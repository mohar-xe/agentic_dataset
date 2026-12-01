"""Author the 15 expected outputs and write evals/gold15/expected.jsonl.

The graphs are corrected versions of the Gemma-4 outputs: the clean five are
kept as regression guards, the minor/major ones are repaired against the rules
in ``legal_amr.prompt``. Run this after editing a graph; it refuses to write a
file that fails the mechanical checks.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from legal_amr.check import check_graph
from legal_amr.config import load_config
BEFORE = ROOT / "evals" / "gold15" / "before.jsonl"
OUT = ROOT / "evals" / "gold15" / "expected.jsonl"

CASES: dict[str, dict] = {}

# --------------------------------------------------------------------------- #
# Clean regression guards
# --------------------------------------------------------------------------- #
CASES["legal-000012"] = {
    "sentence": None,  # same as original
    "edits": [],
    "rule_ids": ["C3", "T2"],
    "clauses": [
        {"span": "Sections 29 and 30 recognise the participation of persons "
                 "with disabilities in cultural, recreational and sporting "
                 "activity", "type": "main", "predicate": "recognize-01"},
        {"span": "while sections 40 and 42 address accessibility standards, "
                 "access to information and compliance with accessibility "
                 "requirements", "type": "concessive",
         "predicate": "address-01", "attach_to": "recognize-01",
         "role": ":contrast"},
    ],
    "amr": """(c / contrast-01
      :ARG1 (r / recognize-01
            :ARG0 (a1 / and
                  :op1 (p1 / provision
                        :legal-level "section"
                        :legal-name "Section 29")
                  :op2 (p2 / provision
                        :legal-level "section"
                        :legal-name "Section 30"))
            :ARG1 (p3 / participate-01
                  :ARG0 (p4 / person
                        :ARG0-of (h / have-03
                              :ARG1 (d / disability)))
                  :ARG1 (a2 / and
                        :op1 (act1 / activity
                              :mod (c1 / culture))
                        :op2 (act2 / activity
                              :mod (r1 / recreation))
                        :op3 (act3 / activity
                              :mod (s / sport)))))
      :ARG2 (a / address-01
            :ARG0 (a3 / and
                  :op1 (p5 / provision
                        :legal-level "section"
                        :legal-name "Section 40")
                  :op2 (p6 / provision
                        :legal-level "section"
                        :legal-name "Section 42"))
            :ARG1 (a4 / and
                  :op1 (s1 / standard
                        :mod (a5 / accessibility))
                  :op2 (a6 / access
                        :ARG1 (i / information))
                  :op3 (c2 / compliance
                        :ARG1 (r2 / requirement
                              :mod (a7 / accessibility))))))""",
}

CASES["legal-000451"] = {
    "sentence": None,
    "edits": [],
    "rule_ids": ["C1", "R1"],
    "clauses": [
        {"span": "The petition alleges that the digital modification was made "
                 "without such an amendment", "type": "main",
         "predicate": "allege-01"},
        {"span": "that the digital modification was made without such an "
                 "amendment", "type": "complement", "predicate": "modify-01",
         "attach_to": "allege-01", "role": ":ARG1"},
        {"span": "and seeks restoration of the statutory form",
         "type": "coordinate", "predicate": "seek-01"},
        {"span": "restoration of the statutory form", "type": "complement",
         "predicate": "restore-01", "attach_to": "seek-01", "role": ":ARG1"},
    ],
    "amr": """(a / and
      :op1 (a2 / allege-01
            :ARG0 (p / petition)
            :ARG1 (m / modify-01
                  :mod (d / digital)
                  :manner (a3 / amend-01
                        :polarity -
                        :mod (s / such))))
      :op2 (s2 / seek-01
            :ARG0 p
            :ARG1 (r / restore-01
                  :ARG1 (f / provision
                        :mod (s3 / statute)))))""",
}

CASES["legal-000152"] = {
    "sentence": None,
    "edits": [],
    "rule_ids": ["T1", "T2"],
    "clauses": [
        {"span": "the Transgender Persons (Protection of Rights) Amendment "
                 "Act, 2026 was tabled in the Lok Sabha", "type": "main",
         "predicate": "table-01"},
    ],
    "amr": """(t / table-01
      :ARG1 (s / statute
            :legal-name "Transgender Persons (Protection of Rights) Amendment Act, 2026"
            :legal-year 2026)
      :time (d / date-entity
            :year 2026
            :month 3
            :day 13)
      :location (g / gov-entity
            :legal-name "Lok Sabha"))""",
}

CASES["legal-000269"] = {
    "sentence": None,
    "edits": [],
    "rule_ids": ["C1", "C2"],
    "clauses": [
        {"span": "One person detained during the protests",
         "type": "participial", "predicate": "detain-01"},
        {"span": "who asked not to be named", "type": "relative",
         "predicate": "ask-02", "attach_to": "detain-01", "role": ":ARG0-of"},
        {"span": "told me that they were picked up by the police near Mandi "
                 "House", "type": "main", "predicate": "tell-01"},
        {"span": "that they were picked up by the police near Mandi House",
         "type": "complement", "predicate": "pick-up-04",
         "attach_to": "tell-01", "role": ":ARG1"},
        {"span": "and later left at Narela, on the northern edge of the city, "
                 "roughly 40 kilometres away", "type": "coordinate",
         "predicate": "leave-11"},
    ],
    "amr": """(t / tell-01
      :ARG0 (p / person
            :quant 1
            :ARG1-of (d / detain-01
                  :time (pr / protest-01))
            :ARG0-of (a / ask-02
                  :ARG1 (n / name-01
                        :polarity -
                        :ARG1 p)))
      :ARG1 (a2 / and
            :op1 (p2 / pick-up-04
                  :ARG0 (p3 / gov-entity
                        :legal-name "police")
                  :ARG1 p
                  :location (n2 / location
                        :mod (n3 / near-02
                              :ARG1 (b / building
                                    :name "Mandi House"))))
            :op2 (l / leave-11
                  :ARG0 p
                  :location (l2 / location
                        :name "Narela"
                        :part-of (e / edge
                              :mod (n4 / north)
                              :part-of (c / city))
                        :distance (d2 / distance-quantity
                              :quant 40
                              :unit (k / kilometer)
                              :mod (r / roughly)))
                  :time (a3 / after
                        :op1 p2)))
      :ARG2 (i / i))""",
}

CASES["legal-000421"] = {
    "sentence": (
        "Effectively, Supreme Court of India found that the dropping of the "
        "write-down provisions from the final scheme created a legitimate "
        "expectation that AT-1 bonds will not be written down by "
        "RBI-appointed administrator."
    ),
    "edits": [
        {"surface": "the Court", "occurrence": 1,
         "replacement": "Supreme Court of India",
         "resolved_to": "Supreme Court of India", "evidence": "ledger",
         "kind": "gov-entity"},
        {"surface": "the bonds", "occurrence": 1, "replacement": "AT-1 bonds",
         "resolved_to": "AT-1 bonds", "evidence": "ledger",
         "kind": "legal-instrument"},
        {"surface": "the Administrator", "occurrence": 1,
         "replacement": "RBI-appointed administrator",
         "resolved_to": "RBI-appointed administrator", "evidence": "ledger",
         "kind": "gov-entity"},
    ],
    "rule_ids": ["C1", "T3"],
    "clauses": [
        {"span": "Supreme Court of India found that the dropping of the "
                 "write-down provisions from the final scheme created a "
                 "legitimate expectation", "type": "main",
         "predicate": "find-02"},
        {"span": "the dropping of the write-down provisions from the final "
                 "scheme", "type": "participial", "predicate": "drop-05"},
        {"span": "created a legitimate expectation", "type": "complement",
         "predicate": "create-01", "attach_to": "find-02", "role": ":ARG1"},
        {"span": "a legitimate expectation that AT-1 bonds will not be "
                 "written down", "type": "complement",
         "predicate": "expect-01", "attach_to": "create-01", "role": ":ARG1"},
        {"span": "that AT-1 bonds will not be written down by RBI-appointed "
                 "administrator", "type": "complement",
         "predicate": "write-down-08", "attach_to": "expect-01",
         "role": ":ARG1"},
    ],
    "amr": """(f / find-02
      :ARG0 (s / gov-entity :legal-name "Supreme Court of India")
      :ARG1 (c / create-01
            :ARG0 (d / drop-05
                  :ARG1 (p / provision
                        :ARG1-of (w1 / write-down-08))
                  :ARG2 (s2 / legal-instrument
                        :mod (f2 / final)))
            :ARG1 (e / expect-01
                  :ARG1 (w2 / write-down-08
                        :polarity -
                        :ARG0 (a / gov-entity :legal-name "RBI-appointed administrator")
                        :ARG1 (b / legal-instrument :legal-name "AT-1 bonds"))
                  :ARG1-of (l / legitimate-02)))
      :ARG1-of (e2 / effective-04))""",
}

# --------------------------------------------------------------------------- #
# Minor repairs
# --------------------------------------------------------------------------- #
CASES["legal-000028"] = {
    "sentence": None,
    "edits": [],
    "rule_ids": ["R3", "R4"],
    "clauses": [
        {"span": "a wheelchair user was denied entry to Goa's Mangueshi Temple",
         "type": "main", "predicate": "deny-01"},
        {"span": "because her wheelchair was treated as a vehicle",
         "type": "coordinate", "predicate": "treat-01",
         "attach_to": "deny-01", "role": ":cause"},
        {"span": "an incident that required intervention by disability rights "
                 "groups", "type": "relative", "predicate": "require-01",
         "attach_to": "treat-01", "role": ":ARG1-of"},
        {"span": "intervention by disability rights groups",
         "type": "complement", "predicate": "intervene-01",
         "attach_to": "require-01", "role": ":ARG1"},
        {"span": "rather than resolution through any existing regulatory "
                 "channel", "type": "concessive", "predicate": "resolve-01",
         "attach_to": "intervene-01", "role": ":contrast"},
    ],
    "amr": """(d / deny-01
      :ARG1 (e / enter-01
            :ARG0 (p / person
                  :ARG0-of (u / use-01
                        :ARG1 (w / wheelchair)))
            :ARG1 (t / location
                  :legal-name "Mangueshi Temple"
                  :location (l / location :legal-name "Goa")))
      :ARG2 p
      :time (t1 / date-entity :year 2017)
      :ARG1-of (c / cause-01
            :ARG0 (t2 / treat-01
                  :ARG1 w
                  :ARG2 (v / vehicle)
                  :ARG0-of (r / require-01
                        :ARG1 (i / intervene-01
                              :ARG0 (g / group
                                    :purpose (r2 / right
                                          :ARG1 (d2 / disability)))
                              :contrast (res / resolve-01
                                    :location (ch / channel
                                          :mod "regulatory"
                                          :ARG1-of (ex / exist-01))))))))""",
}

CASES["legal-000072"] = {
    "sentence": None,
    "edits": [],
    "rule_ids": ["C3"],
    "clauses": [
        {"span": "The accessibility standard then must be accompanied by "
                 "adequate monitoring and enforcement mechanisms",
         "type": "main", "predicate": "accompany-01"},
        {"span": "monitoring mechanisms", "type": "purpose",
         "predicate": "monitor-01"},
        {"span": "enforcement mechanisms", "type": "purpose",
         "predicate": "enforce-01"},
    ],
    "amr": """(o / obligate-01
      :ARG2 (a / accompany-01
            :ARG0 (a2 / and
                  :op1 (m / mechanism
                        :purpose (mon / monitor-01))
                  :op2 (m2 / mechanism
                        :purpose (e / enforce-01))
                  :mod (a3 / adequate))
            :ARG1 (s / standard
                  :topic (a4 / access-01)))
      :time (t / then))""",
}

CASES["legal-000090"] = {
    "sentence": None,
    "edits": [],
    "rule_ids": ["T3", "R4"],
    "clauses": [
        {"span": "The 57th GST Council's recommendation on Rule 86A addresses "
                 "this problem", "type": "main", "predicate": "address-02"},
        {"span": "by proposing an objection mechanism and a personal hearing",
         "type": "purpose", "predicate": "propose-01",
         "attach_to": "address-02", "role": ":manner"},
        {"span": "before the officer decides the objection",
         "type": "temporal", "predicate": "decide-01",
         "attach_to": "hearing-02", "role": ":time"},
    ],
    "amr": """(a / address-02
      :ARG0 (r / recommend-01
            :ARG0 (g / gov-entity
                  :legal-name "GST Council"
                  :ord 57)
            :ARG1 (p / provision
                  :legal-name "Rule 86A"))
      :ARG1 (p2 / problem)
      :manner (p3 / propose-01
            :ARG0 r
            :ARG1 (a2 / and
                  :op1 (m / mechanism
                        :purpose (o / objection))
                  :op2 (h / hearing-02
                        :mod "personal"
                        :time (b / before
                              :op1 (d / decide-01
                                    :ARG0 (o2 / officer)
                                    :ARG1 o))))))""",
}

CASES["legal-000349"] = {
    "sentence": None,
    "edits": [],
    "rule_ids": ["T1"],
    "clauses": [
        {"span": "The draft electoral rolls will go live on 1 August 2025",
         "type": "main", "predicate": "go-08"},
    ],
    "amr": """(g / go-08
      :ARG1 (r / roll
            :mod (d2 / draft)
            :mod (e / electoral))
      :ARG2 (l / live)
      :time (d / date-entity
            :year 2025
            :month 8
            :day 1))""",
}

CASES["legal-000286"] = {
    "sentence": None,  # keep the original: the fix is to refuse the bad edit
    "edits": [],
    "rule_ids": ["W1", "W2", "W3"],
    "clauses": [
        {"span": "2025 INSC 162 added that the burden of proving compliance "
                 "lies on the police", "type": "main", "predicate": "add-01"},
        {"span": "that the burden of proving compliance lies on the police",
         "type": "complement", "predicate": "burden-01",
         "attach_to": "add-01", "role": ":ARG1"},
        {"span": "that telling a relative or preparing an arrest memo does "
                 "not suffice", "type": "complement", "predicate": "suffice-01",
         "attach_to": "add-01", "role": ":ARG1"},
        {"span": "telling a relative", "type": "coordinate",
         "predicate": "tell-01"},
        {"span": "preparing an arrest memo", "type": "coordinate",
         "predicate": "prepare-01"},
        {"span": "that once a violation is shown, the court must order release",
         "type": "complement", "predicate": "obligate-01",
         "attach_to": "add-01", "role": ":ARG1"},
        {"span": "once a violation is shown", "type": "temporal",
         "predicate": "show-01", "attach_to": "obligate-01", "role": ":time"},
    ],
    "amr": """(a / add-01
      :ARG0 (j / judgment
            :legal-name "2025 INSC 162"
            :legal-citation "2025 INSC 162")
      :ARG1 (a2 / and
            :op1 (b / burden-01
                  :ARG1 (p / gov-entity
                        :legal-name "police")
                  :ARG2 (p2 / prove-01
                        :ARG0 p
                        :ARG1 (c / comply-01)))
            :op2 (s / suffice-01
                  :polarity -
                  :ARG0 (o / or
                        :op1 (t / tell-01
                              :ARG0 p
                              :ARG2 (r / relative))
                        :op2 (p3 / prepare-01
                              :ARG0 p
                              :ARG1 (m / legal-instrument
                                    :legal-name "arrest memo"
                                    :topic (a3 / arrest-01)))))
            :op3 (o2 / obligate-01
                  :ARG2 (o3 / order-01
                        :ARG0 (c2 / court)
                        :ARG2 (r2 / release-01)
                        :time (s2 / show-01
                              :ARG1 (v / violate-01)))))
      :legal-cites j)""",
}

# --------------------------------------------------------------------------- #
# Major repairs
# --------------------------------------------------------------------------- #
CASES["legal-000005"] = {
    "sentence": None,
    "edits": [],
    "rule_ids": ["C1", "C2", "C4"],
    "clauses": [
        {"span": "While Indian law acknowledges", "type": "concessive",
         "predicate": "acknowledge-01", "attach_to": "fail-01",
         "role": ":concession"},
        {"span": "and recognises the reinforcement of accessibility of "
                 "entertainment to people with disabilities",
         "type": "coordinate", "predicate": "recognize-01"},
        {"span": "it fails to unveil the differentiation between physical "
                 "accessibility and entertainment accessibility",
         "type": "main", "predicate": "fail-01"},
        {"span": "to unveil the differentiation", "type": "complement",
         "predicate": "unveil-01", "attach_to": "fail-01", "role": ":ARG1"},
        {"span": "the differentiation between physical accessibility and "
                 "entertainment accessibility", "type": "complement",
         "predicate": "differentiate-01", "attach_to": "unveil-01",
         "role": ":ARG1"},
    ],
    "amr": """(f / fail-01
      :ARG0 (l / statute
            :legal-jurisdiction "India")
      :ARG1 (u / unveil-01
            :ARG0 l
            :ARG1 (d / differentiate-01
                  :ARG1 (a1 / accessibility
                        :mod (p / physical))
                  :ARG2 (a2 / accessibility
                        :mod (e / entertainment))))
      :concession (ac / and
            :op1 (ack / acknowledge-01
                  :ARG0 l
                  :ARG1 (r / reinforce-01
                        :ARG1 (a3 / accessibility
                              :ARG1 (en2 / entertainment)
                              :ARG2 (p2 / person
                                    :ARG0-of (h / have-03
                                          :ARG1 (d2 / disability))))))
            :op2 (rec / recognize-01
                  :ARG0 l
                  :ARG1 r)))""",
}

CASES["legal-000037"] = {
    "sentence": None,
    "edits": [],
    "rule_ids": ["C1", "C2"],
    "clauses": [
        {"span": "If this is true for accessibility rules in general",
         "type": "conditional", "predicate": "true-01",
         "attach_to": "open-07", "role": ":condition"},
        {"span": "the entertainment specific duties under Sections 29 and 30 "
                 "are open to the same objection", "type": "main",
         "predicate": "open-07"},
        {"span": "framed in similarly soft language", "type": "participial",
         "predicate": "frame-03", "attach_to": "duty", "role": ":ARG1-of"},
        {"span": "and never tested this way", "type": "participial",
         "predicate": "test-01", "attach_to": "duty", "role": ":ARG1-of"},
    ],
    "amr": """(o / open-07
      :ARG1 (d / duty
            :legal-name "entertainment specific duties"
            :part-of (p / provision :legal-level "section" :legal-name "Section 29")
            :part-of (p2 / provision :legal-level "section" :legal-name "Section 30")
            :ARG1-of (f / frame-03
                  :ARG2 (l / language
                        :mod (s / soft-02))
                  :manner (s2 / similar))
            :ARG1-of (t / test-01
                  :polarity -
                  :manner (w / way
                        :mod (th / this))))
      :ARG2 (o2 / objection)
      :condition (tr / true-01
            :ARG1 (r / rule
                  :mod (a / accessibility)
                  :mod (g / general))))""",
}

CASES["legal-000023"] = {
    "sentence": (
        "the Delhi High Court has since treated the grievance as extending "
        "beyond a single film to the broader question of accessibility in "
        "cinema, directing stakeholders to arrive at a workable resolution."
    ),
    "edits": [
        {"surface": "The Court", "occurrence": 1,
         "replacement": "the Delhi High Court",
         "resolved_to": "Delhi High Court", "evidence": "article",
         "kind": "gov-entity"},
    ],
    "rule_ids": ["R1", "R2", "C3"],
    "clauses": [
        {"span": "the Delhi High Court has since treated the grievance",
         "type": "main", "predicate": "treat-01"},
        {"span": "as extending beyond a single film to the broader question "
                 "of accessibility in cinema", "type": "complement",
         "predicate": "extend-01", "attach_to": "treat-01", "role": ":ARG2"},
        {"span": "directing stakeholders to arrive at a workable resolution",
         "type": "participial", "predicate": "direct-01",
         "attach_to": "treat-01", "role": ":manner"},
        {"span": "to arrive at a workable resolution", "type": "complement",
         "predicate": "arrive-01", "attach_to": "direct-01", "role": ":ARG2"},
    ],
    "amr": """(t / treat-01
      :ARG0 (c / gov-entity :legal-name "Delhi High Court")
      :ARG1 (g / grievance)
      :ARG2 (e / extend-01
            :ARG1 g
            :ARG2 (q / question
                  :mod (b2 / broad)
                  :ARG1 (a / accessibility
                        :location (c2 / cinema)))
            :source (f / film
                  :mod (s / single)))
      :time (s2 / since)
      :manner (d / direct-01
            :ARG0 c
            :ARG1 (s3 / stakeholder)
            :ARG2 (a2 / arrive-01
                  :ARG1 (r / resolution
                        :mod (w / workable)))))""",
}

CASES["legal-000026"] = {
    "sentence": None,
    "edits": [],
    "rule_ids": ["C1", "C3", "R3"],
    "clauses": [
        {"span": "two visually impaired spectators were stopped from entering "
                 "Holkar Stadium in Indore", "type": "coordinate",
         "predicate": "stop-01"},
        {"span": "because their accompanying aides did not possess separate "
                 "tickets", "type": "coordinate", "predicate": "possess-01",
         "attach_to": "stop-01", "role": ":cause"},
        {"span": "and were allowed entry", "type": "coordinate",
         "predicate": "allow-01"},
        {"span": "after intervention by senior police officials",
         "type": "temporal", "predicate": "intervene-01",
         "attach_to": "allow-01", "role": ":time"},
    ],
    "amr": """(a0 / and
      :op1 (s / stop-01
            :ARG1 (e / enter-01
                  :ARG0 (p / person
                        :quant 2
                        :mod (v / visually-impaired)
                        :ARG1-of (s2 / spectator))
                  :ARG1 (st / stadium
                        :legal-name "Holkar Stadium"
                        :location (c / city
                              :name "Indore")))
            :time (d / date-entity
                  :month 1
                  :year 2023)
            :ARG1-of (c2 / cause-01
                  :ARG0 (p2 / possess-01
                        :polarity -
                        :ARG0 (a2 / aide
                              :ARG0-of (a3 / accompany-01
                                    :ARG1 p))
                        :ARG1 (t / ticket
                              :mod (s3 / separate)))))
      :op2 (a4 / allow-01
            :ARG1 (e2 / enter-01
                  :ARG0 p)
            :time (a5 / after
                  :op1 (i / intervene-01
                        :ARG0 (o / official
                              :mod (s4 / senior)
                              :ARG1-of (p3 / police)))
                  :mod (o2 / only))
            :contrast (m / matter
                  :topic (r / right
                        :ARG1-of (e3 / establish-01)))))""",
}

CASES["legal-000179"] = {
    "sentence": (
        "Justice Leila Seth is rightly remembered as the first woman to be "
        "designated a Senior Advocate by the Supreme Court, the first woman "
        "judge of the Delhi High Court and the first woman to become Chief "
        "Justice of a State High Court in India, but beyond these historic "
        "firsts lie two rather unusual stories; bats in a makeshift toilet at "
        "The Hon'ble High Court of Judicature at Patna and a grateful litigant "
        "who called her “Leila Babu” together both these occurrences offer a "
        "glimpse of the woman behind the milestones and the profession she "
        "helped change."
    ),
    "edits": [
        {"surface": "Justice Seth", "occurrence": 1,
         "replacement": "Justice Leila Seth",
         "resolved_to": "Justice Leila Seth", "evidence": "metadata",
         "kind": "person"},
    ],
    "rule_ids": ["C1", "C3", "C4"],
    "clauses": [
        {"span": "Justice Seth is rightly remembered", "type": "main",
         "predicate": "remember-01"},
        {"span": "the first woman to be designated a Senior Advocate by the "
                 "Supreme Court", "type": "coordinate",
         "predicate": "designate-01"},
        {"span": "the first woman judge of the Delhi High Court",
         "type": "coordinate", "predicate": "serve-01"},
        {"span": "the first woman to become Chief Justice of a State High "
                 "Court in India", "type": "coordinate",
         "predicate": "serve-01"},
        {"span": "beyond these historic firsts lie two rather unusual stories",
         "type": "coordinate", "predicate": "lie-01"},
        {"span": "who called her “Leila Babu”", "type": "relative",
         "predicate": "call-01", "attach_to": "litigant", "role": ":ARG0-of"},
        {"span": "both these occurrences offer a glimpse of the woman behind "
                 "the milestones", "type": "coordinate", "predicate": "offer-01"},
        {"span": "the profession she helped change", "type": "relative",
         "predicate": "change-01", "attach_to": "profession",
         "role": ":ARG1-of"},
    ],
    "amr": """(c / contrast-01
      :ARG1 (r / remember-01
            :ARG1 (p / person
                  :legal-name "Justice Leila Seth")
            :ARG2 (a / and
                  :op1 (w1 / woman
                        :mod (f1 / first)
                        :ARG1-of (d / designate-01
                              :ARG0 (sc / gov-entity
                                    :legal-type "court"
                                    :legal-name "Supreme Court of India")
                              :ARG2 (sa / advocate
                                    :mod (sen / senior))))
                  :op2 (w2 / woman
                        :mod (f2 / first)
                        :ARG0-of (sv1 / serve-01
                              :ARG1 (dhc / gov-entity
                                    :legal-type "court"
                                    :legal-name "Delhi High Court")
                              :ARG2 (j / judge)))
                  :op3 (w3 / woman
                        :mod (f3 / first)
                        :ARG0-of (sv2 / serve-01
                              :ARG1 (shc / gov-entity
                                    :legal-type "court"
                                    :legal-name "State High Court"
                                    :location (i / country
                                          :name "India"))
                              :ARG2 (cj / chief-justice)))))
      :ARG2 (a3 / and
            :op1 (l / lie-01
                  :ARG1 (s / story
                        :quant 2
                        :mod (u / unusual)
                        :example (a1 / and
                              :op1 (b / bat
                                    :location (t / toilet
                                          :mod (m / makeshift)
                                          :part-of (phc / gov-entity
                                                :legal-type "court"
                                                :legal-name "The Hon'ble High Court of Judicature at Patna")))
                              :op2 (lit / person
                                    :mod (g / grateful)
                                    :ARG0-of (c2 / call-01
                                          :ARG1 p
                                          :ARG2 (n / name
                                                :value "Leila Babu")))))
                  :location (b2 / beyond
                        :op1 (f4 / first
                              :mod (h / historic))))
            :op2 (o / offer-01
                  :ARG0 (e / occurrence
                        :quant 2
                        :mod (bo / both))
                  :ARG1 (g1 / glimpse
                        :ARG1 (p2 / person
                              :legal-name "Justice Leila Seth"
                              :ARG1-of (b1 / behind-01
                                    :ARG2 (m1 / milestone)))
                        :ARG2 (pr / profession
                              :ARG1-of (c3 / change-01
                                    :ARG0 p))))))""",
}


def main() -> None:
    cfg = load_config()
    before = {row["id"]: row for row in (
        json.loads(line) for line in BEFORE.open(encoding="utf-8") if line.strip())}
    expected = []
    failed = False
    for case_id, spec in CASES.items():
        row = before[case_id]
        original = row["sentence_original"]
        sentence = spec["sentence"] or original
        edits = spec["edits"]
        clauses = spec["clauses"]

        report = check_graph(original, sentence, spec["amr"], edits, cfg,
                             clauses=clauses, checks={})
        if not report["ok"]:
            failed = True
            print(f"FAIL {case_id}")
            for error in report["errors"]:
                print("   -", error)
            continue
        checks = dict(report["checks"])
        report = check_graph(original, sentence, spec["amr"], edits, cfg,
                             clauses=clauses, checks=checks)
        if not report["ok"]:
            failed = True
            print(f"CHECK-MISMATCH {case_id}")
            for error in report["errors"]:
                print("   -", error)
            continue
        expected.append({
            "id": case_id,
            "sentence_original": original,
            "sentence": sentence,
            "amr": spec["amr"],
            "edits": edits,
            "entities": row.get("entities") or [],
            "clauses": clauses,
            "checks": checks,
            "rule_ids": spec["rule_ids"],
            "verdict": "clean",
        })

    if failed:
        raise SystemExit("gold not written: fix the graphs above")
    OUT.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in expected),
        encoding="utf-8",
    )
    print(f"wrote {len(expected)} expected rows to {OUT}")


if __name__ == "__main__":
    main()
