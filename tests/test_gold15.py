"""Regression tests for the gold-15 reference set and the lint contract."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from legal_amr.check import check_graph
from legal_amr.config import load_config
from legal_amr.lint_graph import _same_lemma


def _rows(name: str) -> dict[str, dict]:
    path = ROOT / "evals" / "gold15" / name
    with path.open(encoding="utf-8") as handle:
        return {row["id"]: row for row in
                (json.loads(line) for line in handle if line.strip())}


def _concepts(amr: str) -> set[str]:
    import penman
    graph = penman.decode(amr)
    return {str(target) for _, role, target in graph.triples
            if role in (":instance", "instance")}


class Gold15Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cfg = load_config()
        cls.cases = _rows("cases.jsonl")
        cls.expected = _rows("expected.jsonl")
        cls.before = _rows("before.jsonl")

    def test_fifteen_cases_five_each(self) -> None:
        self.assertEqual(len(self.expected), 15)
        verdicts = [self.cases[key]["before"]["verdict"]
                    for key in self.expected]
        self.assertEqual(verdicts.count("clean"), 5)
        self.assertEqual(verdicts.count("minor"), 5)
        self.assertEqual(verdicts.count("major"), 5)

    def test_expected_is_lint_clean(self) -> None:
        for case_id, row in self.expected.items():
            with self.subTest(case=case_id):
                report = check_graph(
                    row["sentence_original"], row["sentence"], row["amr"],
                    row.get("edits") or [], self.cfg,
                    clauses=row.get("clauses"), checks=row.get("checks"),
                    require_audit=True, enforce_lint=True,
                )
                self.assertTrue(report["ok"], report["errors"])
                checks = report["checks"]
                self.assertEqual(checks["clauses_total"],
                                 checks["clauses_graphed"])
                self.assertEqual(checks["duplicate_roles"], 0)
                self.assertEqual(checks["inverse_collisions"], 0)
                self.assertTrue(checks["rewrite_ok"])

    def test_expected_has_audit_fields(self) -> None:
        for case_id, row in self.expected.items():
            with self.subTest(case=case_id):
                self.assertTrue(row.get("clauses"))
                self.assertTrue(row.get("checks"))
                self.assertEqual(row["verdict"], "clean")
                self.assertTrue(row.get("rule_ids"))

    def test_clean_before_cases_have_no_lint_failures(self) -> None:
        for case_id, case in self.cases.items():
            if case["before"]["verdict"] != "clean":
                continue
            row = self.before[case_id]
            report = check_graph(
                row["sentence_original"], row["sentence"], row["amr"],
                row.get("edits") or [], self.cfg,
                require_audit=False, enforce_lint=True,
            )
            with self.subTest(case=case_id):
                self.assertTrue(report["ok"], report["errors"])

    def test_lint_catches_most_original_defects(self) -> None:
        caught = []
        for case_id, case in self.cases.items():
            if case["before"]["verdict"] == "clean":
                continue
            row = self.before[case_id]
            report = check_graph(
                row["sentence_original"], row["sentence"], row["amr"],
                row.get("edits") or [], self.cfg,
                require_audit=False, enforce_lint=True,
            )
            if not report["ok"]:
                caught.append(case_id)
        # 023, 026, 072, 090, 179, 286, 349
        self.assertGreaterEqual(len(caught), 7, caught)

    def test_gold_clause_coverage_exposes_omissions(self) -> None:
        for case_id in ("legal-000005", "legal-000037", "legal-000179"):
            expected = self.expected[case_id]
            before = self.before[case_id]
            concepts = _concepts(before["amr"])
            covered = sum(
                1 for clause in expected["clauses"]
                if any(_same_lemma(clause["predicate"], concept)
                       for concept in concepts)
            )
            with self.subTest(case=case_id):
                self.assertLess(covered, len(expected["clauses"]))

    def test_prompt_contract_is_present(self) -> None:
        from legal_amr.prompt import system_prompt
        prompt = system_prompt(self.cfg)
        for marker in (
            "C1 CLAUSE INVENTORY", "C2 SUBORDINATOR MAP", "C3 COORDINATION",
            "R1 ROLE CARDINALITY", "R2 INVERSE ROLES", "R3 FRAME DIRECTION",
            "T1 LEGAL CONCEPT", "T3 LEGAL RELATION SENSE", "W2 PRONOUN GUARD",
            "S1 SELF-CHECK", '"clauses"', '"checks"', "clauses_graphed",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, prompt)


if __name__ == "__main__":
    unittest.main()
