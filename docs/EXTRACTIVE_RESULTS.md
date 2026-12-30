# Extractive resolution, acquisition and symbolic lift: results

Scored once, 30 Dec 2026, under the frozen registration (`4c5cba1`) as amended for memory (`387c2bb`), whose code reproduces the frozen code exactly. Raw outputs are in `experiments/extractive/results/`; the per-token bit arrays are listed there by checksum. Part II remains deferred.

## Conservation and gates

- **Conservation.** Checked before and after the run, both passing: every frozen-estate file matches its seal, 53,388 of 53,388 certificates round-trip, 1,230 of 1,230 passages rebuild, postings equal a recount, and `verify.py` and every checkpoint are byte-identical. Nothing was written to any estate, checkpoint or iterator path.
- **Stage A reproduction**, in Stage A's own accounting: 8.1085 for seed 0 and 8.1052 for seed 1. The recomputed resolver equals the stored bits exactly.
- **Alignment.** Exact at all 157,321 targets.

**Acquisition** is the admission of conserved threads of earlier held-out passages at each cursor. This is not independent validation of live re-ingestion, which the ingestion faculty refuses for already-conserved passages.

## Registered endpoints

All positions (157,321), total word bits, passage-clustered 95% intervals; E4 is Bonferroni-adjusted.

| Endpoint | Criterion | Seed 0 (primary) | Seed 1 (replication) | Outcome |
| --- | --- | --- | --- | --- |
| E1, extraction: C1 − C0 | ≤ −0.10 | **+0.285** [+0.270, +0.300] | +0.285 [+0.270, +0.300] | **Not met**, wrong direction |
| E2, acquisition: C2 − C1 | ≤ −0.02 | **−0.439** [−0.561, −0.331] | −0.438 [−0.559, −0.330] | **Met** |
| E2s, relevance: C2 − C2-shuffled | ≤ −0.02 | **−0.378** [−0.497, −0.270] | −0.377 [−0.496, −0.270] | **Met** |
| E2s robustness, cursors with unrelated volume at least 95% of relevant (139,262 targets) | Must support direction and magnitude | −0.396 [−0.530, −0.276] | −0.395 [−0.529, −0.276] | **Supports** |
| E3, lift: C3 − C2 | ≤ −0.02 | **−0.033** [−0.058, −0.012] | −0.037 [−0.061, −0.016] | **Met** |
| E4, neural contribution: C3 − C4b (C3 selected; Bonferroni 97.5%) | ≤ −0.10 | **−0.930** [−0.977, −0.883] | −0.933 [−0.980, −0.887] | **Met** (C2 − C4b: −0.897) |

Seed 1 replicates every outcome. Under the registered decision hierarchy:
- **Specific acquisition:** met (E2 and E2s), with the volume-matched robustness check supporting its direction and magnitude.
- **Lift:** retained (E3).
- **Neural contribution:** demonstrated (E4).
- **Extraction as a static resolver:** not supported (E1 fails).

Specific acquisition and E4 together meet the registered condition under which Part II arm A, a genuinely word-blind generator built as an architectural step, may be considered. Authorisation remains a joint decision.

## Decomposition: symbolic anticipation and conditional literal resolution

Seed 0, generator intact, all positions, bits per token:

| Condition | Symbol | Literal given symbol | Total |
| --- | --- | --- | --- |
| C0, Stage A resolver (all-string) | 4.999 | 5.311 | 10.310 |
| C1, extraction, training evidence | 4.999 | 5.596 | 10.596 |
| C2, + relevant acquisition | 4.999 | 5.157 | 10.157 |
| C2-shuffled, + unrelated acquisition | 4.999 | 5.535 | 10.535 |
| C3, + lift | **4.965** | 5.158 | 10.123 |
| C4a, explorer only | 5.530 (implied) | 6.083 | 11.613 |
| C4b, explorer only + acquisition | 5.435 (implied) | 5.618 | 11.053 |

**Where each gain sits:**
- Acquisition acts on literal resolution (5.596 to 5.157).
- The lift acts on symbol prediction (4.999 to 4.965).
- The generator's advantage over explorer-only lies in both components.

## Where the acquisition gain comes from

