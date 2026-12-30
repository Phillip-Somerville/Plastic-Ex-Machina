# Arm A migration, stages 1–4: acceptance results

30 Dec 2026, under the migration authorisation endorsing the adoption assessment (`2226d19`). This report is returned for review.

**Not done:**
- The operational generator switch has not been made in any configuration. Starting the machine on `education-gen2` is the switch, and it awaits acceptance.
- The full reciprocal system (resolver, acquisition, lift) is not activated; stage 5 is deferred.
- No training, resolver, teaching, schema or tensor change was made.

## What was built

| Item | Where |
|---|---|
| Successor education generation | `/home/claude/estates/education-gen2` (all files read-only) |
| Generation builder (read-only on the parent; refuses to overwrite) | `estate/build_generation.py` |
| Generation resolution and checksum-verified loading of the operational generator | `estate/generation.py` |
| Architecture-aware loader: `spr` path unchanged; `sym` path, word-blind | `estate/seqmodel.py` |
| Append-only provenance | `estate/ingest.py` |
| `PEM_MODEL=operational` | `estate/pem.py` |
| App server loads the generation's operational generator, not a hard-coded SPR path | `app/server.py`, `app/README.md` |
| Acceptance suite | `estate/tests/migration_tests.py`, with results in `results_migration.json` |

**education-gen2:**
- **Stores.** `literal.sqlite` and `associative.sqlite` are byte-identical to gen1 (sha `9ec70b38…` and `d8396f4d…`). Their internal metadata (generation `education-v1`, `inherited_model`) is gen1's history and is not rewritten.
- **Model folder.** `neural/` holds the sealed Arm A seed-0 checkpoint (`a691f232…`), its configuration, maps and probe. It also holds the SPR comparison instrument (`599b4af8…`), byte-identical to gen1's, with its probe.
- **`GENERATION.json`** (sha `f0a66de5…`) records:
  - the generation name;
  - the parent, with the parent's seal hash;
  - that the stores are identical;
  - the designated operational generator and the comparison instrument;
  - that the reciprocal system is not part of this generation.
- **`FROZEN.json`** (sha `3fbb68ec…`) is an independent seal of all 11 files. Verification: 53,388 certificates, 1,230 passages, postings equal to a recount.

## Acceptance gates

All passed (`ALL PASS`).

| Gate | Result |
|---|---|
| **M1, generation** | Both seals match with no unsealed files (gen1: 9 files; gen2: 11). Stores are byte-identical. The Arm A and SPR checkpoints match their seals. gen1 resolves in legacy form to SPR; gen2 resolves through `GENERATION.json` to Arm A, naming its parent. |
| **M2a, SPR path** | The frozen probe reproduces exactly (max deviation 0.0) from gen1 and from the gen2 instrument copy. |
| **M2b, both paths against the sealed harness** | On 200 validation windows, the operational forward pass equals the sealed `gcommon` forward to within 1.9 × 10⁻⁵ in the logits and 7.6 × 10⁻⁶ in bits, for both architectures. Mean bits are identical. |
| **M2c, Arm A probe** | Reproduces exactly: SPR 6.311 and Arm A 5.758 bits on the fixed probe. |
| **M2d, word-blindness in operation** | Through the operational path, 29 of 39 probe words were swapped for other words of the same symbol. Arm A's scores did not change (max 0.0), while the SPR control moved by up to 6.8 bits. |
| **M2e, dispatch and integrity** | A head with no operational path (`control`) is refused. A wrong recorded checksum is refused. |
| **M3, provenance** | Each change of generation or generator appends a `bind` event naming the generation, generator, architecture, sha and previous binding. Ingest events carry the generator identity in both the surprise score and a `provenance` field. Conversation turns record the model sha and generation. Personal-estate creation metadata is never rewritten. A personal estate created on gen2 records `education_generation_record: education-gen2` beside the unchanged store name. |
| **M4, rollback drill** | A personal estate was run gen1 (SPR) → gen2 (Arm A) → gen1 (SPR) on synthetic text. After rollback: <ul><li>every earlier event and queue entry is byte-identical;</li><li>all three passages are retained, and re-ingesting the gen2 passage is refused as a duplicate (the experience is kept);</li><li>each recorded score equals a direct recomputation under the model that made it (difference 0.0);</li><li>the personal estate verifies;</li><li>the SPR probe is exact after rollback.</li></ul> |
| **M6, seals afterwards** | gen1 and gen2 seals intact. |

