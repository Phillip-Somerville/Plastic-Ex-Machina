# Plastic Ex Machina

An experimental symbolic machine with a conserved literal memory. It is a research prototype by Phillip Somerville, with Chas (ChatGPT) as external reviewer and Claude as implementer. The code is MIT-licensed; the release package is for non-commercial research and educational use (`NOTICE`).

- **What it does:** keeps every text it is given exactly, with a checkable record of where the text came from. It reorganises associations over that record, and keeps what it has recorded apart from what it derives.
- **What it is not:** a demonstration of general semantic learning or understanding. Its word classes come from WordNet and a part-of-speech tagger. "Teaching" records the classes and definitions an operator supplies. Anticipation is prediction of the next word class, from a frozen generator combined with counts.

## Installation

Use a release package (`PlasticExMachina-<version>.tar.gz`). The repository alone has no estates.

```
PlasticExMachina-<version>/
  plastic-ex-machina/   the code (this repository at the release commit)
  ESTATES/              education-gen1 (rollback), education-gen2 (operational), OPERATIONAL.json, exports/
  NLTK_DATA/            WordNet 3.0 and the averaged perceptron tagger
  RELEASE.json          expected checksums for verification
  MANIFEST.sha256       checksum of every file in the package
```

You need Python 3.11 or later and about 2 GB of free memory. From the package folder:

```
pip install -r plastic-ex-machina/requirements.txt
sha256sum -c MANIFEST.sha256
```

**Tested environment:** Python 3.13.18 on Linux x86_64, with Flask 3.1.3, Werkzeug 3.1.9, numpy 2.5.3, scipy 1.18.1, torch 2.16.0 (a CPU-only build is enough), safetensors 0.8.0, nltk 3.10.4 and cryptography 50.0.1. Exact pins are in `requirements.txt`.

## Running it

From the package folder:

```
python3 plastic-ex-machina/app/server.py --education operational --personal ESTATES/personal --nltk NLTK_DATA
```

Then open `http://127.0.0.1:8080` in a browser on the same computer. By default the server listens only on this computer (localhost).

- **Personal estate:** created in `ESTATES/personal` the first time the server starts.
- **What you can do:** feed it text, recall, ask, repair, teach and correct words, explore associations, and see anticipations. You can also conserve conversation turns, and export the personal estate (optionally encrypted with a passphrase).
- **Command line:** `estate/pem.py` offers the same operations.

**Finding the estates.** The code looks for `ESTATES` beside `plastic-ex-machina/`, or in the folder named by `PEM_ESTATES`. Two further variables override single paths:
- `PEM_DESIGNATION` for the designation record;
- `PEM_ANTICIPATE_MAPS` for the anticipation maps.

**The operational machine** is the last entry of the append-only `ESTATES/OPERATIONAL.json`. Rollback means appending a new entry (`estate/generation.py`, `designate`); earlier entries are never edited. Never edit anything inside `education-gen1` or `education-gen2`: they are sealed, and the machine checks them.

### Access from another device: trusted local network only

The prototype has **no authentication and no encryption**. Anyone who can reach the server can read, change and export the personal estate.

To use it from a tablet or another computer on a private network you trust, start it with `--host 0.0.0.0` (optionally `--port`). Then open `http://<the computer's local address>:8080`. Stop the server when you have finished.

**Never expose the server to the public internet.** That rules out port forwarding, public tunnels and cloud hosting.

## Verifying a release

From the package folder:

```
python3 plastic-ex-machina/scripts/verify_release.py            # add --no-ui to skip the interface checks
```

Each run writes a new record in `verify-work/<UTC date and time>/`, so earlier records are kept, and it can be repeated at any time. It checks:
- the two education seals, the designation and both checkpoints;
- conservation in both generations;
- evidence eligibility against a control estate;
- server and command-line operation;
- that nothing sealed changes during the run.

The interface checks need `pip install -r plastic-ex-machina/requirements-test.txt` and a Chromium-family browser. That can be Chrome at `/usr/bin/google-chrome`, a browser path in `PEM_CHROME`, or `python3 -m playwright install chromium`.

## Architecture and rationale

**Three layers per estate.**
- **Literal layer (append-only).** Every word form and gap string is stored once, as a reversible certificate from the bijective quadratic iterator (Encoder A′, seed 0.087801). Every passage is a thread of addresses that rebuilds the original text exactly and is checked against its checksum.
- **Associative layer (mutable, reconstructable).** This holds symbol threads, type tags and composition counts. All of it can be recounted exactly from the literal record and the recorded teaching.
- **Neural layer (frozen within a generation).** The Arm A generator predicts word classes without reading words.

**Two estates.** The education estate is sealed by generation. The personal estate grows with use.

