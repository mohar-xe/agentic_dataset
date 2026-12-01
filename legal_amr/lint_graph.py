"""Mechanical invariants that go beyond "the PENMAN parses".

``validate_amr`` proves the graph is well-formed core AMR and
``check_legal_amr`` proves the legal tagset is used correctly. Neither proves
that the graph says the same thing as the sentence. The checks here target the
failure families found in the manual audit:

* a clause was dropped (the clause inventory does not match the predicates);
* a predicate has the same ``:ARGn`` twice;
* an inverse ``:ARGn-of`` duplicates a role the target already fills;
* a legal tag is used for the wrong kind of referent;
* a rewrite duplicates text or replaces a pronoun with a name already present.

They are deliberately conservative: a check must catch a real defect without
failing the clean reference graphs. Anything uncertain is reported in the
``checks`` block as an advisory, not as an error.
"""

from __future__ import annotations

import re
from typing import Any

try:  # penman is optional before dependencies are installed
    import penman
except ImportError:  # pragma: no cover
    penman = None

from legal_amr.common import coverage as _coverage
from legal_amr.common import stem
from legal_amr.rewrite import apply_edits

# Roles that may occur at most once on one predicate. ``:mod``, ``:time``,
# ``:location`` and ``:opN`` are intentionally absent: they can legitimately
# repeat.
SINGLE_VALUED = frozenset(
    [f":ARG{i}" for i in range(10)]
    + [
        ":legal-cites", ":legal-overrules", ":legal-amends", ":legal-repeals",
        ":legal-notifies", ":legal-implements", ":legal-applies-to",
        ":legal-exempts", ":legal-empowers", ":legal-delegates-to",
        ":legal-administered-by", ":legal-defines",
        ":legal-name", ":legal-level", ":legal-type", ":legal-year",
        ":legal-jurisdiction", ":legal-citation", ":legal-status",
        ":legal-valid-from", ":legal-valid-until", ":legal-enacted-on",
        ":legal-notified-on", ":legal-weight", ":polarity",
    ]
)

PRONOUNS = frozenset({
    "it", "its", "they", "them", "their", "he", "him", "his", "she", "her",
    "this", "these", "those", "such", "the same",
})

DEFINE_RE = re.compile(
    r"\b(mean|means|meaning|define[sd]?|definition|defined as|"
    r"referred to as|known as|called)\b",
    re.IGNORECASE,
)
NOTIFICATION_RE = re.compile(
    r"\b(notif\w*|gazette|s\.?o\.?\s*\d|extraordinary)\b", re.IGNORECASE
)
REGULATION_RE = re.compile(r"\b(regulation|regulations|rules?)\b", re.IGNORECASE)
NEGATION_RE = re.compile(
    r"\b(not|never|no|none|without|neither|nor|cannot)\b", re.IGNORECASE)
CRITICAL_WORDS = frozenset({
    "first", "second", "third", "last", "only", "all", "every", "each",
    "both", "none", "never", "without",
})


def _decode(amr: str):
    if penman is None or not amr or not amr.strip():
        return None
    try:
        return penman.decode(amr.strip())
    except Exception:  # noqa: BLE001 - invalid graphs are reported elsewhere
        return None


def _parts(graph):
    concepts: dict[str, str] = {}
    edges: list[tuple[str, str, str]] = []
    attributes: list[tuple[str, str, str]] = []
    for source, role, target in graph.triples:
        if role in (":instance", "instance"):
            concepts[str(source)] = str(target)
        elif str(target).startswith('"') or re.fullmatch(r"-?\d+", str(target)):
            attributes.append((str(source), str(role), str(target)))
        else:
            edges.append((str(source), str(role), str(target)))
    return concepts, edges, attributes


def _lemma(value: str) -> str:
    """``acknowledge-01`` -> ``acknowledg`` (same stemmer as coverage)."""
    text = str(value).strip().strip('"').lower()
    text = re.sub(r"-\d+$", "", text)
    return stem(text)