**Acquired literals.** 928 tokens (0.6%) are words absent from training but met in an earlier test passage, mostly names and rare terms.

| Acquired-literal subset | Seed 0 |
| --- | --- |
| C1 (no acquisition) | 72.2 bits |
| C2 (relevant acquisition) | 17.1 bits |
| Saving, C2 − C1 | −55.1 [−60.8, −50.0] bits |
| Against unrelated acquisition, C2 − C2-shuffled | −52.2 [−58.7, −46.3] bits |

About 74% of E2's total gain comes from these tokens, by saving their spelling cost. The registered character model is a deliberately plain one (about 7.9 bits per character), so that share depends on it.

**In-vocabulary tokens** (152,202, every word seen in training) carry no spelling effect. On these tokens, the gains are:

| In-vocabulary tokens | Seed 0 | Seed 1 |
| --- | --- | --- |
| Acquisition, C2 − C1 | −0.120 [−0.154, −0.090] | −0.120 [−0.154, −0.090] |
| Relevance, C2 − C2-shuffled | −0.116 [−0.150, −0.084] | −0.116 [−0.150, −0.084] |
| Lift, C3 − C2 | −0.057 [−0.082, −0.034] | −0.059 [−0.084, −0.037] |
| Neural contribution, C3 − C4b | −0.846 [−0.884, −0.808] | −0.852 [−0.890, −0.814] |

The contextual acquisition and relevance effects therefore survive without any spelling effect, at about 0.12 bits per token. Nearly all of that gain is specific to relevant experience.

## Explorer-only comparisons

- **Acquisition helps the explorer more than the generator-led system.** For the explorer alone (C4b − C4a), the gain is −0.559 [−0.697, −0.428] on all positions and −0.227 on in-vocabulary tokens. With the generator (C2 − C1) it is −0.439 and −0.120.
- **The generator-led system is far better overall**, by about 0.9 bits (E4).

## Secondary and descriptive findings

**Residual zeroed** (seed 0, all positions):
- Without the lift, the symbolic pathway loses the residual's 0.43 bits (C2 at 10.580, against 10.157 intact).
- With the lift, C3 reaches 10.206, within 0.08 of the intact C3 (10.123). Symbol bits fall from 5.427 to 5.048, against 4.965 intact.

Conserved evidence lifted at the output thus supplies most of what the learned word residual contributed to symbol prediction. This is a diagnostic only, not a test of a word-blind generator.

**λ sensitivity** (not used, no tuning): C3 at λ = 0.25 gives 10.055, at 0.50 (registered) 10.123, at 0.75 10.340.

**E1.** Conserved extraction through the registered six-level ladder resolves worse than Stage A's three-level count resolver, by +0.243 on in-vocabulary tokens.

A plausible mechanism, not tested here, is the fixed discount compounding across sparse intermediate levels. Each sparse level that holds the context but not the word costs about 0.4 bits. Under the registration, no smoothing, depth or ladder change is made after scoring.

The finding is confined to this ladder and its three-literal depth. It does not extend to the variable-depth exploratory faculty generally.

## Reading

1. **Static extraction did not beat the fixed resolver** in this configuration.
2. **Updateability works, specifically.** Admitting conserved relevant experience without any weight change improves later prediction by 0.44 bits per token overall, and by 0.12 bits per token on words already known. Unrelated experience of matched volume does not.
3. **Reciprocal lift adds a small, replicated gain** in symbol prediction, and largely compensates for the word residual when that is removed.
4. **Neural symbolic anticipation contributes** well beyond adaptive conserved counts alone, by about 0.85 to 0.93 bits.
5. **The loop closes** in the registered sense. Experience acquired without weight change, resolved through the symbolic interface, improves the generator-led prediction of later text, beyond the frozen baseline and beyond unrelated acquisition.

**Limits.**
- One corpus, one generator architecture, two training seeds of one model.
- Acquisition by admission of conserved threads, not live re-ingestion.
- A plain spelling model, which drives most of the overall acquisition figure. The in-vocabulary figures are free of it.
- An unrelated control pool up to 15,746 tokens short at the end, which the robustness check addresses.
- No teaching or reinterpretation.
- No claim about general language modelling or reasoning.
