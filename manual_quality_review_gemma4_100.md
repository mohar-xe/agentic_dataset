# Manual quality review: Gemma 4 31B combined_100

Reviewed on 28 November 2026. This is a **manual semantic review** of the 96
accepted records in `combined_100/records.jsonl`. The 4 rejected records
(sentence IDs 48, 55, 374, 402) are not included because they have no accepted
graph.

## What was checked

For each record I read the rewritten `sentence` (the text the graph is meant to
represent) against the final `amr` and checked:

- root predication, core arguments and role direction;
- coverage of every clause (main, subordinate, relative, conditional,
  concessive);
- negation, modality and scope;
- entity resolution and legal entity typing;
- the sentence rewrite itself (`sentence` vs `sentence_original`);
- structural sanity that the mechanical validator can miss, especially
  duplicate roles and contradictory inverse edges.

I did not use the automatic validator as the quality label. A graph is
**clean** if it has no meaning-changing defect; **minor** if it has one local
defect that a downstream user could fix without re-reading the source;
**major** if a proposition is missing or the central predication/causal
structure is wrong.

## Headline result

| Verdict | Records | Share of 96 accepted | Share of 100 inputs |
| --- | ---: | ---: | ---: |
| Clean / faithful | **65** | **67.7%** | 65% |
| Minor local defect | **24** | **25.0%** | 24% |
| Major semantic defect | **7** | **7.3%** | 7% |
| Rejected upstream | 4 | — | 4% |

So **65 of 96 accepted graphs (67.7%) are clean as-is**, and **89 of 96
(92.7%) are usable after a light local fix**. Seven need re-annotation. If the
four upstream rejections are counted against the original 100 inputs, the
clean rate is 65%.

The four upstream rejections are not counted here: 374 and 402 are structurally
broken (multiple roots/unbalanced parentheses), 55 is a genuine ambiguity, and
48 failed only on a legal-type check and may be recoverable with a schema fix.

**Sensitivity to the bar.** If only graph semantics is scored and the seven
legal-entity-typing defects are ignored, the clean rate is 72/96 (75.0%). If
legal typing is scored strictly and the GST/NEP types are also counted, it is
60/96 (62.5%). The 65/96 figure is the middle, overall Legal-AMR judgment used
in this review.

## The 7 major errors

