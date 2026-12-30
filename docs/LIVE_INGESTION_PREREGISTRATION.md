# Live-ingestion validation: assessment and proposed pre-registration (draft for joint review)

30 Dec 2026. **Not frozen. Nothing has been run.**

Throughout, stage 5 stays inactive, no model is trained, and teaching, classification and resolver parameters stay fixed. The operational designation (`education-gen2`, Arm A) is not changed.

## 1. Question

Does genuinely new text entering through the operational ingestion faculty (`Machine.ingest`) produce the same evidential and predictive updates as the experimentally validated admission of conserved threads?

## 2. Assessment: where the two routes can differ

The extractive and Arm A results rest on **admission**: conserved threads of held-out education passages, frozen at gen1's construction, enter an acquisition index at historical cursors. **Live ingestion** builds its threads at the moment of entry. Five differences matter, and each must be measured, not assumed:

| # | Difference | Consequence if unmeasured |
|---|---|---|
| 1 | **Derivation.** Live text is derived under the personal rule (every paragraph with a word); conserved threads used the corpus rule of the freeze. | Token streams may differ, mostly at paragraph and heading boundaries. |
| 2 | **Type symbols.** Live symbols are prospective: the classifier's type tag or suffix tag for each word. Conserved test-thread symbols were fixed at freeze. | Symbol-keyed evidence and the generator's input may differ. This is likeliest for the 928 literals first met in the test passages, the ones that carried most of the acquisition gain. |
| 3 | **Cursor.** Admission uses passage order in the frozen stream. Live entry order is the personal event log, with one-second timestamps. | Passages ingested within the same second could be wrongly included or excluded under the explorer's conservative timestamp rule. |
| 4 | **Availability.** Admission adds a whole passage to an in-memory index. Live entry writes literal, threads, lexemes, symbols and postings to sqlite. | It must be shown that a newly acquired literal is available to the resolver, lift and explorer at the next cursor, with nothing lost, delayed or cached stale. |
| 5 | **The duplicate guard.** Ingestion refuses any literal already conserved in the education estate. | The sealed test passages cannot be ingested verbatim, so a like-for-like comparison with the validated admission needs a decision (D1). |

## 3. Design: two parts

### Part I: equivalence with admission (the sealed material)

The 126 education test passages are ingested live, in their registered order, into a fresh experimental personal estate bound to `education-gen2`. Separately, the 115 unrelated-control validation passages are ingested into a second experimental estate, in their registered order.

Both estates are scored through the sealed extractive machinery with Arm A seed 0 as generator, with live threads in place of admitted ones:
- **C2(live)** and **C3(live)** use the test-passage estate.
- **C2s(live)** uses the unrelated-control estate.

Each is compared, per target, with the sealed admitted arrays (`bits_armA_s0.npz`).

**Decision D1, the duplicate guard.** Three options for review:
- **(a) Recommended.** A validation-only argument, `allow_education_duplicate=True`, skips only the guard's education lookup. It is logged in each ingest event, unavailable to the server and command line, and covered by a test that the guard still refuses by default. Everything after the guard is the operational code, unchanged.
- **(b)** Ingest a carrier variant of each passage (for example with a trailing newline). Then the literal itself is not identical, which weakens the conservation endpoint.
- **(c)** Omit Part I and rely on Part II alone. There would then be no direct comparison with the validated route.

### Part II: genuinely new text

The material is new English text in no education generation. It comes from a fresh seeded rule-based draw: Project Gutenberg fiction, single named author, excluding every PEM source and author and the morphic study's works. The draw rule, seed and checksums are frozen before any ingestion.

- **Relevant set:** N works, split into passages under the education build's passage rule, ingested in reading order into an experimental personal estate.
- **Unrelated set:** works disjoint in author and title, ingested into a second estate and volume-matched at each cursor by the registered rule.

The generator scores the live type-symbol stream under the Stage A window protocol (T 64, stride 32, first window scored in full).

**Decision D2, the material.** A fresh draw is recommended. Reusing the morphic replication's material would cross the separation set for that study.

### Historical cursors

- **What a cursor is.** It is a personal-estate event id, never a timestamp.
- **What it admits.** The acquisition view for a target in passage k admits exactly the passages whose ingest event id is earlier than passage k's.
- **Pacing.** Ingestion is paced at least 1.1 s apart, so the explorer's conservative timestamp rule and the event-id rule must agree. Any same-second pair is reported.

## 4. Registered endpoints (proposed margins for review)

### Part I: equivalence

