# Plastic Ex Machina: Stage C pre-registration

Dec 29, 2026 · @Phillip

## Question and principal hypothesis

Stage C asks whether the architecture confers a **contextual advantage distinct from conventional sequence prediction**: whether conserved literals, organised by symbolic context and composed at query time, retrieve, associate and generalise better than matched literal and conventional semantic methods, and whether material ingested without any weight change joins that organisation.

The stage A result stands unqualified: as a prospective word predictor the architecture is worse than the Phase I control, by 0.25 bits per token. Stage C does not revisit it. It tests a different claim, on tasks where the context is known, the memory grows, and no weights change.

**Principal hypothesis (H1).** On contextual association, VSSM contextual retrieval and association outperform the matched literal baseline, with no weight changes and with every success traceable to conserved literals.

**Null (H0).** The symbolic channel adds nothing beyond literal word statistics; any VSSM success is explained by the same words, counts or pretrained components available to the baselines.

This document was written, and its test sets constructed and checksummed, before any comparative result was computed. Parameters are fixed here or chosen on validation data only. No mechanism is added, and no parameter re-tuned, in response to test results.

## Frozen inputs, arms and matching

**Frozen inputs.** Education estate education-v1 (FROZEN.json, export SHA-256 `c514a2f7…`), schema v1, education corpus v1 and its fixed split. Every comparison draws its memory from the same passages, so each arm sees exactly the same words. Test material is always drawn from the held-out **test** works; tuning uses the **validation** works only.

**Arms.**

| Family | Arm | What it uses | Trained on |
| --- | --- | --- | --- |
| Literal | BM25 | Word unigrams (k1 = 1.2, b = 0.75) | Nothing (index statistics only) |
| Literal | Literal context | Word n-gram contexts: word bigrams, and each word with its left and right neighbour words | Nothing (counts only) |
| Conventional semantic | LSA | 300-dimensional truncated SVD of TF-IDF, cosine | Education training passages (matched) |
| Conventional semantic | Dense encoder | all-MiniLM-L6-v2 sentence embeddings, cosine | Pretrained externally (unmatched; reported, never a success criterion) |
| VSSM | Symbolic context | Type-majority symbol trigrams | Nothing beyond the frozen schema |
| VSSM | Lexeme in context | Each lexeme with its left and right type symbols, (z₋₁, w, z₊₁) | Nothing beyond the frozen schema |
| VSSM | Combined | Literal BM25 + symbolic context + lexeme in context, scores fused | Fusion weights chosen on validation queries |

- **Feature scoring.** Every bag-of-features arm (BM25, literal context, both VSSM feature sets) is scored by the same BM25 function, so arms differ only in their features.
- **Fusion.** Each arm’s scores are min–max normalised per query. The weights are fixed by a grid search (0, 0.25, …, 1) on validation queries before any test query is scored.
- **Matching.** Same candidate pool, same queries and the same tokenisation (schema v1 tokeniser) for every arm. Index storage and query time are reported for every arm.
- **Ablation built in.** The literal-context arm is the VSSM arms with symbols removed, so the symbolic channel’s contribution is the difference between them.

## Tier 1: exact retrieval

This tier tests access to what was conserved. The expectation is that literal arms reach the ceiling. It is an engineering check, not evidence for H1.

- **Pool.** Every paragraph of 20 words or more in the test passages.
- **Queries.** 500 paragraphs sampled with seed 20261229. From each, one fragment of 12 consecutive words is taken from a random start (R1a). The same fragment with 30% of its words deleted (seeded) makes R1b.
- **Target.** The source paragraph.
- **Measures.** Recall at 1 and 10, and mean reciprocal rank, for every arm.

## Tier 2: contextual association

Tier 2 tests retrieval and association where the shared content is contextual, not lexical. It also tests whether newly acquired material joins prior knowledge with no weight change.

### R2a: paraphrase retrieval

- **Pool.** KJV verses of 8 words or more in the Phase I split-0 test fold.
- **Queries.** 500 verses sampled with seed 20261229, each given in the American Standard Version (R2a-ASV) and in the World English Bible (R2a-WEB). The target is the KJV verse with the same reference.
- **Classification.** The KJV pool is classified with schema v1 in its archaic setting, and the queries with the contemporary setting. Before symbols are compared, the archaic verb classes are mapped to their modern counterparts, as in the Phase I cross-corpus study (V.3sg.eth → VBZ, V.2sg.est → VB).
- **Measures.** Recall at 1 and 10, and mean reciprocal rank.

### R2b: discourse continuation