def _same_lemma(a: str, b: str) -> bool:
    la, lb = _lemma(a), _lemma(b)
    if not la or not lb:
        return False
    return la == lb or (len(la) >= 4 and len(lb) >= 4 and (la in lb or lb in la))


def duplicate_roles(edges) -> list[str]:
    """Return one message per predicate that repeats a single-valued role."""
    seen: dict[tuple[str, str], int] = {}
    for source, role, _ in edges:
        if role in SINGLE_VALUED:
            seen[(source, role)] = seen.get((source, role), 0) + 1
    return [
        f"{source} has {count} fillers for {role}"
        for (source, role), count in sorted(seen.items())
        if count > 1
    ]


def inverse_collisions(edges) -> list[str]:
    """``(x :ARGn-of p)`` when ``p`` already has a different explicit ARGn."""
    explicit: dict[tuple[str, str], list[str]] = {}
    for source, role, target in edges:
        if role.startswith(":ARG") and role[4:].isdigit():
            explicit.setdefault((source, role), []).append(target)
    out: list[str] = []
    for source, role, target in edges:
        match = re.fullmatch(r":ARG(\d+)-of", role)
        if not match:
            continue
        forward = f":ARG{match.group(1)}"
        fillers = explicit.get((target, forward), [])
        if any(filler != source for filler in fillers):
            out.append(
                f"{target} already has {forward} {fillers}; adding "
                f"{source} through {role} would duplicate it"
            )
    return out


def clause_errors(clauses: Any, checks: Any, concepts: dict[str, str]
                  ) -> tuple[list[str], int, int]:
    """Check the model's pre-graph clause inventory against the graph."""
    errors: list[str] = []
    if not clauses:
        return errors, 0, 0
    if not isinstance(clauses, list):
        return ["clauses must be a list"], 0, 0
    total = len(clauses)
    graphed = 0
    known = set(concepts.values())
    for index, clause in enumerate(clauses):
        if not isinstance(clause, dict):
            errors.append(f"clauses[{index}] is not an object")
            continue
        predicate = str(clause.get("predicate") or "").strip()
        if not predicate:
            errors.append(f"clauses[{index}] has no predicate")
            continue
        if any(_same_lemma(predicate, concept) for concept in known):
            graphed += 1
        else:
            errors.append(
                f"clauses[{index}] predicate {predicate!r} has no node in the "
                "graph (dropped clause?)"
            )
    if isinstance(checks, dict):
        try:
            claimed_total = int(checks.get("clauses_total"))
        except (TypeError, ValueError):
            claimed_total = None
        try:
            claimed_graphed = int(checks.get("clauses_graphed"))
        except (TypeError, ValueError):
            claimed_graphed = None
        if claimed_total is not None and claimed_total != total:
            errors.append(
                f"checks.clauses_total={claimed_total} but clauses has {total}"
            )
        if claimed_graphed is not None and claimed_graphed != graphed:
            errors.append(
                f"checks.clauses_graphed={claimed_graphed} but {graphed} "
                "clause predicates are in the graph"
            )
    return errors, total, graphed


def _token_spans(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(0), m.start(), m.end())
            for m in re.finditer(r"\S+", text)]


def subordinator_errors(sentence: str, clauses: Any) -> list[str]:
    """Every subordinator in the sentence needs a clause entry.

    This is the cheapest guard against the "only the main clause was graphed"
    family: a concessive or conditional marker cannot silently disappear.
    ``that`` is deliberately excluded because it is too often a complementizer
    rather than a clause boundary.
    """
    if not clauses:
        return []
    spans = " ".join(
        str(clause.get("span") or "").lower()
        for clause in clauses if isinstance(clause, dict)
    )
    out: list[str] = []
    for match in re.finditer(
            r"\b(while|although|though|if|unless|because|since|who|which|"
            r"when|after|before)\b", sentence, re.IGNORECASE):
        marker = match.group(1).lower()
        if marker not in spans:
            out.append(
                f"subordinator {marker!r} has no clause entry (dropped "
                "subordinate clause?)"
            )
    return out


