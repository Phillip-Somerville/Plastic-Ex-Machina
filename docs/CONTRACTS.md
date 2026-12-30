# Interface contracts

## Versioning policy

Each interface carries a contract identifier. An additive change (a new optional field) keeps the identifier. A change to the meaning or shape of an existing field needs a new identifier, and the old one stays served until it is retired by a recorded decision.

## pem-substrate/1 (`estate/substrate.py`)

**Needs:** no numerical faculty and no torch. Read-only.

**Declaration** (`Substrate.declaration()`): `contract`, `derivation` (`v1`), `inventory_sha256` (SHA-256 of the 869-symbol inventory as a JSON list), `inventory_size`, `core_sha256` (the sealed resolver core), `ladder`, `D`, `lift_lambda`, `education_evidence`, `personal_evidence`.

**Context** (`Substrate.context(text=...)`, or `forms=` with `symbols=`): `forms`, `lexemes`, `symbols`, `keys` (the six ladder contexts).

**Distribution** (`Substrate.distribution(ctx, cursor=None, top_symbols, top_literals)`):

| Field | Meaning |
|---|---|
| `symbols[].symbol` | `sem/syn` |
| `symbols[].evidence` | conserved symbolic distribution p_E(z). It sums to 1 over the inventory (`evidence_sum`) |
| `symbols[].unseen_literal_conditional` | mass within z reserved for a literal not yet seen |
| `symbols[].literals[]` | `literal` (exact form); `normalised` (derived lexical identity, **not** a claim of semantic equivalence); `conditional` = P(w \| z, context); `attested` = conserved counts at each ladder level `{level, context, education_training, personal}`; `support` (attested or smoothed) |
| `provenance.evidence` | `generation_seal_sha256`, `education_training_passages`, `estate_identity`, `evidence_revision` (hash of the admitted passages and their symbols at the cursor), `passages`, `machine_derived_excluded`, `cursor` (ingest event id, exclusive) |
| `state` | descriptive only, not part of the result: index build, cache limits and counters |

A literal with no attested occurrence is a smoothed inference. No conserved occurrence is ever attributed to it.

**Availability** (`Substrate.availability(literal)`): occurrences by estate through `?w`.

**Combination** (`Substrate.combine(faculty, ctx, cursor)`): applies the sealed lift and resolution to a faculty's distribution (see below).
- **Overall probability:** each literal also has `overall` = P(z) × conditional.
- **Provenance:** names the substrate, the faculty declaration, the lift applied, the context and the evidence.
- **Binding:** `anticipation_id` binds model, core, context, evidence revision, cursor, estate, seal and lift.

**Cache:** `EvidenceCache(max_personal, max_historical, max_tokens)`, an LRU with explicit limits. Eviction never changes an answer.

## pem-faculty/1 (`estate/faculty.py`)

**Declaration:** `contract`, `name`, `model_sha256`, `architecture`, `derivation`, `inventory_sha256`, `reads_literals`, `uses_substrate_evidence`, `trained`.

**Request:** `contract`, `derivation`, `inventory_sha256`, `symbols` (the context's symbol sequence), `cursor`, `evidence_revision`, and `forms` **only if** the faculty reads literals.

**Response:** `logp`, a list of K log-probabilities in inventory order; or `abstained` with a reason.

**Enforced by the substrate:**
- **Compatibility:** a different contract, derivation or inventory is rejected (`IncompatibleFaculty`).
- **Validity:** a wrong length, non-finite values, or |logsumexp| > 1e-6 is rejected (`InvalidDistribution`).
- **Evidence:** a faculty that declares `uses_substrate_evidence` is **not lifted**, so the same evidence is never counted twice.

**Implementations:**

| Faculty | reads_literals | uses_substrate_evidence |
|---|---|---|
| Arm A (`sym_type_s0_n3000`) | false | false |
| SPR (`spr_type_s0_n3000`) | true | false |
| count-N4 | false | true |

## Version 0.1 HTTP and CLI (frozen as `pem-http/0.1`)

The 20 routes of `app/server.py` and the commands of `estate/pem.py`, as at `ef2bba1`.
- Their responses were byte-identical across the stage 5 change for every read route (gate A8).
- They are unchanged in this round.
- Exposing the substrate over HTTP would be a new contract (`pem-http/0.2`), added beside the old one, and only on acceptance.
