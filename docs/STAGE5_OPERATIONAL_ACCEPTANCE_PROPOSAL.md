# Stage 5: operational acceptance proposal (for joint review)

30 Dec 2026. **A proposal only.** Stage 5 stays inactive. Nothing is implemented or activated, and no predictive scoring, training, classifier change or formula normalisation is part of it.

## 1. Basis, stated plainly

- **What was demonstrated.** On genuinely new text, the live route was productive. Acquisition, relevance (including on previously known words), lift and the neural contribution were all met, and every direction held in leave-one-work-out.
- **What was not established.** Registered equivalence to the admission route. The availability gate failed through a probe defect, and L5 was not met.
- **What remains.** The formula derivation difference stays as it is. Live (personal-rule) threads tokenise formulas differently from the conserved corpus-rule threads, and nothing in this proposal changes that.

Acceptance of stage 5 would therefore rest on productivity and engineering integrity, not on equivalence. Every output will say so in its provenance.

## 2. What stage 5 adds

One read-only prospective faculty, **anticipation**. At a cursor in the operator's personal estate, it gives:

- **Symbolic anticipation:** p(z), from Arm A's distribution over the next symbol, lifted by conserved evidence with the sealed lift (λ = 0.5).
- **Literal resolution:** the ranked literals given each symbol, from the sealed six-level ladder (D = 0.75, Witten–Bell base, normalised spelling model).
- **Provenance:** the evidence windows behind each item, through the explorer.

It would be reachable from a new `/api/anticipate` route, a `pem.py anticipate` command and a UI pane. Each output is labelled **prospective and derived**, never as recall.

**Not changed:**
- ingestion;
- the surprise score, and its 6.0 threshold;
- the queue;
- teaching;
- classification;
- the existing retrospective `resolve` and `repair`;
- every conserved store.

## 3. Configuration (fixed; no parameter optimisation)

**The sealed configuration is used exactly:**
- the ladder, D = 0.75 and the Witten–Bell base;
- the spelling model and the alphabet;
- λ = 0.5;
- the generator, Arm A seed 0 (`a691f232…`, the operational designation).

**How the code is carried over.** The resolver and lift functions are copied into `estate/anticipate.py`. Operational code does not import the experimental harness. An equality gate (gate A1 in section 4) binds the copy to the sealed code.

**Evidence:**
- the education **training partition** (956 passages), as validated;
- plus the personal passages ingested before the cursor, in event-id order.

Whether to widen the education evidence to all of `education-gen2` is a separate decision, **D-E** (recommended: no, because it was not tested).

**Configuration hash.** Every output records a hash of the configuration.

## 4. Acceptance gates

These are engineering only, with no new predictive scoring. Conservation and both seals are checked before and after each gate run.

| | Gate | Pass condition |
|---|---|---|
| **A1** | Code identity with the sealed resolver and lift | The operational copy, fed the sealed conserved threads, reproduces the sealed Arm A per-target arrays (C1, C2, C2s, C3 and the symbol components) exactly. This recomputes sealed values; nothing new is scored. |
| **A2** | Boundary-complete availability through the actual explorer interface | Immediately after each ingest (scratch estates, dry-run material), each newly met literal is checked with the single constrained open slot `?w`, which matches every occurrence wherever it falls in a paragraph. Its window count must equal the literal's occurrences in the thread. Mid-paragraph, paragraph-initial, paragraph-final, single-token-paragraph and passage-final cases are each constructed and checked. Checked on a retained estate: `?whisk` gives 1 window where `whisk ?` gave 0. |
| **A3** | Immediate evidential update to extraction | After each ingest, anticipation's acquisition index has gained exactly that passage's contributions: the (ladder key, filler) multiset and the symbol assignments of its stored thread. Every other key is unchanged, and the next anticipation call uses it with no restart. |
| **A4** | Immediate evidential update to the symbolic lift | At fixed probe contexts, p_E(z) after an ingest equals a recomputation from scratch over the new evidence, bit for bit. Before the ingest it equals the old value. |
| **A5** | Historical cursor integrity | Anticipation at a cursor (event id e) uses only passages with event id below e. Its output, hashed, is identical when recomputed after any number of later ingests. The thread snapshot equals the stored thread, and no type symbol changes across passages. |
| **A6** | Cache invalidation | The training-base cache is keyed by the generation seal and the generator checksum. The acquisition index is keyed by the personal estate's last event id and binding. Any change rebuilds it: a new ingest, a change of designation or binding (rollback), a restored estate, or an altered seal. Tests cover each trigger, and a stale cache is never served. |
| **A7** | Exact conservation | Anticipation writes nothing to any estate or generation. The conservation check, both seals and the designation are unchanged across all gates. Cache state lives only in memory, outside the conserved stores. |
| **A8** | Activation off means identical behaviour | With stage 5 off, the full existing regression suites pass unchanged: estate, migration, teach, recruit, explore and UI. Every existing route gives byte-identical responses with the faculty off, before and after it is installed. |
| **A9** | Provenance | Each output records generation, generator sha, configuration hash, evidence cursor (event id), evidence counts and the label "prospective, derived; live route productive, equivalence to admission not established". An output kept in a dialogue turn is stored as machine-derived with this provenance, never as literal. |
| **A10** | Reversibility and rollback | See section 5. |
| **A11** | Resource bounds (descriptive) | Index memory and latency are measured on the four retained experimental estates, read-only. Library-size monitoring and the prospective management of procedural weights stay deferred. |

## 5. Activation, provenance and rollback

- **Activation is an append-only entry** in `OPERATIONAL.json`: `reciprocal: on`, with the configuration hash and the reason. Deactivation is a later entry with `reciprocal: off`. Earlier entries are never edited.
- **The faculty runs only when the current entry is `on`.** Its personal-estate `bind` events record the activation state.
- **Rollback:**
  - Setting stage 5 off restores the present machine exactly (gate A8).
  - Rolling the generation back to `education-gen1` disables anticipation, because the faculty is defined only for its validated generator, Arm A.
  - Either way, no personal experience is discarded and no recorded output is rewritten.

**Drill:** off → on → anticipate → ingest → anticipate → off → on, on a scratch estate. At every step the gates hold, and the outputs recorded while it was on keep their provenance.

## 6. Explicit acknowledgements

- **Equivalence between the live and admission routes was not established.** The availability gate failed through a probe defect, and L5 was not met.
- **The formula derivation difference remains, unharmonised.** For passages with formulas, the symbolic stream the generator sees differs from what the corpus rule would give.
- **All effect sizes are from the registered experiments.** Stage 5 acceptance adds no new predictive evidence.

## 7. Decisions requested

1. **D-E, education evidence scope:** training partition only (recommended, as validated) or all of gen2.
2. **Surfaces:** API, command line and a UI pane (recommended), or a subset.
3. **Gates:** acceptance of A1–A11 as the conditions for activation.
4. **Implementation:** authorisation to implement and run the gates with stage 5 off, then return results before any activation.
