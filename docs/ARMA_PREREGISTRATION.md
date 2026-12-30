# Arm A: education of a word-blind symbolic generator. Pre-registration

Frozen 30 Dec 2026 after joint design review. The architecture and all margins are endorsed, and the five review requirements are incorporated. **No Arm A model has been trained beyond the authorised three-step smoke run, which is quarantined. No Arm A test score has been computed.** Training awaits final authorisation.

This is an architectural investigation in its own right. It is not a continuation or rescue of the tensor-geometry experiment, whose Part II stays deferred and is not affected.

## 1. Question

Can symbolic competence be educated without access to literal identity? And does a system built that way keep the demonstrated advantages of adaptive acquisition and reciprocal lift, so that it does as well as the inherited symbol-plus-residual architecture?

No claim about general reasoning will be made from any outcome.

## 2. What is held fixed

- **The frozen education estate** (`education-gen1`), its threads, postings and type symbols.
- **The data stream** (`data.npz`, sha 37cf0b76) and its train, validation and test folds.
- **The inherited frozen checkpoints** (`spr_type_s0/s1`, `control_type_s0/s1`). They are read only from the chmod 444 copies.
- **The sealed extractive harness** (`extract.py` at the amended checksum), without change to:
  - the ladder, the discount D = 0.75 and the Witten–Bell base;
  - the spelling model;
  - acquisition by admission of conserved threads at historical cursors;
  - the unrelated control pool;
  - the lift p(z) ∝ p_M^0.5 p_E^0.5.
- **The sealed results.** The extractive verdicts and every earlier verdict stand. E1 stays negative, and nothing in the resolver is re-tuned.

## 3. The generator

**Arm A** is trained by `experiments/armA/train_armA.py`. This is the inherited `estate/seq_train.py` (sha 52ee646f) with one added head, `sym`, which is the SPR head with the word-residual table removed:

| | SPR (inherited, frozen) | Arm A |
|---|---|---|
| Input | E_sym[z] + E_res[w], residual zero for ⟨unk⟩ | E_sym[z] only; no word table exists |
| Output | P(symbol \| h) | P(symbol \| h), identical head |
| Body | 2 layers, d 128, 4 heads, T 64, dropout 0.1 | identical |
| Optimiser and schedule | AdamW 2e-3 (0.9, 0.98), wd 0.01, warm-up 100, cosine to 0.1, clip 1.0 | identical |
| Steps | 3,000 of 32 × 64 tokens | identical |
| Batches | set by `np.random.seed(seed)` | identical, verified by digest |
| Parameters | 6,185,957 (residual 5,557,632) | about 0.63 million (reported exactly) |
| Forward FLOPs per token | 1.04 million | identical (the residual is a lookup) |

**Seeds.** Seed 0 is primary and seed 1 is the replication.

**Matching.** The frozen SPR checkpoints are the matched comparison, and no inherited model is retrained. What is matched, and how far it was verified:

| Element | Matched? | Evidence |
|---|---|---|
| Batch sequence | Yes | The seed alone sets the batches: one `randint` per step, and nothing else in the script draws from numpy. The 3,000-step digests for seeds 0 and 1 are regenerated now, and each Arm A run's logged digest must equal them (checked after training). The 3-step smoke digest already equals the regenerated prefix. |
| Initialisation of shared tensors | Yes, bit-identical | Arm A draws a phantom word table at the same point in construction and initialisation, then discards it. In the new script, all 30 shared tensors (symbol table, positions, both blocks, final norm, output head) and the RNG state after initialisation are bit-identical to the SPR head's, for both seeds. |
| Dropout sequence | Same draws | After one training-mode forward pass on the first batch, the torch RNG state is identical for both heads and both seeds. Draws per step are set by tensor shapes, which are the same. The masks are applied to different activations, because the inputs differ from step 1. |
| Link to the inherited run | By code identity | The inherited run logged no RNG state, so its actual trajectory can't be observed without retraining, which is not done. The new script's SPR path is code-identical to `seq_train.py` (see the published diff) and reproduces the inherited checkpoints' validation figures exactly. |
| Forward computation per token | Yes | 1.04 million FLOPs. The residual is a lookup. |
| Training exposure | Yes | Same tokens, batches, steps, schedule and clipping. |
| Total training cost | No (reported) | AdamW updates every parameter densely each step: 6.19 million (SPR) against 0.63 million (Arm A). Optimiser state is 2 × parameters (49.5 MB against 5.0 MB in fp32), and gradient memory scales the same way. Reported: optimiser seconds and peak memory measured for Arm A; inherited wall time from its logs; the SPR optimiser cost estimated analytically, since it was not logged. |