| ID | Sentence (abridged) | What is wrong |
| --- | --- | --- |
| `legal-000005` | "While Indian law acknowledges and recognises the reinforcement of accessibility ..., it fails to unveil the differentiation ..." | The entire concessive clause is missing. Only the main "fails to unveil" clause is graphed. |
| `legal-000023` | "... treated the grievance as extending ... directing stakeholders to arrive at a workable resolution." | The participial clause is attached with `:ARG1-of direct-01` while `direct-01` already has an explicit `:ARG1 stakeholder`. `direct-01` gets two ARG1 fillers and the court is lost as the director. `extend-01` also has two `:ARG4` edges. This is structurally non-standard even though the validator accepted it. |
| `legal-000026` | "... were stopped from entering ... because their aides did not possess separate tickets, and were allowed entry only after intervention ..." | The graph makes the later "were allowed entry" clause part of the **cause** of "were stopped" (`cause` ARG0 is an `:and` of the aides' lack of tickets and the allowance). The source coordinates two main events; it does not say the allowance caused the stop. |
| `legal-000037` | "If this is true for accessibility rules in general, the entertainment specific duties ... are open to the same objection." | The conditional premise is missing; only the consequent is graphed. |
| `legal-000179` | "Justice Leila Seth is rightly remembered as the first woman to be designated ..., the first woman judge ..., and the first woman to become Chief Justice ..." | "first woman" is dropped from all three historic-first descriptions, which is the sentence's central claim. The "offer a glimpse" clause is also attached as the ARG2/location of "lie" instead of being coordinated with it. |
| `legal-000191` | "When Justice Leila Seth asked her only female colleague how she managed, the response was blunt, ..." | The entire "when" clause — the asking event and the reported question — is missing. Only the colleague's blunt response and the rhetorical question remain. |
| `legal-000208` | "... a lawyer who had made a genuine difference to his life." | The final relative clause is missing. The lawyer is left as a bare beneficiary with no predication about the difference made. |

The common pattern is clear: **long, multi-clause sentences lose a
subordinate, conditional, concessive or relative clause**, while the main
clause is kept. Five of the seven majors are clause omissions.

## The 24 minor defects

| Type | Records | Examples |
| --- | --- | --- |
| Role direction / predicate misuse | `000028`, `000032`, `000073`, `000206`, `000227`, `000284`, `000399`, `000434`, `000444`, `000502` | `include-01` reversed in `000073`; `result-01` given two ARG1 fillers in `000032`; `include-01` given two ARG1 fillers in `000206`; `adopt-01` and `possess-01` given two ARG0 fillers in `000399`/`000434`; `fix-02` given two ARG1 fillers in `000502`; "having lived" made the cause of dying in `000227`; nonsensical `render-01` inverse in `000284`; "at the centre of the petition" turned into `petition-01` in `000444`. |
| Attachment / coordination | `000002`, `000072`, `000090` | The relative clause in `000002` is split into an opportunity node with a negative `provide-01` inverse whose object is missing; "monitoring and enforcement mechanisms" loses "mechanism" on the first conjunct; "objection mechanism" uses `:legal-defines` where purpose/topic is intended. |
| Legal entity typing | `000349`, `000351`, `000365`, `000368`, `000525`, `000538`, `000560` | SIR typed as `notification` (three records); draft electoral rolls typed as `notification`; Central Government given `:legal-type "state-government"`; CLAT typed as `regulation`; BRLM typed as `gov-entity`. |
| Missing local content | `000418` | "AT-1 write-down provisions" loses "write-down"; the provision is only `:part-of` AT-1 bonds. |
| Rewrite corruption | `000286` | "it added" became "2025 INSC 162 added", duplicating the citation and making the sentence ungrammatical. The graph itself is adequate. |
| Entity/role representation | `000336` | BLO is a person who has the org role BLO (circular), and "house-to-house" is a string `:manner`. |
| Case/approach encoding | `000112` | The case name is attached as `:location`; "Karnataka appellate approach" is encoded as a provision modifying `approach-01`. |

### By source

| Source | Records | Clean | Minor | Major |
| --- | ---: | ---: | ---: | ---: |
| LiveLaw | 48 | 30 (62.5%) | 11 (22.9%) | 7 (14.6%) |
| Supreme Court Observer | 26 | 18 (69.2%) | 8 (30.8%) | 0 |
| IndiaCorpLaw | 22 | 17 (77.3%) | 5 (22.7%) | 0 |

All seven majors are LiveLaw, clustered in two long-form articles: four in the
entertainment/accessibility article and three in the Justice Leila Seth
profile. The legal-analysis sources are cleaner; the weakness is long narrative
sentences with several subordinate clauses.

## Recurring issues beyond the verdicts

### 1. The validator does not catch all structural errors

**Eight accepted records contain duplicate role fillers on one node:**
`legal-000023` (`:ARG1`, `:ARG4`), `legal-000026` (`:ARG1`), `legal-000032`
(`:ARG1`), `legal-000179` (`:ARG1`), `legal-000206` (`:ARG1`), `legal-000399`
(`:ARG0`), `legal-000434` (`:ARG0`) and `legal-000502` (`:ARG1`). The current
validator checks roots, parentheses, variable references, schema domains and
ranges, but not duplicate role fillers or contradictory inverse edges. Adding a
duplicate-role check would have caught all eight.

### 2. Legal entity typing is weaker than the graph semantics

Even some records counted as clean have questionable legal types:

- **GST typed as `statute`** in `legal-000076`, `000077`, `000080`, `000086`.
  GST is a tax; the statute is the GST Act.
- **National Education Policy 2020 typed as `statute`** in `legal-000540`.
  It is a policy, not a statute.

If legal typing is held to the same bar as graph semantics, at least 5 more
clean records have a wrong kind/type, so the strict rate is closer to
**60/96 (62.5%)**, before counting the 7 legal-typing minors above.

### 3. Sentence rewrites need their own check

The rewrite layer is mostly good, but there is one clear corruption
(`000286`), one over-specific rewrite (`000091`, "the Rules" → "Rule 86A"),
one lower-cased sentence start (`000023`), and one loss of scope (`000365`,
"Bihar SIR exercise" → "Special Intensive Revision (SIR)"). A diff guard or a
grammaticality check on the rewritten sentence would catch most of these.

### 4. The retry did not lower the clean rate

| Subset | Clean | Minor | Major |
| --- | ---: | ---: | ---: |
| Original 77 | 52 (67.5%) | 20 (26.0%) | 5 (6.5%) |
| Recovered 19 | 13 (68.4%) | 4 (21.1%) | 2 (10.5%) |

The 19 recovered records have a similar clean rate to the original 77, so the
retry mainly increased coverage rather than inflating the dataset with bad
records. Two of the seven majors are recovered records (`000037`, `000179`).

## Recommendation

- **Use the 65 clean records as silver data** now; spot-check a random sample
  before calling them gold.
- **Fix the 24 minor records** with targeted edits; none needs a full rewrite.
- **Re-annotate the 7 majors**, starting with the five clause-omission cases
  (`000005`, `000037`, `000179`, `000191`, `000208`) and the two
  structure/causation cases (`000023`, `000026`).
- **Add two validator checks**: duplicate role fillers on one node, and a
  rewrite-vs-original diff/grammaticality guard.
- **Do a second manual pass** on the 31 non-clean records and a random sample
  of the 65 clean ones; this review is a single annotator's judgment, not an
  inter-annotator agreement study.

## Files

- `manual_quality_review.csv` — one row per accepted record with verdict,
  issue type and note.
- This report.
