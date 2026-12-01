"""Build the 15-case gold input packets from the corpus and the Gemma run.

Inputs:
  data/india.db                          article/paragraph/sentence text
  evals/gold15/before.jsonl              15 original Gemma records
  artifacts/reviews/manual_quality_review_gemma4_100.csv   verdicts

Output:
  evals/gold15/cases.jsonl               input packets (no expected graph)
"""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "india.db"
BEFORE = ROOT / "evals" / "gold15" / "before.jsonl"
REVIEW = ROOT / "artifacts" / "reviews" / "manual_quality_review_gemma4_100.csv"
OUT = ROOT / "evals" / "gold15" / "cases.jsonl"


def main() -> None:
    before = [json.loads(line) for line in BEFORE.open(encoding="utf-8")
              if line.strip()]
    review = {row["id"]: row for row in csv.DictReader(REVIEW.open(encoding="utf-8"))}
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row

    ledger_by_article: dict[int, list[dict]] = {}
    cases = []
    for rec in sorted(before, key=lambda r: (r["article_id"], r["sentence_id"])):
        aid = rec["article_id"]
        sentence_id = rec["sentence_id"]
        article = conn.execute(
            "select * from articles where id=?", (aid,)).fetchone()
        para = conn.execute(
            "select * from paragraphs where id=?", (rec["paragraph_id"],)
        ).fetchone()
        para_rows = conn.execute(
            "select id, idx, text from sentences where paragraph_id=? "
            "order by idx", (rec["paragraph_id"],)).fetchall()
        paragraph_text = " ".join(row["text"] for row in para_rows)

        ledger = ledger_by_article.setdefault(aid, [])
        verdict = review.get(rec["id"], {})
        cases.append({
            "id": rec["id"],
            "sentence_id": sentence_id,
            "paragraph_id": rec["paragraph_id"],
            "para_index": rec["para_index"],
            "sentence_index": rec["sentence_index"],
            "source": rec["source"],
            "article_id": aid,
            "article_title": rec["article_title"],
            "article": {
                "id": aid,
                "title": article["title"] if article else rec["article_title"],
                "source": article["source"] if article else rec["source"],
                "statutes": json.loads(para["statutes"] or "[]") if para else [],
                "provisions": json.loads(para["provisions"] or "[]") if para else [],
                "precedents": json.loads(para["precedents"] or "[]") if para else [],
            },
            "paragraph": paragraph_text,
            "sentence_original": rec["sentence_original"],
            "ledger": [dict(entry) for entry in ledger],
            "before": {
                "verdict": verdict.get("verdict", ""),
                "issue": verdict.get("issue", ""),
                "note": verdict.get("note", ""),
                "sentence": rec["sentence"],
                "amr": rec["amr"],
                "edits": rec.get("edits") or [],
                "entities": rec.get("entities") or [],
            },
        })

        # The ledger after this sentence is what the next sentence would see.
        for entry in rec.get("entities") or []:
            name = entry.get("name")
            if name and not any(e.get("name") == name for e in ledger):
                ledger.append({
                    "name": name,
                    "kind": entry.get("kind"),
                    "alias": entry.get("alias"),
                    "aliases": [entry["alias"]] if entry.get("alias") else [],
                    "wiki": entry.get("wiki"),
                    "declared_at": sentence_id,
                })

    OUT.write_text(
        "".join(json.dumps(case, ensure_ascii=False) + "\n" for case in cases),
        encoding="utf-8",
    )
    print(f"wrote {len(cases)} cases to {OUT}")


if __name__ == "__main__":
    main()
