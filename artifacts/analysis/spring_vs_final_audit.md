# SPRING base graphs vs. final Gemma 4 31B graphs

**Question.** Did the seven *major* AMR defects come from severely corrupted
SPRING base graphs? Hypothesis: where SPRING output was very bad, the agent
could not produce a clean graph with adequate coverage.

**Short answer.** The strong form of the hypothesis is **not supported**. All
seven major cases started from *structurally valid, single-root* SPRING graphs;
two of the 100 SPRING graphs in this run were genuinely malformed (one cyclic,
one with an uppercase concept) and both were repaired to **clean** final graphs. SPRING
quality is a weak predictor of the final verdict.

A weaker form **is** supported: SPRING graphs are partial almost everywhere
(mean lexical coverage 0.54), and in all seven major cases the agent failed to
turn a partial base into a complete graph. Four majors simply **inherit** the
base defect; the other three **fix the base's gap but drop a proposition the
base had**. The binding constraint is sentence length/complexity, not SPRING
corruption.

---

## 1. Data completeness

The precomputed SPRING graphs were checked against the actual run, not just the
`base_amr` field.

| Check | Result |
| --- | --- |
| Precomputed graph present for all 100 sentences (96 accepted + 4 rejected) | **100 / 100** |
| Accepted records with non-null `base_amr` | **96 / 96** |
| `base_amr` identical to `data/precomputed/graphs.jsonl` | **96 / 96** |
| Rejected records with a precomputed graph | **4 / 4** (all status `ok`) |

So no major case is explained by a missing base graph.

Files: `data/precomputed/graphs.jsonl` (keyed by `sentence_id`),
`combined_100/records.jsonl` (`base_amr`).

---

## 2. SPRING is partial across the board — and usually repaired

Lexical coverage = content words of the sentence found in the graph
(`common.coverage`, the same score the validator stores).

| Set | n | Mean SPRING cov. | Mean final cov. | Mean gain |
| --- | ---: | ---: | ---: | ---: |
| All accepted | 96 | 0.542 | 0.704 | +0.162 |
| clean | 65 | 0.546 | 0.708 | +0.162 |
| minor | 24 | 0.557 | 0.712 | +0.155 |
| **major** | **7** | **0.456** | **0.646** | **+0.190** |

Across the 96 records: **64 improved**, 26 unchanged, 6 slightly worse.
The agent is, on average, a strong coverage repairer.

The two mechanically invalid SPRING graphs were both repaired to **clean**:

| ID | SPRING problem | Final verdict |
| --- | --- | --- |
| `legal-000437` | invalid concept `Litigation` (uppercase) | clean |
| `legal-000561` | **graph contains a cycle** (`file-01 :time (before :op1 file-01)`) | clean |

`000561` is the clearest counter-example: a cyclic base graph, fully rewritten
into a clean 10-node graph (from 15). Extreme structural corruption did **not** block a
clean result.

---

## 3. SPRING badness only weakly predicts major defects

Structural defects counted on the SPRING graph: invalid parse, multiple roots,
duplicate role fillers (after normalising inverse roles), numeric `:mod`.
Preposition-style roles (`:prep-under`, `:manner-of`, `:domain`) are *not*
counted as defects.

| Verdict | n | SPRING invalid | duplicate roles | numeric `:mod` | any hard defect |
| --- | ---: | ---: | ---: | ---: | ---: |
| clean | 65 | 2 | 8 | 10 | **17 / 65** |
| minor | 24 | 0 | 3 | 2 | 5 / 24 |
| **major** | **7** | **0** | **3** | **1** | **4 / 7** |

* Major rate with any structural defect: 4/26 (15%) vs 3/67 (4.5%) without —
  Fisher exact **p = 0.08**. Suggestive, but not significant, and driven by
  duplicate roles rather than by unparseable output.
* **3 of the 7 majors had no structural defect at all** in SPRING
  (`000005`, `000026`, `000179`).
