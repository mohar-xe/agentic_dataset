"""One place to validate an agent-produced graph.

Wraps the reused core/schema checkers and adds the rewrite invariant. The
result is the object the agent gets back from the ``check_amr`` tool and the
object the runner records in the event log.

Beyond validity, ``lint_graph`` enforces the meaning-preservation invariants
(clause inventory, role cardinality, inverse collisions, legal-lexical
licensing, rewrite integrity). A graph that is valid PENMAN but wrong is not
accepted.
"""

from __future__ import annotations

from typing import Any

from legal_amr.common import coverage as _coverage
from legal_amr.lint_graph import audit as _audit
from legal_amr.rewrite import validate_rewrite


def check_graph(original: str, sentence: str, amr: str,
                edits: list[dict[str, Any]], cfg: dict,
                clauses: list[dict[str, Any]] | None = None,
                checks: dict[str, Any] | None = None,
                require_audit: bool = False,
                enforce_lint: bool = True) -> dict[str, Any]:
    ok, errors, info = validate_rewrite(original, sentence, amr, edits or [], cfg)
    report = _audit(original, sentence, amr, edits or [], cfg, clauses, checks)
    lint_errors = list(report["errors"]) if enforce_lint else []
    errors = list(errors) + lint_errors
    if require_audit:
        if not clauses:
            errors.append(
                "missing clauses inventory: list every clause before graphing"
            )
        if not checks:
            errors.append(
                "missing checks block: report clauses_total, clauses_graphed, "
                "duplicate_roles, inverse_collisions and rewrite_ok"
            )
    return {
        "ok": ok and not lint_errors,
        "errors": errors,
        "n_errors": len(errors),
        "coverage": round(_coverage(sentence, amr), 3) if amr else None,
        "legal_concepts": (info.get("schema") or {}).get("legal_concepts", []),
        "legal_relations": (info.get("schema") or {}).get("legal_relations", {}),
        "edits": info.get("edits", []),
        "checks": {
            "clauses_total": report["clauses_total"],
            "clauses_graphed": report["clauses_graphed"],
            "duplicate_roles": len(report["duplicate_roles"]),
            "inverse_collisions": len(report["inverse_collisions"]),
            "rewrite_ok": report["rewrite_ok"],
            "uncovered_content": report["uncovered_content"],
            "coverage": report["coverage"],
        },
    }
