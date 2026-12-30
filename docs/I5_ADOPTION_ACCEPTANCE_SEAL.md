# Seal: I5 correction and substrate adoption acceptance

Accepted by Phill and Chas on 31 Dec 2026: "The reported results satisfy our acceptance requirements. No further acceptance cycle is requested."

This seal covers the acceptance record at commit c2b9e0f (pushed to `stage-c`): the I5 proposal and results, the substrate adoption acceptance (including the combined rerun), Recruitment Modes revision 3, the eligibility policy `pem-eligibility/e1` (rules sha c151ae2a…), the adoption candidate, and every results file of development rounds 2 and 3.

The record is fixed as it stands. Later changes are new records, never edits to these files. Full implementation conformance with Recruitment Modes is not declared.

At the time of sealing, these are unchanged:

- Version 0.1 (`estate/anticipate.py`), retained as the historical reference;
- both education seals, gen1 and gen2;
- both experiential checkpoints, 4ae8b7bd… and 514dacfe…;
- every previous experimental verdict;
- the operational designation, with 3 entries (adoption follows as a separate record).

| File | SHA-256 |
|---|---|
| `docs/I5_CORRECTION_PROPOSAL.md` | `dd49db5d8128d59470ff3fd434f883cf5124cba7e3d5b354dbb6a83668f067cc` |
| `docs/I5_CORRECTION_RESULTS.md` | `b3ce7099a9bfa131b19bfd6124647066e386740aeda5a951ab4df0b9d7829de1` |
| `docs/SUBSTRATE_ADOPTION_ACCEPTANCE.md` | `2cc3a63c52cf872f0672d521f1b4714fae16baa9a9599863a7dab5e412fc83e9` |
| `docs/RECRUITMENT_MODES_CLAUSE.md` | `ac265163ebf1ce3acb02ceb45692b4c3c42f8fd0938a108c36ea6e693ac32e63` |
| `estate/eligibility.py` | `b59bca0e1945289319088ab196182c581e9a8c3076199f2dc251aebbee5f9d87` |
| `estate/anticipate_substrate.py` | `6a7bc72b85872d52f12dcd8e98eeb785c5d0b81552f7f5172faaeff02b82ad3c` |
| `estate/substrate.py` | `9cc39deaeeb9c682db53c38e271c6f25ffc3f8963c797737441c9d00f3fbb072` |
| `estate/tests/eligibility_tests.py` | `d78c5948c6a7bb46cc861c1a166a4af0589dc4e683509b0c593ca7354aaf9ef9` |
| `estate/tests/eligibility_routes.py` | `1c0919481789dd1da594f43aecc2d248b528e19297f976e1542330358516a59a` |
| `estate/tests/adoption_tests.py` | `e9f860c350e5c7ac35d3c1d222c397340c4cdc8651038d97c3ecd1237af7a237` |
| `estate/tests/devround3/a8.py` | `cafa64aa8888eebbda2ee974defa2b3ceb81d25f3e6da1c8ffe82716824430f6` |
| `estate/tests/devround3/a8_routes.json` | `9d42bf77bbbc109e17cf4d7d72f0f7b94ef0ae2ae93232aa464328c12db5ccc1` |
| `estate/tests/devround3/adoption_tests.json` | `8ee48b50eae204f9611e3ced3519c287b0ff1c79933c1174078db5f709f2db2f` |
| `estate/tests/devround3/anticipate_substrate.json` | `23a298445118398b7ae562e7e658cab53e45c3e97c8bf11570be411ec82fe988` |
| `estate/tests/devround3/anticipate_v01.json` | `7fa252353f03fb8dd239743387c7d8972375fdf8cfcf04953f9d18e9b2c2db46` |
| `estate/tests/devround3/derive_v2_tests.json` | `8eafdb6b960d694374a7f7b5b5268ac46c93fefe10fee0e20ab3552933acc513` |
| `estate/tests/devround3/eligibility_routes_substrate.json` | `be2fcbcccab34815caa95a3407402b7f516a814d9f30a4888295a0d6e66a8263` |
| `estate/tests/devround3/eligibility_routes_v01.json` | `37f202d4d7cabbd0f5eace9fe6b51d984de7a3087c8f729a167f6bc1df5977f3` |
| `estate/tests/devround3/eligibility_tests.json` | `b78b77b90def9c14944abcec26a7e35e6fcb6c6f9331e7c84a3c4fd3c85db1fa` |
| `estate/tests/devround3/inventory.json` | `c6466dc8875aca797913a8aac7e2382b7a96dfe7550758e85cabdc532f01a8b8` |
| `estate/tests/devround3/inventory.py` | `ee5e13435ed415492100ffc6e99da3ab2110d20cd39b2b03734d21a97cd8fa61` |
| `estate/tests/devround3/results_ui_ui-op.json` | `5f067b34506d1b468a6702740636332cb93ccf4b4c5a81b802563f629ceb02d8` |
| `estate/tests/devround3/results_ui_ui-sub.json` | `5f067b34506d1b468a6702740636332cb93ccf4b4c5a81b802563f629ceb02d8` |
| `estate/tests/devround3/run_all.log` | `fc53152451b0c8835ba71f14fbf25a31680e30d3454ed5089bbfe8522e79033b` |
| `estate/tests/devround3/run_all.sh` | `66e399bfd99ac21e10f68fc1df7eb011018abad7dc9e0091890a34c6681d98bb` |
| `estate/tests/devround3/substrate_tests.json` | `987148ff57941758cd611ceca59a88619b46eafd6d55bb7b320898fdfde54d5f` |
| `estate/tests/devround2/a8_anticipate.json` | `0f8aef79d30e7d759412925bd86c3ddc5287b09efd9962214819916a13575fea` |
| `estate/tests/devround2/a8_routes.json` | `f15685b0659f64f3f7011c0ca798ccf76be8c487cde4ddf1876c2ab915cfa54d` |
| `estate/tests/devround2/adoption_tests.json` | `c99de31e9d6440299a3ea826467e9080e6a509603553d8db594a2e21322d7350` |
| `estate/tests/devround2/anticipate_substrate.json` | `c848c599f5fbe64c74caa550b7e7cbfdb19849c27bbbbaef4215df880a79e2b6` |
| `estate/tests/devround2/anticipate_v01.json` | `7615b313d4962db2715052554725ff587e5ef66c5bbb3f0db3701a0c5bec2066` |
| `estate/tests/devround2/derive_v2_tests.json` | `af07edece27e02f5cb317c7e7d4c48865e6eb9712aa8df1d8466333d47b90e00` |
| `estate/tests/devround2/recruitment_write_paths.json` | `63d5876759394bb9bff860f61569b785c548e6b796d9a2a301576bf39ce75310` |
| `estate/tests/devround2/results_ui_operational_designation.json` | `5f067b34506d1b468a6702740636332cb93ccf4b4c5a81b802563f629ceb02d8` |
| `estate/tests/devround2/results_ui_substrate_designation.json` | `5f067b34506d1b468a6702740636332cb93ccf4b4c5a81b802563f629ceb02d8` |
| `estate/tests/devround2/substrate_tests.json` | `987148ff57941758cd611ceca59a88619b46eafd6d55bb7b320898fdfde54d5f` |
