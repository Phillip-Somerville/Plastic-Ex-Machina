# Arm A: word-blind symbolic generator. Results

Trained and scored once on 30 Dec 2026, under the frozen registration `82dcd23` (pushed, checksums verified). Nothing was amended after scoring. Raw outputs are in `experiments/armA/results/`.

These results do not authorise adopting Arm A into the operational machine; that awaits joint review.

## Integrity

- **Conservation.** Passed at all four registered checkpoints: before and after training, before and after scoring. Nothing was written to any estate, thread, iterator path or frozen checkpoint.
- **Batches.** The full-run batch digests logged by both seeds equal the regenerated SPR digests (seed 0: `ce361c58…`; seed 1: `7092cf7c…`). Each Arm A seed therefore saw exactly the batches its SPR counterpart saw. Initialisation of shared tensors and dropout draws were matched by construction and verified at the gates.
- **Checkpoints.** Sealed read-only with SHA-256 recorded in `SEAL.json`: seed 0 `a691f232…`, seed 1 `7db76b92…`. The smoke model stayed in quarantine.
- **Word-blindness.** This holds relative to the symbolic interface: Arm A sees only the type-symbol stream. 24.8% of test targets carry a lexically determined symbol, and that literal information is available to Arm A through the symbol.

## Registered endpoints

All 157,321 test positions, total word bits, passage-clustered 95% intervals. Seed s of Arm A is compared with seed s of the frozen SPR model.

| Endpoint | Criterion | Seed 0 (primary) | Seed 1 (replication) | Outcome |
|---|---|---|---|---|
| **P1**, competence beyond conserved symbol counts: sym(A) − sym(N4) | ≤ −0.10, interval excludes 0 | **−0.765** [−0.805, −0.724] | −0.779 [−0.819, −0.738] | **Met** |
| **P2**, full system against inherited: C3(A) − C3(SPR) | upper bound ≤ +0.10 | **−0.086** [−0.096, −0.075] | −0.091 [−0.100, −0.081] | **Met** |
| **P3a**, acquisition: C2(A) − C1(A) | ≤ −0.02, excludes 0 | **−0.439** [−0.560, −0.331] | −0.439 [−0.560, −0.331] | **Met** |
| **P3b**, relevance: C2(A) − C2s(A) | ≤ −0.02, excludes 0 | **−0.378** [−0.497, −0.270] | −0.378 [−0.498, −0.270] | **Met** |
| P3b robustness: volume-matched cursors (139,262) | supports direction and magnitude | −0.396 [−0.529, −0.277] | −0.396 [−0.530, −0.277] | **Supports** |
| **P3c**, lift: C3(A) − C2(A) | ≤ −0.02, excludes 0 | **−0.066** [−0.095, −0.042] | −0.063 [−0.091, −0.038] | **Met** |
| **P4**, neural contribution: C3(A) − C4b | ≤ −0.10, excludes 0 | **−1.016** [−1.058, −0.972] | −1.024 [−1.067, −0.980] | **Met** |

Seed 1 replicates every outcome.

**Under the decision hierarchy,** P1, P2, P3 (a, b and c) and P4 are all met with replication. In this configuration, a word-blind generator combined with conserved acquisition and lift is at least an equal alternative to symbol-plus-residual.

**P2 was registered as non-inferiority.** Its whole interval in fact lies below zero: the word-blind system has lower word bits than the inherited one, by 0.086 and 0.091 bits per token. That is a descriptive observation; superiority was not a registered endpoint.

## Decomposition (seed 0; seed 1 within 0.02)

| Condition | Arm A: symbol / literal / total | SPR: symbol / literal / total |
|---|---|---|
| C1, extraction | 4.945 / 5.598 / 10.543 | 4.999 / 5.596 / 10.596 |
| C2, + relevant acquisition | 4.945 / 5.159 / 10.104 | 4.999 / 5.157 / 10.156 |
| C2s, + unrelated acquisition | 4.945 / 5.537 / 10.482 | 4.999 / 5.535 / 10.535 |
| C3, + lift | **4.879** / 5.159 / **10.038** | 4.965 / 5.158 / 10.123 |
| C4b, explorer only + acquisition | 5.435 / 5.618 / 11.053 (no generator) | |
| N4, symbol 4-gram | 5.710 symbol bits | |

- **The whole difference is in symbol prediction.** Literal resolution given the symbol is effectively unchanged, because the conserved resolver is shared.
- **Arm A predicts symbols better than SPR** before any lift: by −0.054 [−0.081, −0.028] (seed 0) and −0.069 [−0.095, −0.043] (seed 1).
- **The lift helps Arm A more.** E3(A) − E3(SPR) is −0.033 [−0.050, −0.015] and −0.025 [−0.042, −0.008].

## Secondary analyses (seed 0; seed 1 in brackets where it differs materially)

**In-vocabulary tokens** (152,202), free of spelling effects:

