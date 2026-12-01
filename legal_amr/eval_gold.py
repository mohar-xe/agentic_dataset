"""Compare agent output with the 15-case reference set.

This is a **reference report, not a pass/fail gate**. It prints how close each
prediction is to the expected sentence and graph, plus the lint result, so a
human can review the differences. The only hard checks are the mechanical ones
(valid PENMAN, Legal-AMR schema, clause/role/rewrite invariants).

Usage::

    python -m legal_amr.eval_gold \
        --cases evals/gold15/cases.jsonl \
        --expected evals/gold15/expected.jsonl \
        --pred predictions.jsonl

Without ``--pred`` it scores the expected file against itself (a self-test).
"""

from __future__ import annotations

import argparse
import difflib
import json
import sys
from pathlib import Path
from typing import Any

try:
    import penman
except ImportError:  # pragma: no cover
    penman = None

from legal_amr.check import check_graph
from legal_amr.config import load_config
from legal_amr.lint_graph import _same_lemma


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _index(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(row.get("id")): row for row in rows if row.get("id")}


def _sentence_ratio(a: str, b: str) -> float:
    return round(difflib.SequenceMatcher(None, a or "", b or "").ratio(), 3)


def _canonical(amr: str) -> list[tuple[str, str, str]] | None:
    """Rename variables by first appearance and return sorted triples."""
    if penman is None or not amr or not amr.strip():
        return None
    try:
        graph = penman.decode(amr.strip())
    except Exception:  # noqa: BLE001
        return None
    mapping: dict[str, str] = {}
    out: list[tuple[str, str, str]] = []
    for source, role, target in graph.triples:
        if role in (":instance", "instance"):
            out.append((str(source), ":instance", str(target)))
            continue
        src = str(source)
        if src not in mapping:
            mapping[src] = f"v{len(mapping)}"
        tgt = str(target)
        if tgt.startswith('"') or tgt.lstrip("-").isdigit():
            value = tgt
        else:
            if tgt not in mapping:
                mapping[tgt] = f"v{len(mapping)}"
            value = mapping[tgt]
        out.append((mapping[src], str(role), value))
    return sorted(out)


def _graph_similarity(expected: str, predicted: str
                      ) -> tuple[float | None, bool]:
    """Smatch F1 (or concept/edge F1 fallback) and exact alpha-equality."""
    if not expected or not predicted:
        return None, False
    exact = _canonical(expected) == _canonical(predicted)
    if exact:
        return 1.0, True
    try:
        import smatch
        match, test, gold = smatch.get_amr_match(expected, predicted)
        if test + gold:
            return round(2 * match / (test + gold), 3), exact
    except Exception:  # noqa: BLE001 - optional dependency
        pass
    return None, exact


def _concepts(amr: str) -> set[str]:
    graph = None
    if penman is not None and amr and amr.strip():
        try:
            graph = penman.decode(amr.strip())
        except Exception:  # noqa: BLE001
            graph = None
    if graph is None:
        return set()
    return {str(t) for _, role, t in graph.triples
            if role in (":instance", "instance")}


def _clause_coverage(clauses: list[dict[str, Any]], amr: str
                     ) -> tuple[int, int]:
    concepts = _concepts(amr)
    total = 0
    covered = 0
    for clause in clauses or []:
        if not isinstance(clause, dict):
            continue
        predicate = str(clause.get("predicate") or "").strip()
        if not predicate:
            continue
        total += 1
        if any(_same_lemma(predicate, concept) for concept in concepts):
            covered += 1
    return covered, total


def _first_diff(expected: str, predicted: str) -> str:
    diff = difflib.unified_diff(
        (expected or "").splitlines(), (predicted or "").splitlines(),
        fromfile="expected", tofile="predicted", lineterm="", n=0,
    )
    lines = list(diff)[:8]
    return "\n".join(lines) if lines else ""


