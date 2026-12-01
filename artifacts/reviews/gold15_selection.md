# Gold-15 selection and repairs

Reference set for the prompt-contract work. Five per verdict, balanced across
the three sources and across distinct failure families. Full sentences and
graphs are in `evals/gold15/{cases,before,expected}.jsonl`; nothing is
truncated here.

| # | Verdict | ID | Article / source | Issue | What the gold changes |
|---|---|---|---|---|---|
| 1 | clean | legal-000012 | a1 livelaw | — | kept; regression guard for contrast + provision coordination |
| 2 | clean | legal-000451 | a9 scobserver | — | kept; regression guard for coordination/complement and low coverage |
| 3 | clean | legal-000152 | a3 scobserver | — | kept; statute/date/gov-entity typing |
| 4 | clean | legal-000269 | a6 livelaw | — | kept; relatives, participial, long-distance reentrancy |
| 5 | clean | legal-000421 | a8 indiacorplaw | — | kept; three-edit rewrite + legal instrument |
| 6 | minor | legal-000028 | a1 livelaw | role_direction | “resolution through channel” becomes `resolve-01 :location channel`; intervention is contrasted with it, not made its ARG2 |
| 7 | minor | legal-000072 | a1 livelaw | coordination | both conjuncts are `mechanism` nodes, each with its own `:purpose` |
| 8 | minor | legal-000090 | a2 livelaw | attachment | `:legal-defines` → `:purpose` (the sentence defines nothing) |
| 9 | minor | legal-000349 | a7 scobserver | legal_typing | `notification` → core `roll`; no gazette word licenses notification |
| 10 | minor | legal-000286 | a6 livelaw | rewrite_corruption | keeps `it`; refuses the edit that inserted `2025 INSC 162` twice |
| 11 | major | legal-000005 | a1 livelaw | clause_omission | adds the full concessive clause (`acknowledge`/`recognize` → `reinforce` → accessibility → persons with disabilities) under `:concession` |
| 12 | major | legal-000026 | a1 livelaw | causal_structure | root `:and` of `stop` and `allow`; only the ticketless aides are the cause of the stop; the later allowance is not |
| 13 | major | legal-000037 | a1 livelaw | clause_omission | adds the conditional premise `true-01` under `:condition` |
| 14 | major | legal-000179 | a4 livelaw | clause_omission | attaches `:mod first` to three `woman` nodes; coordinates `lie` and `offer` instead of nesting `offer` under `lie` |
| 15 | major | legal-000023 | a1 livelaw | structural_role | one `:ARG1` per predicate; `extend-01` gets one `:ARG2`; `direct-01` becomes a `:manner` clause with `court` as ARG0, not an inverse `:ARG1` |

## Why these five majors

- Three omission types: concessive (005), conditional (037), relative/content
  (179).
- One causal inversion (026): the source coordinates two events, it does not
  say the allowance caused the stop.
- One structural duplication (023): passes validity but has two `:ARG1` and
  two `:ARG4` fillers and an inverse-role collision.

The seven majors not used (`000191`, `000208`, and the four already covered by
the same patterns) remain in the 85-case holdout so the off-machine run can
report overfitting separately.

## Why the five minors

Each is a different repair, not five instances of one bug:

- role direction (`028`),
- coordination head (`072`),
- wrong legal relation (`090`),
- wrong legal concept (`349`),
- rewrite integrity (`286`).

This makes the prompt rules independently testable.

## Calibration result on the original Gemma-4 outputs

`python -m legal_amr.eval_gold --legacy --pred evals/gold15/before.jsonl`

| Detection | Cases |
|---|---|
| Lint failure | 023, 026, 072, 090, 179, 286, 349 (7/10) |
| Gold clause coverage < 100% | 005 (3/5), 037 (3/4), 179 (6/8) |
| Graph similarity only | 028 (0.91) |
| Clean cases with false lint failures | none (5/5 clean pass, graph 1.00) |

`028` is a role-direction swap; the linter does not attempt a general
semantic-role classifier, so it is left to the similarity report and manual
review. The prompt rule R3 is what prevents it.

## How the gold is kept honest

`scripts/build_gold15_expected.py` runs every row through
`validate_rewrite` + `check_legal_amr` + `lint_graph` and refuses to write the
file on any error. `python -m legal_amr.eval_gold` self-test then reports
15/15 lint-clean and 15/15 exact (alpha-equivalent) graphs.
