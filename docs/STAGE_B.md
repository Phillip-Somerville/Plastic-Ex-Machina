# Stage B — the estate (29 Dec 2026)

**Closing criterion (proposal):** all export and restoration tests pass from the command line. **Met:** tests 1–7, 9
and 10 pass (`estate/tests/estate_tests.py`); test 8 (host loss) is deferred with hosting, as agreed.

## What was built

| Module | Role |
|---|---|
| `estate/store.py` | The estate format: one SQLite database per layer (`literal.sqlite`, `associative.sqlite`) plus `neural/` |
| `estate/iterator.py`, `estate/canonical/verify.py` | Canonical iterator encoding of literal units (frozen Encoder A′, Encrostic packing) |
| `estate/derive.py` | `normalise_v1` as a function of the conserved literal alone |
| `estate/classifier.py` | Schema v1 classifier (Phase I rules plus the v1 changes) |
| `estate/ingest.py` | Personal estate, ingestion (charter §5), conversation, feedback and designation records |
| `estate/query.py` | Interrogation, retrospective resolution and repair, capacity accounting |
| `estate/seqmodel.py` | The frozen sequence model, inference only (surprise at ingestion) |
| `estate/estate_io.py` | Verification, export (optionally encrypted), exact restoration, rebuild from plain dumps |
| `estate/pem.py` | Command line over all of the above |
| `estate/tests/` | KJV classifier regression; export and restoration tests |

## The estate format

- **Literal layer (append-only).** Sources; passages (provenance, checksum and **literal thread**: the (gap, unit,
  case) addresses of every word occurrence); literal units, each conserved as its **canonical iterator certificate**
  and verified by exact round trip when first written. The readable literal is rebuilt from the thread and
  checked against its SHA-256; it is written in full in every export. Conversations, turns, feedback,
  designations and the event log also live here.
- **Associative layer (mutable).** Schema v1 (rules, classifier checksum, fitted names, frozen type-majority tags);
  symbols; lexemes; for every passage its **symbol threads in both representations** (occurrence and type majority)
  and their alignment to the literal word occurrences; composition counts (S, L, R, L3, R3) for both
  representations as compact posting lists; recruitment; the consolidation queue; benchmark records.
- **Neural layer.** Sequence-model checkpoints as safetensors with their training record, vocabulary and symbol
  maps, and a fixed probe with reference scores. Pickle files are refused.
- **Separate estates.** The education estate is the inherited, read-only education. Each personal estate is its
  own directory that names the education generation and schema it grew on, certifies its own units, keeps its
  own counts, and exports, encrypts and restores on its own. Symbols and lexemes are matched between estates by
  their strings.

## Ingestion (charter §5), measured

One passage: conserved with provenance; units certified and verified; duplicate passages refused (against both
estates); classified with the frozen schema v1 in both representations; counts added; novel configurations
(left three-symbol contexts never counted), uncertain classifications (words unseen in education, no WordNet
class, occurrence differing from type) and predictive surprise (frozen model, prospective symbol bits) reported;
queued for consolidation with reasons. **No weight changes.** A 14-word note takes about 2 seconds, most of it
loading the tagger.

## Export and restoration tests

| # | Test | Result |
|---|---|---|
| 1 | Integrity: every file matches the manifest | Pass (22 files) |
| 2 | Exact restoration: every table identical; queries answer identically | Pass (14 tables) |
| 3 | Derivation: all 1,230 education passages re-derived from literal + frozen schema to identical symbol threads; 53,388 certificates round-trip; counts equal a recount | Pass |
| 4 | Independence from SQLite: the plain dumps alone rebuild an identical estate | Pass |
| 5 | Model reload from safetensors: probe scores identical (max deviation 0.0) | Pass |
| 6 | Round trip in operation: only the new passage, its units, one turn and its feedback differ | Pass |
| 7 | Fork: identical start, same parent, independent divergence | Pass |
| 8 | Host loss | Deferred with hosting |
| 9 | Migration rehearsal v1 → v1.1 (noun.artifact/NN split by word length via `symbol_map`; re-derive, recount) | Pass; literal untouched; resolution on the first 3,000 validation words unchanged (40.87%) |
| 10 | Personal privacy: encrypted export (AES-256-GCM, scrypt), wrong passphrase rejected, no plaintext in the file, restores onto the education estate, no estate files in the repository | Pass |

## Command line

```
export PEM_EDUCATION=… PEM_PERSONAL=… PEM_NLTK=… PEM_MODEL=…/neural/<model>
python3 pem.py create-personal …        python3 pem.py ingest PERSONAL note.txt --title "…"
python3 pem.py lookup light             python3 pem.py passage <id>
python3 pem.py resolve "fn.det/DT|noun.object/NN|fn.role/IN"
python3 pem.py repair "She opened the ___ and walked in."
python3 pem.py capacity                 python3 pem.py verify ESTATE
python3 pem.py export PERSONAL out.pex --passphrase "…"      python3 pem.py restore out.pex TARGET --passphrase "…"
```

## Not in stage B (by the proposal)

The browser interface, native dialogue responses, the contextual retrieval benchmark and the generalisation
tests are stage C and Version 0.1 acceptance work. Conversation, feedback and designation records already
exist in the estate, so dialogue history is portable from its first turn.