- **Pool.** Every test paragraph of 30 words or more.
- **Queries.** 500 seeded pairs of consecutive paragraphs in one test passage, both of 30 words or more. The query is the first paragraph; the target is the one that follows it. The query paragraph itself is removed from the pool.
- **Measures.** Recall at 10 and mean reciprocal rank.

### A1: acquisition with nonce words

This is the test of acquisition without weight change. An invented word can carry no association except what the machine acquires by ingestion.

**Target words.**

- Eligible: lexemes whose type-majority tag is NN, with a WordNet noun class, at least 4 letters, at least 5 occurrences in education training passages, and present in at least 8 test paragraphs across at least 2 test passages.
- Selected: 40 eligible words, sampled with seed 20261229 and stratified by test frequency.

**Nonce forms.**

- Generated syllable strings of 5 to 8 letters, seeded.
- Each must be absent from WordNet (any part of speech), the education vocabulary and literal units, the tagger’s dictionary, CMUdict and the dense encoder’s vocabulary as a whole word.
- Each must be at least edit distance 2 from its target.
- Every singular and regular plural (s, es) occurrence of the target in the test paragraphs is replaced, preserving capitalisation, with the nonce or nonce + s.

**Split.** For each target, its test paragraphs are grouped by passage and shuffled (seeded). Passages go to **acquisition** until they hold at least 60% of the target’s occurrences; the rest are **probe**. A target needs at least 3 acquisition paragraphs and 1 probe paragraph, or it is dropped.

**Conditions.** Each is a fresh personal estate on education-v1.

| Condition | Ingested |
| --- | --- |
| Pre | Nothing |
| Post | All acquisition paragraphs |
| Shuffled control | The same paragraphs, each nonce moved to a seeded random position in its own paragraph, destroying its contexts but keeping its frequency |

**A1a: masked-nonce recovery.** Every nonce occurrence in a probe paragraph is masked. The nonce’s rank among candidates is recorded at top 1 and top 10.

- VSSM: retrospective repair by symbol composition over education and personal counts.
- Literal context: P(word | left word, right word) over the same passages, with backoff to each side alone.
- Combined: the product of the two, renormalised.
- The frozen Phase I control: reported for completeness. It cannot produce an unseen word, so it scores 0 by construction.

**A1b: association retrieval.** The query is a probe paragraph with its nonce occurrences removed. The pool is every test paragraph with the substitutions applied; the targets are the acquisition paragraphs holding the same nonce. The measure is recall at 10 of any target, for BM25, LSA, dense and VSSM combined.

**A1c: association to prior knowledge.** Does the acquired word attach to the word it replaced? Candidates are education lexemes with type-majority tag NN and at least 5 training occurrences. The original word’s rank among them is recorded by similarity to the nonce:

- VSSM: the distribution over left and right type-symbol contexts, plus lexeme-in-context features, compared by cosine.
- Literal: positive PMI vectors over a window of ±2 words.
- LSA: the nonce is folded in as the sum of its acquisition paragraphs’ LSA vectors, compared with LSA term vectors.
- Dense: the mean embedding of the acquisition sentences, compared with the mean embedding of up to 20 training sentences per candidate.

The measures are median rank, the top-10 rate and the top-100 rate. In the pre condition the nonce has no contexts, so every arm is undefined there and reported as chance.

## Tier 3: compositional generalisation

Tier 3 tests whether separately stored relationships combine to handle configurations never stored whole.

**C1: resolution in novel configurations.**

- **Positions.** Words in test probe paragraphs (post condition) whose left and right three-symbol contexts were never counted, but whose two-symbol parts were.
- **Task.** Masked-word resolution: retrospective with the true symbol (C1a), and by repair with the symbol unknown (C1b).
- **Arms.** VSSM composed triples; VSSM enumerated with backoff; literal context; combined.
- **Measure.** Top-1 accuracy. Real words may draw on the tagger’s pretraining and WordNet, so the novelty audit labels this tier “possibly pre-encoded”.

**C2: two-cue retrieval.**

- **Queries.** 300 seeded test passages of at least 3 paragraphs. Each query is two 10-word fragments, from two paragraphs of the same passage at least one paragraph apart, each with 30% of its words deleted (seeded).
- **Pool.** All test passages; the target is the source passage.
- **Measures.** Recall at 1 and 10, and **conjunction gain**: the target’s rank from both cues together against its better rank from either cue alone, for every arm.

**C3: composition with acquired words.** This is the subset of A1a positions where the nonce’s centred configuration never occurred whole in the acquisition set, though both of its two-symbol parts did. Here the machine composes relationships it acquired without training. It is reported for every A1a arm.