* 17 clean records started from a structurally defective SPRING graph.
* Of the 14 records whose SPRING graph had duplicate role fillers, 9 kept a
  duplicate in the final graph — but only 2 of those 9 are major (`000023`,
  `000191`); 6 are clean and 1 is minor. Inheritance is common, yet usually not
  meaning-breaking.

Rank correlations with severity (clean=0, minor=1, major=2):

| Feature | Spearman ρ |
| --- | ---: |
| SPRING coverage | −0.084 |
| SPRING absolute missing content words | +0.215 |
| Sentence length | **+0.244** |
| Final coverage | −0.031 |

SPRING coverage is essentially uncorrelated with the final verdict. Final
coverage is also uncorrelated — `000023` is major with final coverage 0.95.

---

## 4. The seven majors, case by case

| ID | Words | SPRING coverage | SPRING defect | Final defect | Relation |
| --- | ---: | ---: | --- | --- | --- |
| `000005` | 28 | 0.33 | Drops the concessive clause (`While Indian law acknowledges…`) | Same clause missing; subject reduced to `statute` | **inherited** |
| `000023` | 31 | 0.47 | Duplicate `:ARG4` on `extend-01` | Same duplicate `:ARG4`, **plus** new double `:ARG1` on `direct-01` | **inherited + new** |
| `000026` | 43 | 0.63 | `cause-01 :ARG0 (and possess- allow-)`; year 2002 | Same causal inversion; year fixed to 2023 | **inherited** |
| `000037` | 34 | 0.50 | Drops the `If this is true…` premise; `:mod 29` | Same premise missing; legal typing fixed | **inherited** |
| `000179` | 96 | 0.29 | Covers `first woman` ×3, drops the whole second half | Drops `first woman`, covers the second half | **non-monotonic rewrite** |
| `000191` | 32 | 0.28 | Covers the `when`-clause (`ask`/`manage`), drops the rhetorical question | Drops `ask`/`manage`, covers the question | **non-monotonic rewrite** |
| `000208` | 42 | 0.68 | Garbled main clause, but keeps `lawyer… made a difference` | Clean main clause, drops that relative clause | **non-monotonic rewrite** |

Reading of the two patterns:

* **Inherited (4/7).** The final graph is a cleaned-up copy of the base's
  structure. Surface details improve (legal types, dates, lemmas), the defect
  survives. `000005` keeps the same predication and the same omission, simplifying the
  complement and renaming `law`→`statute`; `000026` keeps the same `cause-01`
  shape verbatim.
* **Non-monotonic rewrite (3/7).** The agent repairs the part SPRING missed but
  deletes a proposition SPRING had. In `000191` it gains the rhetorical
  question and loses the `when`-clause; in `000208` it gains a clean main clause
  and loses the relative clause; in `000179` it gains the second half and loses
  the `first woman` modifier. Coverage moves up (+0.39, +0.35, +0.00) while
  central content is swapped out.

No major final graph is a strict, defect-free superset of its base. Either the
base's defect survives (4/7) or a proposition the base had is dropped (3/7).
The failure is a **non-conservative edit**, not an inability to escape a
corrupted base.

---

## 5. What actually predicts a major defect: length / clause count

| Sentence length | n | Majors | Rate |
| --- | ---: | ---: | ---: |
| < 25 words | 56 | 0 | **0%** |
| 25–34 words | 28 | 4 | 14% |
| 35–44 words | 10 | 2 | 20% |
| 45+ words | 2 | 1 | 50% |

≥25 words vs <25 words: 7/40 vs 0/56, Fisher exact **p = 0.0016**.
Mean length: majors **43.7** words, non-majors **21.8** words.

The apparent "SPRING missing content" effect is largely this length effect.
Across all 96, majors rise from 0% in the lowest missing-content quartile to
25% in the highest. But **within sentences of ≥25 words**, the major rate is
flat across SPRING-missing quartiles (10% / 20% / 20% / 20%), and:

