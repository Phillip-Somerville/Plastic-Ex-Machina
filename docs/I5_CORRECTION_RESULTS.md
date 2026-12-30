# I5 correction: implementation and acceptance results

**Status:** implemented and tested in isolated scratch estates only. The operational designation is unchanged (`OPERATIONAL.json`, 3 entries). Full implementation conformance with Recruitment Modes is not declared. Results files: `estate/tests/devround3/`.

## What changed

**The policy.** `estate/eligibility.py` defines `pem-eligibility/e1` (rules sha c151ae2a…).

- It is explicit, versioned and fail-closed. It reads only conserved, immutable fields (role, source, provenance), first match wins, and anything unmatched is undeclared.

| Route | Condition | Status |
|---|---|---|
| education build | role education-train, -validation or -test | experiential |
| conserved machine turn | personal, source `dialogue:machine` | machine-derived |
| conserved operator turn | personal, source `dialogue:operator` | experiential |
| undeclared dialogue | personal, any other `dialogue:` or `external` source | undeclared |
| live ingestion | personal, kind `passage`, family `personal` | experiential |
| operator-supplied definition | personal, kind `definition` with `defines` and `authorised_by` | experiential |
| anything else | unknown role, kind or fields, or unparseable provenance | undeclared |

- Only experiential passages are evidence.
- An unknown policy name is refused.
- The reference policy reproduces Version 0.1 counting. It is refused unless `isolated=True`, and its use is labelled in the event it records.

**Storage.**
- Counts of passages that are not evidence go to `posting_derived` in the associative store (D3); `posting` holds evidence only.
- The table is created only when first needed, so sealed estates and checkpoints are never touched.

**Readers.** One policy is used throughout:
- lookup and passage scans;
- passage views and listings (a label appears only where a passage is not evidence);
- capacity, with a labelled not-evidence figure;
- recall: evidence by default, plus a separate population on explicit request (D2);
- association (literal and VSSM), recruitment, exploration and the substrate's evidence;
- reinterpretation (type tags are inferred from evidence only) and type recounts;
- the ingestion novelty and queue checks: vocabulary is known only through evidence, and nothing is queued from material that is not evidence;
- the post-ingestion question hook (D1);
- estate verification, the rebuild from plain dumps, and the fingerprint.

**Recount.** `estate_io.apply_eligibility` makes an exact partitioned recount from the threads. It writes only if the result differs, and records one appended `eligibility_recount` event with the policy, the rules and the before and after partition digests.

**Unchanged.**
- `anticipate.py` (the Version 0.1 path) is kept as the historical reference.
- Literal records, iterator certificates, thread history and existing events are never edited.

## Acceptance tests (all pass)

The treatment estate T and the control estate K both start from checkpoint 2. They receive the same experiential steps: two passages, a conserved operator turn, teaching, and reinterpretation. T also receives two conserved machine turns, an undeclared dialogue passage and an undeclared route. The fixtures exercise machine-only literals (zorblatt, quindle, flarn, gribble), mixed-origin vocabulary (toves, rath, wabe, and zorblatt once it appears later in experience) and historical cursors.

| Test | Result |
|---|---|
| C0: fail-closed predicate | 15 unit cases pass; unknown policy refused |
| C1: conservation | The machine turn is byte-exact; certificates and checksum verify; it survives export and restore. It is returned on explicit request, labelled, with its designation, and never among the evidence results |
| C2: exclusion, 19 readers | Identical to the control estate: postings (all kinds), type assignments, the reinterpretation report, thread symbols, lookup, passage scans, repair, symbol members, capacity, questions, the ingestion report of a later passage (vocabulary novelty, queue, surprise, novel configurations), the hook, the recruitment digest, vocabulary and profiles, exploration now and at a historical cursor, and anticipation now and at a historical cursor (distributions, literals and unseen mass) |
| C2: routes, substrate designation | recall, ask, repair, association, unit, symbols, questions and anticipation identical to the control; capacity equal, with a labelled not-evidence figure |
| C2b: literal conservation | Only machine-only literals stay in the alphabet as units, with zero counted occurrences |
| C2c: cache construction | A later machine turn leaves anticipation, postings and the evidence revision unchanged |
| C2d: undeclared provenance | Not evidence; no questions; nothing queued |
| C3: consistency | Every reader module goes through the policy; no negative list remains outside it |
| C4: eligibility retained | Experience, operator turns and definitions are experiential; in the control estate, policy counting equals Version 0.1 counting |
| C5: historical identity | Both checkpoints: no change, no derived table, files byte-identical. gen2 files unchanged. A8 (pre-change code against corrected code): all 15 GET routes byte-identical; recall, ask and repair identical; anticipation identical apart from estate identity, with one Version 0.1 tie-order difference between the two processes |
| C6: reconstruction and reversal | The rebuild from plain dumps reproduces both partitions. Reference policy refused without isolation; with it, every passage is counted; returning to the policy restores the original digests exactly. Literals, units, threads, thread history and earlier events are unchanged; 2 events appended, each with digests. A Version 0.1-built estate with a machine turn: recount logged, evidence plus derived equals the old counts exactly, and the reference policy reproduces the old digest |
| C7: provenance | Source rows unchanged by interrogation and recount; derived products cite the exclusion count; passage views carry the label separately from provenance |
| C8: conservation and seals | ok before and after; designation unchanged; checkpoints 4ae8b7bd… and 514dacfe… |

**Two test expectations were corrected before the passing run, both my own errors.**
- C2 compared the new labelled capacity figure as if it were a count.
- C2b assumed zorblatt exists only in T, but the later experiential passage introduces it in both estates.

**Under the Version 0.1 designation** (informative), every route matches the control except anticipation. Version 0.1's negative list admits the two undeclared passages. That is the reference behaviour; the substrate path, which the adoption makes operational, is fail-closed.

## Migration inventory (read-only)

All 434 estates in this workspace were classified: 74,683 experiential passages, 27 machine-derived and 16 undeclared.

- **Needing a recount:** 19 estates, all test scratch (Stage 5 gates and this round's fixtures).
- **Not needing one:** gen1, gen2, the operational personal estate, both checkpoints, and every live-ingestion, accretion and package estate.

No recount is needed for any estate intended for migration here. Estates outside this workspace should be inspected with `estate/tests/devround3/inventory.py` before adoption.
