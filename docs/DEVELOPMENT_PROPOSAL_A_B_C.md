# Plastic Ex Machina: development proposal for work packages A, B and C

31 Dec 2026. A read-only architectural and engineering assessment, for joint review before any implementation.

Nothing was changed: no training, scoring, experimental run or derivation migration, and no modification of the operational machine. Version 0.1 (`ef2bba1`, now also on `main`), both education generations, the operational designation and both experiential checkpoints are preserved as they are.

**Classes used throughout:**
- **E**, essential for release;
- **D**, desirable;
- **S**, speculative research, deferred.

## Work package A: Delineation

**Purpose:** how conserved literals are derived into lexical and symbolic representations.

### A.1 Existing capabilities

| Capability | Where |
|---|---|
| Normalisation of the derived text (quotes, dashes, URLs, brackets) | `estate/derive.py` (`normalise_v1`) |
| Corpus rule (formulas become `<FORMULA>`) and personal rule | `estate/derive.py` (`derive`, `derive_personal`) |
| Tokenisation, clitic splitting, case folding | `estate/classifier.py` (`tokenize`, `fold`) |
| Occurrence and type symbols (WordNet sense with Penn tag; unknown words by suffix tag) | `estate/classifier.py` (`symbol`, `suffix_tag`) |
| Taught symbols affecting retrospective classification only | `estate/teach.py`, `ingest.type_symbol` |
| Reinterpretation history | `estate/reinterpret.py` |
| Schema versioning: a schema version on each thread, a `schema` table, a `symbol_map(old_version, new_version, weight)` table | `estate/store.py` |
| Literal conservation independent of all of the above (units, certificates, passages) | `estate/iterator.py`, `estate/store.py` |

### A.2 Deficiencies shown by the experiments

1. **Quotation read as possession.** `normalise_v1` maps both ‘ and ’ to `'`, and `tokenize` accepts one trailing apostrophe on a word. So ‘toves’ becomes `toves'`, a separate lexeme with a genitive symbol (`unknown/NN.gen`), and the opening quote vanishes (Humpty Dumpty).
2. **Lexical identity is fragmented.** Quoted and unquoted forms, singular and plural (`rath` against `raths`), and inflections (`outgrabe` against `outgrabing`) are separate lexemes with no link between them.
3. **The two derivation rules treat formulas differently.** This is the retained formula difference of the live-ingestion validation.
4. **Type symbols are fixed functions of the word.** A novel word cannot be recruited outside its assigned symbol (`toves` stays `unknown/NNS`), and an explanatory association cannot move it.
5. **Only one interpretation per passage.** The `thread` table is keyed by passage alone, so a revised derivation could only replace a thread, never stand beside it.
6. **Numbers are tokenised** (`\d+(?:[.,]\d+)*`) **but carry no exact value or qualifier.**

### A.3 Minimum refinements for the reduced scope

| | Refinement | Class |
|---|---|---|
| A1 | **Versioned derivation.** Derivation and tokenisation are identified by version (`v1` as frozen; a `v2` that only adds). Each thread records the version that produced it. | E |
| A2 | **Parallel interpretations.** Threads keyed by (passage, derivation version, classifier version), so a revised derivation is added beside v1, never in place of it. The v1 threads, postings and every literal stay byte-identical. This needs a new associative-store schema in a new generation; literal stores are copied unchanged, as in gen2. | E |
| A3 | **Quotation and possession in v2.** Paired curly quotes are treated as quotation marks, not apostrophes; possessive `'s` / `s'` is decided by rule, with the quote kept as a punctuation token. This is fixed and tested on the Humpty Dumpty dialogue before any generation is built. | E |
| A4 | **Two identities.** The exact literal form (the conserved unit) is kept distinct from a normalised lexical identity (folded, with quote and possessive marks stripped). Both are recorded per token, so retrieval can choose either and nothing is lost. | E |
| A5 | **Formula treatment** unified for future derivations, so personal and education text derive formulas alike. The v1 difference stays as recorded history. | D |
| A6 | **Alternative symbolic interpretations.** A token may carry more than one candidate symbol, each with its provenance (classifier version, taught, external), and recruitment may consult them. This is where externally supplied classifiers fit, with traceable outputs and their contribution stated. | D |
| A7 | **Inflectional linkage** (`rath`/`raths`, `outgrabe`/`outgrabing`) as a derived, versioned relation, never a rewrite. | D |
| A8 | **Exact numerical qualifiers** beyond the basic representation. | S |