Arm A therefore differs from the inherited SPR model in its lexical parameters, their gradients and optimiser state, and whatever follows from them in training.

**Isolation.**
- Models are written only to `/home/claude/armA/models`.
- The training run reports validation only (the inherited periodic 600-window check and the final validation figure). Test evaluation is removed from the training script and happens only at scoring.
- There is no early stopping: the 3,000-step model is the model.

**What word-blind means here.** Arm A's inputs and parameters are a function of the type-symbol stream alone.

The type symbols are a frozen function of the word, and some carry literal identity: about 21% of training tokens fall in single-word classes, and about 24% in classes where one word makes up at least 90% of uses. Arm A is blind to everything the symbol interface does not carry, not to every lexical fact. Results are stratified by this property (see 6.3).

## 4. Conditions scored

Total word bits on all 157,321 test positions, under the sealed evaluation protocol:

| Condition | Generator | Evidence |
|---|---|---|
| C1(A) | Arm A | extraction, training evidence |
| C2(A) | Arm A | + relevant acquisition |
| C2s(A) | Arm A | + unrelated acquisition (sealed pool) |
| C3(A) | Arm A | + relevant acquisition + lift |
| C1–C3(SPR) | frozen SPR | sealed values, recomputed with an exact-equality gate |
| C4a, C4b | none | sealed explorer-only values, recomputed with an exact-equality gate |
| N4 | none | symbol-only conserved 4-gram: interpolated absolute discounting, D = 0.75, training counts of type symbols, three previous symbols. Fixed now, never tuned. |

Each condition is decomposed into symbol bits and literal-given-symbol bits.

## 5. Registered endpoints

Seed 0 is primary and seed 1 must replicate the outcome. Intervals are passage-clustered bootstrap 95% intervals, as in the extractive experiment.

| | Question | Statistic | Criterion |
|---|---|---|---|
| **P1** | Competence beyond conserved symbol counts | sym(A) − sym(N4) | ≤ −0.10 bits |
| **P2** | Full-system non-inferiority to the inherited architecture | C3(A) − C3(SPR) | upper bound ≤ +0.10 bits |
| **P3a** | Acquisition retained | C2(A) − C1(A) | ≤ −0.02 |
| **P3b** | Relevance retained | C2(A) − C2s(A) | ≤ −0.02; the 95%-volume-matched robustness subset must support direction and magnitude |
| **P3c** | Lift retained | C3(A) − C2(A) | ≤ −0.02 |
| **P4** | Neural contribution beyond adaptive counts | C3(A) − C4b | ≤ −0.10 |

The margins are endorsed and binding.

- **Superiority endpoints** (P1, P3a, P3b, P3c and P4) are met only if the point estimate reaches the registered magnitude and the 95% interval excludes zero in the favourable direction.
- **P2 is a non-inferiority endpoint.** It is met if the upper bound of the 95% interval is at most +0.10 bits.
- **Seeds.** Seed 0 is primary. Seed 1 is the required replication: an endpoint counts as met only if it is met in both. Seed s of Arm A is compared with seed s of SPR, which shares its batches.

## 6. Secondary and descriptive analyses

These are reported in full, but no verdict depends on them.

1. **Cost of blindness at the symbol level.** sym(A) − sym(SPR) and C1(A) − C1(SPR), the gap before lift. This is compared with the Part I residual-zeroed ablation (+0.43) and with the lifted residual-zeroed C3 (10.206).
2. **Lift substitution.** E3(A) − E3(SPR): whether the lift helps the word-blind generator more, as the diagnostic suggested. Reported with its interval, with no direction registered as a verdict.
3. **Target-class stratification.** Every endpoint is also reported by target class: lexically determined (single word, or one word at 90% or more of training tokens) versus ambiguous. Every endpoint is also reported on in-vocabulary positions, free of spelling effects.
4. **History composition.** Over the generator's visible input history, take the proportion of positions whose symbol is lexically determined, and split targets into quintiles of that proportion. Per quintile, report sym(A) − sym(SPR), C3(A) − C3(SPR) and E3(A) − E3(SPR).
5. **After novel words.** Every endpoint and comparison on targets within two tokens after a novel word.
6. **Cost accounting**, matched and unmatched separately (section 3): parameters; forward FLOPs per token; training tokens and steps; optimiser parameters, state and seconds; peak memory; wall time; and the validation curves for both arms.

## 7. Decision hierarchy

Every endpoint and every secondary analysis is computed and reported, whatever the outcome of P1 or any other endpoint. The hierarchy governs interpretation only, never what is reported.

