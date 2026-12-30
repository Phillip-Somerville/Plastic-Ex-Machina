# Extractive resolution, acquisition and symbolic lift: pre-registration (frozen)

Frozen 30 Dec 2026, before any registered endpoint was scored. The design was endorsed jointly by Phillip and Chas, including their final clarifications. The code is checksummed in `experiments/extractive/PREREGISTRATION.sha256`, and every engineering gate passed (section 8).

**Fixed by joint decision:**
- No training.
- Nothing written to any operational estate, checkpoint or iterator path.
- All earlier verdicts stand.
- Teaching and reinterpretation are excluded: they remain a separate faculty whose predictive contribution is not established.
- The three-literal exploration limit applies to this experiment only. Negative conclusions are confined to that scale, not extended to the variable-depth faculty generally.

## 1. Question

Can the inherited VSSM become extractive and updateable without training?

- The frozen generator predicts the next symbol.
- Conserved evidence resolves the literal.
- Experience acquired after training sharpens both.

And does the neural symbolic prediction contribute beyond adaptive conserved counts alone?

## 2. Materials and isolation

**Generator.** The frozen symbol-plus-residual model, from isolated read-only copies.
- **Primary:** seed 0, the inherited model, residual intact.
- **Registered replication:** seed 1, residual intact, reported independently with the same endpoints.
- **Secondary diagnostic, both seeds:** residual zeroed. This is not a substitute for genuinely word-blind training.

**Education evidence.** The training split only: 956 passages, 1,117,924 tokens.

**Evaluation.** Every target that Stage A's evaluation scored on the test split, 157,321 positions, using Stage A's own window protocol: windows every 32 tokens; the first window scores all its positions, later windows their second half. The same targets are scored in every condition.

**Acquisition: a disclosed implementation decision.** The held-out passages are already conserved in the frozen education estate, as uncounted literal records with threads. The ingestion faculty therefore refuses to re-ingest them, as duplicates by design. This was verified on three passages: the refusal left one empty experimental estate at `/home/claude/extract/align_probe`, outside every operational estate.

Acquisition is represented instead by admitting those passages' conserved threads into evidence at each cursor, in insertion order. This is exactly what ingestion adds, since type symbols are word-derived. Nothing is written anywhere.

**Evidence streams:**
- **Relevant (P_rel):** the 126 test passages in insertion order.
- **Unrelated (P_unrel):** validation passages in insertion order, excluding every passage whose source contributes a test passage. That leaves 115 passages, 140,182 tokens, from works disjoint from the test works.

**Historical cursors.** For a target in test passage i:
- P_rel holds test passages 0 to i − 1.
- P_unrel holds the largest prefix of its stream whose volume does not exceed P_rel's.

The current passage is never in evidence.

**Volume matching.** The unrelated pool is smaller than the relevant stream (140,182 against 155,928 tokens at the last cursor). It is exhausted near the end, with a maximum shortfall of 15,746 tokens. A descriptive robustness check of E2s is therefore registered, on cursors where the unrelated volume is at least 95% of the relevant volume.

**Type assignments at the cursor.** Every context and evidence type symbol is the training-majority tag or the suffix rule, which are functions of the word alone and available at any cursor. Nothing is derived from later occurrences or from retrospective classification. Gate 2 verifies equality with the Stage A stream at every target, and every lexeme has exactly one type symbol (48,985 of 48,985).

**Conservation.** `run_extract.sh` runs the full conservation check before and after the run, against the geometry baseline. Any discrepancy stops it.

## 3. Prospective interrogation (no oracle)

The queries are fixed by the preceding literals and their type symbols within the paragraph ('#' = outside the paragraph). The target is read only afterwards, to score the probability it was given. Gate 3 verifies this: replacing the target token never changes its queries.

**Ladder**, deepest first. Its counts equal the exploratory faculty's results exactly (gate 6).

| Level | Context |
| --- | --- |
| 1 | w₋₃ w₋₂ w₋₁ |
| 2 | w₋₂ w₋₁ |
| 3 | T:z₋₂ w₋₁ |
| 4 | w₋₁ |
| 5 | T:z₋₁ |
| 6 | Class base |

The paragraph end (`</p>`) is a filler, as the explorer's continuations report it.

## 4. Probabilities

**Literal given symbol.** Interpolated absolute discounting, D = 0.75, down the ladder. A level with no support for the symbol is skipped. The base is Witten–Bell over the evidence:
- a seen literal: c / (n + t);
- an unknown literal: t / (n + t);
- a symbol with no members in evidence: 1.

Punctuation and placeholder symbols are one-literal classes, so P(w | z) = 1 for them.

**Unknown literals (safeguard 1).**
- **Characters.** Each character is drawn from the 235-character training alphabet (probability q each), or is an escape (probability q) followed by one code point *outside* that alphabet (probability 1 / (1,114,112 − 235)). Then comes an end symbol (probability q), with q = 1 / 237. Every string has exactly one representation, and the masses sum to 1 over all finite strings.
- **Renormalisation.** The model is renormalised over *eligible* unknown strings: non-empty strings not seen in that condition's evidence.

**Marginalisation (safeguard 2).**
- **Seen literal:** P(w) = Σ over the classes containing w of p(z) P(w | z, context). Each lexeme has exactly one class.
- **Unseen string:** P(s) = P_unk(s) · Σ_z p(z) U(z, context), where U is each class's interpolated unknown mass. No target-dependent symbol is used.