## Retrospective reinterpretation

RI tests whether new context changes how the machine reads something it already holds, without touching the literal record.

**Procedure.** For each A1 target, one probe paragraph is designated **early**.

1. **t1.** The early paragraph is ingested alone into a fresh personal estate, and its interpretation I1 is recorded.
2. **t2.** The acquisition paragraphs are ingested, the reinterpretation rule applies, and the interpretation I2 is recorded.

The shuffled control is run the same way.

**Reinterpretation rule (deterministic; part of operation, not training).** A word unseen in education receives a personal type tag once it has 3 or more personal occurrences. The tag is the majority of its occurrence tags; until then the classifier’s suffix guess stands. Every personal thread containing the word is then re-derived. The previous thread is kept in a history table with its time and reason. Literal threads, units and certificates are never touched.

**Measures, I1 against I2.**

- **Tag agreement.** The share of early-paragraph nonce occurrences whose type-majority symbol matches the original word’s education type symbol.
- **Attachment.** The rank of the original word among the nonce’s neighbours, by the A1c VSSM measure.
- **Literal preservation.** The early passage’s literal checksum, thread and certificates must be byte-identical across t1 and t2: required 100%.
- **History.** I1 must be recoverable exactly from the history table: required 100%.
- **Prospective scores.** Surprise recorded at t1 is never rewritten. A prospective score records what was predicted at the time.

## Novelty audit and prospective/retrospective separation

**Novelty classes.** Every scored result carries one of these classes, reported beside it.

| Class | Meaning | Applies to |
| --- | --- | --- |
| Acquired | The association involves a nonce, so it can come only from ingested experience | A1, C3, RI (all arms but dense) |
| Acquired, context possibly pretrained | As above, but the arm’s pretraining may contain the original passages, since Gutenberg and Wikipedia are common pretraining text | A1 and C3, dense arm |
| Corpus-encoded | Recoverable from education counts of real words | Tier 1, R2b, C1, C2 |
| Dictionary or pretrained-encoded | Rests on WordNet classes, the tagger’s pretraining or the dense encoder’s pretraining | VSSM symbol assignment for real words; R2a for the dense arm, likely trained on Bible translations |

**Provenance of each success.** For every VSSM A1a and C3 success, the audit records the share of the winning candidate’s support that came from personal (acquired) counts, against education counts. The share of nonce occurrences the pretrained tagger tags as nouns is also reported, since that syntactic guess is pretrained knowledge even when the word is new.

**Separation rules.**

- Prospective computation may use only type-majority symbols, which are functions of the word alone and frozen with the education estate, or causal features. This covers sequence-model scoring, surprise at ingestion and any prediction of a token not yet seen.
- Occurrence symbols depend on a tagger that looks up to two words ahead, so they are retrospective only.
- Retrieval, repair, resolution and reinterpretation are retrospective by definition, and are labelled so in every output and in the interface.

**Gates, run before any comparative result.**

- **L1, perturbation.** At 200 seeded positions in test paragraphs, every token after the position is replaced by a random training word. Every prospective score at or before the position must be bitwise identical: required 100%.
- **L2, interface.** The prospective interfaces accept words only and derive type symbols themselves. A test confirms that no prospective code path can receive occurrence symbols.

## Endpoints, success and closure criteria

**Primary endpoints.** H1 is decided by these three, each against the matched literal baseline.

| Endpoint | Measure | Success threshold |
| --- | --- | --- |
| P1: acquisition, contextual | A1a top-10 masked-nonce recovery, post condition: VSSM combined minus literal context | At least +5 points, 95% interval excluding 0; and VSSM post minus shuffled control with an interval excluding 0 |
| P2: attachment to prior knowledge | A1c top-100 rate of the original word: VSSM minus literal PPMI | At least +5 points, 95% interval excluding 0 |
| P3: contextual retrieval | R2b recall at 10: VSSM combined minus BM25 | At least +3 points, 95% interval excluding 0 |

**Decision.**

- **H1 supported:** P1 and at least one of P2 and P3 succeed.
- **H1 partly supported:** exactly one endpoint succeeds, reported as such.
- **H0 retained:** none succeeds. The question then closes at the present bounds.

**Reinterpretation.** RI passes as engineering if literal preservation and history recovery are both 100%. It succeeds experimentally if tag agreement and attachment both improve from I1 to I2, each with an interval excluding 0, and more than in the shuffled control.

