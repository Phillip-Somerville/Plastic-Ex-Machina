# VSSM tensor geometry: technical addendum A

Narrowly scoped technical conditions set by the joint review (Chas). The original registration, commit `9cd1f7f`, is preserved unchanged on `stage-c`, with its own checksum file. This addendum's files are checksummed separately in `experiments/geometry/PREREGISTRATION_ADDENDUM_A.sha256`.

No threshold, eligible population, stage order, dependency or closure condition is changed, and no earlier closure is reopened.

## Status at the time of writing

Part I was scored once under the original registration, at Phillip's instruction of 30 Dec 2026. Its results were reported, and they are preserved unchanged in commit `335fe3a` and `docs/GEOMETRY_RESULTS_PART_I.md` (Part I, version 1).

This addendum was received after that scoring. Its condition that primary endpoints not be inspected while it is implemented therefore cannot be met with respect to version 1. Implementing it involved no new inspection of any primary endpoint.

Any rescoring under this addendum is Part I, version 2, which must be authorised explicitly, and both versions are kept, as with the Track G precedent.

## A1. Exact receptive field (G4, and G3's history lengths)

**The fault.** Banding attention to the last k positions in each layer does not limit a two-layer model to k tokens. Layer 2 reads layer-1 states that have already seen k − 1 earlier tokens, so the receptive field is 2k − 1.

This was verified on validation data: with band 2, the output at a target changes when the token three places back is altered.

**Consequences for version 1:**
- G4's "two-token" model read three tokens.
- G3's history lengths 1, 2, 4, 8, 16 and 32 were in fact receptive fields of 1, 3, 7, 15, 31 and 63 tokens.
- The unregistered G4 diagnostic compared receptive fields of three and one tokens, not two and one.

**The correction.** `gcommon.evaluate_rf(model, fold, k)` gives the model, for every scored target, only the k tokens before it, placed at their original positional indices (q − k + 1 … q). Targets and their order are identical to the full-context evaluation. It was verified that:
- the exact two-token output is unchanged by the token three places back;
- a prefix placed at preserved positions reproduces the full-window logits to within 10⁻⁴.

**Where it applies.**
- G4 uses the exact two-token receptive field.
- G3 uses exact receptive fields k ∈ {1, 2, 4, 8, 16, 32} against full context, for its bits curve, its gain, its head-ablation fractions, its effective ranks and its token-wise correspondence. This implements the registered text, "supply history lengths 1 to 64", which the banding did not.

## A2. G5 definitions

- **Negative fidelities** are retained in every mean and median. The share of negative fidelities is reported.
- **Nonpositive captured divergence is failure.** If the full displacement's summed divergence reduction over half B is not above 10⁻⁶ bits per cursor, captured(r) is undefined for every r, r\* is undefined, and P5a is not met.
- **Frozen tolerances.**
  - The pseudoinverse cut-off is rtol = 10⁻¹⁰, relative to the largest singular value of JC.
  - The denominator tolerance is 10⁻⁶ bits per cursor, as above.
- **Rank relative to what is available.** The numerical rank of JC under the same tolerance is reported (128 at check), with the displacement's effective rank given relative to it.
- **Descriptive evidence-shuffle null.** Each cursor's evidence distribution is replaced by that of another cursor in the same stratum of supported depth and support decile, separately in halves A and B (seeds 41 and 42). The same quantities are then recomputed: fraction explained, fidelity, effective rank, captured-divergence failure and r\*. The null is descriptive and is not a criterion.

## A3. G3: positive baseline gain required

The fraction of gain removed, F, is evaluated only if the baseline gain on the evaluation subsample (exact two-token field minus full context) has a passage-clustered 95% lower bound above zero. Otherwise F is undefined and P3 is not met. The gain and its interval are reported.

## A4. Additional records

- **G1.** For every table, the hold-out coverage under the permutation null (mean, minimum and maximum number of held-out symbols across permutations), beside the observed coverage.
- **G2.** For every targeted subspace, the adequacy of the energy matching: attempted and accepted draws, acceptance rate, minimum, maximum and mean ratio of removed energy to the target, and the spectrum power p.
- **G5.** Repeated-context overlap for each evidence partition: the number of half-B contexts, distinct contexts, the share of half-B cursors whose context repeats within B, and the share also occurring in half A.

## A5. Part II batches and favourable directions

**Identical batches.** `train_matched.py` now records a SHA-256 digest of every training-window start. `verify_batches.py` regenerates the starts from the seed alone, without building any model so that initialisation cannot influence them, and requires every arm's logged digest to match. A three-step smoke run (scratch folder, discarded) matched for all three arms at both seeds.

**Favourable directions** for every comparison metric. "Favourable" means favourable to the governing conjecture.

| Metric | Favourable direction |
| --- | --- |
| Symbol bits (test) | Lower |
| G1 R²_oos, and its excess over the null | Higher |
| G2 double dissociation | Present |
| G2 targeted minus energy-matched random change in bits | Larger (more causal use) |
| G3 fraction of context gain removed by selected heads, F | Higher (more head-specific mediation) |
| G4 novel-composition advantage | Higher |
| G5 reconstruction fidelity, fraction of logit discrepancy explained | Higher |
| G5 r\* | Lower |
| G5 effective displacement rank (relative) | Lower, counted favourable only with fidelity at or above 0.50 |
| G5 attention-to-depth Spearman ρ | Higher (positive) |

## Disclosures

- **Engineering checks** for A1 to A5 ran on validation data, random tables, or a validation-cursor run of the G5 scoring path. Only structural fields were inspected.
- **One verdict line printed.** The validation-cursor run printed its own summary verdict lines for that non-registered configuration (validation cursors with test-split evidence). That is not a registered endpoint.
- **No primary endpoint was computed or viewed** while implementing this addendum.
