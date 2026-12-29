# Plastic Ex Machina: Stage C pre-registration, Addendum A

29 Dec 2026. Amends docs/STAGE_C_PREREGISTRATION.md (commit de1e8ac), which is unchanged.

## Addendum A (pre-result)

This addendum follows Chas’s review and was committed before any comparative result was computed. The original registration remains commit `de1e8ac`.

1. **Decision matrix completed.** If P2 and P3 succeed without P1, that is **partial support**: the acquisition criterion necessary for full support of H1 is unmet. In full:

| P1 | P2 | P3 | Verdict |
| --- | --- | --- | --- |
| Yes | Yes or no | Yes, if P2 is no | H1 supported |
| Yes | No | No | Partial support (acquisition only) |
| No | Yes | Yes | Partial support; acquisition criterion unmet |
| No | One of P2 and P3 |  | Partial support; acquisition criterion unmet |
| No | No | No | H0 retained |

2. **Robustness intervals.** A1a and C3 keep the registered probe-paragraph cluster bootstrap. They additionally report intervals clustered by target word, since paragraphs sharing a nonce are not independent. The registered intervals decide; the target-clustered intervals are reported beside them.
3. **The shuffled contrast must favour intact ingestion.** P1 requires VSSM post minus VSSM shuffled control to be positive, with its interval excluding 0. A difference in the other direction fails P1.
4. **Mask integrity gate (M1).** It is distinct from prospective look-ahead. Before any A1a, C3 or C1b result is computed, a check must show all of these:
   - Each masked probe text is built by replacing the nonce before any processing, and contains neither the nonce nor its plural.
   - The scoring functions receive only the masked text and the estates, never the target, its symbol or its position’s original token.
   - No probe paragraph is in any estate.
   - In each personal estate, the nonce’s counted occurrences equal its occurrences in the ingested acquisition paragraphs exactly, so no counts come from the unmasked probes.
5. **Reduced samples and power.** The realised samples are smaller than planned. Nothing is redrawn and no threshold is relaxed.

| Measure | Realised | Implication |
| --- | --- | --- |
| P1 (A1a) | 126 masked occurrences in 114 probe paragraphs; 29 nonces | The standard error of a proportion is about 4 to 5 points; about 3 to 4 points for paired differences. Only a difference of about 10 points or more is likely to clear the +5 threshold with an interval excluding 0 |
| P2 (A1c) | 29 targets | One target is 3.4 points; the standard error is 7 to 9 points. P2 can succeed only with a large effect, roughly 20 points or more. A null P2 is weak evidence of no effect |
| P3 (R2b) | 500 queries | Adequate for the +3 threshold |
| C2 | 116 queries | Secondary; standard error about 4 to 5 points |
| C3 | Subset of the 126 A1a positions, size known only once the acquisition threads exist | Likely small; reported with its size |

6. **Weights gate (W1).** SHA-256 of every model file (both stage A checkpoints and the dense encoder) is recorded before acquisition and after all testing. Any change fails the gate.
7. **Clarification: VSSM attachment profile (A1c).** The lexeme-in-context features contain the word itself, so a nonce can never share them with the word it replaced. The VSSM attachment profile therefore uses the symbolic neighbour features alone: left and right type symbols, and the two-symbol left and right contexts (z₋₂ z₋₁, z₊₁ z₊₂), weighted by positive PMI and compared by cosine.
8. **Clarification: tag agreement (RI).** A nonce has no WordNet entry, so under the frozen schema its semantic class is “unknown” both before and after acquisition. An exact symbol match with the original word is impossible by construction. Tag agreement therefore compares the syntactic component of the type symbol with the original word’s education syntactic class.
9. **Gates order.** L1, L2, M1 and W1 run first. Any failure stops the benchmark and is reported.