**The substrate** (`estate/substrate.py`, contract pem-substrate/1) serves evidence to faculties through a declared contract (pem-faculty/1). It replays history by event, so a question asked at a past point is answered as the machine stood then.

**Evidence eligibility** (`estate/eligibility.py`, policy pem-eligibility/e1) is explicit, versioned and fail-closed. Machine-derived or undeclared passages are conserved exactly and can be examined on request, but they are never counted as experience.

These separations keep experience apart from derivation, and memory apart from competence. Each can be checked, reversed or replaced without disturbing the others. The specification is in `docs/ARCHITECTURE.md`, `docs/CONSERVATION.md`, `docs/CONTRACTS.md` and `docs/RECRUITMENT_MODES_CLAUSE.md`.

## What has been shown, and of what kind

### Registered scientific findings

These were pre-registered before scoring, and negative results are reported alongside positive ones.

- **Extractive experiment:** E1 negative; E2, E2s, E3 and E4 met (`docs/EXTRACTIVE_RESULTS.md`).
- **Arm A, the word-blind generator:** closed positively (`docs/ARMA_RESULTS.md`, `docs/ARMA_CLOSURE.md`).
- **Live ingestion:** productive, but its equivalence to the education build was not established (`docs/LIVE_INGESTION_CLOSURE.md`).
- **Accretion over 288 passages,** a pre-registered measurement only: storage grows linearly and modestly, and the cost of new material falls as the library repeats itself (`docs/ACCRETION_RESULTS.md`).
- **Other records:** the Stage C, C+, D and geometry Part I records in `docs/` report their own verdicts.

### Engineering acceptance tests

These test that the machine does what its specification says. They do not test cognitive capability.

- **Conservation:** certificates round-trip, and estates restore exactly, also from plain-text dumps alone.
- **Stage 5 anticipation:** gates A1–A11 (`docs/STAGE5_ACCEPTANCE_RESULTS.md`).
- **The substrate:** gates S1–S8, and adoption G1–G5 against Version 0.1 with three documented corrections (`docs/SUBSTRATE_ADOPTION_ACCEPTANCE.md`).
- **Evidence eligibility:** C0–C8 (`docs/I5_CORRECTION_RESULTS.md`).
- **Release verification:** V1–V7, and the 25 interface checks.

### Informal experiential demonstrations

Jabberwocky and Humpty Dumpty are kept as checkpoints in `ESTATES/exports`. They show that conserving a passage keeps it exact, and that teaching words assigns them operator-supplied meanings without rewriting the literal.

They are illustrations, not evaluations: they show no generalisation beyond the passages involved.

## Known limitations

- **Live ingestion and the education build** are not shown to be equivalent, and a formula-derivation difference remains.
- **Warm query latency** grows faster than the library: about 0.1 s with one personal passage, about 1.3 s with 288. Nothing has been optimised.
- **The v2 derivation** (exact spans, quotation and possessive resolution) is tested in isolation only, and no generation uses it.
- **Reserved, not built:** replay, recombination, internal cues and recruitment ledgers. There is no dreaming, neural consolidation or predictive scoring. Full conformance with the Recruitment Modes clause is not declared.
- **Retrospective views** (repair, occurrence symbols) use context on both sides, so they are not predictions.
- **The server** has no authentication. Use it on localhost or a trusted local network only.
- **Development scripts:** the test suites under `estate/tests/` and the scripts under `experiments/` reproduce the development record. They refer to the development workspace's paths and data. Releases are checked with `scripts/verify_release.py`.
- **Version 0.1** is preserved as commit ef2bba1 (tag `v0.1`) and as `estate/anticipate.py`, the historical reference path.

## Licences and terms of use

**The release package, and the corpus archive in `archives/`, are for non-commercial research and educational use** (see `NOTICE`), because its education estates include Brown Corpus excerpts. Whether the Brown Corpus terms permit this redistribution is unresolved, and the designation does not itself establish permission. Rights holders can reach us through the repository's issues; we will amend or withdraw affected material on request. The **software** itself is under the MIT licence (`LICENSE`). The **bundled data** (education estates, checkpoints and language data) is not, and keeps its own terms, listed with attributions in `THIRD_PARTY_NOTICES.md`:
- Project Gutenberg texts: public domain in the USA.
- Wikipedia and Wikibooks: CC BY-SA 4.0.
- OpenStax: CC BY 4.0, from pinned pre-2026 releases.
- Wikinews: CC BY 2.5.
- WordNet 3.0: its own licence.
- The tagger: MIT.
- Brown Corpus: its terms are unresolved, so treat that material as non-commercial research and educational use only.

The licensing status of the trained weights is not resolved.
