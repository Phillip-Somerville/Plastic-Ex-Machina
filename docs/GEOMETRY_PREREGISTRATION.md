# VSSM tensor geometry and reciprocal interrogation: pre-registration

Registered 30 Dec 2026, before any registered endpoint was scored. The design was reviewed jointly by Phillip and Chas, and every one of Chas's approved methodological amendments is incorporated.

This is a new investigation of representational geometry and computational correspondence. It does not reopen Stage C+, endogenous classification, the iterator mesh or any other closed experiment, and every earlier verdict stands. The fractal optimisation-landscape proposal is outside its scope.

**Governing conjecture.** Does explicit semantic–syntactic decomposition encourage the acquisition of a discernible, causally functional and compositionally advantageous numerical geometry, within which conserved external evidence can be economically represented?

**Governing principle.** Conservation beneath plasticity.

## 0. Conservation (an invariant, not a variable)

- **Baseline.** `scripts/conservation_check.py` recorded the baseline at `geometry/conservation/baseline.json` before any experimental implementation. Everything passed:
  - every file of the frozen education estate `education-gen1` matches its sealed checksums;
  - exact reconstruction: all 53,388 certificates decode, close on the canonical seed and re-encode identically; all 1,230 passages rebuild to their checksums; postings equal a recount;
  - the canonical `verify.py` matches its recorded checksum;
  - byte checksums of every frozen checkpoint (the estate's two and the six Stage A runs).
- **Stop rule.** Every stage runs through `experiments/geometry/run_stage.sh`, which repeats the check against the baseline before and after the stage. Any discrepancy stops all work immediately.
- **Isolation.**
  - Interrogation reads read-only copies of the four Stage A checkpoints (`geometry/models_frozen_copies`, chmod 444) and the Stage A training streams (`data.npz`).
  - Every intervention acts on transient tensors inside a manual forward pass: residual zeroing, subspace projection, head ablation, context banding, and counterfactual displacement.
  - The manual forward pass reproduces the original implementations to within 1.5 × 10⁻⁵ in logits on all four checkpoints.
  - No parameter is changed, and nothing is written to any estate, iterator path or model directory.
  - The exploratory faculty is read-only and its estate checksums are verified by its own tests.
  - Part II models are trained and saved in a separate directory (`geometry/models_matched`).
- **No feedback.** Nothing from the neural experiments enters the conserved iterator substrate, its historical paths, the threads or reinterpretation.

| Material | SHA-256 (first 16) |
| --- | --- |
| `spr_type_s0_n3000` (inherited) | `599b4af8bc4cf172` |
| `spr_type_s1_n3000` | `e9ff1c466ed38995` |
| `control_type_s0_n3000` | `5a73c605b8daff37` |
| `control_type_s1_n3000` (comparative control) | `a0541e9121db860d` |
| `data.npz` (Stage A streams) | `37cf0b76c0984a6c` |
| `data_meta.json` (identical to the model maps) | `789488c326e61308` |

**Alignment.** The training stream is exactly the concatenation of the estate's threads in insertion order: all 1,423,716 in-vocabulary tokens match, and the folds match the passage splits exactly. Passage identities are therefore exact for clustering.

## 1. Models, states and data

**Models and states.**
- **Primary models:** the symbol-plus-residual models, seeds 0 and 1.
- **Primary state:** the word residual zeroed. This is the symbolic pathway, an ablation of a model trained with the residual and not equivalent to a genuinely symbol-only generator (Part II, arm A).
- **Secondary state:** residual intact.
- **Controls** (literal input, symbol- and word-supervised): seeds 0 and 1, reported descriptively.

**Data and scoring.**
- Folds are evaluated as the concatenation of their own passages, as in Stage A, in windows of 64 with stride 32.
- Scored positions are 32 to 63, so each token is scored once with at least 32 tokens of history.
- Test (fold 2) is used for evaluation; validation (fold 1) for calibration and estimation wherever an amendment requires separate partitions.

**Losses**, in bits per token:
- joint symbol bits;
- marginal syntactic bits, −log₂ Σₘ p(m, s);
- marginal semantic bits, −log₂ Σₛ p(m, s);
- conditional semantic-given-syntactic bits (joint minus syntactic).

**Uncertainty.** 95% bootstrap intervals clustered by passage, with 4,000 resamples.

## 2. Stages, predictions and closure

### G0. Residual reliance

**Measure.** Test joint bits with the residual intact and zeroed, for each seed. The marginal syntactic and semantic costs are reported alongside.

**Operational criterion.** A cost of at most 0.25 bits per token (mean).

**Interpretation.** Passing does not establish word-blindness: removing the residual is an ablation, not training without it. Failing labels the G1–G5 results as the geometry of the factorised lexical model. No stage is blocked.

### G1. Geometric organisation (proposition 1)

**Tables tested:**
- the input symbol table S and the output projection C of both seeds;
- descriptively, the controls' frequency-weighted class centroids of their word embeddings, and their C.

**Eligibility.** At least 50 training occurrences (284 symbols). Descriptive sensitivity at 25 (317 symbols) and 100 (249 symbols).

**Out-of-sample additive reconstruction.**
- Model: S(m, s) ≈ μ + A(m) + B(s), with ridge λ = 0.1 on the class components.
- Validation: 10-fold hold-out of joint symbols, assigned so that every held-out symbol's semantic and syntactic classes remain represented in the fitting set. Symbols that cannot be held out under that rule are always fitted, and their number is reported.
- Statistic: R²_oos = 1 − Σ‖y − ŷ‖² / Σ‖y − μ_fit‖².

**Null.** 1,000 permutations. Semantic labels and syntactic labels are each permuted independently within log-frequency deciles of the eligible symbols. This breaks class membership while preserving class sizes and the frequency profile of each class. The whole cross-validated fit is repeated for each permutation.

**Random initialisation.** 20 tables drawn as N(0, 0.02).

**Reproducibility.** Orthogonal Procrustes alignment of the stacked class components across seeds (mean cosine), against 200 row-permuted nulls.

**Subspaces.** Fixed before scoring at 8 dimensions each: the top eight principal directions of the fitted semantic components and of the syntactic components, from S at the 50-occurrence floor. Principal cosines are reported. A direction is *shared* if its cosine exceeds 0.9; otherwise it is independently identifiable.

**Probes.** Descriptive linear probes on standardised states (embedding, after layer 1, after layer 2) for the semantic and syntactic class of the current and of the next token.
- Training set: 20,000 validation tokens. Evaluation set: 10,000 test tokens.
- Selectivity is measured against a control task in which each word type receives a fixed random label drawn from the task's label marginal.

**P1.** For S in both seeds, R²_oos exceeds the null's 95th percentile by at least 0.10 and exceeds every random-initialisation draw.

**Closure C1.** Semantic–syntactic geometry is not discernible in the inherited model.

### G2. Causal implication (proposition 2)

**Primary locus.** The input table S: the subspace is projected out of every symbol vector used (S′ = S − SP), residual zeroed, evaluated on test.

- The subspaces come from the G1 parameter fit, which uses no evaluation data.
- The covariance used for energy matching comes from validation tokens.

**Energy-matched random controls.**
- Removed energy is E(P) = tr(PΣ), where Σ is the uncentred second moment of the input vectors of validation tokens.
- Random 8-dimensional subspaces are drawn as orth(Σ^{p/2}G), with p set by bisection so that the median removed energy equals the targeted subspace's.
- Only draws within ±10% of that energy are accepted: 40 per subspace and seed.
- Targeted and random ablations are compared on the same fixed subsample of 1,500 test windows. Full-test values are reported for the targeted ablations.

**P2. Double dissociation**, in both seeds:
- Removing U_syn raises marginal syntactic bits by at least 0.05, by more than the random controls' 95th percentile, and by at least three times their median. Marginal semantic bits rise by at most one third of that.
- Removing U_sem does the converse.

**Also reported:**
- conditional semantic-given-syntactic bits;
- shared versus independently identifiable directions, including an ablation of U_sem orthogonalised against U_syn;
- the residual-intact state;
- a secondary locus: the residual stream after layer 1. Subspaces there are estimated from validation activations (class means of classes with at least 50 tokens, top 8), with 10 energy-matched random controls, and evaluated on test.

**Closure C2.** Structure that is detectable but not causally used. Computational use would not itself establish advantage.

### G3. Context width (proposition 3, in part)

**Banded attention.**
- Every query attends only to its last k positions, for k ∈ {1, 2, 4, 8, 16, 32}, against full context.
- Positions and positional embeddings stay unchanged. Since scored positions are 32 to 63 in every condition, the learned positional embeddings are controlled: only the visible history changes.

**Gain.** Bits at k = 2 minus bits at full context.

**Head selection.** On calibration (validation, 500 windows): the two heads with the greatest attention mass on keys more than 8 positions back.

**Intervention.** On held-out test data (the 1,500-window subsample), zero the selected heads' outputs at both k = 2 and full context. The fraction of gain removed is F = 1 − (b_abl(2) − b_abl(full)) / (b(2) − b(full)).

**Comparison set.** All 27 other head pairs.

**"Most of the gain", operationalised.** F ≥ 0.5, and F at least twice the median over the other pairs.

**P3.** That criterion holds in both seeds (residual zeroed).

**Descriptive.** Attention distance and entropy per head, effective rank (participation ratio) of the final hidden state against k, the residual-intact state, and the token-wise Spearman correlation between the model's gain from k = 2 to 3 and the symbol-count gain from bigram to trigram under the same Kneser–Ney model as G4.

**Closure C3.** No head-specific mediation of the wider-context benefit.

### G4. Compositional generalisation (proposition 3)

**Targets.** Test tokens whose symbol triple (z₋₂, z₋₁, z) never occurs in training, while both bigrams (z₋₂, z₋₁) and (z₋₁, z) do (novel compositions).

**Matched seen triples.** Each novel token is paired, without replacement, with a seen-triple token in the same two-dimensional bin of ⌊log₂⌋ bigram counts. Unpaired novel tokens are reported.

**Model.** History restricted to two tokens (band 2) and the residual zeroed.

**Baseline.** Interpolated Kneser–Ney over training symbols: trigram, then bigram, then continuation unigram, with discount 0.75.

**Advantage.** KN bits minus model bits, with passage-clustered intervals.

**P4.** In both seeds:
- the mean advantage on novel compositions is at least 0.10 bits, with the lower bound above 0;
- it is at least as large as the advantage on matched seen triples.

**Causal step.** Only if P2 is met: the novel advantage is reported under U_syn and U_sem ablation.

**Scope.** A positive result establishes a bounded compositional generalisation, not general symbolic reasoning.

**Closure C4.** Interpolation and frequency suffice.

### G5. Reciprocal interrogation and counterfactual displacement (proposition 4)

**Observational correspondence only.** No displacement is applied to the generator, and there is no adaptive weighting, modulation, feedback or parameter update.

**Cursors.**
- 2,000 seeded test positions with at least 64 tokens of fold history, where the target and its four predecessors lie in one paragraph of one passage.
- Halves A and B are taken alternately.
- p_M comes from the 64 preceding fold tokens, with the residual zeroed (primary) or intact (secondary).

**Evidence.**
- Calibration evidence uses the training split; substantive evidence uses the validation split.
- Both are disjoint from the cursor passages, and the education estate is frozen, so the as-of state is the current state.
- Explicit partitions are recorded, and no occurrence symbol is used.
- Query: the read-only explorer runs `T:z₋₄ T:z₋₃ T:z₋₂ T:z₋₁ ?` with variable depth, and takes the deepest level with support of at least 10.
- Counts: the open-slot symbols from the supporting windows.

**Smoothing.** p_E = (counts + α p_bg) / (n + α), with α = 1, where p_bg is the evidence partition's in-paragraph symbol distribution with add-0.5.

**Displacement.** With N = 869, J = I − (1/N)11ᵀ, h the final-norm output entering C, and C the output projection:
- q = J(log p_E − log p_M);
- Δh = (JC)⁺q;
- r = q − JCΔh.

**Reported quantities:**
- the representable displacement ‖Δh‖ and the irreducible residual ‖r‖;
- the fraction of centred logit discrepancy explained, 1 − ‖r‖²/‖q‖²;
- distributional reconstruction fidelity, 1 − KL(p_E ‖ p′)/KL(p_E ‖ p_M), where p′ = softmax(C(h + Δh) + b);
- the displacement's effective rank;
- the stability of the top-16 bases between halves A and B, and between calibration and substantive evidence (principal cosines).

**Captured divergence.** D(Δ) = KL(p_E ‖ p_M) − KL(p_E ‖ softmax(C(h + Δ) + b)).
- The basis is estimated from the Δh of half A by singular value decomposition.
- On half B: captured(r) = Σ_B D(P_r Δh) / Σ_B D(Δh).
- r\* = min{r : captured(r) ≥ 0.80}.

**P5a.** For substantive evidence, in both seeds, r\* ≤ 16 and mean fidelity on B ≥ 0.50, the minimum acceptable reconstruction fidelity.

**Attention to depth.** Per head, the attention mass at the cursor on keys more than two positions back. This is a fixed window, which controls for the mechanical growth of cumulative mass with included positions. Report its Spearman correlation with the explorer's supported depth across half-B cursors, with Bonferroni-corrected (8 heads) passage-clustered intervals.

**P5b.** In both seeds, at least one head shows ρ > 0 with the interval excluding 0.

**Calibration.** Training-partition correspondence is reported as calibration only.

**Closure C5.** No economical correspondence in the existing coordinates.

### Dependencies

- G0 never blocks a stage; it qualifies interpretation.
- G1, G2, G3 and G5 are run and judged independently.
- G2 uses the G1-fitted subspaces whatever G1's outcome.
- G4's causal step depends on P2.
- Failure at one stage does not invalidate the others.
- Part II runs only after Part I is complete.

## 3. Part II: matched training programme (registered now, run after Part I)

**Arms.** Three isolated experimental arms, two seeds each (0, 1), trained with `experiments/geometry/train_matched.py`:

| Arm | Input | Output | Parameters (total / input embedding / body / output head) |
| --- | --- | --- | --- |
| A, symbolic generator | Symbols only | Symbols | 0.63M / 111k / 397k / 112k |
| B, lexical, symbol-supervised | Literal words | Symbols | 6.07M / 5.56M / 397k / 112k |
| C, purely lexical | Literal words | Literal words (tied), no symbol supervision | 6.01M / 5.56M / 397k / 5.60M (tied to input) |

**Matching.** Identical body, data, steps (3,000 of 32 × 64 tokens), optimiser and schedule. The seed fixes both the initialisation and the training-window sample, so arms with the same seed see identical batches. Matched bodies do not match total capacity: parameters, embedding and head sizes, training time and FLOPs are reported per arm.

**Arm C's symbolic probabilities** at evaluation: P(z) = Σ over in-vocabulary words of class z of P(w), plus P(⟨unk⟩) · u(z), where u is the add-0.5 symbol distribution of novel-word tokens in validation. No symbol enters its training.

**Measures per arm:**
- test symbol bits;
- G1 out-of-sample additivity of the input-side symbol geometry (A: S; B, C: training class centroids of E) and of C where it exists;
- G2 dissociation at the layer-1 residual stream (all arms) and at the input table (A);
- G3 fraction of gain removed;
- G4 novel-composition advantage (history of two tokens);
- G5 for A and B (C has no linear symbol output projection).

**Comparisons.** A against B (symbolic input under common symbolic supervision), B against C (symbolic supervision under lexical input), A against C (the two regimes overall).

**Decision rule.** A difference is *consistent* only if both seeds of one arm exceed both seeds of the other by at least: 0.05 symbol bits; 0.10 in R²_oos; 0.20 in G3's F; 0.05 bits of G4 advantage; 0.10 in G5 fidelity and 8 in r\*. A dissociation counts only if present in both seeds of one arm and absent in both of the other. Anything else is *not distinguished*. Two seeds support preliminary conclusions only.

**Code freeze.** Part II's analysis code (the arm-aware forward pass and these measures) is frozen and checksummed in a short addendum before any Part II model is trained. That addendum changes no design element above.

## 4. Disclosures before scoring

1. **A sanity evaluation was seen.** Of the inherited model with the residual intact: 5.028 bits on 200 test windows, against the published Stage A figure of 5.000. This was a check of the manual forward pass and is not a registered endpoint.
2. **Two G1 statistics were displayed by mistake.** During an engineering check, G1 ran on the trained tables and displayed:
   - one descriptive statistic: the controls' seed-1 output projection, excess of about 0.49 over a 5-permutation null;
   - the leading principal cosines of the inherited model's semantic and syntactic subspaces (0.78, 0.74, 0.54, 0.50).
   
   No P1 statistic (the S tables) was displayed. P1's threshold had already been proposed in the joint review. Check mode now uses random tables only.
3. **Smoke training.** Each Part II arm was run for three steps into a scratch folder to test the code, then discarded. No Part II model has been trained.
4. **Other engineering checks** ran on validation data, or on random tables, with scores suppressed:
   - removed energy computed exactly as tr(PΣ);
   - random draws accepted at the requested tolerance;
   - seen and novel triples matched;
   - evidence distributions sum to one and are strictly positive;
   - the residual r is orthogonal to the range of JC (to about 10⁻¹¹).

## 5. Frozen files

The checksums are in `experiments/geometry/PREREGISTRATION.sha256`:

- this document;
- `experiments/geometry/{gcommon.py, stages.py, g5.py, train_matched.py, run_stage.sh}`;
- `scripts/conservation_check.py`;
- `estate/explore.py`, unchanged since its acceptance.

**Run order.** G0 to G5, each through `run_stage.sh`, each once; then the Part II addendum, training and analysis. Every stage is reported whatever its outcome.
