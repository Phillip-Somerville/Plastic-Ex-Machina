# Plastic Ex Machina: architectural specification and scope

Version 0.1 reference, with the substrate interfaces of the 2027 development round. 31 Dec 2026.

## Scope

Plastic Ex Machina is **a conserved literal memory with plastic experiential organisation, reciprocally accessible to numerical intelligence.** It does three things:
- conserves experience exactly;
- derives mutable procedural weights from it;
- makes that experience recruitable by a numerical faculty without retraining it.

**Demonstrated:** the loop of literal experience, procedural evidence and prediction is closed.
- Acquisition, relevance, lift and neural contribution were all met.
- A word-blind generator was educated.
- Live ingestion is productive.

**Not demonstrated, and not claimed:**
- general symbolic procedural learning;
- relational abstraction;
- semantic comprehension;
- indefinite improvement;
- superiority to contemporary language models;
- registered equivalence of live ingestion to admission.

**Deliberately complementary to large language models.** The substrate's purpose is to improve intelligence's relationship with memory, not to reproduce intelligence procedurally.

## Layers

| Layer | What it holds | Mutability |
|---|---|---|
| **Literal** (`literal.sqlite`) | Sources; passages with literal SHA-256 and literal thread; literal units, each conserved as its canonical iterator certificate; conversations, turns, feedback, designations, instructions; the event log | Append-only. No row is ever rewritten. |
| **Associative** (`associative.sqlite`) | Derivation schema; symbols; lexemes; per-passage threads (occurrence and type symbols, alignment); thread history; type tags; postings (S, L, R, L3, R3); queue; entry components | Mutable, but always reconstructable exactly from the literal layer (see below) |
| **Neural** (`neural/`) | Frozen symbolic generators (safetensors and JSON, maps, probe) | Unchanged in operation |

Integer identifiers are database addresses only. The conserved form of a literal unit is its certificate.

## Generations and estates

- **An education generation** is a sealed estate (`FROZEN.json`). gen1 holds SPR; gen2 holds Arm A and the SPR comparison instrument, with stores byte-identical to gen1.
- **A personal estate** is the operator's own: created against a generation, exportable, restorable, never custodied.
- **The operational designation** (`OPERATIONAL.json`) is append-only. Its current entry names the generation, generator and stage 5 state. Personal estates record each change as an appended `bind` event.

## Modules

| Concern | Module |
|---|---|
| Iterator, certificates, conservation | `estate/iterator.py` (`canonical/verify.py` frozen, hash-checked), `estate/store.py` |
| Derivation (v1) | `estate/derive.py`, `estate/classifier.py` |
| Ingestion, provenance, binding | `estate/ingest.py` |
| Teaching and reinterpretation | `estate/teach.py`, `estate/reinterpret.py` |
| Exploration (patterns, cursors, joint provenance) | `estate/explore.py` (see `docs/EXPLORER.md`) |
| Queries | `estate/query.py` |
| **Substrate** (model-independent): evidence, distributions, resolution, support, availability, bounded cache | `estate/substrate.py` (contract `pem-substrate/1`) |
| **Faculty contract** and implementations (Arm A, SPR, count-only) | `estate/faculty.py` (contract `pem-faculty/1`) |
| Operational anticipation (Version 0.1, unchanged) | `estate/anticipate.py` |
| Generations and designation | `estate/generation.py`, `estate/build_generation.py` |
| Export, restore, verify | `estate/estate_io.py` |
| Reconstruction by replay | `estate/tests/replay_reconstruct.py` |
| Interfaces | `app/server.py` (HTTP), `estate/pem.py` (CLI) |

Contracts are in `docs/CONTRACTS.md`, and conservation in `docs/CONSERVATION.md`.

## Invariants

1. **Literal conservation.** Every literal reconstructs byte for byte from its units, and every unit's certificate round-trips through the frozen iterator.
2. **No rewriting.** No literal row is rewritten. A new interpretation is added beside the old one, never in place of it.
3. **Reconstructability.** Every derived weight can be rebuilt exactly from the literals, the versioned derivation, the event log and the instruction records.
4. **Historical reproducibility.** Evidence at a cursor uses only experience before it, with the symbols that stood at that time.
5. **Separation.** Machine-derived output is never experiential evidence.
6. **Read-only interrogation.** Exploration, the substrate and faculties write nothing.
7. **Independence.** Personal estates are independently owned and restorable. Hosting is not custodianship.
8. **Verdicts preserved.** Architectural evolution never destroys experiential history or overturns an earlier verdict.

## Version 0.1 and the development round

- **Version 0.1 is preserved unchanged** as the original operational reference (`ef2bba1`).
- **The substrate and faculty modules are additions.** The operational machine does not yet use them; switching it over is a separate acceptance.
- **Arm A stays on derivation v1.**
