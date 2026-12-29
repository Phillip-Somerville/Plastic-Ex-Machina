# Plastic Ex Machina: Stage C results

29 Dec 2026. Frozen benchmark run once against the pre-registration (commit `de1e8ac`) and Addendum A (commit `d2ca6c4`).
Code: `benchmarks/stagec/run_benchmark.py`, `lib.py`, `gates.py`, `estate/reinterpret.py`. Results: `benchmarks/stagec/results/`.

## Verdict

**H0 retained.** None of the three primary endpoints succeeded. Two of them failed in the wrong direction, with intervals excluding 0. The question closes at the present bounds, as registered.

**Retrospective reinterpretation passes as engineering and fails experimentally.** Literal preservation, history recovery and the unchanged prospective record are all 100%. Attachment improved, by more than in the shuffled control, but tag agreement fell.

| Endpoint | Measure | Result (probe or query clusters) | Threshold | Outcome |
| --- | --- | --- | --- | --- |
| P1 | A1a top 10, VSSM combined − literal context | −6.3 points [−11.5, −2.4] | ≥ +5, interval > 0 | Fails (wrong direction) |
| P1 | VSSM combined, post − shuffled | 0.0 [0.0, 0.0] | interval > 0 | Fails |
| P2 | A1c top 100, VSSM − literal PPMI | −24.1 points [−48.3, −3.4] | ≥ +5, interval > 0 | Fails (wrong direction) |
| P3 | R2b recall at 10, VSSM combined − BM25 | −1.0 points [−2.8, +0.7] | ≥ +3, interval > 0 | Fails |

Target-clustered robustness interval for P1 (Addendum A, item 2): −6.3 [−14.6, 0.0].

## Gates

All gates passed before any comparative result was computed.

- **L1, perturbation.** 200 of 200 positions gave bitwise-identical prospective scores.
- **L2, interface.** Prospective scoring now takes words only (`Machine.prospective_surprise`). Poisoning the occurrence symbols changed nothing, and the only model call derives type symbols itself.
- **M1, mask integrity.**
  - The masked texts contain no nonce, plural or target.
  - The scorers received only masked texts: 228 inputs, all masked, none holding a nonce.
  - No probe paragraph is in any estate, and no nonce is in the education estate.
  - The nonce counts equal the occurrences in the ingested acquisition paragraphs exactly, in both conditions.
  - The education estate holds the held-out test passages as uncounted literal records, carrying the original words. No scorer reads that layer. The education postings equal the training threads exactly (976,500 positions, asserted).
- **W1, weights.** The SHA-256 of both stage A checkpoints and the dense encoder is the same before acquisition and after all testing.

## Primary and acquisition results

### A1a: masked-nonce recovery

126 positions in 114 probe paragraphs, covering 29 nonces.

| Condition | VSSM symbolic, top 1 / top 10 | Literal context, top 1 / top 10 | VSSM combined, top 1 / top 10 |
| --- | --- | --- | --- |
| Pre | 0 / 0 | 0 / 0 | 0 / 0 |
| Post | 0 / 0 | 4.8 / 6.3% | 0 / 0 |
| Shuffled | 0 / 0 | 0 / 0 | 0 / 0 |

- The frozen Phase I control scores 0 by construction.
- For the literal arm, post − shuffled is +6.3 [+2.4, +11.5].

VSSM never recovered a nonce. A diagnostic, not registered and not counted, shows why:

- Under the frozen schema, every nonce has the semantic class "unknown", since it has no WordNet entry.
- Among the candidate symbols that repair considers, the nonce's own symbol has median rank 47. It falls inside the five that repair keeps at only 2 of 126 positions.
- Within unknown/NN the nonce is one of 1,664 members, holding a median 0.2% of the class's count.

Acquisition adds the word to a large residual class; it does not give the word a symbolic identity. The VSSM success provenance audit is therefore empty, with no successes to attribute.

### C3: composition with acquired words

44 of the A1a positions qualify, in 43 probe paragraphs. VSSM scores 0 in every arm. The literal arm reaches top 10 at 4.5% post and 0 shuffled.

### A1c: attachment to prior knowledge

There are 4,565 candidate nouns; chance for the top 100 is 2.2%.

| Arm (post) | Median rank | Top 10 | Top 100 | Top 100, shuffled |
| --- | --- | --- | --- | --- |
| VSSM symbolic contexts | 273 | 17.2% | 31.0% | 13.8% |
| Literal PPMI | 87 | 17.2% | 55.2% | 24.1% |
| LSA | 100 | 17.2% | 55.2% | 55.2% (order-invariant) |
| Dense (unmatched) | 87 | 17.2% | 58.6% | 51.7% |

VSSM's symbolic profile attaches nonces well above chance and loses most of that when contexts are shuffled. It attaches less well than literal PPMI.

### A1b: association retrieval

114 queries, recall at 10, with weights from R2b validation:

| Arm | Recall at 10 |
| --- | --- |
| BM25 | 25.4% |
| Literal context | 20.2% |
| LSA | 28.1% |
| Dense | 23.7% |
| VSSM combined | 25.4% |

No paired difference excludes 0.

## Tier 1 and tier 2 retrieval

Fusion weights were chosen on validation:

| Task | BM25, symbolic, lexeme-in-context |
| --- | --- |
| R1 and R2a | 0.5, 0, 0.25 |
| R2b | 1, 0.25, 0 |
| C2 | 0.25, 0, 0.25 |