### A.4 Dependencies and conservation risks

1. **Arm A is trained on the v1 symbol stream.** A v2 derivation changes its input at quotes and formulas.
   - **Safest position:** the generator keeps reading v1 threads, and v2 serves the substrate and other consumers.
   - **Making v2 Arm A's input** would need a registered re-evaluation, which is predictive scoring and not authorised now.
2. **Schema migration of the associative store.**
   - Built only as a new generation, with gen1 and gen2 untouched.
   - Personal estates migrate by an added derivation, never by rewriting a thread.
   - Every existing round-trip, export and restore test must pass unchanged.
3. **Existing exact results must not move.** The sealed Arm A and live-ingestion results depend on v1 threads, so the gates reproducing them must stay exact.
4. **Classifier dependencies.** NLTK data and WordNet. Any external classifier must be pinned by version.

### A.5 Proposed acceptance tests

- **Literal and v1 integrity.** v1 threads, postings and every literal are byte-identical before and after adding v2, in education and personal estates.
- **Sealed reproduction.** The A1 and harness-equality gates (sealed Arm A arrays) reproduce exactly.
- **Quotation fixtures:** quoted, unquoted, possessive (`James's`, `the boys'`), clitic and nested quotation cases. The Humpty Dumpty dialogue under v2 gives `toves` (not `toves'`) for every quoted explained word.
- **Two identities.** For every token, the exact form round-trips to the conserved unit, and the normalised identity is deterministic.
- **Version tagging.** Every derivation carries its version, and querying either version gives stable results.
- **Restore.** Export and restore of a personal estate carrying both versions is exact.

### A.6 Recommended order

A1 and A2 (schema and versioning) → A3 and A4 (v2 rules with fixtures) → a new generation built only after review → A6 → A5 and A7.

### A.7 Deferrable until after release

A5, A6 (beyond the data model), A7 and A8.

## Work package B: Interoperability

**Purpose:** the substrate as an independent research instrument.

### B.1 Existing capabilities

| Capability | Where |
|---|---|
| Literal, symbolic (`T:sem/syn`), occurrence (`O:`), wildcard and gap (`~k-m`) patterns; joint provenance across estates; variable depth; certification | `estate/explore.py` |
| Historical cursors and the prospective guard | `explore.cursor`, `explore.view` |
| Constrained-slot availability (`?w`) | `estate/explore.py` |
| Lookups, postings, members, the retrospective resolver, masked repair, capacity | `estate/query.py` |
| Acquisition index, ladder counts, attested support, evidence revision and cursor, cache identity | `estate/anticipate.py` |
| Generator resolution and checksum verification | `estate/generation.py` |
| 20 HTTP routes | `app/server.py` |
| CLI | `estate/pem.py` |
| Export, restore, verify | `estate/estate_io.py` |

### B.2 Deficiencies

1. **Substrate and Arm A are entangled.** `anticipate.py` mixes model-independent operations (evidence index, ladder counts, symbolic lift p_E, literal resolution within a symbol, attested support) with the Arm A forward pass. Nothing exposes "the evidence distribution at this context" without a generator.
2. **No versioned interface contract** for routes, CLI or Python calls. Responses have grown by convention (for example, A8 needed byte-identity checks to protect them).
3. **The explorer probe semantics are undocumented.** `w ?` cannot see paragraph-final occurrences, which caused the live-ingestion gate failure; `?w` can.
4. **No explicit acquisition and recruitment API for an external consumer.** Ingestion is the operational faculty; recruitment exists only inside anticipation.
5. **No authentication.** One process with one lock. Caches are per process and unbounded.

### B.3 Minimum refinements