1. **P1 not met.** There is no evidence that a word-blind generator learns symbolic competence beyond conserved symbol counts. No architectural conclusion favouring Arm A is drawn. The other endpoints are still reported in full as findings, for example whether acquisition and lift together make up for a weak generator.
2. **P1 met, P2 not met.** Word-blind competence is educated, but the lexical residual carries predictive value that acquisition and lift do not supply in this configuration. The size of the gap is reported, and the inherited architecture stays the reference.
3. **P1, P2, P3 (a, b and c) and P4 all met, with seed 1 replicating.** This configuration supports a word-blind generator, combined with conserved acquisition and lift, as an equal alternative to symbol-plus-residual. Adopting it in the operational machine would be a separate joint decision, not part of this registration.
4. **Any other combination** is reported as found, endpoint by endpoint.

## 8. Gates (all passed before freeze)

Evidence is in `experiments/armA/gates_results/`. Gates used validation data, sealed figures or seeds only.

1. **Code identity: passed.** `train_armA.diff` shows the only changes: the `sym` head, the phantom initialisation draw, removal of test evaluation, logging (batch digest, RNG digests, optimiser time, peak memory), and three engineering modes that never train (`--init-only`, `--eval-checkpoint`, `--rng-probe`).
2. **Forward equivalence: passed, exactly.** The frozen SPR checkpoints evaluated by the new script reproduce the inherited validation figures exactly: 4.969178 (seed 0) and 4.987451 (seed 1) symbol bits, and every other figure.
3. **Batch, initialisation and dropout identity: passed** (section 3). The full-run digest is checked again after training.
4. **Word-blindness: passed.**
   - Arm A holds no word-indexed tensor.
   - Replacing 65% of the words in 200 validation windows with other words of the same symbol leaves Arm A's logits bit-identical (maximum difference 0.0).
   - Positive control: the same substitution moves SPR's logits by up to 12.1.
   - The gate used the quarantined smoke model, read-only.
5. **Harness equality: passed, exactly.** With SPR as the generator, the new harness reproduces every sealed per-target test array: C1, C2, C2s, C3, C4a, C4b, the symbol components, symbol bits, volume ratios and passage assignment, with maximum difference 0.0 for both seeds. This recomputes sealed values; no new score is computed.
6. **N4 normalisation: passed.** Maximum |Σp − 1| is 4.4 × 10⁻¹⁶ on 5,000 validation targets. Scores were suppressed.
7. **Dry run: passed.** The full scoring path ran on 3,000 validation targets with the quarantined smoke model. Values were suppressed and are not reported.

**Smoke run.** Three steps of Arm A seed 0 were run, as authorised, into `/home/claude/armA/quarantine/smoke`. The folder is read-only, excluded from all training, and never used as an initialisation; it was used only in gates 4 and 7.

**Engineering conservation check: ok.**

## 9. Conservation

The conservation check (`scripts/conservation_check.py`) runs:
- before training;
- after training;
- before scoring;
- after scoring.

Any discrepancy is an immediate stop.

Nothing from arm A enters:
- the estate;
- the threads;
- the iterator paths;
- reinterpretation;
- any frozen checkpoint.

## 10. What this does not test

- **Training the symbolic faculty on accrued literal experience.** Arm A is educated only on the training fold, and acquisition stays inference-time.
- **Live ingestion**, which is still to be validated.
- **Teaching or reinterpretation.**
- **The tensor geometry of arm A**, which belongs to the independent geometry investigation.
- **Generality.** The test is one corpus, one body size, one training budget and two seeds. In particular, nothing about whether arm A would gain from more capacity or more steps is tested here. Any such question needs a fresh registration.

## 11. Run order after final training authorisation

`experiments/armA/run_armA.sh` runs each stage between conservation checks. It stops at any discrepancy, and it refuses to run a stage twice.

1. Push the frozen registration and verify `PREREGISTRATION.sha256`.
2. `run_armA.sh train`: conservation check, train seeds 0 and 1 (3,000 steps, validation-only logging, models made read-only), conservation check.
3. Verify both logged batch digests against the regenerated ones.
4. `run_armA.sh score`: conservation check, score once, conservation check.
5. Report every endpoint and secondary analysis, whatever the outcome.

## 12. Standing restrictions

- No resolver refinement, added capacity, smoothing adjustment or mixing-weight optimisation is made, before or after scoring.
- Symbolic education (the training fold) stays distinct from inference-time acquisition (conserved threads at historical cursors).
- Arm A does not test neural education from accrued personal experience, teaching or tensor geometry.