**Lift (C3).** p(z) ∝ p_M(z)^0.5 · p_E(z)^0.5, with λ = 0.5 fixed and untuned (0.25 and 0.75 are descriptive).
- p_E is the same ladder over filler symbols.
- Its base is the evidence symbol distribution with add-0.5 over all 869 symbols, so it is positive for every admissible symbol regardless of branch support (minimum at gate 4: 2 × 10⁻¹³).

**Explorer-only (C4).** The same ladder over fillers without symbols, with a Witten–Bell word base and the same unknown-string model. No neural model is used.

**Acquisition's saving (safeguard 3).** No saving is presumed. The actual probabilistic difference is reported, including on the acquired-literal subset: tokens whose word is absent from training but present in an earlier test passage.

## 5. Conditions

All conditions use identical targets and cursors.

| Condition | Symbols | Literal resolution | Evidence |
| --- | --- | --- | --- |
| C0 | p_M | Stage A count resolver (symbol, w₋₁, w₋₂), all-string version: Witten–Bell base and the unknown model above | Training counts |
| C1 | p_M | Ladder | Training |
| C2 | p_M | Ladder | Training + P_rel at cursor |
| C2-shuffled | p_M | Ladder | Training + P_unrel at matched cursor |
| C3 | Lifted, λ = 0.5 | Ladder | As C2 |
| C4a | None | Word ladder | Training |
| C4b | None | Word ladder | Training + P_rel at cursor |

**Losses**, reported per condition on all 157,321 positions, on Stage A's in-vocabulary set and on the acquired-literal subset:
- **Total word bits.**
- **Symbol bits:**
  - p_M for C0 to C2-shuffled;
  - the lifted distribution for C3;
  - for C4, the implied mass of the target's class, as a closed-form sum over its seen literals.
- **Conditional literal bits:** total minus symbol bits.

**Stage A reproduction (safeguard 6)** is kept separate. It is Stage A's own accounting (in-vocabulary targets, the stored count-resolver bits with their 10⁻⁵ floor) and is not the all-string accounting used by the endpoints.

## 6. Endpoints

All endpoints are on total word bits, all positions, with 95% intervals clustered by test passage (4,000 resamples). Each is computed for seed 0 (primary) and seed 1 (replication), independently.

| Endpoint | Comparison | Criterion |
| --- | --- | --- |
| E1, extraction | C1 − C0 | ≤ −0.10, upper bound < 0 |
| E2, acquisition | C2 − C1 | ≤ −0.02, upper bound < 0 |
| E2s, relevance | C2 − C2-shuffled | ≤ −0.02, upper bound < 0 |
| E3, lift | C3 − C2 | ≤ −0.02, upper bound < 0 |
| E4, neural contribution | Reciprocal condition − C4b | ≤ −0.10, upper bound < 0 |

**E4 (safeguard 4).** The reciprocal condition is chosen among C2, and C3 if E3 is met, as the one with lower mean bits. Every candidate's interval is Bonferroni-adjusted for the number of candidates (97.5% when there are two).

**Descriptive:**
- the components;
- the in-vocabulary and acquired-literal subsets;
- C4b − C4a set against C2 − C1;
- λ sensitivity;
- the residual-zeroed diagnostic;
- the volume-matched E2s robustness check.

## 7. Decision hierarchy and implications

| Finding | Criteria | Implication |
| --- | --- | --- |
| Extraction | E1 | Conserved extraction resolves better than fixed counts: the extractive VSSM stands as a static architecture |
| Specific acquisition | E2 and E2s | The loop is productive through relevant experience, without weight change |
| Lift | E3 | Retained in the architecture only if met; otherwise descent only |
| Neural contribution | E4 | Demonstrated only if met. Failure means insufficient evidence of neural contribution, not proof of its absence |
| Further neural training (Part II arm A) | Specific acquisition and E4 | Only then; its purpose would be architectural (a genuinely word-blind generator), not the tensor-geometry comparison |
| None | E1 and E2 both not met | The extractive pathway closes at this scale; Part II is not needed |

Seed 0 decides. Seed 1 is reported beside it as a replication, and any disagreement is reported as such.

## 8. Engineering gates (all passed before freezing)

1. **Stage A reproduction.** 8.1085067 against the published 8.1085067. The recomputed resolver equals the stored bits exactly (maximum difference 0).
2. **Alignment.** Symbols and literals equal the Stage A stream at all 157,321 test and 158,556 validation targets.
3. **No oracle.** Over 2,000 positions, no query changed when the target was replaced.
4. **Normalisation.**
   - Every class (with its unknown mass): worst error 1.8 × 10⁻¹³.
   - The explorer-only word distribution: 1.1 × 10⁻¹⁶.
   - The lifted distribution is positive and sums to 1.
   - The spelling model's mass converges to 1.
5. **Cursors.** Unrelated volume never exceeds relevant volume. The pool is exhausted, with a maximum shortfall of 15,746 tokens (see section 2).
6. **Explorer equivalence.** 750 of 750 contexts across levels 1 to 5 equal the exploratory faculty's counts.

## 9. Disclosures

- **Gate 1 used the test split.** It recomputed a published figure (Stage A's) and no registered endpoint.
- **Every other engineering check used validation data or structure only.** Check-mode runs scored validation passages and printed no scores.
- **Acquisition and the probe estate** are as described in section 2.

## Frozen files

- `docs/EXTRACTIVE_PREREGISTRATION.md`
- `experiments/extractive/extract.py`, `gates.py`, `run_extract.sh`
- `experiments/geometry/gcommon.py`, the addendum-A version
- `scripts/conservation_check.py`
- `estate/explore.py`