def _score_one(case: dict[str, Any], expected: dict[str, Any],
               predicted: dict[str, Any], cfg: dict[str, Any],
               legacy: bool = False) -> dict[str, Any]:
    original = case.get("sentence_original") or case.get("sentence") or ""
    sentence = predicted.get("sentence") or original
    amr = predicted.get("amr") or ""
    edits = predicted.get("edits") or []
    clauses = predicted.get("clauses") or []
    checks = predicted.get("checks") or {}

    report = check_graph(original, sentence, amr, edits, cfg,
                         clauses=clauses, checks=checks,
                         require_audit=not legacy)
    smatch, exact_graph = _graph_similarity(expected.get("amr", ""), amr)
    clause_covered, clause_total = _clause_coverage(
        expected.get("clauses") or [], amr)
    result = {
        "id": case["id"],
        "verdict_before": (case.get("before") or {}).get("verdict"),
        "issue_before": (case.get("before") or {}).get("issue"),
        "sentence_similarity": _sentence_ratio(
            expected.get("sentence", ""), sentence),
        "graph_similarity": smatch,
        "exact_graph": exact_graph,
        "lint_ok": report["ok"],
        "lint_errors": report["errors"],
        "coverage": report.get("coverage"),
        "clauses_total": report.get("checks", {}).get("clauses_total"),
        "clauses_graphed": report.get("checks", {}).get("clauses_graphed"),
        "gold_clauses_covered": clause_covered,
        "gold_clauses_total": clause_total,
        "sent_expected": expected.get("sentence", ""),
        "sent_predicted": sentence,
        "graph_diff": "" if exact_graph else _first_diff(
            expected.get("amr", ""), amr),
    }
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path,
                        default=Path("evals/gold15/cases.jsonl"))
    parser.add_argument("--expected", type=Path,
                        default=Path("evals/gold15/expected.jsonl"))
    parser.add_argument("--pred", type=Path, default=None,
                        help="agent predictions; omit to self-test expected")
    parser.add_argument("--legacy", action="store_true",
                        help="score old outputs that predate clauses/checks")
    parser.add_argument("--json", type=Path, default=None,
                        help="write the full report here")
    args = parser.parse_args(argv)

    cases = _index(_read_jsonl(args.cases))
    expected = _index(_read_jsonl(args.expected))
    predictions = _index(_read_jsonl(args.pred)) if args.pred else expected
    cfg = load_config()

    rows: list[dict[str, Any]] = []
    for case_id, case in cases.items():
        if case_id not in expected:
            continue
        rows.append(_score_one(
            case, expected[case_id], predictions.get(case_id, {}), cfg,
            legacy=args.legacy))

    print(f"{'id':14s} {'before':7s} {'issue':18s} {'sent':>6s} "
          f"{'graph':>6s} {'clauses':>8s} {'lint':>5s}  detail")
    for row in rows:
        detail = ""
        if not row["lint_ok"]:
            detail = "; ".join(row["lint_errors"])[:110]
        print(f"{row['id']:14s} {str(row['verdict_before']):7s} "
              f"{str(row['issue_before'] or '-'):18s} "
              f"{row['sentence_similarity']:6.2f} "
              f"{(row['graph_similarity'] if row['graph_similarity'] is not None else -1):6.2f} "
              f"{row['gold_clauses_covered']:>3d}/{row['gold_clauses_total']:<4d} "
              f"{'OK' if row['lint_ok'] else 'FAIL':>5s}  {detail}")

    lint_ok = sum(1 for row in rows if row["lint_ok"])
    exact = sum(1 for row in rows if row["exact_graph"])
    print(f"\n{len(rows)} cases | lint clean {lint_ok}/{len(rows)} | "
          f"exact graph {exact}/{len(rows)}")
    print("Similarity is for manual review; it is not a pass/fail threshold.")

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(
            json.dumps({"rows": rows,
                        "lint_clean": lint_ok,
                        "exact_graph": exact,
                        "total": len(rows)}, indent=2, ensure_ascii=False),
            encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
