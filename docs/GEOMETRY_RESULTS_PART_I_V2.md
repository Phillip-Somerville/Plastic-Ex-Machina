# VSSM tensor geometry, Part I, version 2: corrected rerun

**Version 2 is a corrected rerun made with version 1's results known. It is not a fresh blind experiment.**

| Item | Detail |
| --- | --- |
| Run | Once, 30 Dec 2026, under the original registration (`9cd1f7f`) as amended by technical addendum A (`938d40a`) |
| Order and checks | Registered order, every stage through the conservation wrapper |
| Version 1 | Preserved unchanged: `335fe3a`, `docs/GEOMETRY_RESULTS_PART_I.md`, `experiments/geometry/results/` |
| Version 2 raw outputs | `experiments/geometry/results_v2/` |
| Changed by the addendum | No threshold, population, dependency or closure condition |
| Part II | Deferred pending joint review |

## Conservation

Version 2 ran 12 checks, one before and one after each of G0 to G5, all passing. Each confirmed every frozen-estate file against its seal, 53,388 of 53,388 certificates round-tripping exactly, 1,230 of 1,230 passages rebuilding to their checksums, postings equal to a recount, and `verify.py` and every checkpoint byte-identical. Together with version 1, that makes 24 of 24 checks passed. Nothing was written to any estate, iterator path or model, and no displacement was applied.

## Which results each correction affects

| Correction | Affects | Does not affect |
| --- | --- | --- |
| A1, exact receptive field | G3 (bits curve, gain, head fractions, effective ranks, token correspondence); G4 (model bits, advantages); the unregistered G4 diagnostic | G0, G1, G2, G5 (all use full context or no context restriction) |
| A2, G5 definitions and shuffle null | G5 failure definition, tolerances and new descriptive records | G5's registered values, which are unchanged |
| A3, G3 gain gate | G3 (F evaluated only with positive baseline gain; the gate passed) | All other stages |
| A4, records | Adds G1 coverage, G2 energy matching and G5 overlap | No endpoint |
| A5, Part II | Not yet run | Part I |

## Endpoints, original and corrected

| Stage | Version 1 (original) | Version 2 (corrected) | Verdict change |
| --- | --- | --- | --- |
| G0, residual cost (seeds 0 / 1) | 0.43 / 0.46: not met | Identical: not met | None |
| G1 (P1), excess over null (R²_oos) | 0.58 (0.126) / 0.56 (0.111): met | Identical: met | None |
| G2 (P2), double dissociation | Absent in both seeds: not met | Identical: not met | None |
| G3 (P3), fraction of context gain removed by selected heads, F | 0.31 / 0.24 (receptive field 3, mislabelled 2): not met | **0.36 / 0.27** (exact 2): not met | None |
| G3, other pairs' median F | 0.11 / 0.07 | 0.13 / 0.08 | None |
| G3, baseline gain (k = 2 to full) | 0.36 / 0.41 | **0.42 / 0.47**; gate lower bounds 0.36 / 0.41 above 0 | None |
| G4 (P4), novel advantage over trigram Kneser–Ney | +1.11 / +1.02: met | **+1.07 [1.02, 1.11] / +0.98 [0.93, 1.03]**: met | None |
| G4, matched seen advantage | −0.97 / −1.07 | **−1.03 / −1.11** | None |
| G5 (P5a), r\* and fidelity | 120, −0.21 / 90, −0.08: not met | Identical: not met (captured divergence positive, so no failure under A2) | None |
| G5 (P5b), attention to depth | Met (mixed sign) | Identical: met (mixed sign) | None |

No registered verdict changed. The corrected G3 and G4 values move by at most 0.06 bits or 0.05 in F, in no case across a threshold.

## G3, corrected (exact receptive fields)

| Receptive field k | 1 | 2 | 4 | 8 | 16 | 32 | Full |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Bits, seed 0 | 6.08 | 5.85 | 5.67 | 5.54 | 5.47 | 5.43 | 5.43 |
| Bits, seed 1 | 6.24 | 5.92 | 5.71 | 5.57 | 5.49 | 5.46 | 5.46 |
| Effective rank of h, seed 0 | 15.9 | 20.4 | 21.3 | 20.5 | 19.2 | 18.4 | 18.3 |

