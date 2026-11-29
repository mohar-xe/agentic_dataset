# Is the agent only an editor — does it create nothing SPRING omits?

**Short answer.** The precise version of the hypothesis is **partly correct, but
"only edit" / "never creates nodes" is too strong.**

> The agent is primarily a **repair-from-base editor**, not a from-scratch
> builder. It reliably preserves content already in SPRING (**~97%**) and
> frequently **adds** novel nodes/edges, **but it does not guarantee that
> propositions SPRING omitted will be created**: recovery of SPRING-missing
> content is only **~40%**, and it can simultaneously **drop** propositions
> SPRING had (non-monotonic). The `000005` concessive clause — omitted by
> SPRING and not created by the agent — is a typical instance. The binding
> constraint is not SPRING corruption; it is the agent's **local,
> non-conservative editing on long, multi-clause sentences**.

---

## 1. What "only edit" means mechanically

Checked `agent.py`, `tools.py`, `verifier.py`, `common.py`,
`scripts/run_gemma_pilot.py`:

* The agent is handed `base_amr` (the SPRING graph, keyed by `sentence_id`,
  from `data/precomputed/graphs.jsonl`, 100/100 present; 96/96 accepted records
  carry a non-null `base_amr` identical to the precomputed file; 4/4 rejected
  too).
* Prompt in `agent.py`: *"SPRING base graph in `base_amr` first: repair from
  that graph (call `spring_parse` again if one is missing)"*, and in
  `_repair_note`: *"Each one still has its SPRING base graph in `base_amr`
  first: repair from that graph."* The `spring_parse` tool is always available;
  `check_amr` returns verifier feedback.
* **But it outputs a complete rewritten `amr`, not a patch.** There is no
  "add node" operation; it writes a full graph. `verifier.verify_result`
  normalizes and `check_graph` validates; nothing checks that the output
  contains everything the base contained.
* The **`edits`** field is for **sentence rewriting**
  (`apply_edits(original, edits, cfg)` → rewritten `sentence`), **not** graph
  editing. In all 15 documented cases `edits` is empty.
* Acceptance = mechanical validity + schema + evidence + rewrite matching, not
  semantic completeness (`verifier.py`, `check.py`, `common.validate_amr`).

So "repair-from-base" is accurate; "only edit, nothing is created" is not
enforced and not observed.

---

## 2. The numbers

All 96 accepted records. SPRING = `data/precomputed/graphs.jsonl`;
AGENT = `combined_100/records.jsonl` `amr`. Two metrics are reported because
they answer different things:

* **Sentence-word level** (reuses `common.coverage` tokenizer/stemmer/stopwords):
  content words of the sentence, matched in each graph.
* **Concept level** (`penman`, concepts + roles; concept `-NN` suffixes
  stripped, inverse roles normalized): novel concepts/triples in agent not in
  SPRING. **Inflated by renaming and legal-schema additions.**

### Sentence-word conservation vs recovery

| Measure | Total | Share |
| --- | ---: | ---: |
| Sentence words present in SPRING → retained in agent | **694 / 717** | **97%** |
| Sentence words present in SPRING → **lost** by agent | 23 / 717 | 3% |
| Sentence words **missing from SPRING** → **recovered** by agent | **264 / 654** | **40%** |
| Sentence words missing from SPRING → still not recovered | 390 / 654 | 60% |

**Conservation ≫ recovery.** This asymmetry is the core finding.

### Novelty (raw; see renaming caveat)

| Measure | Value |
| --- | ---: |
| Mean novel concepts in agent not in SPRING | 3.14 / record |
| Mean novel triples in agent not in SPRING | 7.91 / record |
| Mean kept concepts | 8.02 / record |
| Records with **zero** novel concepts | 10 / 96 |
| Records with **zero** novel triples | 4 / 96 |
| Records with ≥3 novel concepts | 47 / 96 |

### By verdict (mean per record)

| verdict | n | SPRING-missing | recovered | recovery rate | lost | novel concepts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| clean | 65 | 6.14 | 2.46 | 40% | 0.20 | 2.80 |
| minor | 24 | 6.67 | 2.54 | 38% | 0.12 | 2.83 |
| **major** | **7** | **13.57** | **6.14** | **45%** | **1.00** | **7.29** |

Majors have more SPRING-missing content, recover slightly more absolutely, but
still lose SPRING-present content (`lost` 1.00 vs 0.20) and have many more
novel concepts. `000023` has 0.95 final coverage and is still major.

---

## 3. The `000005` example, exactly

`legal-000005`, LiveLaw, article 1. **MAJOR / clause_omission.**

Sentence:

> While Indian law acknowledges and recognises the reinforcement of
> accessibility of entertainment to people with disabilities, it fails to
> unveil the differentiation between physical accessibility and entertainment
> accessibility.