**R1: exact retrieval, 1,755 paragraphs.**

- R1a: every lexical and VSSM arm reaches recall at 10 of 100%. LSA reaches 93.4% and dense 90.6%.
- R1b, with 30% of words deleted:
  - VSSM combined reaches recall at 1 of 99.2%, against 97.4% for BM25: +1.8 [+0.6, +3.1].
  - The symbolic arm alone reaches 83.4%.

**R2a: paraphrase retrieval, 3,092 KJV verses, recall at 1.**

| Arm | ASV | WEB |
| --- | --- | --- |
| BM25 | 93.4% | 92.2% |
| Literal context | 94.2% | 91.6% |
| LSA | 89.8% | 81.8% |
| Dense | 93.8% | 91.0% |
| VSSM symbolic | 87.4% | 83.0% |
| VSSM lexeme-in-context | 92.0% | 88.2% |
| VSSM combined | 94.4% | 92.6% |

VSSM combined is level with BM25. The symbolic arm is 5 to 9 points below the literal arm.

**R2b: discourse continuation, 1,398 paragraphs, recall at 10.**

| Arm | Recall at 10 |
| --- | --- |
| BM25 | 47.6% |
| Literal context | 32.4% |
| LSA | 24.6% |
| Dense | 57.0% |
| VSSM symbolic | 19.0% |
| VSSM lexeme-in-context | 22.4% |
| VSSM combined | 46.6% |

Combined − literal context is +14.2 [+9.8, +18.7], but literal context is the weaker of the two literal baselines, and combined − BM25 is −1.0.

**C2: two-cue retrieval, 116 queries.**

- The pool is the 126 test passages, which is small enough that BM25 and literal context reach 100% at rank 1. VSSM combined reaches 99.1%, LSA 40.5% and dense 38.8%.
- Conjunction gain is about 0 for the lexical arms, which are at the ceiling.
- The task does not discriminate at this pool size.

**Cost per query.** The lexical and VSSM arms index in 0.04 to 0.13 s and query in under 0.15 ms. The dense encoder indexes in 24 s and queries in 18 ms.

## Tier 3: C1, resolution in novel configurations

516 positions in 61 passages, top 1 accuracy. Novelty class: possibly pre-encoded.

| Arm | C1a: true symbol given | C1b: symbol unknown |
| --- | --- | --- |
| VSSM composed | 40.7% | 1.7% |
| VSSM enumerated | 37.2% | 2.5% |
| Literal context | 6.6% | 6.6% |
| Combined | 44.2% | 3.1% |

- With the true symbol, composition beats literal context by +34.1 [+30.4, +38.3]. That arm is given the symbol and literal context is not, so the comparison is not matched in information.
- With the symbol inferred, VSSM is below literal context: −4.8 [−7.4, −2.3].

## Retrospective reinterpretation

There are 29 targets. The rule re-derived the early paragraph's thread for 8 of them, in each condition.

| Measure | Post | Shuffled |
| --- | --- | --- |
| Literal checksum, thread and certificates byte-identical | 100% | 100% |
| I1 recovered exactly from thread history | 100% | 100% |
| t1 prospective record unchanged | 100% | 100% |
| Tag agreement, I1 → I2 | 89.7% → 79.3% (−10.3 [−24.1, 0]) | 89.7% → 79.3% |
| Attachment, median rank I1 → I2 | 1,797 → 252 | 1,797 → 797 |
| Attachment, percentile improvement | +26.8 [+17.3, +37.1] | +16.5 [+6.2, +27.6] |

- Post − shuffled for attachment is +10.3 [+3.3, +17.6]; for tag agreement it is 0.0.
- The suffix guess at t1 was already right for 26 of 29 targets. The majority-of-occurrences rule overrode it in a few cases: vumop (drive) went to VB and sumal (oven) to JJ. Some forms, such as fuberus and rivaras, went to NN.
- The shuffled control's equal tag result comes from different reinterpretations that happen to cancel.

## Novelty audit

- The tagger, which is pretrained, tags 86.3% of nonce occurrences as nouns in the intact acquisition paragraphs, and 54.1% in the shuffled ones.
- The syntactic part of every acquired symbol is therefore pretrained knowledge. Its semantic part is "unknown" throughout.

## Decisions fixed before scoring and deviations

The implementation decisions D1 to D10 are listed in `run_benchmark.py`. The main ones:

- Fusion weights by validation recall at 10.
- Average-tie ranks.
- The A1b query removed from its own pool.
- Masked neighbours treated as unknown.
- Lemma grouping for the A1c profiles.

D10: two OpenStax heading paragraphs repeat verbatim inside the A1 acquisition sets. The stage B duplicate rule conserves each once. The shuffled control ingests the same paragraphs, so frequencies match. A1b still counts every acquisition paragraph as a target.

**Repository correction.** An ignore rule written for estate data (`estate/`) had kept the estate code out of every earlier commit. Commit `c38799a` adds that code as it stood at registration. The Stage C changes follow in their own commit: the words-only prospective interface and `reinterpret.py`.

**Closure.** The closure conditions are met:

1. The gates passed first.
2. Every measure was run once on the frozen sets.
3. The results, negative ones included, are reported here.
4. No mechanism was added and no parameter re-tuned in response to a result.

The diagnostic of the nonce symbol's rank is exploratory and changes no result.
