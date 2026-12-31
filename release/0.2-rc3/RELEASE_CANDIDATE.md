# Final research release candidate: PlasticExMachina-0.2-rc3

**For joint review.** Not merged into `main`; not designated a public release.

- **Tarball:** `PlasticExMachina-0.2-rc3.tar.gz`, 155 MB, **sha256 9be72927d9040f032dcfdf5239afe0e16c79346c0c5cc157f19ba663f3b30b99**
- **Code:** `stage-c` at d701c0db76eefd85432194349fbdf84c91dc76d9 (git archive)
- **Files:** 503, listed in `MANIFEST.sha256`
- **Expected values:** in `RELEASE.json`; unchanged from rc2

Unchanged from rc2: seals gen1 f1ecb119… and gen2 3fbb68ec…, designation 560fb738…, checkpoints 4ae8b7bd… and 514dacfe…, eligibility rules c151ae2a…, sealed core 1e14e387….

## Corrections since rc2, as requested in the review

| Item | Change |
|---|---|
| 1. Localhost | The documented launch now uses the server's localhost default. Trusted-LAN access (`--host 0.0.0.0`) is described separately, and exposing the server to the public internet is explicitly prohibited (no authentication, no encryption) |
| 2. Redistribution review | `THIRD_PARTY_NOTICES.md` is generated from the sealed source table: terms per source, all 194 attributions, how texts were changed, ShareAlike, the OpenStax pinned releases, WordNet licence text, tagger licence, and the open status of the trained weights. It is kept separate from the MIT software licence (`LICENSE`). Unused third-party data (CMUdict, NLTK's Gutenberg samples) is no longer bundled |
| | **Finding:** the Brown Corpus terms conflict. NLTK's corpus README says redistribution is permitted; NLTK's index says non-commercial use. 76 passages (5.2% of words) of both sealed generations come from it, 68 of them in the training partition. Recorded conservatively as non-commercial research and educational use |
| 3. Dependencies | `requirements.txt` pins the tested runtime versions, including `cryptography`, which encrypted export needs and the previous instructions omitted. `requirements-test.txt` covers the optional browser tests. The UI test's browser path can be overridden (`PEM_CHROME`) and falls back to Playwright's Chromium |
| 4. Repeat verification | Each verifier run writes a new `verify-work/<UTC time>/` record; two runs gave two records |
| 5. README | Registered findings, engineering acceptance tests and informal demonstrations are separated. It states that general semantic learning is not demonstrated |
| 6. v0.1 tag | Still to push from Phill's side (see the checklist) |

## Isolated verification

Installed under `/opt`; the whole development workspace was hidden by an empty tmpfs, and the estate-path variables were unset.

| Check | Result |
|---|---|
| Manifest | all 503 files verified before and after both runs |
| Installed versions | equal to the pins |
| Run 1 (full) | V1–V7 all pass, including all 25 interface checks |
| Run 2 (repeat, `--no-ui`) | V1–V5 and V7 pass |
