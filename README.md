# Plastic Ex Machina

An experimental symbolic learning machine with a conserved literal memory. It is a research prototype by Phillip Somerville, with Chas (ChatGPT) as external reviewer and Claude as implementer.

The machine keeps every text it is given exactly, word for word, with a checkable record of where it came from. It learns by reorganising associations over that record, and it separates what it remembers from what it infers.

## Installation

Use a release package (`PlasticExMachina-<version>.tar.gz`). The repository alone has no estates. Unpack the package:

```
PlasticExMachina-<version>/
  plastic-ex-machina/   the code (this repository at the release commit)
  ESTATES/              education-gen1 (rollback), education-gen2 (operational), OPERATIONAL.json, exports/
  NLTK_DATA/            language data for the classifier
  RELEASE.json          expected checksums for verification
  MANIFEST.sha256       checksum of every file in the package
```

You need Python 3.11 or later (verified with 3.13) and about 2 GB of free memory. Install the dependencies:

```
pip install flask numpy scipy torch safetensors nltk
```

Check the package after copying it, from the package folder:

```
sha256sum -c MANIFEST.sha256
python3 plastic-ex-machina/scripts/verify_release.py          # add --no-ui without Playwright and Chrome
```

## Operation

From the package folder:

```
python3 plastic-ex-machina/app/server.py --education operational --personal ESTATES/personal --nltk NLTK_DATA --host 0.0.0.0 --port 8080
```

Open `http://<address>:8080` in a browser; a tablet on the same network works well. Your personal estate is created in `ESTATES/personal` the first time you start the server.

- **What you can do:** feed it text, recall, ask, repair, teach and correct words, explore associations, and see anticipations. You can also designate conversation turns for conservation, and export the personal estate. Export may be encrypted with a passphrase.
- **Command line:** `estate/pem.py` offers the same operations.
- **Where the estates are found:** the code looks for `ESTATES` beside `plastic-ex-machina/`, or in the folder named by `PEM_ESTATES`.
  - `PEM_DESIGNATION` overrides the path of the designation record.
  - `PEM_ANTICIPATE_MAPS` overrides the path of the anticipation maps.
- **The operational machine** is the last entry of the append-only `ESTATES/OPERATIONAL.json`: education-gen2, the Arm A generator (seed 0), v1 derivation, and substrate anticipation on.
- **Rollback** means appending a new entry (`estate/generation.py`, `designate`). Earlier entries are never edited.
- **Never edit** anything inside `education-gen1` or `education-gen2`. They are sealed, and the machine checks them.

## Architecture and rationale

**Three layers per estate.**
- **Literal layer (append-only).** Every word form and gap string is stored once as a reversible certificate from the bijective quadratic iterator (Encoder A′, seed 0.087801). Every passage is a thread of addresses that rebuilds the original text exactly, and is checked against its checksum.
- **Associative layer (mutable, reconstructable).** This holds symbol threads, type tags and composition counts. All of it can be recounted exactly from the literal record and the recorded teaching.
- **Neural layer (frozen within a generation).** The Arm A generator predicts symbol classes without reading words. It is word-blind by construction.

**Two estates.**
- The education estate is sealed by generation.
- The personal estate grows with experience.

**The substrate** (`estate/substrate.py`, contract pem-substrate/1) serves evidence to faculties through a declared contract (pem-faculty/1). It replays history by event, so a question asked at a past point is answered as the machine stood then.

**Evidence eligibility** (`estate/eligibility.py`, policy pem-eligibility/e1) is explicit, versioned and fail-closed. Conserving a text is not the same as admitting it as evidence:
- Machine-derived or undeclared passages are conserved exactly and can be examined on request.
- They are never counted.

The design separates what was experienced from what is derived, and memory from competence. Each of those can then be checked, reversed or replaced without disturbing the others. The specification is in `docs/ARCHITECTURE.md`, `docs/CONSERVATION.md`, `docs/CONTRACTS.md` and `docs/RECRUITMENT_MODES_CLAUSE.md`.

## Demonstrated capabilities

Each item is a pre-registered result with its record in `docs/`.

- **Exact conservation and restoration:** certificates round-trip; exported estates restore byte-exact, and also from plain-text dumps alone.
- **Arm A, the word-blind generator:** closed positively (`ARMA_RESULTS.md`, `ARMA_CLOSURE.md`).
- **Extractive experiment:** E1 negative; E2, E2s, E3 and E4 met (`EXTRACTIVE_RESULTS.md`).
- **Stage 5 anticipation:** gates A1–A11 passed and activated (`STAGE5_ACCEPTANCE_RESULTS.md`). Anticipation is derived (prospective), never presented as recall.
- **Experiential demonstrations:** Jabberwocky and Humpty Dumpty, kept as checkpoints in `ESTATES/exports`. Teaching words gives them meanings without rewriting the literal.
- **Substrate adoption:**
  - It matches Version 0.1 apart from three approved corrections: past questions answered with the meanings taught by then, deterministic tie order, and evidence eligibility (`SUBSTRATE_ADOPTION_ACCEPTANCE.md`, `I5_CORRECTION_RESULTS.md`).
  - Machine-derived material does not affect experiential counts or predictions.
- **Accretion, 288 passages:** storage grows linearly and modestly; building in steps equals building from scratch; reconstruction is exact (`ACCRETION_RESULTS.md`).

## Known limitations

- **Live ingestion** is productive, but its equivalence to the education build is not established (`LIVE_INGESTION_CLOSURE.md`). A formula-derivation difference remains.
- **Warm interrogation latency** grows faster than the library: about 0.1 s with one personal passage and about 1.3 s with 288. No optimisation has been made.
- **The v2 derivation** (exact spans, quotation and possessive resolution) is implemented and tested in isolation only. No generation uses it (`V2_DERIVATION_DESIGN.md`).
- **Replay, recombination, internal cues and recruitment ledgers** are reserved in the specification and not implemented. There is no dreaming, neural consolidation or predictive scoring. Full conformance with the Recruitment Modes clause is not declared.
- **Retrospective views** (repair, occurrence symbols) use context on both sides. They are labelled retrospective and are not predictions.
- **Development scripts:** the test suites under `estate/tests/` and the scripts under `experiments/` reproduce the development record. They refer to the development workspace's paths and data. The release is checked with `scripts/verify_release.py`.
- **Version 0.1** is preserved as tag `v0.1` (commit ef2bba1) and as `estate/anticipate.py`, the historical reference path.

## Licence

See `LICENSE`. Education texts keep their own licences, which are recorded per source in the estate.