- **The heads, and the verdict.** The same heads are selected as in version 1. They remove 0.36 and 0.27 of the gain: more than twice the other pairs' median, but short of half. In both seeds another pair removes more (0.43 and 0.44).
- **Residual intact:** F = 0.27 and 0.16.
- **Token-wise correspondence** with the count gain from bigrams to trigrams is still nil (Spearman −0.03 and −0.04).
- **Shape.** Effective rank still peaks around k = 4 and declines with wider context.

## G4, corrected (exact two-token receptive field)

**Population.** 26,408 novel compositions, of which 17,509 were matched with seen triples and 8,899 could not be matched.

| | Seed 0 | Seed 1 |
| --- | --- | --- |
| Novel advantage over trigram Kneser–Ney | +1.07 [1.02, 1.11] | +0.98 [0.93, 1.03] |
| Matched seen advantage | −1.03 | −1.11 |
| Model / Kneser–Ney bits, novel | 8.31 / 9.38 | 8.40 / 9.38 |

**The unregistered diagnostic, corrected** (`results_v2/g4_unregistered_diagnostic_v2.json`, all novel tokens):
- **Against bigram counts.** Bigram-only Kneser–Ney beats the exact two-token model on novel compositions by 0.68 [0.64, 0.72] and 0.75 [0.70, 0.80] bits.
- **The second history token.** It changes the model's bits by −0.02 [−0.05, +0.02] and +0.03 [−0.01, +0.08], indistinguishable from zero in both seeds. (Version 1 reported +0.03 and +0.07, but that compared a three-token receptive field with one token.)

**Reading.** P4 is met as registered, in both versions. The corrected diagnostic strengthens the earlier reading: the model gains nothing reliable from the second token of a novel composition, and bigram counts beat it. The registered advantage reflects the trigram baseline's backoff penalty on unseen triples, not composition by the model.

## G5, added records (addendum A2 and A4)

| Substantive evidence, half B | Seed 0 | Seed 1 |
| --- | --- | --- |
| Projection rank of JC | 128 | 128 |
| Effective displacement rank (relative to 128) | 3.0 (0.023) | 3.0 (0.024) |
| Share of cursors with negative fidelity | 0.51 | 0.41 |
| Summed divergence reduction (bits over 1,000 cursors) | 15.0 | 133.3 |
| Captured-divergence failure | No | No |
| r\* | 120 | 90 |
| **Evidence-shuffle null:** fidelity mean (median) | 0.51 (0.61) | 0.55 (0.64) |
| **Shuffle null:** KL(p_E ‖ p_M), r\* | 3.10, 20 | 3.07, 20 |

**Context overlap.** Of 1,000 half-B contexts, 995 are distinct; 1% repeat within B, and 0.5% also occur in half A.

**Reading the null.** Shuffled evidence, matched on depth and support, sits much further from the model (about 3.1 bits against 1.2). Its larger, coarser discrepancy is far more representable: fidelity about 0.5 to 0.55 and r\* = 20.

So the real evidence's *remaining* discrepancy with the model is precisely the part the output geometry does not represent economically. The fidelity measure is relative to the initial divergence, and the null shows it can score well when the discrepancy is large and coarse.

This sharpens closure C5. It does not change it.

## G1 and G2, added records (addendum A4)

- **G1 coverage.** Under the permutation null, 234 to 245 symbols were held out (mean 240.1), against 241 observed. The null's poor reconstruction is not an artefact of reduced coverage.
- **G2 energy matching.**
  - Acceptance rates were 0.69 to 0.85.
  - Accepted random subspaces removed between 0.91 and 1.10 of the target energy (means 1.00 to 1.02), with spectrum powers 0.72 to 0.91.
  - The matching was adequate, so the non-selectivity finding stands on energy-comparable controls.

## What Part I establishes (both versions)

1. **Geometric organisation:** present, reproducible across seeds, modest in absolute terms. It is the geometry of a model that relies on its word residual.
2. **Causal function:** the class subspaces are used more than energy-matched random directions, but not selectively. No double dissociation.
3. **Compositional advantage:** not shown.
   - Heads that read further back mediate only a minority of the wider-context gain.
   - With an exact two-token field, the model gains nothing reliable from the second token on novel compositions, and bigram counts beat it.
   - The registered P4 "met" reflects the baseline.
4. **Reciprocal correspondence:** not economical in the existing output coordinates. Attention-to-depth correspondence is weak and of mixed sign.

**For Part II.** The corrections changed no verdict, and the case for and against Part II is as before. Part I cannot speak to a genuinely word-blind model (arm A), and gives no positive signal that one would confer compositional or correspondence advantage at this scale. Part II remains deferred for joint review.
