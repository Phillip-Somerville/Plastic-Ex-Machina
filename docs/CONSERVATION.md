# Conservation: the iterator and the literal layer

## The canonical encoding

Each literal unit (a word form, gap string or irregular-case form) is conserved as its **packed reconstruction certificate**. The certificate is produced by the bijective quadratic iterator (Encoder A′), on the exact integer lattice, from seed 0.087801:

```
N (16 bits) | exit - A (39 bits) | jHang + 1 (2 bits) | |J| flags (N - 2 bits) | last | esc
```

- The format is exactly that of the Encrostic database (`packCert` / `unpackCert`).
- The arithmetic is the frozen reference `estate/canonical/verify.py`, imported unchanged; its SHA-256 is checked on load.
- Every unit is encoded from the canonical seed, so its record is context-free: a word is stored once.
- Decoding must close on the canonical seed and re-encode to the same certificate.

## Passages

A passage is stored as:
- its literal SHA-256;
- a **literal thread** of (gap, unit, case) addresses, which rebuilds the exact literal.

The readable text is a view rebuilt from the thread, and is written into every export.

## Verification

`estate_io.verify(root)` checks, for an estate:
- every unit certificate round-trips;
- every passage rebuilds to its SHA-256;
- postings equal a recount.

The standing conservation check (`scripts/conservation_check.py`) adds:
- the generation seal;
- `verify.py` against its manifest;
- the checksums of the frozen checkpoints.

## Reconstruction of everything derived

`estate/tests/replay_reconstruct.py` rebuilds a personal estate into a fresh estate. It uses only four sources:
- the conserved literals;
- the v1 derivation;
- the event log;
- the instruction records.

It re-executes ingests and teaching in event order, then compares every derived table: threads, thread history, postings, type tags, lexemes and symbols. Gate S5 confirms exact equality, including an estate with teaching.

## Export and restore

`pem.py export` writes a manifest-checked bundle, optionally encrypted. `pem.py restore` rebuilds it exactly. A rebuild from plain dumps alone (`rebuild_from_dumps`) shows independence from SQLite.
