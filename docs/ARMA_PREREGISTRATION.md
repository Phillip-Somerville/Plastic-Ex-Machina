# Arm A: education of a word-blind symbolic generator. Pre-registration (draft for joint review)

Draft of 30 Dec 2026. **Not frozen. No training, smoke training or scoring has taken place.** The design follows the December 30 architectural decision.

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

**Matching.** Arm A is matched to the frozen SPR model in body, data, batch sequence, steps, optimiser and compute. It differs only by having no lexical parameters. The frozen SPR checkpoints are therefore the matched comparison, and no new lexical model is trained.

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

The margins in P1, P2 and P4 are proposals for joint review. They become binding only at freeze.

## 6. Secondary and descriptive analyses

These are reported in full, but no verdict depends on them.

1. **Cost of blindness at the symbol level.** sym(A) − sym(SPR) and C1(A) − C1(SPR), the gap before lift. This is compared with the Part I residual-zeroed ablation (+0.43) and with the lifted residual-zeroed C3 (10.206).
2. **Lift substitution.** E3(A) − E3(SPR): whether the lift helps the word-blind generator more, as the diagnostic suggested. Reported with its interval, with no direction registered as a verdict.
3. **Stratification.** Every endpoint is also reported by target class: lexically determined (single word, or one word at 90% or more) versus ambiguous. Every endpoint is also reported on in-vocabulary positions, free of spelling effects.
4. **After novel words.** Symbol bits within two tokens after a novel word, A versus SPR.
5. **Cost accounting.** Parameters, training FLOPs and time, and the validation curves for both arms.

## 7. Decision hierarchy

1. **P1 not met.** There is no evidence that a word-blind generator learns symbolic competence beyond conserved symbol counts. Stop. Nothing further is inferred about architecture.
2. **P1 met, P2 not met.** Word-blind competence is educated, but the lexical residual carries predictive value that acquisition and lift do not supply in this configuration. The size of the gap is reported, and the inherited architecture stays the reference.
3. **P1, P2, P3 (a, b and c) and P4 all met, with seed 1 replicating.** This configuration supports a word-blind generator, combined with conserved acquisition and lift, as an equal alternative to symbol-plus-residual. Adopting it in the operational machine would be a separate joint decision, not part of this registration.
4. **Any other combination** is reported as found, endpoint by endpoint.

## 8. Gates before scoring

Each gate must pass before any test score is computed. All gates use validation data or sealed figures.

1. **Code identity.** The diff between `train_armA.py` and `seq_train.py` is limited to the `sym` head and the removal of test evaluation. The diff is published at freeze.
2. **Forward equivalence.** Loading the frozen SPR checkpoint into the new script's `spr` head reproduces the inherited validation figure exactly (4.969178 symbol bits for seed 0, and seed 1 correspondingly).
3. **Batch identity.** The digest of all 3,000 batch starts for seeds 0 and 1, regenerated from the seed, is logged by arm A's run and must equal the regenerated SPR digest.
4. **Word-blindness test.** On validation windows, swapping each word for another word of the same type symbol leaves arm A's logits bit-identical, and the model holds no tensor indexed by word.
5. **Harness equality.** With SPR as the generator, the scoring pipeline reproduces the sealed C1–C3 and C4a/C4b test figures exactly. This is a recomputation of sealed values, not new scoring.
6. **N4 check.** The N4 baseline normalises exactly on validation windows. Scores are suppressed.

**Smoke training.** With approval, arm A runs three steps into a scratch folder to test the code. That model is then set aside unused (moved to a quarantine folder; nothing is deleted), and the run is disclosed.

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

## 11. Run order after approval

1. Freeze: write the code, run the gates, and checksum the registration, code and gates.
2. Push.
3. Conservation check.
4. Train seeds 0 and 1.
5. Conservation check.
6. Score once.
7. Conservation check.
8. Report every endpoint, whatever its outcome.