| In-vocabulary | Seed 0 |
|---|---|
| C3(A) − C3(SPR) | −0.088 [−0.099, −0.077] |
| Acquisition | −0.120 |
| Relevance | −0.116 |
| Lift | −0.089 |
| P4 | −0.934 |
| sym(A) − sym(SPR) | −0.056 |

**By target class:**

| Statistic | Lexically determined (38,961) | Ambiguous (118,360) |
|---|---|---|
| sym(A) − sym(SPR) | −0.148 [−0.206, −0.088] | −0.023 [−0.045, −0.001] (seed 1: −0.045) |
| C3(A) − C3(SPR) | −0.129 | −0.072 |
| E3(A) − E3(SPR) | +0.019 [−0.018, +0.056] | −0.050 [−0.065, −0.036] |
| Acquisition | −0.009 | −0.581 |
| Relevance | −0.007 [−0.016, +0.001] | −0.501 |
| Lift | −0.051 | −0.071 |

- **Arm A's advantage is larger on lexically determined targets.** But it is present, and replicated, on ambiguous targets too.
- **Acquisition and relevance act almost entirely on ambiguous targets**, as expected: a determined symbol leaves little literal uncertainty to resolve.
- **The extra lift benefit for Arm A is confined to ambiguous targets.**

**By history composition** (quintiles of the share of lexically determined symbols in the visible input; bin edges 0.17, 0.21, 0.26, 0.33):

| Quintile | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| sym(A) − sym(SPR) | −0.038 | −0.033 | −0.025 | −0.064 | −0.110 |
| C3(A) − C3(SPR) | −0.092 | −0.078 | −0.071 | −0.087 | −0.102 |
| E3(A) − E3(SPR) | −0.056 | −0.046 | −0.047 | −0.024 | +0.006 |

Seed 1 shows the same pattern.

- **Arm A's symbol advantage grows** when more of the history is lexically determined.
- **The extra benefit it draws from the lift shrinks** in the same direction, and vanishes in the top quintile.
- **The full-system advantage is roughly constant** across quintiles.

Where the history carries more lexical information through the symbols themselves, conserved evidence adds less beyond it.

**After novel words** (14,402 targets within two tokens of a novel word):
- **Arm A's largest advantage is here.** sym(A) − sym(SPR) = −0.536 [−0.599, −0.480], and C3(A) − C3(SPR) = −0.234.
- **The lift helps Arm A much less here** than it helps SPR: E3(A) − E3(SPR) = +0.299. Lift is null for Arm A here (+0.002 [−0.039, +0.039]) while it substantially helps SPR, which falls back to the symbol alone for a novel word.

## Computational cost

| | Arm A (each seed) | SPR (inherited) |
|---|---|---|
| **Matched** | | |
| Forward FLOPs per token | 1,041,664 | 1,041,664 |
| Training tokens | 6,144,000 (3,000 × 32 × 64), identical batches | same |
| **Unmatched** | | |
| Parameters | 628,325 | 6,185,957 (word residual 5,557,632) |
| AdamW: parameters updated per step | 0.63 million | 6.19 million (dense embedding gradient) |
| Optimiser state (fp32) | 5.0 MB | 49.5 MB |
| Training FLOPs, as logged (forward and backward, plus 14 × params per step for the optimiser) | 1.923 × 10¹³ | 1.946 × 10¹³ |
| Optimiser seconds | 12.4 | not logged |
| Peak memory | 886 MB and 892 MB resident (mostly the data stream and evaluation) | not logged |
| Wall time | 335 s and 326 s | 534 s and 253 s |

The wall times come from different runs on a shared machine and are not comparable.

## Reading

1. **A word-blind symbolic generator can be educated.** At a matched budget it learns symbolic competence well beyond conserved symbol counts (−0.77 bits per token against N4).
2. **With the sealed acquisition and lift, it matches the inherited architecture and here does better.** It beats the symbol-plus-residual system by about 0.09 bits per token overall. Acquisition, relevance and lift are all retained, and the lift contributes more to it than to SPR.
3. **The word residual did not earn its 5.56 million parameters at this budget.** Removing it improved symbol prediction, most of all after novel words, where the residual is absent at the input. It improved symbol prediction on known words too.

   A plausible account, not tested here: with 6.1 million training tokens, the residual table fits training-specific word detail that generalises worse than the symbol stream. It also leaves the model in a regime it rarely trains on (residual zero) whenever an unknown word appears. Whether a larger budget would change this is not tested and needs a fresh registration.
4. **The loop now runs without lexical weights.** Literal identity enters only through conserved evidence: extraction, acquisition at historical cursors, and the lift. It does not enter through learned word parameters. This bears directly on the aim of a machine that reasons with what it remembers rather than storing it in weights. It does not by itself show reasoning.

**Limits.**
- One corpus, one body size, one training budget, two seeds.
- Word-blindness is relative to the symbolic interface, which carries literal identity for about a quarter of tokens.
- Acquisition is by admission of conserved threads, not live ingestion.
- No teaching, reinterpretation or neural education from accrued personal experience was tested.
- No tensor geometry of Arm A.
- No claim of general reasoning.
- Superiority over SPR is descriptive, not a registered endpoint.
