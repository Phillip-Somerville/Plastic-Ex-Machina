# Plastic Ex Machina: Stage D pre-registration, cumulative contextual recruitment

29 Dec 2026. Written, and its fresh test material built and checksummed, before the mechanism was implemented or any arm run.

## Question and hypothesis

Stages C and C+ show what the machine does with a newly acquired literal:

- it keeps each occurrence's context counts separately;
- when taught, it substitutes the instructed class;
- it never gathers the word's accumulated inline environments into a representation that composition or retrieval can use.

In Stage C a nonce recovered nothing by the symbolic route. In Track T a taught word reached composition at most 2.9% of the time.

**H1.** Recruiting a literal's own accumulated inline contexts, built only from what the associative substrate already holds, lets the acquired literal:

- take part in composition and retrieval;
- acquire an individual contextual identity beyond its class and frequency.

This needs no new parameters, no embedding store and no change to the frozen model.

**H0.** Recruiting the existing information adds nothing beyond class membership and frequency.

Only if H0 is retained, and the closure analysis shows that the substrate cannot support the computation, would any additional representational structure be considered. Any such structure is registered separately.

## Mechanism (operation, not training)

Implemented in `estate/recruit.py`.

**Coordinates.** An occurrence of word w at position t in a paragraph contributes:

- **Literal coordinates:** the neighbouring lexemes at offsets −2, −1, +1 and +2. Punctuation is kept as a token, and paragraph edges are marked.
- **Symbolic coordinates:** the neighbouring type symbols at the same offsets, and the pairs (−2, −1) and (+1, +2).

Symbols are the current personal type symbols, so instruction and reinterpretation apply.

**Profile.**

- w's profile is the sum of its occurrences' coordinates. Each occurrence is tagged by evidential kind:
  - **experience:** an ordinary passage;
  - **instruction:** a current definition passage.
- A superseded instruction contributes nothing. It stays conserved, linked and recoverable.
- The profile is the cumulative contextual representation, recomputed from conserved threads whenever it is needed.
- Nothing is trained, and no profile is persisted. Storage accounting reports the in-memory size, and the size an optional persisted index would take.

**Familiar words** get the same coordinates, from the education training threads.

**Weighting.** Positive pointwise mutual information, with marginals over every position in education training and the personal estate. There is no free parameter.

**Recruitment in composition.** The candidates for a masked position are every alphabetic lexeme with a count in either estate. Each candidate w is scored as

```latex
s(w) = \log f(w) + \sum_{c \in C_{lit}} \mathrm{PPMI}_w(c) + \sum_{c \in C_{sym}} \mathrm{PPMI}_w(c)
```

- f(w) is w's count, experience and instruction together, plus 1.
- C_lit and C_sym are the coordinates present at the masked position. Withheld neighbours are omitted.

**Recruitment in retrieval.** The query is the bare acquired literal.

- Its profile is matched against every word position of the education training paragraphs. A position scores the sum of the profile's PPMI over that position's coordinates.
- A paragraph scores its best position.
- This retrieves what the machine already knows about contexts like the new word's.

## Conditions

| Code | Scorer | Uses |
| --- | --- | --- |
| R0 | Existing class and frequency | The Stage C VSSM repair: composed symbol triples, the top 5 symbols, then words by membership counts. For retrieval: Track T's query (bare nonce, or definition expansion when instructed) |
| R1 | Cumulative literal recruitment | log f(w) plus literal coordinates |
| R2 | Cumulative symbolic recruitment | log f(w) plus symbolic coordinates |
| R3 | Combined | log f(w) plus both |

Every condition sees the same estates and counts. That is the matched access to information.

**Decomposition arms (secondary):**

- frequency only, log f(w);
- profile only, both sums without log f(w);
- the Stage C literal-context arm, P(w | left word, right word), as the matched literal reference.

## Material and estates

**Fresh text.** Built by `benchmarks/staged/build_sets.py`.

- 8 Gutenberg works: Crime and Punishment, the Odyssey, Peter Pan, Alice's Adventures in Wonderland, Jekyll and Hyde, Metamorphosis, Montaigne's Essays, The Yellow Wallpaper.
- 30 Wikipedia articles pinned by revision ID.
- 138,519 words.
- 2 passages that shared a 12-word shingle with earlier text (Snow, 16 shingles; Dog, 10) were removed. No other passage shares any.

**Targets.**

- 22 nouns: neck, claws, protein, mantle, fortune, theory, reference, neutron, style, station, love, market, variation, rainforest, base, sediment, idea, flame, pulp, crystal, meaning, voice.
- Each has a WordNet noun sense in its education class, and at least 10 occurrences across at least 3 passages.
- No paragraph serves two targets. 352 candidates were skipped for overlap.
- Each target has acquisition paragraphs from some passages, holding at least 8 occurrences, and probe paragraphs from others: 146 acquisition and 131 probe paragraphs in all.
- Nonces are banned from every vocabulary used so far, from all earlier nonces, and from all earlier fresh text.
- Definitions are WordNet glosses, audited as in Stage C+ Addendum A (5 replacements). The wrong-instruction control is a seeded derangement.

**Encounter levels.** Acquisition paragraphs are ingested in their seeded order.

