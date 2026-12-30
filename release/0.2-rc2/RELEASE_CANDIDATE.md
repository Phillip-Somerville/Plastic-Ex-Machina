# Release candidate PlasticExMachina-0.2-rc2

**For joint review.** Not merged into `main`; not designated a public release.

- **Tarball:** `PlasticExMachina-0.2-rc2.tar.gz`, 160 MB, sha256 a677adcd3a1bd44fb648b19aed2a66a6f9eb7e0b90b7417db1035bd2b9bec2ad
- **Code:** branch `stage-c` at 1efcc61c784b6860d36f8519d7db90ea69f453e7, taken with `git archive`
- **Files:** 510, listed in `MANIFEST.sha256`
- **Expected values:** in `RELEASE.json`

## Contents

| Item | What is included |
|---|---|
| `plastic-ex-machina/` | the code |
| `ESTATES/education-gen1` | sealed; rollback only |
| `ESTATES/education-gen2` | sealed; operational |
| `ESTATES/OPERATIONAL.json` | 4 entries; current: gen2, Arm A seed 0, v1, reciprocal on, anticipation substrate |
| `ESTATES/exports/` | the two experiential checkpoints, Jabberwocky 4ae8b7bd… and Humpty Dumpty 514dacfe… |
| `NLTK_DATA/` | language data for the classifier |
| `RELEASE.json` | expected checksums |
| `MANIFEST.sha256` | checksum of every file |
| `README.txt` | short pointer to the README |

No personal estate is included.

## Release steps

| Step | Result |
|---|---|
| 1. Preserve Version 0.1 | Tag `v0.1` created on ef2bba1. Pushing it was refused by this session's GitHub proxy (HTTP 403, a permission refusal), so the tag exists locally only and needs pushing from an authorised machine |
| 2. Portability | `estate/paths.py`: estates found through `PEM_ESTATES`, else `ESTATES` beside the code; `PEM_DESIGNATION` and `PEM_ANTICIPATE_MAPS` still override. No workspace path remains in the runtime code (app, estate, corpus). `anticipate.py`: only its maps line changed; its sealed core hash is unchanged |
| 3. Isolated build and installation | Installed under `/opt`, outside the development workspace. Verified inside a mount namespace where the whole workspace is an empty tmpfs, so the original estates were unreachable; overriding variables unset |
| 4. Top-level README | Installation, operation, architecture and rationale, demonstrated capabilities, known limitations |
| 5. Checks against the packaged candidate | `scripts/verify_release.py`: all pass (212 s) |

## Verification results

The manifest check passed for all 510 files before verification, and again for the sealed and code files afterwards.

| Check | Result |
|---|---|
| V1 environment | estates resolve to the release; Python 3.13.18, Linux |
| V2 seals | gen1 f1ecb119… and gen2 3fbb68ec… match; designation 560fb738… with 4 entries; checkpoints, eligibility rules and sealed core hash match |
| V3 conservation | every certificate round-trips and every posting equals a recount in both generations (53,388 units, 1,230 passages each); both checkpoints restore and verify, with no change under the policy |
| V4 eligibility | a conserved machine turn and an undeclared passage leave lookup, passage lists, anticipation (every value, including unseen mass) and word counts identical to a control; both stay conserved, labelled and interrogable |
| V5 operation | server on the operational designation: anticipation active through the substrate, prospective; recall, ask, teach, ingestion, conserving a turn (labelled machine-derived), export and verify all work; the command line answers through the substrate |
| V6 interface | 25 of 25 checks; no page errors |
| V7 integrity | no sealed file changed during verification |

## Faults found and corrected during preparation (kept on record)

- **rc1 build:** the first build attempt wrote `__pycache__` into the release and failed on its final summary print. It was set aside, and the builder now writes no bytecode.
- **rc1 verification:** all checks passed except V4. The verifier compared passage lists by passage id, but each estate assigns its own ids; the eligibility comparisons themselves (lookup, anticipation, counts) were equal. The verifier now compares by literal checksum, and rc2 was built with that fix. The rc1 log is `rc1_isolated_verification.log`; rc1 is set aside, not deleted.
- **Seal reference:** the reference saved at adoption (`estate/tests/adoption/seals_after.json`) is the check's own output, including its `ok` field, so it fails as a comparison reference. The seals themselves are unchanged. A corrected reference, `estate/tests/adoption/seals_reference.json`, is added alongside; the adoption record is not edited.
