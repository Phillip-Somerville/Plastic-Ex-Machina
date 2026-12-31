# Plastic Ex Machina 0.2: research demonstrator

An experimental symbolic machine with a conserved literal memory. This is the complete working demonstrator: the code, the sealed education estates, two experiential checkpoints and the language data, ready to run on one computer.

**Terms of use.** The code is MIT-licensed. The release package is for **non-commercial research and educational use**: its education estates include Brown Corpus excerpts, whose redistribution terms are unresolved. That designation does not itself establish permission. See `NOTICE` (with a contact for rights holders) and `THIRD_PARTY_NOTICES.md`.

## Download

| Item | Value |
|---|---|
| Archive | `PlasticExMachina-0.2.tar.gz` (155 MB) |
| SHA-256 | `c0353c662e72a99cb0d24971fe26edd347ee7261d154e4d0ee767d6e63fcaa75` |
| Code | commit d69bd4b9691c0f1621b9497a0caa9c46f62bf389 |

## Installation

You need Python 3.11 or later and about 2 GB of memory.

```
tar xzf PlasticExMachina-0.2.tar.gz && cd PlasticExMachina-0.2
pip install -r plastic-ex-machina/requirements.txt
sha256sum -c MANIFEST.sha256
python3 plastic-ex-machina/scripts/verify_release.py --no-ui
python3 plastic-ex-machina/app/server.py --education operational --personal ESTATES/personal --nltk NLTK_DATA
```

Then open http://127.0.0.1:8080. The server has no authentication: use it on this computer, or on a private network you trust, and never on the public internet. Full instructions are in `plastic-ex-machina/README.md`.

## What it contains

**The operational machine:**
- education-gen2, sealed;
- the Arm A word-blind generator, seed 0;
- v1 derivation;
- substrate anticipation, on;
- evidence eligibility policy pem-eligibility/e1, fail-closed.

**Also included:**
- education-gen1, sealed, for rollback;
- the Jabberwocky and Humpty Dumpty checkpoints.

**Previous version:** Version 0.1 is preserved as tag `v0.1`.

## Records

The pre-registrations, results, negative findings, acceptance tests and seals are in `docs/`. The release verification records are in `release/0.2/`.

The README separates three kinds of record:
- registered scientific findings;
- engineering acceptance tests;
- informal demonstrations.

General semantic learning is not claimed.