- Level Lk is the shortest prefix holding at least k occurrences, for k = 1, 2, 4 and 8.
- The actual occurrence counts are recorded.

**Estates.** Each is fresh, on education-v1.

| Estate | Content |
| --- | --- |
| L1, L2, L4, L8 | Intact |
| L1s, L2s, L4s, L8s | The same paragraphs with each nonce moved to a seeded random position in its own paragraph |
| F0 | Taught (definition and supplied class), no experience |
| F8 | Taught, then L8 |
| Wc8 | Wrongly taught, then L8, then corrected |

No probe paragraph enters any estate.

## Measures

**P1, composition.** Every nonce occurrence in the probe paragraphs is masked, and the rank of the masked form among all candidates is recorded at top 1 and top 10. Probe-paragraph clusters, with target-word intervals beside them.

**P2, identity (particularisation).**

- Within-class identity: the original word's rank among education lexemes that share its education type symbol and have at least 5 training occurrences. Ranking is by cosine between the nonce's profile and each candidate's profile. It is reported as a percentile, 1 being the top.
- The R0 baseline orders the class by training frequency, the only within-class information the existing mechanism has.
- Class membership is reported beside it: the rank among all nouns.

**P3, retrieval.** Precision at 10: the share of the top 10 education training paragraphs that contain the original word or its plural. A query whose scores are all equal scores 0.

**Accumulation.** P1, P2 and P3 at every level, L1 to L8.

**Instruction.** P1, P2 and P3 for F0 and F8, reported apart from experience. Instructional and experiential coordinate mass are reported separately.

**Storage and time.** Profile entries and bytes, per acquired word and in total, against the postings. Query time per position.

## Endpoints, decision and closure

Statistics: paired cluster bootstrap, 2,000 resamples, seed 0. All endpoints are at L8, intact, against the same positions or targets.

| Endpoint | Measure | Threshold |
| --- | --- | --- |
| P1 | Top-10 recovery, R3 − R0; and R3 intact − R3 shuffled | ≥ +10 points, interval excluding 0; ≥ +5, interval excluding 0 |
| P2 | Within-class percentile, R3 profile − R0 frequency order; and intact − shuffled | ≥ +0.15, interval excluding 0; ≥ +0.10, interval excluding 0 |
| P3 | Precision at 10, R3 − R0; and intact − shuffled | ≥ +10 points, interval excluding 0; > 0, interval excluding 0 |
| A | Accumulation, R3 P2 percentile at L8 − L1 | > 0, interval excluding 0 |

**Decision.**

- **Recruitment of existing information suffices (H1 supported):** P1 succeeds, and at least one of P2 and P3 succeeds.
- **Identity is acquired through experience:** A succeeds as well. This is reported as a separate verdict.
- **Partial support:** exactly one of P1, P2 and P3 succeeds.
- **H0 retained:** none succeeds.

**Closure analysis if H0 is retained.** It states which computation failed, using the registered measures alone:

- profiles that discriminate (P2) but do not rank (P1, P3) locate the failure in recruitment;
- profiles that do not discriminate locate it in the substrate.

Only the second would warrant a separately registered representational structure.

**Engineering checks, each at 100%:**

- literals, units, certificates and literal threads are byte-identical before and after every operation;
- profiles are computed from conserved threads alone, and recomputation is identical;
- superseded instructions contribute 0 to instructional evidence (Wc8 against F8);
- instructional and experiential mass sum to the total;
- the mask integrity of Stage C (M1) holds;
- no probe is in any estate;
- weights and the education estate are unchanged.

**Power.** There are 22 targets, so one target is 4.5 points of P2. The P2 standard error is about 0.04 to 0.06 in percentile. P1 rests on about 200 masked occurrences, many from two targets (meaning and voice), so target-clustered intervals will be wide.

**Rules carried forward.**

- No mechanism is added, and no parameter set, in response to a result. There are no tunable parameters.
- The Stage C, C+ and Track T verdicts stand.

## Frozen material

| File | SHA-256 |
| --- | --- |
| fresh\_d.jsonl | `33ca789c701fe91f…` |
| D\_items.jsonl | `2e1edcbbd289f0ff…` |
| build\_sets.py | `8aa8e1b302af5e62…` |

## Clarification before any result (no change to the mechanism or thresholds)

Under the registered coordinates (offsets ±2), a definition passage "nonce: a large wading bird …" contributes only its headword's own inline environment: the paragraph edges, ":" and "a". Its content words do not become coordinates of the defined literal.

Instruction is therefore expected to add little to recruitment. Definition content still reaches retrieval through R0's definition expansion, as in Track T. The F0 and F8 measures are reported under this property. Nothing is added to the mechanism in anticipation of the result.

Engineering tests for `estate/recruit.py` (`estate/tests/recruit_tests.py`) pass 12 of 12. Among them:

- profile counts equal occurrences;
- recomputation is identical;
- the two evidential kinds sum to the total;
- a superseded instruction contributes nothing;
- literals, weights and the education estate are unchanged.

Profiles hold 3.67 million entries, 44 MB in memory, and are recomputed from threads in 19 s. Nothing is persisted.