| Group (≥25 words) | n | Mean SPRING cov. | Mean missing words |
| --- | ---: | ---: | ---: |
| majors | 7 | 0.46 | 13.6 |
| non-majors | 33 | 0.51 | 9.4 |

The distributions overlap heavily. These long sentences had *worse* SPRING
bases than most majors and still came out clean/minor:

| ID | Words | SPRING cov. | SPRING missing | Verdict |
| --- | ---: | ---: | ---: | --- |
| `legal-000560` | 32 | 0.20 | 16 | minor |
| `legal-000286` | 44 | 0.44 | 14 | minor |
| `legal-000418` | 44 | 0.44 | 14 | minor |
| `legal-000012` | 33 | 0.29 | 15 | clean |
| `legal-000540` | 30 | 0.35 | 15 | clean |

So a very bad SPRING graph is neither necessary nor sufficient for a major
defect.

---

## 6. Interpretation

1. **SPRING is a weak anchor, not a hard ceiling.** The agent can and does
   rewrite cyclic and invalid graphs into clean ones. "Base too corrupt to fix"
   is contradicted by `000561` and by 17 clean records with defective bases.
2. **The agent edits locally and non-conservatively.** On long multi-clause
   sentences it repairs the salient gap and loses something already correct.
   This is the dominant mechanism in 3/7 majors; the other 4 inherit the base's
   defect because the edit never revisits that clause.
3. **Lexical coverage hides the failure.** `000023` has 0.95 final coverage and
   is still major (duplicate roles). `000208` has 0.68 and is major (dropped
   relative clause). Coverage cannot be the acceptance gate.
4. **Length is the practical risk flag.** No major under 25 words; 17.5% of
   ≥25-word sentences are major. The two affected articles are long-form
   LiveLaw pieces (article 1 and article 4).

---

## 7. Recommended checks

1. **Monotonic-repair check.** For every content word/proposition the base
   graph covers, require the final graph to cover it too, unless an edit
   explicitly justifies removal. Reject `final_missing − spring_missing ≠ ∅`.
2. **Clause checklist.** For sentences ≥25 words, enumerate finite clauses and
   require one graph node per clause before acceptance. This directly targets
   the 4 inherited omissions and the 3 swapped clauses.
3. **Structural lint on the base, surfaced to the model.** Duplicate roles,
   inverse-role duplicates, `cause-01` with a coordinated `:ARG0`, cycles,
   numeric `:mod`, non-standard roles. Pass these as explicit "do not copy"
   warnings; do not rely on the agent to notice them.
4. **Separate structural and coverage verdicts.** A graph can be complete and
   still wrong (`000023`) or clean-shaped and incomplete (`000208`). Score both.
5. **Route long sentences to a second pass** with the full sentence and the
   first graph, asking only "which clause is missing or mis-scoped?".

---

## 8. Caveats

* `coverage` is a light lexical/stem score; morphology noise (e.g.
  `stopped`→`stopp` vs `stop`, `aides` vs `aide`) inflates some
  inherited-missing counts. The seven case classifications above are based on
  manual graph inspection, not on the score alone.
* Verdicts are from a single annotator.
* n = 7 majors: the length result is significant, the SPRING-badness result is
  suggestive but not significant (p = 0.08).
* The four upstream rejections have SPRING graphs but no final graph, so they
  are outside the verdict analysis.

---

## Reproduce

```bash
# precomputed graphs are in the repo
data/precomputed/graphs.jsonl

# per-record audit table
artifacts/analysis/spring_vs_final_audit.csv
```

Columns: `spring_coverage`, `final_coverage`, `coverage_gain`,
`spring_dup_roles`, `spring_weird_roles`, `spring_numeric_mod`,
`spring_missing_n`, `inherited_missing_n`, `recovered_n`, `new_missing_n`,
`spring_relation` (majors only).
