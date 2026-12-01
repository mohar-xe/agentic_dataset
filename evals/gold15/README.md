# Gold-15: reference outputs for the prompt contract

15 reviewed Gemma-4 cases — **5 clean, 5 minor, 5 major** — with corrected
expected outputs. This is the regression set for `legal_amr/prompt.py`.

Generation is done off-machine. This directory does **not** run a model; it
stores the inputs, the expected answers, and the deterministic checker used to
compare a run against them.

## Files

| File | What it is |
|---|---|
| `cases.jsonl` | input packets: article metadata, the paragraph the agent sees, the target sentence, ledger-before, and the original verdict/issue/graph |
| `before.jsonl` | the 15 original Gemma-4 records (sentence, edited sentence, AMR, edits, entities) |
| `expected.jsonl` | gold: resolved sentence, full PENMAN, edits, entities, clause inventory, checks, rule IDs |
| `README.md` | this file |

The five clean cases are regression guards: a prompt change must not make them
worse. The ten defective cases are the ones the new rules must repair.

## Selection

| Verdict | ID | Issue | Why included |
|---|---|---|---|
| clean | legal-000012 | — | multi-clause contrast, provisions + coordination |
| clean | legal-000451 | — | coordination + complement + low coverage |
| clean | legal-000152 | — | statute/date/gov-entity typing |
| clean | legal-000269 | — | relatives, participial, long-distance reentrancy |
| clean | legal-000421 | — | rewrite with three edits + legal instrument |
| minor | legal-000028 | role_direction | “resolution through channel” reversed |
| minor | legal-000072 | coordination | shared head noun lost on one conjunct |
| minor | legal-000090 | attachment | `:legal-defines` used for purpose |
| minor | legal-000349 | legal_typing | `notification` used for a roll |
| minor | legal-000286 | rewrite_corruption | pronoun replaced by a citation already present |
| major | legal-000005 | clause_omission | concessive clause dropped |
| major | legal-000026 | causal_structure | later allowance made part of the cause of the stop |
| major | legal-000037 | clause_omission | conditional premise dropped |
| major | legal-000179 | clause_omission | “first woman” dropped three times; clauses nested wrongly |
| major | legal-000023 | structural_role | duplicate `:ARG1` / `:ARG4`; inverse collision |

`legal-000525` (Central Government typed `state-government`) was deliberately
not used: the Lean Core v1.1 specification itself uses that encoding, so it is
not a safe gold target.

## Generate the 15 graphs

One command runs the agent on exactly these 15 sentences (each case sees the
paragraph it came from and the ledger it had in the original run), writes
`evals/gold15/predictions.jsonl`, and prints the comparison report:

```bash
.venv/bin/python scripts/run_gold15.py \
  --model <model-id> --api-url <openai-compatible-url>
```

`AMR_MODEL` / `AMR_API_URL` / `AMR_API_KEY` work instead of the flags. The 15
SPRING base graphs are already cached in `data/precomputed/graphs.jsonl`, so
the local parser is not loaded. `--dry-run` checks the cases and the cache
without calling a model; `--force` reruns from scratch.

## Compare a run

Self-test (expected against itself, lint every gold row):

```bash
.venv/bin/python -m legal_amr.eval_gold
```

Compare an off-machine run:

```bash
.venv/bin/python -m legal_amr.eval_gold \
  --cases evals/gold15/cases.jsonl \
  --expected evals/gold15/expected.jsonl \
  --pred /path/to/predictions.jsonl \
  --json artifacts/analysis/gold15_run_report.json
```

The prediction file is one JSON object per case, with at least:

```json
{"id":"legal-000005","sentence":"...","amr":"...","edits":[],
 "clauses":[...],"checks":{...},"status":"ok"}
```

If the run uses the article-level pipeline directly, the existing
`records.jsonl` already has `id`, `sentence`, `amr`, `edits`, `clauses` and
`checks`; it can be passed as `--pred` as-is.

## What the report means

**It is a reference report, not a pass/fail gate.** Each row shows:

- `sent` — sentence similarity (0–1), so edits are easy to review.
- `graph` — Smatch F1 against the expected graph.
- `clauses` — how many of the gold clause predicates appear in the predicted
  graph (`3/5` means two clauses were dropped).
- `lint` — mechanical validity: core AMR, Legal-AMR schema, duplicate roles,
  inverse collisions, subordinator coverage, legal-lexical licensing, rewrite
  integrity, meaning-critical words (ordinals, quantifiers, negation).
- `detail` — the first lint errors.

A row can be lint-clean and still differ from gold; that is exactly the case a
human should review. Conversely, a high similarity with a lint failure is a
real defect (the graph is close but structurally wrong).

## Calibration on the original outputs

Run:

```bash
.venv/bin/python -m legal_amr.eval_gold --legacy \
  --pred evals/gold15/before.jsonl
```

The five clean cases pass lint and score 1.00 graph similarity. Seven of the
ten defective cases fail lint directly (duplicate roles, inverse collision,
coordination head, `:legal-defines`, notification typing, rewrite corruption,
meaning-critical `both`); `legal-000005` and `legal-000037` show up as
`3/5` and `3/4` clause coverage; `legal-000028` is only visible in graph
similarity (`0.91`) and must be reviewed by hand.

## Rule traceability

| Rule | Defect it prevents | Cases |
|---|---|---|
| C1 clause inventory | dropped clauses | 005, 037, 179, 269 |
| C2 subordinator map | conditional/concessive/relative omission | 005, 037, 179, 028 |
| C3 coordination | shared head lost | 072, 012, 026 |
| C4 lexical licensing | missing content, invented predicates | 179, 028 |
| R1 role cardinality | duplicate `:ARGn` | 023, 026 |
| R2 inverse roles | `:ARGn-of` collision | 023 |
| R3 frame direction | reversed ARG0/ARG1 | 028, 026 |
| R4 no frame abuse | copular/locative forced into a verb | 090 |
| T1 legal concept | roll typed as notification | 349 |
| T2 legal attributes | wrong `:legal-type` / `:legal-level` | 152, 421 |
| T3 legal relation sense | `:legal-defines` for purpose | 090 |
| W1–W3 rewrite | corrupt pronoun replacement | 286 |
| S1–S2 audit | self-check + `check_amr` before return | all |

## Expected output invariants

Every `expected.jsonl` row satisfies:

- one root, balanced PENMAN, core AMR;
- Legal-AMR Lean Core v1.1 schema;
- `sentence == original` or `sentence == apply_edits(original, edits)`;
- `checks.clauses_total == checks.clauses_graphed == len(clauses)`;
- zero duplicate single-valued roles and zero inverse collisions;
- no rewrite duplication;
- no dropped subordinator (`while`, `if`, `who`, `because`, `after`, …);
- meaning-critical ordinals/quantifiers present.

`python scripts/build_gold15_expected.py` re-validates and rewrites the file;
it refuses to write a failing graph.
