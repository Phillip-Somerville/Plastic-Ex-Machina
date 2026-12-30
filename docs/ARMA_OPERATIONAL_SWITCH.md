# Arm A: operational switch

The operational machine was switched to `education-gen2` on 30 Dec 2026 at 21:26 (Melbourne), under the joint switch authorisation that followed migration acceptance (`ccaffe7`, pushed). Its designated symbolic generator is Arm A.

## Pre-switch compatibility checks

This was engineering compatibility only, not a reopening of any verdict.

| Suite | education-gen2 (Arm A) | education-gen1 (SPR) |
|---|---|---|
| Teaching | all pass | all pass |
| Recruitment | all pass | all pass |
| Exploratory faculty | all pass | all pass |

Disclosed test change: the teaching suite hard-coded the SPR model path, which on gen2 is the comparison instrument. It now loads the generation's operational generator: Arm A on gen2, and SPR on gen1 as before. The recruitment suite's weights-unchanged check now covers every checkpoint in the generation, not one fixed path. The committed gen1 results files were restored after the runs.

## The switch

- **Designation.** `/home/claude/estates/OPERATIONAL.json` is append-only, and its last entry is current. It sits outside every estate. The first entry records gen1 (SPR `599b4af8…`) as the pre-migration generation and rollback target. The second designates `education-gen2` with generator `sym_type_s0_n3000` (`a691f232…`).
- **How it is used.** `app/server.py --education operational` and `PEM_EDUCATION=operational` read the current designation, and load and checksum-verify the generator that the generation's record names.
- **Verified through the running server:** generation `education-gen2` from `GENERATION.json`, architecture `sym`, checkpoint sha `a691f2324199171909f6ec46cf9816793ff19b52401ea5592ce1f231f6caedc5`.
- **Binding provenance**, checked on a scratch estate with synthetic text, run through the server under each designation in turn. Events in order:
  1. `create`
  2. `bind` gen1 / SPR (no previous)
  3. `ingest` scored by SPR on gen1
  4. `bind` gen2 / Arm A (previous: gen1)
  5. `ingest` scored by Arm A on gen2

  The earlier events are unchanged.
- **No operational personal estate is designated in the workspace.** When the operator's personal estate is first written under the new designation, a `bind` event is appended to it in the same way.
- **The reciprocal resolver, acquisition and lift are not activated.** Stage 5 is deferred pending a live-ingestion pre-registration.

## Conservation after the switch

- **Conservation check against the standing baseline: ok.** It covers the gen1 seal, exact reconstruction of every certificate and passage, postings, `verify.py` and the inherited checkpoints.
- **Seals.** gen1 and gen2 both match their seals (9 and 11 files), with no unsealed files.
- **Sealed Arm A checkpoints:** unchanged.

## Rollback and comparison instruments

`education-gen1` and its SPR checkpoint are unchanged, and remain the exact rollback target. The SPR checkpoint also remains the comparison instrument inside gen2. Rollback is a new designation of `education-gen1`, appended. It:
- restores the SPR faculty exactly;
- keeps every personal passage;
- leaves every recorded score as written, labelled with its model;
- appends a `bind` event.

## Predictive-surprise threshold (kept at 6.0 bits, not recalibrated)

**How flagging changes under Arm A.** From the migration analysis (`docs/ARMA_MIGRATION_ACCEPTANCE.md`):
- **Full passages.** The upper tail of passage-mean surprise is lighter. 2 of 274 education passages are flagged under SPR and none under Arm A. The 90th percentile is 5.29 against 5.43.
- **Short notes.** Mean surprise is higher (+0.12 bits at 12 tokens, +0.09 at 24, +0.04 at 48), but fewer exceed 6.0: 54→53, 28→23 and 13→8.
- **Net effect.** Under Arm A the 6.0 threshold flags somewhat fewer passages for consolidation, most of all among longer passages. The queue is advisory, so nothing is rejected or lost.
- **Earlier entries.** Queue entries made under SPR stay as recorded, labelled with SPR.
