# Plastic Ex Machina: Stage C+ results

29 Dec 2026. Run once against `docs/STAGE_CPLUS_PREREGISTRATION.md` and Addendum A (commit `53ed8be`). Harnesses: `benchmarks/stagecplus/run_g.py` and `run_t.py`. Results are in `benchmarks/stagecplus/results/`.

The two tracks have separate verdicts. Stage C's negative result stands unchanged.

## Track T (teaching): not teachable at the present bounds

The verdict is the registered one. An engineering check (TE) failed, and so did T1. T2 also failed. T3 and T4 passed.

| Endpoint | Result | Threshold | Outcome |
| --- | --- | --- | --- |
| T1, taught retrieval, F − U | +3.75 points precision at 10 [+1.7, +6.3] | ≥ +10, interval > 0 | Fails |
| T1, F − W | +3.75 [+1.7, +6.3] | ≥ +10, interval > 0 | Fails |
| T2, taught composition, F − U, experienced | +2.9 points top 10 [0.0, +9.4] | ≥ +5, interval > 0 | Fails |
| T2, F − W | 0.0 [−7.2, +9.2] | > 0, interval > 0 | Fails |
| T3, taught reinterpretation, F immediate | Semantic agreement 100% (from 0% at t1); literal preservation and history recovery 100% | ≥ 90%, 100%, 100% | Passes |
| T4, correction, both regimes | Threads equal F's; both instructions conserved and linked; history in order; literals byte-identical; weights unchanged | 100% | Passes |
| TE, engineering | Fails on one check (below) | All 100% | Fails |

**The failed engineering check.** One registered definition has only four words: "ragot: a stipulated condition" (for provision). The wrong-definition control reuses it for mifisa (mountain).

- The derivation rule from stage A drops any paragraph under five words before classification. So this definition is conserved, certified and linked, but never classified or counted.
- The check "nonce counts equal ingested occurrences" therefore fails by one occurrence in every condition holding that definition.
- No count came from a probe. The mismatch is one too few, never one too many.
- It is a property of the mechanism, not of the harness, and it is reported as a failure.

**What teaching did and did not do.**

*Retrieval.* With the definition, the bare nonce retrieves training paragraphs that contain the original word in 3.7% of the top 10 (VSSM combined) and 3.3% (BM25). The dense encoder, which is unmatched, reaches 10.4%. Without a definition, nothing is retrieved, so U and S score 0 by construction.

*Composition.* Instruction barely reaches composition. VSSM combined recovers a masked taught word in the top 10 at:
- 0% in every immediate condition;
- 2.9% at best after experience (F, Dg, W and Wc);
- 1.4% for S experienced.

The literal-context arm reaches 5.7% in every experienced condition, taught or not. The instructional count supplied 11% of the winning class support in F's successes.

*Reinterpretation.* The taught class is applied to earlier passages completely and recoverably. Semantic agreement for the early passage:

| Condition | Agreement |
| --- | --- |
| S and F | 100% |
| Dg (genus of the definition) | 45.8% |
| W (wrong instruction) | 8.3% |
| Wc (after correction) | 100% |
| U (inference only) | 0% |

**Decomposition (immediate):**

- *Symbolic designation (S − U).* Reinterpretation +100 points; retrieval 0.
- *Literal expansion (D − U).* Retrieval +3.7 [+1.7, +6.2]; reinterpretation 0.
- *Corrected error (Wc − F).* 0 on every measure.

**Genus classification (TG).** The head noun of the definition gives the right semantic class for 45.8% of targets (11 of 24), and no familiar head noun for 3.

## Track G (guessing): stopped at gate G1; results not confirmatory

**Gate G1 failed.**

- The withholding rule masked the target's own lexeme only. Its plural and possessive forms stayed visible where they occurred in the same window.
- The gate recorded 12 dense-arm inputs containing the target.
- A wider count, by regular plural and possessive forms, gives the extent per window:

| Arm and window | K1 positions | K2 occurrences |
| --- | --- | --- |
| A1, the model (left 63 tokens) | 75 of 6,000 (1.25%) | 69 of 3,600 (1.9%) |
| B1 and B2 (±2 words) | 1 | 2 |
| C2, dense (±10 tokens) | 30 | 18 |

By the registration, a gate failure stops the run, so no Track G verdict is claimed.

**A harness defect was found after scoring.**

- In K2 accumulation, the rule P(z)^(1−k) gave every class outside an arm's own candidate set an overwhelming score once k ≥ 2.
- Every baseline arm (B1, B2, C2, M) therefore scores 0% at k = 2, 4 and 8.
- A1, A2 and A3 cover every class and are unaffected.
- So E2's apparent success, +31 points at k = 8, is an artifact and is withdrawn.

Both faults would have to be corrected before any confirmatory Track G result. Nothing has been re-run.

**Computed figures, reported for completeness and not as evidence.**

