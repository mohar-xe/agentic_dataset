#!/usr/bin/env python3
"""Run the agent on exactly the 15 gold cases and score the result.

Each case is generated independently: the agent sees the paragraph that
contains the case sentence (so it can split it itself, as usual) and starts
from the ledger recorded in ``cases.jsonl``. Outputs go to one small run
directory per case, then the 15 records are collected into
``evals/gold15/predictions.jsonl`` and scored with ``legal_amr.eval_gold``.

This is the generation command for the reference set. It needs an LLM
(``--model`` + ``--api-url`` or ``AMR_MODEL``/``AMR_API_URL``); SPRING graphs
come from the warm cache, so the local parser is not loaded.

Usage::

    python scripts/run_gold15.py --model openai/gpt-4.1 --api-url ...
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from legal_amr.agent import ArticleAgent
from legal_amr.config import load_config
from legal_amr.corpus import Article, Corpus
from legal_amr.llm import OpenAIClient
from legal_amr.run import load_base_graphs
from legal_amr.spring import SpringParser
from legal_amr.store import EventLog, OutputSink
from legal_amr.wiki import LiveWiki

CASES = ROOT / "evals" / "gold15" / "cases.jsonl"
PRED = ROOT / "evals" / "gold15" / "predictions.jsonl"
REPORT = ROOT / "artifacts" / "analysis" / "gold15_run_report.json"


def read_cases(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cases", type=Path, default=CASES)
    p.add_argument("--out", type=Path, default=ROOT / "data" / "runs" / "gold15")
    p.add_argument("--model", default=None)
    p.add_argument("--api-url", default=None)
    p.add_argument("--api-key", default=None)
    p.add_argument("--force", action="store_true",
                   help="delete existing per-case run directories first")
    p.add_argument("--limit", type=int, default=0,
                   help="run only the first N cases (debugging)")
    p.add_argument("--dry-run", action="store_true",
                   help="check cases and cached SPRING graphs, call no model")
    p.add_argument("--no-eval", action="store_true",
                   help="write predictions but do not run eval_gold")
    return p.parse_args()


def sub_article(full: Article, paragraph_id: int) -> Article:
    """The real article, restricted to the paragraph the case sentence is in."""
    sentences = [s for s in full.sentences if s.paragraph_id == paragraph_id]
    return Article(
        id=full.id, title=full.title, source=full.source,
        sentences=sentences, statutes=full.statutes,
        provisions=full.provisions, precedents=full.precedents,
    )


def main() -> None:
    args = parse_args()
    cases = read_cases(args.cases)
    if args.limit:
        cases = cases[: args.limit]
    if not cases:
        raise SystemExit("no cases selected")

    overrides: dict = {}
    if args.model:
        overrides["model"] = args.model
    if args.api_url or args.api_key:
        overrides["llm"] = {}
        if args.api_url:
            overrides["llm"]["api_url"] = args.api_url
        if args.api_key:
            overrides["llm"]["api_key"] = args.api_key
    cfg = load_config(overrides=overrides or None)

    corpus_path = Path(cfg["corpus_db"])
    if not corpus_path.exists():
        raise SystemExit(f"corpus database not found: {corpus_path}")
    corpus = Corpus(cfg["corpus_db"])

    wanted = {int(case["sentence_id"]) for case in cases}
    cache_path = Path(cfg.get("base_graphs") or "")
    if not cache_path.exists():
        cache_path = ROOT / "data" / "precomputed" / "graphs.jsonl"
    base = load_base_graphs(cache_path, wanted)
    missing = sorted(wanted.difference(base))
    print(f"cases: {len(cases)} | SPRING cached: {len(wanted) - len(missing)}"
          f"/{len(wanted)} | cache: {cache_path}", file=sys.stderr)
    if missing:
        raise SystemExit(
            "no cached SPRING graph for sentence ids "
            f"{missing}; add them to {cache_path} or precompute first"
        )
    if args.dry_run:
        for case in cases:
            full = corpus.get_article(int(case["article_id"]))
            para = sub_article(full, int(case["paragraph_id"]))
            print(f"{case['id']}  article {full.id}  "
                  f"{len(para.sentences)} sentence(s) in paragraph  "
                  f"ledger {len(case.get('ledger') or [])}")
        return

    if not cfg.get("model") or not cfg["llm"].get("api_url"):
        raise SystemExit(
            "real run needs an LLM: pass --model and --api-url, or set "
            "AMR_MODEL / AMR_API_URL"
        )

    wiki = LiveWiki(cfg["wiki"])
    spring = SpringParser(cache=base)
    out_root = args.out
    if args.force and out_root.exists():
        shutil.rmtree(out_root)
    out_root.mkdir(parents=True, exist_ok=True)

    records: list[dict] = []
    for case in cases:
        case_id = case["id"]
        run_dir = out_root / case_id
        if run_dir.exists() and (run_dir / "done.jsonl").exists():
            print(f"{case_id}: already done, reusing", file=sys.stderr)
        else:
            sink = OutputSink(run_dir)
            log = EventLog(run_dir / "events")
            # Start from the ledger the original run had for this sentence, so
            # pronouns and aliases resolve as they did in the article.
            sink.save_checkpoint(int(case["article_id"]), {
                "next_index": 0, "ledger": case.get("ledger") or [],
                "stats": {}, "reject_reasons": {}, "rewrite_kinds": {},
                "tool_calls": {},
            })
            full = corpus.get_article(int(case["article_id"]))
            article = sub_article(full, int(case["paragraph_id"]))
            agent = ArticleAgent(cfg, corpus, wiki, sink, log,
                                 OpenAIClient(cfg), spring)
            summary = agent.run(article)
            print(f"{case_id}: article {summary.get('article_id')} "
                  f"accepted={summary.get('sentences_accepted')} "
                  f"rejected={summary.get('sentences_rejected')} "
                  f"repairs={summary.get('repairs')}", file=sys.stderr)
        rows = []
        path = run_dir / "records.jsonl"
        if path.exists():
            with path.open(encoding="utf-8") as handle:
                rows = [json.loads(line) for line in handle if line.strip()]
        match = [row for row in rows if row.get("id") == case_id]
        if match:
            records.append(match[-1])
        else:
            rejected = run_dir / "rejected.jsonl"
            reason = "no record"
            if rejected.exists():
                with rejected.open(encoding="utf-8") as handle:
                    for line in handle:
                        row = json.loads(line)
                        if row.get("id") == case_id:
                            reason = row.get("reason") or reason
            print(f"{case_id}: NOT ACCEPTED ({reason})", file=sys.stderr)

    PRED.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records),
        encoding="utf-8",
    )
    print(f"wrote {len(records)}/{len(cases)} predictions to {PRED}",
          file=sys.stderr)

    if args.no_eval:
        return
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "legal_amr.eval_gold",
           "--cases", str(args.cases), "--pred", str(PRED),
           "--json", str(REPORT)]
    print("running:", " ".join(cmd), file=sys.stderr)
    raise SystemExit(subprocess.call(cmd, cwd=str(ROOT)))


if __name__ == "__main__":
    main()
