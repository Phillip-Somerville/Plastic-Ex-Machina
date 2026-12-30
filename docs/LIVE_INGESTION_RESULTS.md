# Live-ingestion validation: results

Run once on 30 Dec 2026, under the frozen registration `dff91a1` (pushed; all 31 checksummed files verified before the run). Nothing was amended after scoring. Stage 5 remains inactive.

## Outcome under the registered hierarchy

**The live route is not validated as equivalent under this registration.** Two registered conditions failed:

1. **The immediate-availability gate failed in 9 of its 1,585 checks.** The cause is a defect in the gate's own probe (below), not a missing literal. But the gate as registered was not met.
2. **L5 was not met, narrowly.** The upper bound of its interval is +0.0108 against the ±0.01 margin.

Every other registered condition was met: conservation, L1, L4, L6, L7 with robustness, and N1–N4. The live route is therefore **productive but not shown equivalent**. Stage 5 may not be proposed on this registration.

As directed, ingestion was not modified to improve equivalence, and the formula-tokenisation difference is kept as an observed property of the two derivation pathways.

## Integrity

- **Conservation and seals.** Checks before and after ingestion, and before and after scoring, all ok. Both generation seals and the operational designation are unchanged.
- **The four experimental estates verify** (certificates, literals, postings equal to a recount):

  | Estate | Passages | Units |
  |---|---|---|
  | Part I test | 126 | 15,709 |
  | Part I unrelated | 115 | 13,486 |
  | Part II relevant | 142 | 13,064 |
  | Part II unrelated | 146 | 13,439 |

  They are retained read-only, with the per-passage cursor snapshots and the raw arrays (checksums in `experiments/live/results/retained_raw.sha256`).
- **Cursors**, in all four estates:
  - no thread changed after ingestion;
  - no lexeme's type symbol changed across passages;
  - event order equals ingestion order, and event ids increase;
  - every passage has a distinct second.

## Part I: equivalence with admission

| | Result | Outcome |
|---|---|---|
| **L1**, literal conservation | Every literal byte-identical (529 of 529); all estates verify | **Met** |
| **L2a**, lexeme sequences | 80 of 126 passages identical. 664 alignment differences, all at formulas: the corpus rule's `<FORMULA>` placeholder against the raw formula tokens of the personal rule (for example `math display block`, `ns 0 :`, `x`, `1`). 468 conserved and 4,476 live tokens unmatched. | Reported |
| **L2b**, type symbols | Agreement 1.000 on every matched token | Reported |
| **L3**, evidential contributions | Identical for the 80 identical passages. In the 46 others they differ only through the tokens present on one side (median 138 key–filler differences per passage) | **Met where L2 is exact; traced** |
| **L4**, C2(live) − C2(admitted) | **+0.0035** [−0.0020, +0.0091] on 156,853 matched targets (468 unmatched) | **Met** |
| **L5**, C3(live) − C3(admitted) | **+0.0042** [−0.0023, **+0.0108**] | **Not met** |
| **L6**, live saving − sealed saving, on identical matched observations of the fixed 928-token population (all 928 matched) | **−0.027** [−0.063, +0.007]; live −55.125, sealed −55.098 | **Met** |
| **L7a**, acquisition (live) | −0.503 [−0.651, −0.371] | **Met** |
| **L7b**, relevance (live) | −0.437 [−0.584, −0.307]; volume-matched robustness −0.472 [−0.639, −0.327] | **Met; robustness supports** |
| **L7c**, lift (live) | −0.068 [−0.095, −0.044] | **Met** |

**Decomposition** (live − admitted, matched positions):

| | Symbol prediction | Literal given symbol | Total |
|---|---|---|---|
| C1 | +0.0053 [+0.0019, +0.0094] | +0.0001 | +0.0054 |
| C2 (L4) | +0.0053 [+0.0019, +0.0094] | −0.0017 [−0.0059, +0.0013] | +0.0035 |
| C3 (L5) | +0.0054 [+0.0014, +0.0103] | −0.0013 [−0.0054, +0.0018] | +0.0042 |

- **Conditional literal resolution is equivalent:** every interval lies inside ±0.006.
- **The small difference is on the symbol side.** It arises because the generator's input stream differs where formulas were derived differently.
- **In-vocabulary positions:** C2 +0.0059 [+0.0018, +0.0109] and C3 +0.0064 [+0.0016, +0.0125].

**Post-hoc diagnostic** (not registered; it changes no verdict), split by thread identity:

| | Identical passages (80; 83,711 targets) | Differing passages (46; 73,142 targets) |
|---|---|---|
| C2 | +0.0004 [−0.0017, +0.0025] | +0.0071 [−0.0050, +0.0193] |
| C3 | +0.0011 [−0.0004, +0.0025] | +0.0077 [−0.0068, +0.0218] |
| Symbol component of C3 | −0.0015 | +0.0134 [+0.0049, +0.0237] |

- **The L5 shortfall lies in the passages with formula differences.**
- **Identical passages agree to within ±0.0025 bits.** They are not bit-identical, because differing passages earlier in the stream shift later window boundaries and add evidence.

## The availability gate: cause

**Every one of the nine failures is a literal whose only occurrence is the last word of a paragraph:** almonds, apollinaris, alaska, whisk, affront, atom, ribs, accomplishments and adage.

**Why the probe missed them.** The registered probe was the explorer configuration `w ?`. The explorer does not let an open slot match the paragraph boundary, so the probe cannot see a paragraph-final occurrence.

**Post-hoc diagnostic** (not registered; `diagnostic_availability.json`). In the explorer's own prospective view, built at each passage's cursor, each of the nine literals is present exactly once, followed by `</p>`.

**What this means.** The literals were available. The registered probe was blind to paragraph-final occurrences. 1,576 checks were exact.

## Part II: genuinely new text

Six relevant and six unrelated works; 178,596 targets. Two tokens fell outside the symbol inventory and were mapped as the operational generator maps them.

| | Result | Outcome |
|---|---|---|
| **N1**, acquisition, C2 − C1 | **−0.796** [−0.878, −0.714] | **Met** |
| **N2**, relevance, C2 − C2s | **−0.640** [−0.714, −0.567]; robustness −0.653 [−0.730, −0.579] (96.5% of targets at volume ratio 0.95 or more) | **Met** |
| **N3**, lift, C3 − C2 | **−0.076** [−0.088, −0.064] | **Met** |
| **N4**, neural contribution, C3 − C4b | **−0.844** [−0.860, −0.829] | **Met** |

**Strata:**

| | N1 | N2 | N3 | N4 |
|---|---|---|---|---|
| In-vocabulary (173,543) | −0.212 [−0.229, −0.195] | −0.153 | −0.089 | −0.792 |
| Newly acquired literals (2,168) | −48.8 | −44.9 | −0.18 | −1.64 |

**Decomposition** (symbol / literal / total):

| Condition | Symbol | Literal | Total |
|---|---|---|---|
| C1 | 5.025 | 4.958 | 9.983 |
| C2 | 5.025 | 4.162 | 9.187 |
| C2s | 5.025 | 4.802 | 9.827 |
| C3 | **4.947** | 4.164 | 9.111 |
| C4b | 5.426 | 4.529 | 9.955 |

**Works** (N1 / N2 / N3 / N4):

| Work | N1 | N2 | N3 | N4 |
|---|---|---|---|---|
| Pick | −0.82 | −0.78 | −0.06 | −0.95 |
| Richmond | −0.65 | −0.57 | −0.09 | −0.80 |
| Stephens | −0.56 | −0.42 | −0.10 | −0.85 |
| Jackson | −0.70 | −0.56 | −0.11 | −0.78 |
| Huth | −0.52 | −0.35 | **+0.02** | −0.87 |
| Evans | −1.55 | −1.18 | −0.12 | −0.81 |

**Leave-one-work-out** ranges: N1 −0.65 to −0.85, N2 −0.54 to −0.70, N3 −0.067 to −0.094, N4 −0.82 to −0.86. Every direction holds whichever work is left out.

## Reading

1. **Live ingestion conserves literals exactly and keeps historical cursors intact.**
2. **On new text it reproduces every registered effect,** at larger magnitude than on the sealed material: acquisition, relevance (in-vocabulary too) and lift.
3. **Against the validated admission route it agrees in literal resolution and in the acquired-literal saving.** It differs slightly in symbol prediction, entirely where the two derivation rules tokenise formulas differently. That difference is small (L5 upper bound +0.0108) but exceeds the registered margin, and it is kept as found.
4. **The registered availability gate failed through a probe defect.** The diagnostic shows the literals were available, but the gate verdict stands as registered.

## For joint review

- **Accept** these findings as registered.
- **Validation as equivalent** would need a fresh registration, with a probe that also counts paragraph-final occurrences and a population or margin for formula-bearing passages decided in advance. Whether to pursue that, or to proceed on the productive-but-not-equivalent finding, is a joint decision.
- **Stage 5 stays inactive.**
