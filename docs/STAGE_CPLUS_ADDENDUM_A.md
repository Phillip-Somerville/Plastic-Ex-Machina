# Plastic Ex Machina: Stage C+ Addendum A

29 Dec 2026, before any Stage C+ arm was implemented or run. It amends `docs/STAGE_CPLUS_PREREGISTRATION.md` (commits `e1a1445`, `3ad7c72`, `64e7685`). Where the two disagree, this addendum governs.

## 1. Two tracks, two verdicts

- **Track G (guessing):** Phase 1, and Phase 2 if opened. Unassisted inference of a word's class from context.
- **Track T (teaching):** instructed acquisition.

Each track has its own verdict, and they are never pooled. Track T runs whatever Track G's outcome. Stage C's negative result stands.

## 2. Track G: absolute capacity and comparative advantage

Track G reports two verdicts, separately:

- **Absolute classification capacity.** The registered floor U is unchanged: K2 noun and verb semantic accuracy at k = 8 for A1 is at least 40%, with lower bound at least 30%, and at least twice the majority-class rate.
- **Comparative advantage.** E1, E2 and E3 against B\*, as registered.

The Phase 2 gate is unchanged: E2 and at least one of E1 and E3, and U. Every arm reports its accumulation curve at k = 1, 2, 4 and 8, overall and by band.

## 3. Track T conditions (this table supersedes the registered one)

There are six instruction conditions. Each runs in two regimes, in a fresh personal estate:

- **Immediate:** the instruction only.
- **Experienced:** the instruction, then the acquisition paragraphs.

| Condition | Instruction |
| --- | --- |
| U, untaught | None. Experienced regime: the Stage C rule infers from context |
| S, symbol only | The supplied symbol and its instructional count. No definition |
| D, definition only | The definition, conserved and linked. No symbolic designation; the entry stays "unknown". The genus class is computed and reported (TG) but not applied |
| F, fully taught | Definition, supplied symbol and instructional count |
| W, incorrectly taught | Another target's definition and symbol (seeded derangement), with its count |
| Wc, corrected | W, then a correction: the correct definition and symbol, entered as a correction of W |

Secondary condition Dg: the definition with the genus designation applied.

**Endpoints, restated on the new conditions:**

| Endpoint | Measure | Threshold |
| --- | --- | --- |
| T1, taught retrieval | TR precision at 10, VSSM combined, immediate: F − U, and F − W | Each ≥ +10 points, interval excluding 0 |
| T2, taught composition | TC top 10, VSSM combined, experienced: F − U ≥ +5 points, interval excluding 0; and F − W > 0, interval excluding 0 | As stated |
| T3, taught reinterpretation | TI semantic agreement at t2, F immediate | ≥ 90%, with literal preservation and history recovery at 100% |
| T4, correction | See item 7 | Engineering, 100% |

**Decomposition (secondary, every TR, TC and TI measure, both regimes):**

- S − U is the contribution of symbolic designation.
- D − U is the contribution of literal semantic expansion.
- F − S and F − D are each one's increment over the other.
- Wc − F is the residue of a corrected error.

**The verdicts are unchanged:**

- **Teachable:** every TE check passes, and T1, T3 and T4 succeed.
- **Instruction reaches composition:** T2 succeeds as well.

## 4. Definitions audited (item 3)

`benchmarks/stagecplus/audit_definitions.py` replaces, in every correct and wrong definition, any token that discloses the target with the nonce, or the plural nonce for a plural:

- the target itself, and its regular inflections and possessive;
- the lemma names of its WordNet sense;
- the derivationally related forms of those lemmas;
- in a wrong definition, the source target's own nonce.

**Result:**

- 7 replacements. "tonal" in the tone definition. In 6 wrong definitions, the source nonce, which the derangement had carried over.
- One token remains with the target's first five letters: "procedure", in the definition for processing. It is not a lemma or a derivational form, so it was not replaced, and is recorded here.

The audited file `T_items_audited.jsonl` is the registered instruction set. The pre-audit file is retained, and the audit log is `definition_audit.json`.

## 5. The instructional count (item 4)

- A taught symbol contributes exactly one count, for the lexeme in S(symbol).
- It is stored in its own table, `instruction_count` (lexeme, symbol, instruction passage, time), never merged into the experiential postings.
- Composition reads the two sources together. Every TC result reports the share of the winning candidate's support that is instructional.

## 6. Matched baselines receive the same instruction (item 5)

Each baseline arm receives the instruction in the representation its architecture can use:

| Arm | Definition | Supplied symbol |
| --- | --- | --- |
| BM25, LSA, dense (TR) | The linked definition text, as query expansion, identical to VSSM's | No analogue in a literal or dense architecture; not given |
| Literal context (TC) | The definition passage, ingested into its counts like any text | The instructional count, as one unigram count for the nonce |

So the literal arm's S condition is the one count alone, and its F condition is the definition plus the count. In every table, VSSM's advantage from designation is reported beside the baselines' share of the same instruction.

## 7. Correction (item 7)

A correction is an instruction of kind *correction*, naming the instruction it corrects. On receipt:

1. The correction's definition is conserved as a new literal passage, and linked like any definition. The corrected definition stays conserved and linked, marked as superseded, never deleted.
2. The entry gains a new component (basis *supplied*, correcting the earlier one). The earlier component stays in its revision history with weight 0.
3. Every personal thread containing the word is re-derived, keeping the previous thread in history, and the type postings are recounted.
4. The instructional count moves to the corrected symbol. The original count's row is kept, marked superseded.

**T4 requires, at 100% over the 24 targets:**

- after Wc, the word's type symbol in every thread equals F's for the same material;
- both instructions are conserved with their checksums, and both are linked;
- the revision history shows the original, then the correction, in order;
- literals, units, certificates and literal threads are byte-identical;
- weights are unchanged.

The experimental residue (Wc − F on TR, TC and TI) is reported with intervals and no threshold.

## 8. Definitions remain available in interrogation (item 6)

TR is measured in both regimes. In the experienced regime the query expansion must still draw on the linked definition.

Added TE checks:

- after experience, reinterpretation and correction, `Query.passage` returns each linked occurrence with its current definition and its superseded definitions, with the literal byte-identical;
- the expansion used in TR is the linked definition's literal text.

## 9. Retained

Every requirement of the registration and of Stage C is unchanged:

- literal conservation and certificates;
- provenance;
- prospective and retrospective separation (instruction is retrospective operation; prospective scoring still uses education type symbols only);
- unchanged weights;
- no tuning on test;
- separate engineering and experimental verdicts.