| Measure | Result |
| --- | --- |
| K1 symbol accuracy | A1 17.8%, A3 19.3%, B2 22.3%, majority 13.4% |
| E1, A1 − B2 | −4.5 [−5.9, −3.1] |
| E3, noun and verb semantic, A1 − B2 | +0.6 [−0.7, +1.8] |
| U, K2 noun and verb semantic at k = 8, A1 | 29.9% [24.9, 35.2]; threshold 40% |
| A1 accumulation, symbol accuracy at k = 1, 2, 4, 8 | 16.2, 21.6, 25.6, 31.3% |
| A1 accumulation gain, k = 8 − k = 1 | +15.1 [+10.9, +19.8] |

The leak can only have helped the arms that saw the target, and A1 saw the most. So correcting it would not raise A1 above the 40% floor, nor turn E1 or E3 in its favour. On these figures the Phase 2 gate would stay closed under either correction. That is an expectation, not a registered result.

## Decisions fixed before scoring

- **Track G (G-D1 to G-D8):** listed in `run_g.py`. In brief:
  - the accumulation prior;
  - top-1 symbol components;
  - the majority-class rate;
  - out-of-set gold symbols;
  - the tagger's majority tag;
  - hashed features;
  - regression settings;
  - the prefix-cached forward (equal to the full forward within 2e-6).
- **Track T (T-D1 to T-D8):** listed in `run_t.py`. Among them:
  - an all-equal query scores 0 and is recorded as abstained;
  - the correction in Wc experienced comes after the acquisition paragraphs;
  - U experienced applies the Stage C inference rule.
- **Duplicates.** In the experienced Track T conditions, 6 acquisition paragraphs repeated verbatim. The duplicate rule conserved each once, identically in every condition.

## Run history

- A first Track G run was killed by an out-of-memory event when Track T was started beside it. It had produced dev choices only.
- Track G was re-run alone with checkpoints. Every dev value both runs printed (the B1 choice and the B2 grid accuracies) was identical. The second run chose R = 1, w = 0.5 and B\* = B2.
- Track T then ran once.


## Track G, corrected run (v2): closed, on every registered endpoint

Run once with the two faults corrected and nothing else changed (`run_g_v2.py`, results in `results/G_v2`):

- withholding covers the target's word family: the lexeme, its regular plurals and possessives, and -ies for -y;
- pooling over occurrences is restricted to each arm's own candidate set.

The registration, thresholds, sets and dev grids are unchanged. The dev choices came out identical: R = 1, w = 0.5, B\* = B2. Both versions are preserved.

**Gates.**

- G2 (weights), G4 (education estate) and G5 (seal) pass.
- G1 records 1 flag: a dev position for the target "formula", where the check's case-insensitive pattern matched the placeholder token `<FORMULA>`, which stands for an equation.
- No arm's input on the test sets contains any form of a withheld word, and the model's, literal and tagger inputs record 0 on dev and test.
- The flag is a false positive of the check, reported as recorded. It changes no verdict below.

| Endpoint | Result | Threshold | Outcome |
| --- | --- | --- | --- |
| E1, K1 symbol, A1 − B2 | −4.5 points [−5.9, −3.1] | ≥ +3, interval > 0 | Fails (wrong direction) |
| E2, K2 symbol at k = 8, A1 − B2 | −11.1 [−15.8, −6.4] | ≥ +5, interval > 0 | Fails (wrong direction) |
| E2, A1 gain, k = 8 − k = 1 | +15.1 [+10.9, +19.8] | interval > 0 | Holds, but E2 fails |
| E3, K1 noun and verb semantic, A1 − B2 | +0.5 [−0.8, +1.7] | ≥ +3, interval > 0 | Fails |
| U, K2 noun and verb semantic at k = 8, A1 | 29.9% [24.9, 35.2] | ≥ 40%, lower bound ≥ 30%, ≥ 2 × 7.4% | Not met |

**Verdicts.**

- Absolute classification capacity: not met.
- Comparative advantage: none (E1, E2 and E3 all fail).
- Phase 2 stays closed, and endogenous classification closes, as registered.

**Accumulation, symbol accuracy at k = 1, 2, 4, 8:**

| Arm | k = 1 | k = 2 | k = 4 | k = 8 |
| --- | --- | --- | --- | --- |
| A1, model | 16.2% | 21.6% | 25.6% | 31.3% |
| A3, model with counts | 17.3% | 25.3% | 33.8% | 37.6% |
| B2, matched literal regression | 20.4% | 27.3% | 32.9% | 42.4% |
| B1, naive Bayes | 14.2% | 20.0% | 27.1% | 32.4% |

- Noun and verb semantic accuracy at k = 8: B2 38.8%, A1 29.9%.
- Evidence accumulates for every matched arm. The frozen symbolic model accumulates less than the literal regression.

**What the leak did.** K1 single-occurrence results moved by at most 0.04 points: A1 17.82% became 17.78%. The withdrawn E2 "success" came entirely from the pooling defect.