**Secondary measures.** These are reported in full, with no success claimed: R1, R2a (both translations), A1b, C1, C2, C3, every LSA comparison, and every dense-encoder result. The dense encoder is an external, unmatched reference throughout.

**Statistics.** Paired cluster bootstrap, 2,000 resamples, seed 0. The clusters are the probe paragraph (A1a, C3), the query passage (R1, R2b, C1, C2), the verse (R2a) and the target word (A1c, RI).

**Closure.** The benchmark closes when all of these hold:

1. Gates L1 and L2 pass before any comparative result is computed.
2. Every measure above has been run once, on the frozen test sets.
3. The results, negative ones included, are reported against this document.
4. No mechanism has been added, and no parameter re-tuned, in response to a test result. A defect found afterwards is fixed only if it breaks a rule stated here, and both versions are reported.

The interface and hosting proceed whatever the outcome; engineering acceptance stays separate from experimental success.

## Interface and hosting requirements

The interface shows the machine working, not a chat window. Every output names its kind: **faithful** (conserved literal), **retrospective** (uses known context), **prospective** (type symbols only) or **abstained**.

| Pane | What it exposes |
| --- | --- |
| Feed | Each ingestion step as it happens: literal conserved with its checksum; units new and certified, with each certificate and its round-trip check; the symbol thread for each word in both representations, with occurrence symbols marked retrospective; counts added; novel configurations highlighted; prospective surprise per token; reasons for queueing |
| Converse | Native modes (Recall, Ask, Repair, Teach, Correct). Each machine turn carries its provenance trail: for every passage or word it offers, the literal passage (source, provenance, checksum), the units and certificates, and the symbolic contexts and counts that selected it, split into education and personal support. Feedback and designation on every turn |
| Associate | A word’s neighbours by each arm (VSSM, literal, LSA), with the contexts behind them; the A1 measures for any acquired word |
| Reinterpret | A passage’s interpretations over time from the thread history, beside proof that its literal is unchanged |
| Library and Estate | Browse passages, units and symbols; capacity against budgets; export, import, verify, fork |
| External comparison | Off by default and visually separate. Its turns are stored as `external:<model>` and are never ingested, counted or used in any measure |

**Hosting gates.**

1. Local acceptance comes first. All estate tests pass, including on personal estates created through the interface. A headless-browser test covers every pane at iPad width.
2. Hosting then begins. You create the host account and connect the repository.
3. Test 8 (host loss) is completed in the hosted environment: deploy, ingest, take an encrypted backup, delete the volume, redeploy, restore, and confirm the estate fingerprint equals the state at backup.

The mechanistic interpretability and optimisation-landscape investigations are later research. They are not dependencies of stage C.

## Frozen test sets and checksums

The sets were built by `benchmarks/stagec/build_sets.py` from the rules above, with seed 20261229, before any arm was run. Building them read nothing from the education estate’s tables except vocabulary, type tags and training counts, and left its files byte-identical to FROZEN.json. The manifest is `sets_manifest.json`, SHA-256 `dd216c6b…9997858`.

| Set | Rows | SHA-256 |
| --- | --- | --- |
| pool\_test\_paragraphs | 2,499 | `7dd2412c689db620…` |
| R1\_test | 500 | `e526b4b88bae9267…` |
| R2b\_test | 500 | `d34f31018287d80b…` |
| C2\_test | 116 | `303957b4c023f846…` |
| R2a (pool 3,092 KJV verses) | 500 | `51ff6ad17129edbf…` |
| A1 (nonce targets) | 29 | `41e456b47da18ebd…` |
| pool\_test\_substituted | 2,499 | `9739412f1ba4c889…` |
| Validation: paragraphs, R1, R2b, C2, R2a | 2,629 / 500 / 500 / 129 / 300 | in the manifest |

**Realised against planned.**

- **A1: 29 targets, not 40.** 653 eligible words occur in at least 8 test paragraphs. Selection skipped 312 candidates whose paragraphs overlapped a target already chosen, so no paragraph serves two targets: a paragraph acquired for one target would otherwise leak another target’s probe. A further 2 failed the acquisition and probe minimums. That rule is part of this registration.
- **C2: 116 test queries, not 300.** Only 116 sampled passages have two cue paragraphs of at least 12 words at least one paragraph apart.
- **Targets.** They range from 8 to 33 test occurrences: suspicion, drive, scarlet, beach, habitat, quarter, peace, concern, player, bean, integer, uncle, glance, harm, recipe, student, oven, specimen, afternoon, hill, protein, mush, reasoning, party, source, graph, coefficient, cloud and grain.

No set will be re-drawn after results are seen.