| | Refinement | Class |
|---|---|---|
| B1 | **Separate the substrate** into a module with no model dependency: evidence index and cache identity, cursors and evidence snapshots, contextual counts and distributions (p_E over symbols, P(w \| z, context), unseen mass), attested support with windows, and availability. It moves code out of `anticipate.py`; it does not change it. | E |
| B2 | **A numerical-faculty contract (v1).** A faculty receives a context (symbols, literals, cursor) and returns log p(z) over the declared symbol inventory, or abstains. It declares its name, checksum, inventory and whether it reads literals. Arm A becomes one implementation; the lift and resolution stay in the substrate. | E |
| B3 | **Versioned interface contracts** for HTTP, CLI and Python, as JSON schemas with contract version numbers. Existing routes stay byte-identical (the A8 method). | E |
| B4 | **Explorer documentation:** pattern grammar, boundary semantics (`?w` against `w ?`), cursors and the prospective guard. | E |
| B5 | **Minimal alternative-faculty demonstration.** Two consumers that need no training: (a) the frozen SPR checkpoint through the contract, and (b) a count-only symbolic faculty (the registered N4 form). This shows the substrate serving a consumer other than Arm A. General reasoning performance is not a prerequisite. | E (demonstration) |
| B6 | **External-model adapter** (for example, an LLM's next-word distribution mapped onto literals and symbols). Clearly labelled, never presented as native competence. | D |
| B7 | **Snapshot export of evidence at a cursor,** for reproducible third-party analysis. | D |

### B.4 Dependencies and conservation risks

- **B1 is a refactor of sealed logic.** The A1 gate (exact reproduction of the sealed arrays) and A8 (byte-identical routes) must hold throughout. The sealed core stays verbatim and is only relocated, with its hash re-bound.
- **B2 and B5:** SPR reads literals, so the contract must state whether a faculty is word-blind. The separation of machine-derived from acquired experience must hold for every faculty.
- **B6** brings an outside model into the loop. It needs explicit labelling and must never feed evidence back.

### B.5 Proposed acceptance tests

- **Equivalence after the split.** Anticipation through B1 and B2 with Arm A is bit-identical to current anticipation on fixed contexts, and gates A1–A11 all pass.
- **Substrate without a model.** Distributions, counts, support and availability are returned with no faculty loaded.
- **Each faculty through the contract.** SPR and N4 each return valid distributions with full provenance, and abstain correctly outside their scope.
- **Contract tests.** Route and CLI responses validate against their published schemas, and existing routes are byte-identical.
- **Explorer boundary fixtures,** as in A2 of stage 5.

### B.6 Recommended order

B4 → B1 → B2 → B3 → B5 → B6 and B7.

### B.7 Deferrable until after release

B6, B7, concurrency beyond a single writer, and multi-tenant serving.

## Work package C: Accretion

**Purpose:** the resource cost and sustainability of continuous growth.

### C.1 Existing capabilities

| Capability | Where |
|---|---|
| The A11 baseline: education index about 570 MB and 9.2 s to build; personal indices about 75–100 MB at 115–146 passages, 0.6–1.8 s; warm anticipation 0.13–0.26 s | `estate/tests/stage5/results_A11_resources.json` |
| Capacity report against budgets | `query.capacity` |
| Units stored once ("a word is stored once") | `estate/iterator.py`, `estate/store.py` |
| Postings derived and recountable; `verify` checks postings equal to a recount | `estate/estate_io.py` |
| Incremental acquisition index with prefix check; historical indices | `estate/anticipate.py` |

### C.2 Deficiencies

1. **The index lives in Python dictionaries.** The education base costs about 570 MB in every process, and each cached personal estate adds about 0.1 GB.
2. **Caches have no eviction or limit.** `_ACQ` and `_HIST` grow without bound.
3. **The explorer rebuilds its view per call.** Its cost grows with estate size, and ingestion latency at scale was never measured.
4. **No measurements yet** of marginal storage per unit of experience, distinct against repeated literals, or working memory against library size.
5. **No notion of dormant associations.** Every derived association is always live.

### C.3 Minimum refinements

| | Refinement | Class |
|---|---|---|
| C1 | **A measurement harness, descriptive only.** It replays public material into scratch estates in fixed increments and records: marginal persistent storage per token and per new literal (distinct against repeated); working memory and index size against library size; ingestion, explorer and anticipation latency; incremental against full rebuild time. It uses no predictive scoring, but it is an experimental run, so it needs separate authorisation. | E |
| C2 | **Cache policy.** Explicit cache identity (already in place), a memory limit, least-recently-used eviction of personal and historical indices, and rebuild on demand, with reported cache state. | E |
| C3 | **Reconstructability.** A proof that every procedural weight (postings, ladder counts, indices) can be rebuilt exactly from conserved literals plus the versioned derivation. Partly in place (`verify` recount); extended to the anticipation indices. | E |
| C4 | **A more compact base index**, such as arrays or memory-mapped counts in place of dictionaries, built behind an exact-equality gate against the current index. | D |
| C5 | **Dormancy** as derived metadata over associations (last recruited, frequency), held outside the conserved stores. Dormant associations are skipped by default and recruitable on demand. The originating experience is never deleted, and dormancy is reversible. | D |
| C6 | **Redundancy and interference measures** (near-duplicate experience, competing contexts). | S, and later registered science |

### C.4 Dependencies and conservation risks

- **C4 and C5 change what is held in memory.** They must leave every answer bit-identical (C4), or explicitly labelled (C5).
- **The line between forgetting and dormancy** must be enforced in code: no path from dormancy to deleting a literal, unit, passage or thread.
- **C1 depends on A1 and A2** if the measurements are to cover v2 derivations.

### C.5 Proposed acceptance tests

- **C1** reproduces the A11 baseline within measurement noise, and runs deterministically on fixed material.
- **C2:** under a set memory limit, results are identical with and without eviction, and eviction followed by rebuild is exact.
- **C3:** after discarding and rebuilding all derived indices, every count, distribution and anticipation id is identical.
- **C4:** exact equality of every count with the dictionary index.
- **C5:** with dormancy off, behaviour is identical; with it on, outputs are labelled; conserved stores are byte-identical either way.

### C.6 Recommended order

C3 → C1 → C2 → C4 → C5.

### C.7 Deferrable until after release

C4, C5 and C6.

## Consolidated programme

| Stage | Content | Class |
|---|---|---|
| 1. Contracts and documentation (no behavioural change) | B4; scope statement; architectural specification; documentation of the iterator and conservation mechanism | E |
| 2. Substrate separation | B1, B2, B3, with gates A1–A11 and A8 byte-identity | E |
| 3. Reconstructability and cache policy | C3, C2 | E |
| 4. Alternative-faculty demonstration | B5 (SPR and N4) | E |
| 5. Versioned derivation | A1, A2, A3, A4 as a new generation, after a design review of the v2 rules and fixtures | E |
| 6. Measurement | C1, needing separate authorisation as an experimental run | E |
| 7. Release preparation | See the list below | E |
| Later | A5–A7, B6–B7, C4–C5 | D |
| Research | A8, C6, and everything in section 5 of the direction | S |

**Stage 7, release preparation:**
- installation and a reproducible container;
- authentication and instance isolation, with a security review;
- encrypted export as the default;
- versioning and compatibility policy;
- contributor guidelines;
- the Jabberwocky and Humpty Dumpty exercises;
- a redistribution-rights audit of the corpus, NLTK and WordNet data, model checkpoints and dependencies, from the existing source register;
- Version 0.1 preserved as the original reference.

**Ordering.** Stages 1–4 come before 5, so that the derivation migration happens on a separated, contract-tested substrate with exact reconstruction proven. Stage 5 is the only one that changes how new experience is read. It should therefore come after the safety net exists.

## Constraints that hold throughout

- No literal record is ever rewritten.
- v1 threads and both sealed generations stay byte-identical.
- The live-ingestion verdict and all earlier verdicts stand.
- Machine-derived inference is never evidence.
- Personal estates remain independently owned and restorable.
- Hosting is not custodianship of memory.

## Decisions requested

1. **The essential set and its order:** stages 1–7.
2. **Arm A's input:** whether it keeps reading v1 threads after a v2 derivation exists (recommended), with v2 serving the substrate and other faculties.
3. **The alternative faculties for B5:** SPR and the N4 counts (recommended) as the minimal demonstration.
4. **C1:** authorisation of the measurement harness, as an experimental run on public material only.
