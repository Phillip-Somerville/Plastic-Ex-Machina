# VSSM tensor geometry, Part I: results (frozen-model interrogation)

Scored once, 30 Dec 2026, as registered in `docs/GEOMETRY_PREREGISTRATION.md` (commit `9cd1f7f`). All frozen files verified before the first stage. Raw outputs are in `experiments/geometry/results/`. Part II has not started.

## Conservation

Every stage ran between two conservation checks against the baseline: 12 checks, all passing. Each one confirmed:

- every frozen-estate file matches its seal;
- 53,388 of 53,388 certificates round-trip exactly;
- 1,230 of 1,230 passages rebuild to their checksums;
- postings equal a recount;
- `verify.py` and every frozen checkpoint are byte-identical.

No discrepancy occurred, so the stop rule never fired. No model, estate or iterator path was modified, and no displacement was applied to any model.

## Summary

| Stage | Registered criterion | Seed 0 | Seed 1 | Outcome |
| --- | --- | --- | --- | --- |
| G0, residual reliance | Cost ≤ 0.25 bits | 0.43 [0.39, 0.47] | 0.46 [0.42, 0.50] | Not met: the factorised lexical model relies on its word residual |
| G1 (P1), organisation | R²_oos ≥ null 95th percentile + 0.10, and above every random initialisation | excess 0.58 | excess 0.56 | **Met**; absolute organisation modest (R²_oos 0.13 and 0.11) |
| G2 (P2), causal dissociation | Double dissociation | No | No | **Not met**: closure C2 |
| G3 (P3), context mediation | F ≥ 0.5 and ≥ 2 × other pairs' median | F = 0.31 | F = 0.24 | **Not met**: closure C3 |
| G4 (P4), composition | Novel advantage over trigram Kneser–Ney ≥ 0.10 bits, and ≥ seen | +1.11 | +1.02 | **Met as registered**, but the unregistered diagnostic below attributes it to the baseline |
| G5 (P5a), economical correspondence | r\* ≤ 16 and fidelity ≥ 0.50 | r\* = 120, fidelity −0.21 | r\* = 90, fidelity −0.08 | **Not met**: closure C5 |
| G5 (P5b), attention to depth | At least one head with ρ > 0 | Head 0.1, ρ = 0.25 | Heads 0.1, 0.2 | **Met**; other heads significant in the opposite direction |

Intervals are 95% and clustered by passage. Everything below uses the primary state (residual zeroed) unless stated.

## G0. Residual reliance

Zeroing the word residual raises test symbol bits as follows:

| Seed | Intact | Zeroed | Cost |
| --- | --- | --- | --- |
| 0 | 5.00 | 5.43 | 0.43 |
| 1 | 5.00 | 5.46 | 0.46 |

The cost is split about evenly between syntactic and semantic marginals: 0.31 syntactic and 0.31 semantic in seed 0, 0.32 and 0.33 in seed 1.

The operational criterion fails. As registered, G1 to G5 therefore describe the geometry of the factorised lexical model through its symbolic pathway, not that of a word-blind generator. Passing would not have established word-blindness either.

## G1. Geometric organisation

**Out-of-sample additive reconstruction** of joint symbol vectors from their semantic and syntactic classes, at the 50-occurrence floor (284 symbols, 241 held out):

| Table | R²_oos | Null 95th percentile | Best random initialisation | Excess over null |
| --- | --- | --- | --- | --- |
| Inherited S, seed 0 | 0.126 | −0.452 | −0.487 | 0.578 |
| Inherited S, seed 1 | 0.111 | −0.452 | −0.487 | 0.563 |
| Inherited C, seeds 0 / 1 | 0.120 / 0.118 | −0.435 / −0.437 | −0.487 | 0.555 / 0.555 |
| Control word-embedding class centroids, seeds 0 / 1 | 0.397 / 0.398 | −0.416 / −0.411 | −0.487 | 0.813 / 0.809 |
| Control C, seeds 0 / 1 | 0.003 / 0.012 | −0.360 / −0.361 | −0.487 | 0.363 / 0.373 |

**Sensitivity.** At 25 occurrences, the inherited S has R²_oos of 0.094 and 0.082; at 100, 0.148 and 0.119. The same pattern holds at every floor.

**Reading:**
- P1 is met. The learned symbol tables are organised by their semantic and syntactic classes far beyond the null and random initialisation.
- In absolute terms the additive model reconstructs only about 12% of a held-out symbol's variance. The large excess comes partly from how badly a wrongly labelled additive model predicts.
- The literal control's frequency-weighted class centroids are more additively organised (R²_oos 0.40). This does not compare like with like, though: averaging over many words removes word-specific variation that a single learned symbol vector keeps.

**Reproducibility.** Across seeds, the class components align with a mean cosine of 0.87, against a row-permuted null 95th percentile of 0.57.