SPRING concepts: `access-01, country, distinguish-01, entertain-01, fail-01,
law, name, physical, possible-01, unveil-01`
SPRING: `(z1 / fail-01 :ARG1 (z2 / law :mod (z3 / country :name (z4 / name
:op1 "India"))) :ARG2 (z5 / unveil-01 :ARG0 z2 :ARG1 (z6 / distinguish-01
:ARG0 z2 :ARG1 (z7 / possible-01 :ARG1 (z8 / access-01 :ARG1 (z9 / physical)))
:ARG2 (z10 / possible-01 :ARG1 (z11 / access-01 :ARG1 (z12 / entertain-01))))))`

AGENT concepts: `accessibility, differentiate-01, entertainment, fail-01,
physical, statute, unveil-01`
AGENT: `(f / fail-01 :ARG0 (l / statute :legal-jurisdiction "India")
:ARG1 (u / unveil-01 :ARG0 l :ARG1 (d / differentiate-01
:ARG1 (a1 / accessibility :mod (p / physical))
:ARG2 (a2 / accessibility :mod (e / entertainment)))))`

Sentence words missing from SPRING:
`accessibility, acknowledges, between, differentiation, disabilities, indian,
people, recognises, reinforcement, while`
Recovered by agent: `accessibility` (token; the *proposition* was already in
SPRING as `access-01`).
Lost: `law` (renamed `statute`; agent adds `:legal-jurisdiction "India"`).
Novel concepts: `accessibility, differentiate-01, entertainment, statute`
(three renames + legal typing).

**Not created**, because SPRING has no node/edge and the agent doesn't add it:
`while`, `acknowledges`, `recognises`, `reinforcement`, `people with
disabilities`, and no edge for the concessive clause. Agent keeps only
`fail-01 … unveil-01`; SPRING coverage 0.33 → final coverage 0.33.

---

## 4. But the agent *can* create nodes SPRING lacks

| ID | verdict | SPRING lacks | Agent creates | novel concepts |
| --- | --- | --- | --- | ---: |
| `000023` | major | no `direct-01` | `:ARG1-of (d / direct-01 :ARG1 stakeholder :ARG2 arrive-01 …)`; `grievance`, `resolution`, `workable`, `stakeholder`, `broad`, `single`, `question`, `arrive-01`, `accessibility`, `gov-entity` — **and keeps** duplicate `:ARG4`, adding a 2nd `:ARG1` | 11 |
| `000560` | minor | drops PDRHP, SEBI, Regulation 59C; mis-models BRLM | `:ARG1 legal-instrument "Pre-filed Draft Red Herring Prospectus"/PDRHP`, `:ARG2 gov-entity "SEBI"`, `:condition provision "Regulation 59C"`, `gov-entity "Book Running Lead Manager"/BRLM`, `issuer`; **cov 0.20 → 1.00** | 4 |
| `000561` | clean | **cycle** `file-01 :time (before :op1 file-01)`; drops `public`, `concession`, `quantity` | clean rewrite; `public-01`, `concession`, `quantity`, `legal-instrument` | 4 |
| `000179` | major | drops whole second half | +18 sentence words, +47 triples (`bat`, `toilet`, `call-01`, `name "Leila Babu"`, `glimpse`, `profession`, `change-01`, `milestone`, `Patna`, `makeshift`, …) — **and drops `first woman` SPRING had** | 18 |
| `000191` | major | drops rhetorical question | `expect-01`, `practise-01`, `fear-01`, `bat`, `city "Bihar"`, `name "Justice Seth"` — **and drops `ask-01`/`manage-01` SPRING had** | 10 |
| `000437` | clean | invalid concept `Litigation` (uppercase) | repaired to **clean** | — |
| `000012` | clean | omissions | +11 novel concepts; clean | 11 |
| `000035` | clean | omissions | +7 novel concepts; clean | 7 |
| `000540` | clean | omissions | +7 novel concepts; clean | 7 |
| `000394` | clean | omissions | +9 novel concepts; clean | 9 |
| `000205` / `00013` / `000236` / `000399` | clean/minor | omissions | +8 / +7 / +7 / +11 novel concepts | 7–11 |

### Concept renaming is not creation

Raw novelty is inflated. Examples observed: `law`→`statute`;
`distinguish-01`→`differentiate-01`; `access-01`→`accessibility`;
`entertain-01`→`entertainment`; `company`/`person`→`issuer`; `complain-01`
→`grievance`; `question-01`→`question`; `single-02`→`single`;
`broad-02`→`broad`; `name`/`country` removed;
`:legal-type`/`:legal-name`/`:alias`/`:legal-jurisdiction`/`:legal-level`
added. `name` and `country` also appear in SPRING but not agent. A split of
novel concept keys found ~1/3 tied to sentence words missing from SPRING
(recovery) and ~2/3 not in the sentence at all (schema/legal additions), with
renaming unresolvable automatically. **Proposition-level reading is safer.**

