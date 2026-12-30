# Development round, stages 1–4: acceptance results

31 Dec 2026, under the development programme acceptance. Returned for joint review, together with the v2 derivation design (`docs/V2_DERIVATION_DESIGN.md`) and the accretion protocol (`docs/ACCRETION_PROTOCOL.md`).

**Unchanged:** the operational machine, its designation (3 entries, stage 5 on, gen2, Arm A), Version 0.1's code (no operational file changed since `ef2bba1`), both education seals, both experiential checkpoints and every verdict.

**Not done:**
- no training;
- no predictive scoring;
- no derivation migration;
- no new generation.

## Stage 1: contracts, specification and documentation

| Document | Content |
|---|---|
| `docs/ARCHITECTURE.md` | scope statement, layers, generations, modules, invariants |
| `docs/CONSERVATION.md` | iterator encoding, certificates, verification, reconstruction, export |
| `docs/EXPLORER.md` | grammar, boundary semantics (`w ?` is blind to paragraph-final occurrences; `?w` is complete; `# ?` and `? #` give the paragraph edges, checked against the code), joint provenance, cursors |
| `docs/CONTRACTS.md` | `pem-substrate/1`, `pem-faculty/1`, the frozen `pem-http/0.1`, and the versioning policy |

## Stages 2–4: implementation

These are new files only. The operational code does not use them yet.

| File | Content |
|---|---|
| `estate/substrate.py` | The model-independent substrate. Its sealed resolver core is copied verbatim from `anticipate.py`; the core hashes are equal. It provides the training-partition base, experiential evidence before a cursor with teaching history replayed by event, distributions, literal resolution with attested support, availability, combination with a faculty, and a bounded LRU cache with explicit limits (personal, historical, tokens). |
| `estate/faculty.py` | The `pem-faculty/1` contract, its validation, and three faculties: Arm A, SPR and count-N4. |
| `estate/tests/replay_reconstruct.py` | Exact reconstruction by replaying the conserved history. |
| `estate/tests/substrate_tests.py` | The acceptance suite (results in `estate/tests/devround/`). |
| `experiments/accretion/measure.py` | The measurement harness. |

## Acceptance

All passed.

| Gate | Result |
|---|---|
| **S1**, no faculty loaded | In a fresh process the substrate answers with neither torch nor any model loaded. The evidence distribution sums to 1 (difference below 10⁻⁹), and the unseen mass lies in [0, 1]. Exact and normalised identities are reported side by side. `?w` finds all 3 occurrences of "toves". |
| **S2**, separation is exact | Arm A through the contract equals the operational anticipation on 6 contexts and a historical cursor: every symbol, generator, evidence and lifted value, and every literal with its conditional, overall and attested values. |
| **S3**, contract enforcement | A different inventory, derivation or contract is rejected. Wrong length, non-finite values and an unnormalised distribution are rejected. Abstention is passed through. A word-blind faculty receives no forms; a literal-reading one does. Every request names contract, derivation, inventory, context symbols, cursor and evidence revision. All three faculties normalise (|logsumexp| < 10⁻⁶). |
| **S4**, alternative faculties | SPR and count-N4 each give a prospective anticipation with full provenance. **count-N4 is never lifted:** its lifted values equal its own exactly, with the label "not applied: the faculty is itself derived from substrate evidence". This demonstrates interoperability only, with no performance claim. |
| **S5**, exact reconstruction | A fresh estate was replayed from the conserved literals, the v1 derivation, the event log and the instruction records, for checkpoint 2 and for a scratch estate with teaching (4 passages, 2 thread-history rows). Threads, thread history, postings, type tags, lexemes and symbols are all identical, and both verify. |
| **S6**, historical cursors after teaching | At a cursor before teaching, the substrate gives `brennick` its symbol of that time (`unknown/NN`); now it gives `noun.plant/NN`. |
| **S7**, bounded caches | With limits of 1 personal index, 1 historical index and 600 tokens: 7 interleaved calls across two estates and three cursors are identical to an unbounded cache. Every limit held, and evictions occurred under all three limits. |
| **S8**, writes nothing | Both scratch estates and the operational designation are byte-identical after all substrate and faculty calls. |
| **Harness smoke test** | On dry-run works, increments 1, 4 and 8: every measurement field was produced, incremental construction equalled complete construction at each point, and the full replay was identical. The values are engineering output, not measurements. |
| **Conservation** | ok before and after. Both seals intact. Both checkpoints unchanged (`4ae8b7bd…`, `514dacfe…`). |

## Findings about Version 0.1 (reported; the operational code is not changed)

1. **Historical cursors after teaching.**
   - **Defect:** the operational anticipation (`anticipate.py`) reads current threads even at a historical cursor. So after any teaching, an anticipation at an earlier cursor uses the reassigned symbols (S6: `noun.plant/NN` where `unknown/NN` held at the time).
   - **Impact so far:** none. Teaching has never been used operationally, and gates A5 and A10 had no teaching.
   - **The substrate fixes it** by replaying `thread_history` by event. Adopting the substrate operationally would correct it.
2. **Tie order.**
   - **Defect:** the operational anticipation orders literals of equal probability by Python set order.
   - **Observed:** stable across 4 hash seeds and 5 contexts, so it is latent rather than live.
   - **The substrate breaks ties by literal,** deterministically.
3. **Teaching rewrites associative threads.** It keeps `thread_history`, and literals are never touched. Reconstruction must therefore replay teaching in event order, which `replay_reconstruct` does.

## For joint review

1. **Acceptance of stages 1–4** as built.
2. **Operational adoption of the substrate** in a separate decision: replacing `anticipate.py`'s internals with `substrate.combine(ArmA)`. This would fix findings 1 and 2, and would be verified again by gates A1–A11 and the A8 byte-identity of routes.
3. **The v2 derivation design,** before any generation is built.
4. **The accretion measurement,** run under its fixed protocol after acceptance.