**Subspaces.** These are the 8-dimensional semantic and syntactic subspaces. Their principal cosines are 0.78, 0.74, 0.54, 0.50, 0.33, 0.24, 0.14, 0.01 (seed 0) and similar in seed 1. None exceeds 0.9, so the two subspaces overlap partially and are independently identifiable.

**Probes (descriptive).**
- Current-token class is decoded almost perfectly (0.99 to 1.00) in the zeroed state, which is trivial since the input is the symbol itself; with the residual intact it is 0.86 to 0.98.
- Next-token class is decoded at 0.25 to 0.35 accuracy.
- Selectivity for next-token tasks is negative. This reflects a limitation of the registered control task: its random labels are keyed to the *current* word, which is easier to decode than the next token. So the next-token selectivities are not informative.

## G2. Causal implication

Ablations at the input table, residual zeroed, on 1,500 test windows. Each table gives the change in bits; random ablations are energy-matched (40 accepted per subspace).

**Seed 0:**

| Ablation | Joint | Syntactic | Semantic | Semantic given syntactic |
| --- | --- | --- | --- | --- |
| U_syn | +0.39 | +0.31 | +0.26 | +0.08 |
| Random, median (95th percentile) | +0.31 (0.41) | +0.23 (0.31) | +0.21 (0.28) | +0.09 |
| U_sem | +0.65 | +0.47 | +0.43 | +0.18 |
| Random, median (95th percentile) | +0.45 (0.56) | +0.33 (0.43) | +0.31 (0.40) | +0.12 |

**Seed 1:**

| Ablation | Joint | Syntactic | Semantic | Semantic given syntactic |
| --- | --- | --- | --- | --- |
| U_syn | +0.58 | +0.46 | +0.37 | +0.12 |
| Random, median (95th percentile) | +0.41 (0.54) | +0.30 (0.40) | +0.27 (0.35) | +0.12 |
| U_sem | +0.84 | +0.61 | +0.56 | +0.23 |
| Random, median (95th percentile) | +0.37 (0.52) | +0.27 (0.40) | +0.25 (0.34) | +0.10 |

**Reading.**
- **The subspaces are used.** Targeted ablations generally hurt more than energy-matched random ones; in seed 1, by more than the random 95th percentile.
- **They are not used selectively.** Removing the syntactic subspace raises semantic bits nearly as much as syntactic bits, and removing the semantic subspace raises syntactic bits *more* than semantic. No double dissociation, so P2 is not met (closure C2).
- **Other loci show the same.** The semantic subspace orthogonalised against the syntactic one, and the layer-1 residual stream, show the same non-selective pattern.
- **With the residual intact** the effects shrink to +0.10 to +0.18 bits joint, because the word residual compensates.

## G3. Context width

| Supplied history k | 1 | 2 | 4 | 8 | 16 | 32 | Full |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Bits, seed 0 | 6.08 | 5.79 | 5.63 | 5.53 | 5.46 | 5.43 | 5.43 |
| Bits, seed 1 | 6.24 | 5.87 | 5.67 | 5.55 | 5.49 | 5.46 | 5.46 |
| Effective rank of h, seed 0 | 15.9 | 20.3 | 21.2 | 20.4 | 19.2 | 18.4 | 18.3 |

**The wider-context gain** (k = 2 to full) is 0.36 [0.34, 0.38] in seed 0 and 0.41 [0.40, 0.43] in seed 1.

**Head ablation.**
- **Selected heads.** Calibration selected the two heads with the most long-range attention: layer-2 heads 1.0 and 1.1 in seed 0, and 1.0 and 1.3 in seed 1.
- **Effect.** Ablating them on held-out data removes F = 0.31 and 0.24 of the gain. That is more than twice the median of the other 27 pairs (0.11 and 0.07), but well short of half. P3 is not met (closure C3).
- **Better pairs exist.** Some other pair removes more than the selected one in both seeds (maxima 0.39 and 0.46), so long attention distance does not identify the mediating heads.

**Descriptive:**
- Effective rank rises to k = 4 and then *falls* as context widens.
- Token by token, the model's gain from 2 to 3 tokens of history is uncorrelated with the count gain from bigrams to trigrams (Spearman −0.03 in both seeds).
- The residual-intact state shows the same pattern (F = 0.25 and 0.14).

## G4. Compositional generalisation

**Population.** 26,408 test tokens form novel compositions; 17,509 were paired with frequency-matched seen triples, and 8,899 could not be paired. History is two tokens and the residual is zeroed.

| | Seed 0 | Seed 1 |
| --- | --- | --- |
| Advantage over trigram Kneser–Ney, novel | +1.11 [1.06, 1.16] | +1.02 [0.96, 1.07] |
| Advantage, matched seen | −0.97 [−1.05, −0.91] | −1.07 [−1.16, −1.00] |
| Model / Kneser–Ney bits, novel | 8.27 / 9.38 | 8.36 / 9.38 |

