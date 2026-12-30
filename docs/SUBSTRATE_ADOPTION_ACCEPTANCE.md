# Substrate adoption: migration acceptance results

**Status: acceptance results only. The operational designation was not changed.**
`OPERATIONAL.json` still has 3 entries (sha 9e45679c…), and the current entry is gen2 / Arm A / reciprocal on, with no `anticipation` field, so the Version 0.1 path (`estate/anticipate.py`, unchanged) still serves.

## What is proposed

- **New file:** `estate/anticipate_substrate.py`. It has the same API and response shape as `anticipate.py`. It runs the substrate (pem-substrate/1), with Arm A served through pem-faculty/1. Its sealed core is copied verbatim from `anticipate.py`, and `CORE_SHA256` is asserted equal at import.
- **Switching paths:** a designation entry may carry `anticipation: "substrate"`. Without that field the Version 0.1 path runs. The field is not carried forward to later entries.
- **Dispatch:** `app/server.py` and `estate/pem.py` choose the implementation from the current designation entry.
- **Adoption, if accepted:** one new designation entry with `anticipation: "substrate"`. Arm A, v1, the sealed resolver configuration and gen2 are all kept. Rollback means appending an entry without the field.

## Approved exceptions to byte identity

These are the only differences from Version 0.1. Each one is tested explicitly.

1. **Historical cursor after teaching.** Version 0.1 classified a historical context with the current symbols. The substrate replays teaching by event and uses the symbols in force at the cursor. This also covers the context's own classification, which uses the instruction state at the cursor.
   - The evidence revision keeps the Version 0.1 formula, except when an admitted passage was reassigned before the cursor. In that case the revision is bound to the symbols.
2. **Deterministic tie order.** Literals with equal conditional probability are now ordered by literal. In Version 0.1 their order depended on set iteration, and so on the hash seed.
3. **`state.implementation`.** A new field naming the implementation.

4. **Evidence eligibility (I5, approved 31 Dec 2026).** Conserved passages that are not evidence (machine-derived or undeclared under `pem-eligibility/e1`) no longer count anywhere. This is effective only for estates holding such passages; none of the sealed or checkpoint estates do. New labelled fields appear only where a passage is not evidence or on explicit request, and the substrate declaration names the policy. These are legitimate additions; unaffected outputs are identical.

## Version 0.1 findings

- **F1. Historical cursors use current symbols after teaching.** Exception 1 corrects this.
- **F2. Tie order depends on set order.** This was seen in the gates: G1 found 6 tie-order differences in one run and 10 in another. In A8, two Version 0.1 processes gave different orders on one context (unknown/NNS, four literals tied at 7.15e-5). Exception 2 corrects this.
- **F3. The historical cache is keyed without symbols.** After teaching, a cached historical index is served stale. Cached and uncached Version 0.1 then disagree at the same cursor (G2: unknown/NN against noun.plant). The substrate binds its cache key to the symbols.
- **F5. Negative-list exclusion.** Version 0.1 anticipation excludes only `dialogue:machine`, so it admits undeclared provenance. Every other Version 0.1 reader counted conserved machine turns as well (I5). Exception 4 corrects both.
- **F4. Teaching rewrites threads.** Exact reconstruction must therefore replay ingests and teach events in event order. The substrate does this.

## Results

Files are in `estate/tests/devround2/`.

| Gate | Result |
|---|---|
| G1: equivalence without teaching, 46 comparisons (23 contexts × now and a historical cursor) | 36 identical, ids included; 10 differ in tie order only; 0 other differences |
| G2: historical cursor after teaching (exception 1) | Before teaching: unknown/NN. Afterwards the present cursor gives noun.plant/NN and a historical cursor keeps the earlier reading. Matches uncached Version 0.1 before teaching and differs after, as approved |
| G2b: current cursor after teaching | Values equal Version 0.1; revision bound to the symbols |
| G3: historical reproducibility | Identical before teaching, after teaching, after cache eviction, and after export plus in-place restore. Restored elsewhere: same values, with a different estate identity by design |
| G4: tie order | Identical under hash seeds 1, 2 and 3 |
| G5: nothing written | Designation unchanged |
| Stage 5 gates A1–A7, A9, A10 | ALL PASS on the substrate path and ALL PASS on Version 0.1 |
| A8: route byte identity, pre-change code (fd149d3 worktree) against new code, operational designation | All 15 GET routes byte-identical. `/api/anticipate`: values identical, apart from the estate identity of the separate scratch restores (and so the anticipation id), plus one F2 tie-order difference between two Version 0.1 processes |
| Substrate gates S1–S8 | ALL PASS |
| Regressions on gen2 | Estate tests 1–11 pass (8 deferred, as before). Migration, teach, recruit and explore suites all pass |
| UI acceptance, 25 checks | Pass under a scratch substrate designation and under the operational designation. No page errors |
| Conservation and seals after all runs | ok; checkpoints 4ae8b7bd… and 514dacfe… unchanged |

**One test expectation changed.** A10 expected the operational CLI to abstain, but that test predates activation. It now expects whatever the designation actually provides.

## Process notes

- Two `anticipate_tests` runs in parallel exceeded the 8 GB memory limit and were killed. Both were rerun one at a time. The killed directories were moved aside.
- During the UI run, the operational-designation server I had started could not bind to its port. An earlier server of mine, running the same code, designation and scratch estate, was still on that port and answered instead. That server was then stopped.

## Combined rerun with the I5 correction (31 Dec 2026)

All suites passed in one sequential run (`estate/tests/devround3/run_all.log`).

| Suite | Result |
|---|---|
| Eligibility C0–C8 and the routes under the substrate designation | ALL PASS |
| Adoption G1–G5 | Pass. G1: 37 identical, 9 tie-order only, 0 other |
| Stage 5 gates, substrate and Version 0.1 paths | ALL PASS on both |
| Substrate S1–S8 | ALL PASS |
| v2 T1–T7 | ALL PASS |
| Regressions | Estate tests, migration, teach, recruit and explore all pass |
| A8: pre-change against corrected code | GET routes byte-identical; recall, ask and repair identical |
| UI, 25 checks | Pass under both designations, with no page errors |
| Conservation and seals | ok before and after; designation unchanged |

The committed regression results files were restored after the run.
