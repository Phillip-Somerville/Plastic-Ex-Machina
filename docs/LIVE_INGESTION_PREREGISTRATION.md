# Live-ingestion validation: pre-registration

**Frozen** on 30 Dec 2026 after joint design review. Endorsed: D1, D2, all margins and thresholds, and the nine requirements before freeze.

**Nothing registered has yet been ingested or scored.** The engineering checks used only dry-run material outside both registered pools. Stage 5 stays inactive. No model is trained, and teaching, classification and resolver parameters stay fixed. `education-gen2` with Arm A stays the operational designation, unchanged.

## 1. Question

Does genuinely new text entering through the operational ingestion faculty (`Machine.ingest`) produce the same evidential and predictive updates as the validated admission of conserved threads?

## 2. Where the two routes can differ

Each difference is measured here, not assumed:

1. **Derivation.** Live text uses the personal rule; conserved threads used the corpus rule at freeze. The dry run already shows one systematic difference: the corpus rule replaced formulas with a `<FORMULA>` placeholder, and the personal rule tokenises the raw formula text.
2. **Type symbols** are assigned on arrival (prospectively) for live text, but were fixed at freeze for conserved threads.
3. **The cursor** is the ingestion event order, not the frozen passage order.
4. **Availability** of a new literal at the next cursor.
5. **The duplicate guard**, which refuses literals already in the education estate.

## 3. The duplicate exception (D1; requirements 1–2)

- **Who can use it.** It is available only in an estate created by `Machine.create_experimental(root, education, registration)`. That sets the estate's `experimental` metadata and logs an `experimental_designation` event.
- **Everywhere else it is refused.** `Machine.ingest(..., allow_education_duplicate=True)` raises `PermissionError` on any other estate. The server and command line never pass the flag, and both refuse to open an experimental estate at all.
- **The personal guard always applies.** A literal already in the personal estate is refused, with or without the exception.
- **Every use is logged.** It appears in the ingest event as `education_duplicate_exception` (registration, education passage id).
- **The pathway after the guard is the operational code, unchanged.** The guard was only split into its personal and education lookups.

**Structural checks (all passed):**

| Check | Result |
|---|---|
| S1a | An ordinary estate is refused the exception. |
| S1b | An experimental estate still refuses an education duplicate by default. |
| S1c | The exception ingests and is logged. |
| S1d | The personal guard holds under the exception. |
| S1e | The command line refuses an experimental estate. |
| S1f | The server refuses an experimental estate. |
| S2 | The same text ingested into a fresh ordinary estate and a fresh experimental estate gives identical threads (lexemes, occurrence and type symbols, alignment) and identical reports, including per-token surprise. |
| S3 | Live type symbols do not depend on later tokens (every prefix gives the same symbols). |

**Regression** after the change: the estate suite (gen2), the migration acceptance suite and the teaching suite all pass.

## 4. Material and order

**Part I** (lists `partI_test.json` `6a937913…` and `partI_unrel.json` `0d50da0c…`):
- the 126 education test passages, in registered (rowid) order, each as its conserved literal;
- the sealed unrelated-control pool: 115 validation passages from sources disjoint from the test sources, in registered order.

Each set is ingested into its own experimental estate bound to `education-gen2`.

**Part II** (`material.json` `8e1055a2…`; lists `partII_rel.json` `fb30cc6b…` and `partII_unrel.json` `1441415c…`):
- **Selection** (`select_fresh.py`): Project Gutenberg English fiction (LoCC PR or PS), single named author. It excludes every PEM source and author, and every morphic-study candidate work and author, which were read only to exclude them. One work per author, ordered by sha256 of `'pem-live-2026-12-30:' + id`. 6,543 works were eligible.
- **Preparation** (`prepare_fresh.py`): the text between the Gutenberg markers, `\r` removed. Front matter is skipped up to the first block of 40 or more words. Consecutive blocks are joined into passages of at least 1,000 words, up to 25,000 words per work.
- **Relevant works** (142 passages): Pick, *Next year*; Richmond, *A Court of Inquiry*; Stephens, *The reigning belle*; Jackson, *Quintus Oakes*; Huth, *Mathew Dudgeon*; Evans, *Then I'll Come Back to You*.
- **Unrelated works** (146 passages): Beresford, *The Prisoners of Hartling*; Hopper, *Caybigan*; Yonge, *The Chaplet of Pearls*; MacKnight, *Hagar*; Sedgwick, *The Dull Miss Archinard*; Tarkington, *Ramsey Milholland*.
- **Dry-run works**, used only by the engineering checks: Hull, *The Desert Healer*; Shanks, *The people of the ruins*.

**Ingestion** (`ingest_live.py`): through `Machine.ingest`, with the operational generator, Arm A (`a691f232…`). Each passage is paced at least 1.1 s after the previous commit.

**Per-passage log.** After every ingest the log records:
- the event id and timestamp;
- the stored thread (lexeme forms and type symbols), which is the cursor snapshot;
- whether the conserved literal is byte-identical to the source (L1);
- immediate availability: for the three rarest literals first met in that passage, a fresh explorer over the personal estate must return exactly their occurrences at once.

## 5. Scoring (`score_live.py`, once; Arm A seed 0; sealed machinery)

**Evidence** (requirement 7):
- **Training index:** the education training partition, 956 passages. It is asserted to hold no held-out passage.
- **Acquisition at a cursor:** the live passages of the scored estate with an earlier ingest event id. Their threads are taken from the snapshots.
- **Unrelated control:** live passages of the unrelated estate, admitted in order while their cumulative tokens stay at or below the relevant tokens (the sealed volume rule).
- **The sealed education test passages are never evidence.** Their conserved threads are read only for the Part I comparison.