---

## 5. Reconciliation with the seven majors

Nothing here contradicts `artifacts/analysis/spring_vs_final_audit.md`; it sharpens it.

* SPRING is partial everywhere (mean coverage **0.542** → agent **0.704**;
  +0.162; 64/96 improved, 26 unchanged, 6 slightly worse). SPRING-omitted
  content is recovered at ~40%.
* **4/7 majors inherit** the base defect (`000005`, `000023`, `000026`,
  `000037`): same omission / same `cause-01` inversion / same duplicate
  `:ARG4`, while surface details improve.
* **3/7 majors are non-monotonic rewrites** (`000179`, `000191`, `000208`):
  agent repairs what SPRING missed **and drops a proposition SPRING had**.
* No major output is a strict, defect-free superset of its base.
* SPRING corruption severity is **not** what breaks the output: all 7 majors
  had valid single-root SPRING graphs; 3/7 no structural defect; `000208`
  SPRING cov 0.68; `000561` cyclic → clean. Major-rate w/ structural defect
  15% vs 4.5%, **p = 0.08**; SPRING cov ρ = −0.084.
* **What predicts failure is sentence length / clause count** (ρ = +0.244;
  p = 0.0016 for ≥25 words; 0% majors <25 words; 17.5% ≥25; majors 43.7 words
  vs 21.8). The SPRING-missing gradient is this length effect; flat within
  ≥25-word sentences.

Full details: `artifacts/analysis/spring_vs_final_audit.md`, `artifacts/analysis/spring_vs_final_audit.csv`.

---

## 6. Corrected precise hypothesis + practical test

> **Corrected hypothesis.** The agent is a repair-from-base editor. It outputs
> a full rewritten graph and *can* add novel concepts/edges, but it has a
> strong **copy/conservation bias**: it retains ~97% of base-correct content
> while recovering only ~40% of base-omitted content, and it is **not
> monotonic** — it may drop base-correct propositions. Propositions SPRING
> omits are *often* not created. This is not caused by extreme SPRING
> corruption; it emerges on long, multi-clause sentences. The agent cannot
> create what it doesn't notice, and nothing in the pipeline checks completeness.

**Practical test.** Require a proposition-level diff, not node counts:

```
final_propositions  ⊇  base_propositions  ∪  clauses_absent_from_base
```

The **`neither`** count (390 sentence words missing from SPRING still uncovered)
plus **`lost`** (23 SPRING-present words dropped) is exactly what such a check
would reject. **Raw node-count / concept-novelty cannot**, because renaming
inflates it. Combine with a clause checklist for ≥25-word sentences.

Recommended checks (see `artifacts/analysis/spring_vs_final_audit.md` §7): monotonic-repair check;
clause checklist; structural lint on the base surfaced to the model (duplicate
roles, inverse-role duplicates, `cause-01` with coordinated `:ARG0`, cycles,
numeric `:mod`); separate structural vs coverage verdicts; second pass asking
only "which clause is missing or mis-scoped?".

---

## 7. Visual + reproducible artifacts

* **`artifacts/diagrams/spring_vs_agent.html`** — self-contained, 15 cases (exactly those in
  `artifacts/diagrams/gemma4_31b_quality_audit.excalidraw`), SPRING left vs AGENT right, full
  sentence + full graph, no truncation, **green = retained/recovered, red =
  lost/corrupted**, dashed red defect lines, per-case notes + word lists.
* **`artifacts/analysis/spring_vs_final_audit.md` / `.csv`** — full SPRING-vs-final audit.
* **`artifacts/diagrams/gemma4_31b_quality_audit.excalidraw`** — the original 15-case diagram;
  shareable URL `https://excalidraw.com/#json=9UzUml8ESVu-AhMVVEa5-,snQwqBPv16A0QOte5vC0Cg`.
* Generators: `/tmp/opencode/excalidraw/make_html.py`,
  `/tmp/opencode/excalidraw/sharper.py`, `/tmp/opencode/excalidraw/spring_audit.py`.

---

## 8. Caveats

* `coverage`/recovered/lost are light **lexical-stem** scores; morphology noise
  (`stopped`→`stopp` vs `stop`, `aides` vs `aide`, `indian` vs `india`,
  `differentiation` vs `differentiate`) inflates/deflates both `recovered`
  and novelty.
* **Renaming vs creation** cannot be separated automatically; proposition-level
  conclusions rest on manual inspection (authoritative for the 7 majors).
* Sentence words in agent not in SPRING (`recovered`) are not proof of a new
  *proposition*; token presence ≠ structure.
* n = 7 majors; single annotator; `edits` empty in all 15 documented cases.
* SPRING graphs are per `sentence_id`; in `000286` SPRING runs on the
  corrupted *rewritten* sentence but outputs `(z2 / it)`.
