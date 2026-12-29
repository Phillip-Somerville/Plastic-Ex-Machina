# Plastic Ex Machina: Stage D results

30 Dec 2026. Run once against `docs/STAGE_D_PREREGISTRATION.md` and Addendum A (commit `9c9403d`). Harness: `benchmarks/staged/run_d.py`. Results are in `benchmarks/staged/results/`.

## Verdict

**H0 retained.** None of P1, P2 and P3 met its registered threshold.

- P2 missed by less than a ten-thousandth: R3 − R0 = +0.149932 against +0.15.
- Accumulation (A) holds. Identity grows with encounters.
- The compound verdict "identity acquired through experience" needs a primary endpoint to succeed, so it does not apply.

**Engineering: every check passes.**

- Literals and literal threads are byte-identical across correction.
- Recomputation is identical in every estate.
- The two evidential kinds sum to the total.
- Superseded instructions contribute nothing: Wc8's instructional mass equals F8's for all 22 targets.
- No probe is in any estate, and the scorers' inputs are clean.
- Weights and the education estate are unchanged.

| Endpoint (L8, intact) | Result | Threshold | Outcome |
| --- | --- | --- | --- |
| P1, top-10 recovery, R3 − R0 | +4.8 points [+1.9, +8.3]; target-clustered [+1.7, +10.0] | ≥ +10, interval > 0 | Fails |
| P1, R3 intact − shuffled | +4.8 [+1.9, +8.3] | ≥ +5, interval > 0 | Fails |
| P2, within-class percentile, R3 − R0 | +0.1499 [+0.061, +0.249] | ≥ +0.15, interval > 0 | Fails (by 0.00007) |
| P2, R3 intact − shuffled | +0.321 [+0.191, +0.441] | ≥ +0.10, interval > 0 | Met |
| P3, precision at 10, R3 − R0 | +4.5 points [+0.9, +9.1] | ≥ +10, interval > 0 | Fails |
| P3, R3 intact − shuffled | +0.9 [−2.7, +5.5] | > 0, interval > 0 | Fails |
| A, R3 P2 at L8 − L1 | +0.286 [+0.194, +0.383] | > 0, interval > 0 | Met |

## What recruitment did

**Identity is acquired, and it is contextual.**

- At L8 the nonce's cumulative profile places its original word at a mean within-class percentile of 0.925 (R3). For neutron, pulp and rainforest, the original is first among 110 to 193 class members.
- Shuffling the contexts takes this to 0.604.
- Across all nouns, the percentile is 0.944.
- It rises with encounters: 0.639, 0.715, 0.814 and 0.925 at L1, L2, L4 and L8.
- The R0 baseline is strong, at 0.775, because the selected targets are frequent words within their classes. That frequency baseline is what P2 narrowly failed to beat by 0.15.

**Identity is not recruited into ranking.**

- Composition recovers the masked acquired word in the top 10 at 4.8% (R3, L8) against 0% for the existing mechanism, and 3.0% for the matched literal reference.
- Retrieval reaches 4.5% precision at 10, and is no better intact than shuffled.

**The closure analysis** (Addendum A, item 3): the profiles discriminate (P2, A, and P2 intact against shuffled), but they do not rank (P1, P3). Within the registered coordinates and mechanism, that locates the failure in recruitment, not in the profiles. It establishes no limit of the conserved substrate.

## R3 against R1: symbolic organisation adds nothing

| Measure at L8 | R3 − R1 |
| --- | --- |
| P1 | −0.6 points [−3.3, +1.9] |
| P2 | −0.021 [−0.048, +0.009] |
| P3 | −2.3 points [−6.8, +1.8] |

- Literal coordinates alone (R1) do best throughout: P1 5.4%, P2 0.946, P3 6.8%.
- Symbolic coordinates alone (R2) score 1.8%, 0.777 and 3.6%.
- Against R0 on P1: R1 +5.4 [+2.3, +9.1]; R2 +1.8 [0.0, +4.0].
- Separately from the registered endpoint, R1 − R0 on P2 is +0.17. This is reported, not claimed.

## Instruction (accepted limitation)

| Estate | P2 (R3) | P3 | P1 |
| --- | --- | --- | --- |
| F0, taught, no experience | 0.503 (chance) | R3 0.4%; R0 with definition expansion 5.4% | 0% |
| F8, taught then L8 | 0.910 | R3 3.2%; R0 5.4% | Same as L8 within 0.6 points |
| Wc8, wrongly taught, experienced, corrected | Identical to F8 on every measure | | |

- Instructional mass is 10 coordinate counts per word, against 83 from experience at L8.
- As registered, the ±2 coordinates carry only the headword's own environment. Per Addendum A, this is not read as a failure of definition assimilation in general.

## Storage and time

- Profiles: 3.71 million entries, 44.7 MB in memory, recomputed from threads. Nothing is persisted.
- Personal coordinate occurrences at L8: 135,690.
- Composition scoring: about 22 ms per masked position, all arms included.