def coordination_errors(sentence: str, edges,
                        concepts: dict[str, str]) -> list[str]:
    """A coordinated pair that shares a head noun must keep it on both sides.

    Narrow on purpose: only the ``X and Y <head>`` pattern, where the head is
    a common legal/work noun. ``monitoring and enforcement mechanisms`` must
    yield two ``mechanism`` nodes, not one verb and one noun.
    """
    heads = ("mechanism", "provision", "rule", "standard", "duty", "right",
             "requirement", "policy", "authority", "committee", "body")
    pattern = re.compile(
        r"\b(\w+)\s+and\s+(\w+)\s+(" + "|".join(heads) + r")s?\b",
        re.IGNORECASE,
    )
    out: list[str] = []
    for match in pattern.finditer(sentence):
        head = match.group(3).lower()
        for source in {s for s, r, _ in edges if r == ":op1"}:
            op_targets = [t for s, r, t in edges
                          if s == source and r.startswith(":op")]
            op_concepts = [concepts.get(t, t) for t in op_targets]
            if len(op_concepts) < 2:
                continue
            if not any(head in str(c).lower() for c in op_concepts):
                continue  # this :and is not the one in the sentence
            missing = [c for c in op_concepts if head not in str(c).lower()]
            if missing:
                out.append(
                    f"coordination around {head!r} drops the head on "
                    f"{missing}; repeat the noun on every conjunct"
                )
            break
    return out


def rewrite_errors(original: str, sentence: str, edits: list[dict[str, Any]],
                   cfg: dict[str, Any]) -> tuple[list[str], bool, list[Any]]:
    """Rewrite-specific corruption checks, on top of ``validate_rewrite``."""
    errors: list[str] = []
    rewritten, located, edit_errors = apply_edits(original, edits or [], cfg)
    errors.extend(edit_errors)
    if rewritten is None:
        return errors, False, located
    if rewritten != sentence:
        errors.append("sentence is not equal to original with the declared edits")

    original_lower = original.lower()
    for edit in located:
        surface = str(edit.surface or "").strip().lower()
        replacement = str(edit.replacement or "").strip()
        if surface in PRONOUNS and replacement:
            before = original[:edit.start] + original[edit.end:]
            if replacement.lower() in before.lower():
                errors.append(
                    f"edit replaces pronoun {edit.surface!r} with "
                    f"{replacement!r}, which already occurs in the sentence "
                    "(duplicate introduced)"
                )

    # Adjacent n-grams duplicated by a replacement.
    spans = [(e.start, e.end) for e in located if 0 <= e.start < e.end]
    if spans:
        tokens = _token_spans(rewritten)
        for n in (2, 3, 4):
            for i in range(len(tokens) - n + 1):
                window = " ".join(t[0].lower() for t in tokens[i:i + n])
                overlap = any(
                    tokens[i][1] < end and start < tokens[i + n - 1][2]
                    for start, end in spans
                )
                if not overlap:
                    continue
                rest = " ".join(
                    t[0].lower() for t in tokens[:i] + tokens[i + n:]
                )
                if window and window in rest:
                    errors.append(
                        f"edit introduces a duplicate {n}-gram: {window!r}"
                    )
                    break
            else:
                continue
            break
    return errors, True, located


def legal_lexical_errors(sentence: str, edges, attributes, concepts
                         ) -> list[str]:
    """Catch legal tags that the sentence's own words do not license."""
    errors: list[str] = []
    instances = set(concepts.values())
    if "notification" in instances and not NOTIFICATION_RE.search(sentence):
        errors.append(
            "concept 'notification' used without a notification/gazette word "
            "in the sentence; use a core noun (roll/list/document) instead"
        )
    if "regulation" in instances and not REGULATION_RE.search(sentence):
        errors.append(
            "concept 'regulation' used without regulation/rules in the sentence"
        )
    if any(role == ":legal-defines" for _, role, _ in edges + attributes):
        if not DEFINE_RE.search(sentence):
            errors.append(
                ":legal-defines used without a definition trigger "
                "(means/defined/referred to as); use :purpose/:topic instead"
            )
    return errors