**Regression:**

| Suite | gen1 (SPR) | gen2 (Arm A) |
|---|---|---|
| Estate tests 1–11 (export, exact restoration, rederivation, independence, model reload, round trip, fork, migration rehearsal, privacy, frozen files; test 8 deferred as before) | all pass | all pass, model reload against the Arm A probe |
| Teach, recruit and exploratory-faculty tests | all pass | not run |
| UI acceptance (23 checks, iPad width) | all pass | all pass |

**Test change, disclosed.** The UI check `status_shown` looked for the literal `education-v1`, which only gen1 displays. It now checks for the generation that the server reports. gen1 still displays `education-v1`, unchanged.

**Conservation** (against the standing baseline): ok before the migration, after the acceptance suite, and finally after the UI runs. The sealed Arm A checkpoints are unchanged.

## Surprise distribution and operational thresholds

The one operational threshold that uses the generator is the ingestion queue reason "predictive surprise": a passage is queued when its mean symbol bits exceed **6.0**. It has **not** been changed.

Education validation and test passages (274), scored through the operational path (non-overlapping 64-token windows):

| | SPR | Arm A |
|---|---|---|
| Passages above 6.0 | 2 | 0 |
| Mean (median) passage bits | 5.005 (4.985) | 5.001 (5.005) |
| 90th percentile; maximum | 5.431; 6.391 | 5.293; 5.808 |

Short notes, simulated as passage prefixes:

| Prefix | Mean shift (Arm A − SPR) | Above 6.0: SPR → Arm A |
|---|---|---|
| 12 tokens | **+0.122** | 54 → 53 |
| 24 tokens | **+0.094** | 28 → 23 |
| 48 tokens | +0.040 | 13 → 8 |

**What this implies:**
- **Short notes look slightly more surprising on average.** With little context, Arm A's mean surprise is higher than SPR's.
- **Fewer passages cross the threshold.** At every length Arm A's upper tail is lighter, so slightly fewer passages are queued for predictive surprise.
- **Short context matters most here.** The operational path scores from the start of each 64-token window, so it includes more short-context positions than the registered evaluation did, which scored only positions with at least 32 tokens of context. This new descriptive finding does not contradict any registered result.
- **The 6.0 threshold was set against SPR.** Under Arm A it is somewhat more conservative. The queue is advisory (consolidation), so nothing is lost or rejected, but fewer passages would be flagged.
- **Personal estates in the workspace** (counts only; no personal text was read): the passages queued today for predictive surprise are mostly in short-note UI and teach test estates, at 3 of 4 passages in each `pem-ui` estate. Their recorded scores are kept and stay labelled with SPR.

The threshold is left as is. Whether to re-express it for Arm A is a decision for review.

## Rollback

Rollback means starting the machine (`app/server.py --education` or `PEM_EDUCATION` with `PEM_MODEL=operational`) on `education-gen1`. This:
- restores the SPR faculty exactly;
- discards no personal experience;
- rewrites no historical score;
- appends a `bind` event.

gen1 is unmodified, and gen2 stays available alongside it.

## For review

1. **Acceptance** of stages 1–4 as built.
2. **The switch.** Authorisation to make it: run the machine on `education-gen2`. It is distinct from activating the reciprocal system.
3. **The predictive-surprise threshold under Arm A:** keep it at 6.0 (it becomes somewhat more conservative), or re-express it in a separate decision.
4. **Push** of the migration commit.
