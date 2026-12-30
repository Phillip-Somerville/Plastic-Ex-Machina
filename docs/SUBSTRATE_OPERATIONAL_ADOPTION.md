# Operational adoption of the separated substrate

**Authorised** by Phill and Chas on 31 Dec 2026, after acceptance of the sealed combined I5 correction and substrate adoption record (eb3fdc3).

## Designation

`OPERATIONAL.json` now has 4 entries; the first three are byte-identical to before. The new entry:

| Field | Value |
|---|---|
| education | education-gen2 |
| generator | sym_type_s0_n3000 (Arm A seed 0, sha a691f232…) |
| reciprocal | on |
| anticipation | substrate |

- **Implementation:** the substrate (pem-substrate/1), with Arm A through pem-faculty/1, v1 derivation, and evidence eligibility `pem-eligibility/e1`.
- **Timestamp:** the entry is stamped in UTC (+0000, the workspace clock); earlier entries are +1100.
- **Rollback:** append an entry without the `anticipation` field; Version 0.1 then serves.
- **Recount:** none needed. The migration inventory shows that no operational or checkpoint estate holds a passage that is not evidence.

## Post-adoption checks

All checks ran on scratch restores of checkpoint 2 under the operational designation. Results are in `estate/tests/adoption/`.

| Check | Result |
|---|---|
| Server | Anticipation active; replies prospective with implementation `substrate (pem-substrate/1) with Arm A through pem-faculty/1`; recall answers |
| CLI (`pem.py anticipate`, operational) | prospective, substrate implementation |
| UI | 25 of 25 checks pass; no page errors |
| Stage 5 gates on the adopted path | ALL PASS |
| Eligibility C0–C8 | ALL PASS |
| Conservation | ok before and after |
| Generation seals | gen1 f1ecb119…, gen2 3fbb68ec…; unchanged against the reference |
| Experiential checkpoints | 4ae8b7bd… and 514dacfe…, unchanged |

The designation sha changed from 9e45679c… to 560fb738…, by the appended entry only. The new seal reference is `estate/tests/adoption/seals_after.json`.

Version 0.1, both education seals, both checkpoints and every previous experimental verdict are preserved.