As registered, P4 is met. The causal step was not run, because P2 was not met.

**Unregistered diagnostic**, added to help interpretation and not changing the registered outcome (`results/g4_unregistered_diagnostic.json`, all 26,408 novel tokens):
- Bigram-only Kneser–Ney, which ignores the first history token, scores 7.68 bits on the novel compositions. That beats the model by 0.64 [0.59, 0.68] and 0.71 [0.66, 0.76] bits.
- The model's second history token improves on one token by only 0.03 and 0.07 bits.

**Reading.**
- The registered advantage arises because interpolated trigram Kneser–Ney penalises triples it never saw after a seen context more than its own bigram estimate does (9.31 against 7.68 bits).
- It is not evidence that the model composes the two attested relationships.
- The model is about one bit worse than Kneser–Ney on seen triples, and it does not exploit the second token on novel ones.
- Recommendation for joint consideration: record P4 as met as registered but uninformative about composition. Closure C4 (interpolation and frequency suffice) better describes the evidence.

## G5. Reciprocal interrogation and counterfactual displacement

These are observational results; nothing was applied. There were 2,000 test cursors (1,000 for basis estimation, 1,000 for evaluation). The explorer's deepest supported depth with substantive (validation) evidence was: 0 for 3 cursors, 1 for 279, 2 for 500, 3 for 197, 4 for 21.

| Substantive evidence, half B | Seed 0 | Seed 1 |
| --- | --- | --- |
| KL(p_E ‖ p_M), bits | 1.219 | 1.228 |
| Fraction of centred logit discrepancy explained | 0.865 | 0.865 |
| Reconstruction fidelity, mean (median) | −0.21 (−0.00) | −0.08 (0.11) |
| KL after the full displacement | 1.204 | 1.095 |
| Displacement effective rank | 3.0 | 3.0 |
| r\* (80% of captured divergence) | 120 | 90 |
| Basis stability, halves A and B (mean top-16 cosine) | 0.89 | 0.85 |
| Basis stability, calibration and substantive | 0.80 | 0.81 |

**Reading.**
- **Low rank without correspondence.** The minimum-norm least-squares displacement represents most of the centred log-ratio discrepancy (0.87). But it barely moves the model's distribution towards the evidence in KL terms: mean fidelity is negative, median about zero. It has low effective rank (about 3) and stable directions, yet captures little divergence. This is exactly the situation the amendment warned of: low rank is not economical correspondence. P5a is not met (closure C5).
- **Likely mechanism.** Least squares over all 869 log-ratios weights improbable symbols equally with probable ones, so the displacement fits the log-probabilities of symbols that matter little to KL.
- **Calibration matches.** Training-partition evidence gives the same picture (fidelity −0.15 and −0.08), so the shortfall is not specific to held-out evidence.
- **Residual intact.** Fraction explained 0.86 and fidelity −0.04 and +0.10.

**Attention to depth.** Spearman correlation between the explorer's supported depth and each head's attention mass more than two positions back. Intervals are Bonferroni-corrected for 8 heads.

| Seed | Positive | Negative |
| --- | --- | --- |
| 0 | Layer-1 head 0.1: ρ = 0.25 [0.15, 0.33] | Head 0.2: −0.22; head 0.3: −0.13 |
| 1 | Head 0.1: 0.09 [0.02, 0.16]; head 0.2: 0.10 [0.02, 0.18] | Head 0.0: −0.14; head 0.3: −0.20 |

P5b is met as registered. But some heads correlate significantly in the opposite direction, so this is a mixed correspondence, not evidence that the model attends further back where conserved evidence supports longer context.

## What Part I establishes, for the four propositions

1. **Geometric organisation: yes, modestly.** The inherited model's symbol geometry is organised by semantic and syntactic class beyond strong nulls, and reproducibly across seeds. Additive reconstruction is weak in absolute terms (about 12% of held-out variance), and this is the geometry of a model that leans on its word residual.
2. **Causal function: used, but not as a decomposition.** The class-derived subspaces matter more than random directions of equal energy, but neither selectively carries its own class. No double dissociation.
3. **Compositional advantage: not shown.** Wider-context benefit is not mediated by identifiable long-range heads. The registered composition criterion was met only against a baseline that penalises novelty: the model does not use the second history token, and bigram counts beat it.
4. **Reciprocal correspondence: not economical in the existing output coordinates.** The evidential discrepancy lies largely within the output projection's range, but the least-squares displacement does not reproduce the evidence distribution. Attention-to-depth correspondence is weak and of mixed sign.

**Bearing on Part II.** Part I characterises a model trained with a word residual, ablated at inference. It cannot say whether a genuinely word-blind model (arm A) would acquire more selective geometry. That remains the clean question Part II was designed to answer. But Part I gives no positive signal that such geometry would confer compositional or correspondence advantages at this scale. Running Part II, in full, in part (for example A against B only), or not at all, is for joint decision.