**Cursors** (requirement 6):
- The scoring uses each passage's thread as it was snapshotted at its ingestion.
- The final estate threads are compared with those snapshots.
- Any lexeme whose type symbol differs across passages is counted and reported.
- If live acquisition ever changed an earlier assignment automatically, the cursor would still use the assignment available at that time, and the change would be reported.

**Positions.** The Stage A window protocol (T 64, stride 32, first window in full) runs over the live stream, so every position after the first is scored exactly once.

**Generator input.** Live type symbols, mapped exactly as `FrozenModel.ids` maps them. The symbol inventory is identical to the harness's (869).

**Intervals.** Passage-clustered bootstrap 95% intervals, by the sealed procedure (`gcommon.cluster_ci`).

**Token alignment** (requirement 3):
- Per passage: exact equality of the lexeme-form sequences, or else `difflib.SequenceMatcher(autojunk=False)`.
- **Comparison population:** the sealed targets whose conserved position aligns with a live position.
- Every unmatched position and every non-equal alignment operation is reported. None is excluded silently.

**Harness gate (passed, exactly).** The conserved threads through this harness reproduce every sealed Arm A per-target array (C1, C2, C2s, C3, C4a, C4b, symbol components, symbol bits, volume ratio) with maximum difference 0.0. The same gate fixes:
- the L6 population at the 928 sealed acquired-literal tokens;
- the sealed reference saving at −55.098 bits.

## 6. Registered endpoints

### Part I: equivalence with admission

| | Statistic | Criterion |
|---|---|---|
| **L1** | Every ingested literal is byte-identical to its source; every experimental estate verifies (certificates, literals, postings) | exact |
| **L2a** | Passages with identical lexeme sequences; every derivation difference itemised | reported |
| **L2b** | Type-symbol agreement on matched tokens | reported |
| **L3** | Per-passage evidential contributions, (ladder key, filler) multisets and symbol assignments, equal to the admitted ones; differences traced | exact where L2 is exact; otherwise traced |
| **L4** | C2(live) − C2(admitted), on matched positions | 95% interval within ±0.01 bits |
| **L5** | C3(live) − C3(admitted), on matched positions | 95% interval within ±0.01 bits |
| **L6** | Live saving minus sealed Arm A saving (C2 − C1), on the fixed 928-token population (its matched part; the matched count is reported) | 95% interval within ±1 bit |
| **L7** | Through the live route: acquisition C2 − C1, relevance C2 − C2s (with the 95%-volume robustness subset) and lift C3 − C2 | each ≤ −0.02, interval excluding 0; robustness must support |

For L4 and L5, symbol prediction, conditional literal resolution and total word bits are each reported separately (requirement 4), as are the in-vocabulary positions.

### Part II: new text

| | Statistic | Criterion |
|---|---|---|
| **N1** | Acquisition, C2 − C1 | ≤ −0.02, interval excludes 0 |
| **N2** | Relevance, C2 − C2s (volume rule; 95% robustness subset reported) | ≤ −0.02, interval excludes 0 |
| **N3** | Lift, C3 − C2 | ≤ −0.02, interval excludes 0 |
| **N4** | Neural contribution, C3 − C4b | ≤ −0.10, interval excludes 0 |

Reported descriptively:
- in-vocabulary and newly-acquired-literal strata;
- per-work means;
- leave-one-work-out: each statistic over the targets of the other five works, with evidence unchanged;
- the decomposition;
- the volume ratios.

## 7. Gates (in `gates_results/`)

| Gate | Result |
|---|---|
| Structural, S1–S3 | passed |
| Harness equality | passed, exact |
| Dry run of every path (`check.json`) | Literals exact. Availability exact for all 66 sampled literals. No thread changed after ingestion, and no lexeme changed symbol across passages. Distinct event seconds, increasing event ids, event order equal to ingestion order. Experimental estates verify. 0 out-of-inventory symbols. |
| Conservation (engineering stage) | ok |
| Seals and designation | both generation seals and `OPERATIONAL.json` match their values at freeze |

**Dry-run retries, disclosed.** These were scratch estates, moved aside and never deleted:
- an explorer configuration needed an open slot;
- pacing was moved to the commit time, so that event seconds are distinct;
- S2 was moved to fresh estates of equal prior state;
- the literal check was added.

## 8. Decision hierarchy (requirement 9)

1. **Validation fails** if an engineering gate, conservation or L1 fails, or if L3 fails where L2 is exact. Stop, and report the defect.
2. **Live ingestion is equivalent to admission** if L4, L5 and L6 are all met.
3. **Stage 5 may be proposed, by a separate joint decision, only if all of the following hold:**
   - the engineering gates;
   - conservation;
   - L1;
   - L4–L6;
   - L7 (with robustness support);
   - N1–N4.
4. **If the live route is productive but not equivalent** (L7 or N1–N3 met, but L4–L6 not), that distinction is kept. The operational ingestion machinery is not changed to reproduce the experimental route.

Every endpoint is reported whatever the outcome.

## 9. Run

`experiments/live/run_live.sh`:
- `ingest`: four experimental estates, each verified, between conservation and seal checks. About 30 minutes.
- `score`: once, between conservation and seal checks.

Any discrepancy stops the run. The experimental estates are kept and never designated.