| | Question | Statistic | Criterion |
|---|---|---|---|
| **L1** | Literal conservation | Each ingested literal is byte-identical to the source, its certificate reconstructs exactly, and the personal estate verifies | exact, all passages |
| **L2a** | Thread equivalence: lexemes | Share of passages whose live lexeme sequence equals the conserved thread | reported; every difference itemised |
| **L2b** | Thread equivalence: type symbols | Share of tokens whose live type symbol equals the conserved one; separately on the 928 acquired literals | reported; every difference classified by cause |
| **L3** | Evidential equivalence | At every cursor, the live acquisition index and the admitted index hold identical counts in every ladder context | exact where L2 is exact; otherwise the differing keys are traced to L2 differences |
| **L4** | Predictive equivalence of literal resolution | C2(live) − C2(admitted), all positions | 95% interval within ±0.01 bits |
| **L5** | Predictive equivalence with symbolic lift | C3(live) − C3(admitted) | 95% interval within ±0.01 bits |
| **L6** | Acquired-literal subset | Live saving on the 928 acquired-literal tokens, against the admitted saving (−55.1 bits) | interval of the difference within ±1 bit |
| **L7** | The validated effects reproduce through the live route | Acquisition C2 − C1, relevance C2 − C2s and lift C3 − C2, all live | each ≤ −0.02 with the interval excluding 0, matching the sealed P3 criteria |

**If L2 is not exact,** L4 and L5 still decide equivalence. The decomposition then says whether the residual difference lies in symbol prediction (differences 2 and 1) or in literal resolution.

### Part II: new text

| | Question | Statistic | Criterion |
|---|---|---|---|
| **N1** | Acquisition on new text | C2 − C1 | ≤ −0.02, interval excludes 0 |
| **N2** | Relevance | C2 − C2s (volume-matched) | ≤ −0.02, interval excludes 0 |
| **N3** | Lift | C3 − C2 | ≤ −0.02, interval excludes 0 |
| **N4** | Neural contribution | C3 − C4b | ≤ −0.10, interval excludes 0 |

Every endpoint is reported on all positions, on in-vocabulary positions (words known to the education training split) and on newly acquired literals.

### Engineering gates (both parts; each must pass before any endpoint is scored)

1. **Cursor integrity.**
   - Every admitted passage at every cursor has an earlier event id.
   - No passage contributes to its own targets or to earlier ones.
   - The historical view at cursor k, rebuilt from the estate after all ingestion has finished, equals the view captured incrementally at k, by hash.
2. **Immediate availability.** After each `ingest` returns:
   - the new lexemes, symbols and postings are present with counts equal to a recount;
   - the explorer returns every occurrence of each newly acquired literal;
   - at the next occurrence of a literal first acquired in passage k (in a later passage), the resolver treats it as a known string and not through the spelling model.
3. **Prospective integrity.** No live type symbol depends on a later token: re-scoring every truncated prefix gives identical symbols.
4. **Harness equality.** On admitted threads, the scoring path reproduces the sealed Arm A arrays exactly, as in gate G5.
5. **Guard (Part I).** With the default argument, re-ingesting an education literal is still refused.

### Conservation

The conservation check runs:
- before and after ingestion;
- before and after scoring.

It also verifies that both generation seals and the designation record are unchanged.

Any discrepancy is an immediate stop. The experimental personal estates are separate from any operator estate. They are kept after the run and never designated.

## 5. Decision hierarchy

1. **Any of L1, L3 (where applicable) or a gate fails.** The live route is not validated. Stop, and report the defect.
2. **L4 and L5 met.** Live ingestion is equivalent to the validated admission on the sealed material.
3. **N1–N3 also met.** Its effects extend to genuinely new text. This is the condition under which stage 5 may be proposed, by a separate joint decision.
4. **L4 or L5 not met but L7 met.** The live route acquires usefully but not equivalently. Report the size of the difference and its source (L2).

Every endpoint is reported whatever the outcome.

## 6. Not tested

- Activation of stage 5.
- Teaching or reinterpretation during ingestion.
- Personal or operator text (all material here is public-domain literature).
- Other generators: Arm A seed 0 only, as designated.
- Ingestion at scale beyond about 300 passages per estate.
- Throughput as an endpoint (timings are reported descriptively).

## 7. Decisions requested

- **D1:** how to handle the duplicate guard in Part I (recommended: a validation-only, logged flag).
- **D2:** Part II material (recommended: a fresh seeded draw excluding PEM's and the morphic study's works). Also the number of works N; proposed 6 relevant and 6 unrelated, about 150,000 tokens each.
- **Margins:** ±0.01 bits for L4 and L5, ±1 bit for L6, and the P3-matched criteria for L7 and N1–N4.