def critical_word_errors(sentence: str, amr: str, edges) -> list[str]:
    """Ordinals/quantifiers/negation change meaning; they cannot vanish.

    Negation is satisfied by a ``:polarity -`` edge. The other words must
    survive as a concept, ``:mod`` or attribute.
    """
    graph_text = amr.lower()
    graph_stems = {stem(w) for w in re.findall(r"[A-Za-z][A-Za-z'-]+",
                                               graph_text)}
    has_negative_polarity = any(
        role == ":polarity" and str(target).strip() == "-"
        for _, role, target in edges)
    out: list[str] = []
    for word in CRITICAL_WORDS:
        if not re.search(rf"\b{word}\b", sentence, re.IGNORECASE):
            continue
        if NEGATION_RE.fullmatch(word) and has_negative_polarity:
            continue
        if word in graph_text or stem(word) in graph_stems:
            continue
        out.append(
            f"meaning-critical word {word!r} is absent from the graph"
        )
    return out


def audit(original: str, sentence: str, amr: str,
          edits: list[dict[str, Any]] | None, cfg: dict[str, Any],
          clauses: Any = None, checks: Any = None) -> dict[str, Any]:
    """Compute the full lint report for one answer."""
    graph = _decode(amr)
    if graph is None:
        return {
            "errors": ["graph could not be decoded"],
            "duplicate_roles": [],
            "inverse_collisions": [],
            "clauses_total": len(clauses or []),
            "clauses_graphed": 0,
            "rewrite_ok": False,
            "coverage": _coverage(sentence, amr) if amr else 0.0,
            "uncovered_content": [],
        }
    concepts, edges, attributes = _parts(graph)
    dup = duplicate_roles(edges + attributes)
    inv = inverse_collisions(edges)
    clause_errs, clause_total, clause_graphed = clause_errors(
        clauses, checks, concepts)
    subordinator_errs = subordinator_errors(sentence, clauses)
    coord_errs = coordination_errors(sentence, edges, concepts)
    rewrite_errs, rewrite_ok, _ = rewrite_errors(
        original, sentence, edits or [], cfg)
    lexical = legal_lexical_errors(sentence, edges, attributes, concepts)
    critical = critical_word_errors(sentence, amr, edges)
    claim_errs: list[str] = []
    if isinstance(checks, dict):
        for key, actual in (("duplicate_roles", len(dup)),
                            ("inverse_collisions", len(inv))):
            if key in checks:
                value = checks.get(key)
                if isinstance(value, list):
                    claimed = len(value)
                else:
                    try:
                        claimed = int(value)
                    except (TypeError, ValueError):
                        claimed = None
                if claimed is not None and claimed != actual:
                    claim_errs.append(
                        f"checks.{key}={claimed} but the graph has {actual}"
                    )
        if "rewrite_ok" in checks and bool(checks.get("rewrite_ok")) != rewrite_ok:
            claim_errs.append(
                "checks.rewrite_ok does not match the rewrite check"
            )
    errors = (dup + inv + clause_errs + subordinator_errs + coord_errs
              + rewrite_errs + lexical + critical + claim_errs)

    # Advisory only: which content words are absent from the graph. Clean
    # graphs can legitimately abstract some of them, so this is not an error.
    sent_tokens = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]+", sentence)
                   if len(w) > 3]
    graph_text = amr.lower()
    graph_stems = {stem(w) for w in re.findall(r"[A-Za-z][A-Za-z'-]+",
                                               graph_text)}
    uncovered = sorted({
        w for w in sent_tokens
        if w.lower() not in graph_text and stem(w.lower()) not in graph_stems
    })
    return {
        "errors": errors,
        "duplicate_roles": dup,
        "inverse_collisions": inv,
        "clauses_total": clause_total,
        "clauses_graphed": clause_graphed,
        "rewrite_ok": rewrite_ok,
        "coverage": round(_coverage(sentence, amr), 3) if amr else 0.0,
        "uncovered_content": uncovered[:20],
    }
