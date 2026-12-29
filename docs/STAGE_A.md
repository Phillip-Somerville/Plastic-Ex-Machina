# Stage A — education (in progress)

## Phase I substrate: received and regenerated (29 Dec 2026)

Received: `vssm-phase1-frozen.zip` (code, results, README, manifest), the count and neural pilot zips,
`vssm-phase2-pilot.zip`, `vssm-contextual-resolution.zip`. The frozen manifest verifies except for the
three neural data files (`results/data{0,1,2}.npz`), which were excluded from the zip.

Regeneration (`scripts/regenerate_phase1.sh`) from the Gutenberg KJV, WordNet, CMUdict, the NLTK
perceptron tagger and Brown clustering reproduces the substrate exactly where it can be checked:

- 66 books, 31,102 verses, 787,888 word tokens, 12,838 word types.
- Split 0 folds: 746,333 / 99,958 / 95,627 tokens (train / validation / test), as on record.
- Alphabet: 64 semantic classes; 429 / 423 / 427 semantic-syntactic symbols on splits 0–2
  (436 with punctuation and boundary on split 0), as on record.

The regenerated `.npz` files cannot match the manifest byte for byte: they embed measured build times.

## KJV contextual particularisation benchmark: rebuilt and reproduced

The code for native reconstruction, symbolic adjacency and the relational experiments was not among the
received archives. `benchmarks/kjv/kjv_resolution.py` rebuilds it from the documented method.

| Resolution | Record | Rebuilt (split 0) |
|---|---|---|
| Individual symbol | 58.0% | 58.04% |
| Left pair | 63.7% | 63.68% |
| Right pair | 62.8% | 62.86% |
| Centred triple | 67.2% | 67.13% |
| Centred quintuple | 67.9% | 67.95% |
| Composed left × right pairs (weights 1/1) | 67.5% | 67.48% |
| Composed left × right triples (weights 0.75/0.75) | 69.9% | 69.80% |

Composed triples − enumerated quintuple: +1.85 points [+1.66, +2.03] (record +2.0 [+1.8, +2.2]).
Composed pairs − enumerated triple: +0.35 [+0.17, +0.53] (record +0.33 [+0.15, +0.52]).
Test words 79,772; unseen 1.1%. Validation chose the same composition weights as the record.

Differences from the record, all within the 0.5-point regression tolerance:
- Intervals here are a word-level bootstrap (200 resamples); the record used a paired verse-level
  bootstrap (2,000). Verse-level resampling is to be restored.
- Cross-entropy differs slightly (e.g. singleton 2.439 against 2.391 bits per word), because the unseen-word
  floor was not re-tuned on validation. Accuracies are unaffected.

## Education corpus: assembled (29 Dec 2026)

Recipe in `corpus/`: `register.py` (source register), `split.py` (held-out split, fixed before any text was
fetched; seed 20261229; split checksum `c09ceb48…0508042`), `fetch.py` and `fetch_tex.py` (extraction and
normalisation), `finalise.py` (deduplication, replay reserve, report). `register.json` holds every source with
its split; `corpus_report.json` the measured result. The passages themselves (`corpus.jsonl`, 7 MB) are not
committed; they become the first content of the education estate in stage B.

| Domain | Planned share | Training words | Share of training |
|---|---|---|---|
| Scientific explanation | 15% | 155,403 | 16.0% |
| Narrative and description | 15% | 156,318 | 16.1% |
| Philosophy and reasoning | 15% | 152,000 | 15.7% |
| Practical instruction | 15% | 112,811 | 11.6% |
| Dialogue and contemporary expression | 10% | 95,073 | 9.8% |
| History and biography | 10% | 105,138 | 10.8% |
| Mathematics and logical argument | 10% | 94,064 | 9.7% |
| Natural history and observation | 10% | 98,503 | 10.2% |

1,230 passages; 1,241,291 words (969,310 training, about 136,000 each in validation and test); replay reserve
103,846 words (10% of training passages, stratified). One exact duplicate removed, no near duplicates.
Largest single author: 12,411 words (Russell, two works). Corpus checksum `1b738a57…0373727`.

By family: Gutenberg 556k, Wikipedia 277k, OpenStax 175k, Wikibooks 99k, Brown 69k, Wikinews 65k words.

Findings and deviations:
- **OpenStax relicensed** its books to CC BY-NC-SA 4.0 in 2026. Each book is pinned to its last CC BY 4.0
  commit (mostly 31 March 2023; commits recorded in the register). Calculus was never CC BY and is excluded.
- **Practical instruction is 3.4 points short** of plan: the open how-to material on Wikibooks is thin.
- **Contemporary dialogue** rests on Wikinews interviews and articles (2004–2026) plus Brown press (1961);
  the rest of the domain is pre-1930 drama. Conversational English remains the weak cell, as expected.
- **Six typeset mathematics books** exist on Gutenberg only as TeX or HTML; converted with formulas as
  `<FORMULA>` placeholders.
- **Wikimedia rate-limits** this workspace's shared address; pages were fetched 50 per request. Each passage
  records its page revision, but `fetch.py` fetches the current revision: exact reproduction needs a
  fetch-by-revision mode (to do).

## Literal conservation and the frozen education corpus (29 Dec 2026)

Accepted as assembled; no retrospective top-up or rebalancing.

- **Literal and derived text are separate** (`corpus/literal.py`). Each passage conserves its `literal` source
  text and carries `derived = normalise_v1(literal)`. Placeholders (`<URL>`, `<FORMULA>`, `<CODE>`), straight
  quotes, plain dashes, hyphen rejoining, whitespace collapse and marker removal exist only in the derived
  form. Gutenberg plain-text literals are exact character spans of the downloaded file (all 1,230 spans
  checked); marked-up sources conserve their rendered text with every formula and code block verbatim.
- **Revision-pinned retrieval.** Wikimedia pages are fetched by recorded revision ID and cached as wikitext;
  Wikibooks budgets are replayed over every page consulted (`consulted_pages.json`).
- **Rebuild check.** From pinned sources, the derived text equals the accepted corpus for 1,222 of 1,230
  passages. The other 8 (Russell, *Introduction to Mathematical Philosophy*; Thompson, *Calculus Made Easy*;
  Gutenberg HTML only) are flagged corrected renderings: the accepted text had silently dropped inline
  mathematics encoded as `<img data-tex=…>`.
- **Archive.** `archives/education-corpus-v1.zip` (28 MB; SHA-256 in `archives/SHA256SUMS`; revised at the estate freeze with the OpenStax literal fix): corpus, register,
  provenance, every cited source file as downloaded (614 files plus Brown), code, README, MANIFEST.sha256
  (670 files).
- **Recorded limitations:** Gutenberg is 45% of the corpus (556k of 1.24M words), almost all pre-1930;
  contemporary dialogue is thin (Wikinews, 1961 Brown press, pre-1930 drama); practical instruction 11.6%
  against 15%.

## Clustered bootstrap restored

KJV intervals are again a paired cluster bootstrap over verses, 2,000 resamples (`benchmarks/kjv`); the
contemporary benchmark clusters by passage. KJV, frozen Phase I labels:

| Comparison | Record | Rebuilt |
|---|---|---|
| Composed triples − enumerated quintuple | +2.0 [+1.8, +2.2] | +1.85 [+1.64, +2.06] |
| Composed pairs − enumerated triple | +0.33 [+0.15, +0.52] | +0.35 [+0.16, +0.53] |

## Schema v1 classifier (`estate/classifier.py`)

One configurable classifier. With Phase I settings (archaic normalisation, Phase I tables, first WordNet
sense) it reproduces **all 12,838 frozen KJV split-0 labels exactly** (`estate/tests/kjv_regression.py`).
Schema v1 adds: contraction splitting with clitics as function words; indefinite pronouns, discourse words,
further quantifiers, spatial, linking and wh-ever words; names subdivided into person, location,
organisation and other; placeholder and numeral symbols; majority WordNet sense by SemCor counts.

**KJV regression with schema v1 labels** (archaic on): 1.0% of tokens change semantic class, 0.02% syntactic;
every resolution figure within 0.15 points of Phase I (58.02, 63.60, 62.85, 67.06, 67.91, 67.40, 69.75%),
composed triples − quintuple +1.85 [+1.64, +2.06]. Passes the 0.5-point criterion.

## Contemporary resolution benchmark (`benchmarks/contemporary/resolution.py`)

Run on the frozen corpus v1 derived text (`results_corpus_v1.json`); a first run on the accepted text differed by at most 0.03 points.

True symbol chains, training passages only for counts, parameters on validation, scored on 136,288 words in
126 held-out test passages; paired passage bootstrap, 2,000 resamples. 3.8% of test words never occur in training.

| Resolution | KJV (Phase I) | Contemporary, occurrence | Contemporary, type majority |
|---|---|---|---|
| Individual symbol | 58.0% | 37.3% [36.1, 38.6] | 38.3% [37.1, 39.6] |
| Left pair | 63.7% | 41.5% | 42.4% |
| Right pair | 62.8% | 41.1% | 42.1% |
| Centred triple | 67.2% | 43.7% | 44.8% |
| Centred quintuple | 67.9% | 43.8% | 45.0% |
| Composed pairs | 67.5% | 44.3% | 45.4% |
| Composed triples | 69.9% | 45.7% [44.6, 47.0] | 46.8% [45.6, 48.1] |
| Alphabet (symbols) | 436 | 815 | 496 |

- **The relational result transfers:** composed triples beat the enumerated quintuple by +1.93 [+1.73, +2.13]
  (occurrence) and +1.88 [+1.69, +2.06] (type), as on the KJV; composed pairs beat the enumerated triple by
  +0.57 [+0.35, +0.77] (occurrence). On triple configurations unseen in training (16% of words), composition gives 39.1%
  against 36.1% for enumeration.
- **Absolute resolution is much lower** than on the KJV (37–47% against 58–70%): a larger, more varied vocabulary.
  Content words 10–20%, names 2–10%, function words 64–73%.
- **Occurrence-specific labels resolve about 1 point worse** than type-majority labels here: per-token tags
  enlarge the alphabet (815 against 496) and spread counts. Retrospective resolution rewards consistent labels,
  so this does not settle whether occurrence labels carry more structure in the chain itself (the random-alphabet
  lesson of Phase I); both are kept and reported.
- Names: 9,045 types, of which 1,254 person, 614 location, 15 organisation, 7,162 other. WordNet has no
  class for 0.8% of training tokens.

## Canonical iterator encoding of literals (`estate/iterator.py`)

Architectural clarification of 29 Dec 2026: the iterator's prospective computational faculties stay out of
Version 0.1, but its canonical encoding is the **conserved numerical representation of literals**. Integer
identifiers are database addresses only.

- **Reference.** The frozen `verify.py` of *Exact Symbolic Recovery* (Encoder A′, seed 0.087801), copied unchanged
  into `estate/canonical/` (SHA-256 `34c2ef11…851652ec`); rerun here, its output is byte-identical to the
  published expected output (ALL CHECKS PASSED). The packed certificate is the Encrostic format:
  N (16 bits) | exit − A (39) | jHang + 1 (2) | |J| flags (N − 2) | last | esc; every unit from the canonical seed.
- **Cross-check against the established derivation.** Reproduces the Encrostic King James account exactly:
  12,851 types, 366,026 certificate bytes against 104,414 string bytes, one exit collision (hodesh / joshbekashah).
- **Education corpus, literal text** (`estate/iterator_account_education_v1.json`): the literal decomposes into
  50,302 word units (lower-cased, plus 488 forms whose case a 2-bit code cannot restore) and 3,168 gap units
  (the exact characters between words); 1,350,878 word occurrences. Every unit was encoded, decoded, checked to
  close on the canonical seed and re-encoded to identical bytes (45 s). No overrides; no unit near the 16-bit N limit.

| Representation | Bytes |
|---|---|
| Literal text, UTF-8 | 7,922,068 |
| Unit certificates (word 1,496,841 + gap 96,490) | 1,593,331 |
| Unit strings, for comparison | 464,435 |
| Address stream (gap, word, case per occurrence; 30 bits fixed width) | 5,067,638 |
| Certified units + address stream (reconstructs every passage exactly) | 6,660,969 |
| Whole-passage certificates, estimated (≈2.8× payload) | ≈22,200,000 |

- **Storage implication.** Certificates cost 3.4× the strings they conserve (Encrostic: 3.5×), but units are
  stored once, so the marginal cost over an ordinary address-based database is the unit certificates:
  1.6 MB for this corpus, about 1.2 bytes per word occurrence, growing only with new vocabulary.
- **Exit values are not identities:** 12 exit collisions among 53,470 units; the full certificate distinguishes them.
  The database key therefore stays an integer address; the certificate is the conserved value.
- **Whole-passage certification is not recommended:** about 2.8× the literal, and 822 of 1,230 passages exceed the
  16-bit N field (payloads above about 2.9 KB), which would require changing the established format.

## Sequence models (29 Dec 2026)

Same body as VSSM Phase I (2 layers, width 128, context 64, AdamW 2e-3, 3,000 steps of 2,048 tokens, about
5.9 passes over the 1.12M training tokens); two seeds each; scored on the held-out test works (157,322 tokens).
`estate/seq_prep.py`, `estate/seq_train.py`, `estate/seq_analyse.py`; records in `benchmarks/sequence/`.

- **Control (Phase I reference):** literal word history; P(type symbol | history) × P(word | symbol, history), neural.
- **Symbol-plus-residual:** input = symbol embedding + word residual (a word unseen in training enters by its
  symbol alone); predicts the next symbol only; the word is resolved from the associative store,
  P(word | symbol, two preceding words), prospectively.

Test, mean of two seeds (range in brackets); word bits on in-vocabulary targets (96.7% of tokens):

| Model | Params | Symbol bits/token | Word bits/token | Word bits after a novel word | Train time | Train FLOPs |
|---|---|---|---|---|---|---|
| Control | 6.12M | 5.495 [5.495, 5.495] | **7.856** [7.854, 7.857] | **8.476** | 817 s | 2.16e13 |
| Symbol-plus-residual, type symbols | 6.19M | **5.000** [4.999, 5.000] | 8.107 [8.105, 8.109] | 8.649 | 394 s | 1.95e13 |
| Symbol-plus-residual, occurrence symbols | 6.19M | 4.937* | 8.270* | 8.733* | 400 s | 1.95e13 |

\* Not a valid prospective measure: the tagger assigns an occurrence symbol looking up to two words ahead, so the
history the model reads carries some information about what follows. Type-majority symbols depend only on the
word, so the type-symbol model and the control are compared on identical targets with no look-ahead.

**Findings:**
- **Symbol prediction improves:** on identical targets, the symbol-plus-residual model predicts the next symbol
  0.49 bits/token better than the control, reaches the control's final validation level within its first 250
  steps (about a twelfth of the training), and trains in 48% of the time at 90% of the analytic compute.
- **Word prediction does not (negative):** total word bits are 0.25 bits/token worse. Resolving the word from counts
  with two preceding words costs more than the control's neural choice within the symbol: the Phase I finding
  for the static dictionary, repeated on contemporary prose.
- **Open vocabulary (negative):** after a word unseen in training, the symbol-plus-residual model is still worse in
  word bits (8.649 against 8.476). Entering novel words by their symbol does not, at this scale, recover the
  control's advantage.
- **Occurrence symbols are retrospective by construction:** their prospective use would need a causal tagger.
  Both representations are kept in the estate; prospective models use type-majority symbols.

The inherited model is the symbol-plus-residual model with type symbols, seed 0 (best on validation: 8.018
word bits against 8.033); the control, seed 1 (7.814 against 7.825), is kept beside it as the comparative control.
Neither is trained further in Version 0.1 operation.

## The frozen education estate (generation education-v1)

Built from corpus v1 by `estate/build_education.py`, frozen by `estate/freeze_education.py`.

- **Literal layer (12.2 MB):** 194 sources; 1,230 passages, each with its checksum and literal thread; 53,388
  literal units (word forms, gap strings and irregular-case forms), each conserved as its canonical iterator
  certificate. The readable literal is rebuilt from the thread on demand and checked against its SHA-256.
- **Associative layer (34.8 MB):** schema v1 (rules, classifier checksum, 9,045 fitted names, 43,407 frozen
  type-majority tags); 868 symbols; 48,985 lexemes; both symbol threads for every passage, aligned to the literal
  word occurrences (99.61% of derived word tokens aligned; the rest are inside formulas, code or URLs);
  composition counts from training passages only, both representations (1,476,043 and 1,524,865 entries in
  279,467 posting rows).
- **Neural layer (50.3 MB):** the inherited model and the comparative control, safetensors with training records,
  maps and a probe.
- **Budget:** literal and associative together 47.1 MB against the 50 MB education budget. Two design choices
  made it fit: the literal is conserved only as certificates plus threads (the readable text is a view), and
  three-symbol contexts share posting rows by prefix.
- **No derived text is stored.** `derive(literal)` reproduces the derived text of all 1,230 passages exactly, and
  test 3 re-derives every symbol thread from the literal and the frozen schema.
- **Frozen.** `FROZEN.json` holds the SHA-256 of every file; frozen estates open without writing a byte, and the test
  suite confirms all nine files unchanged afterwards. Export `education-estate-gen1.zip`: 83 MB, SHA-256
  `c514a2f7…6e823f18` (`archives/education-estate-gen1/`).

**Correction made while freezing:** the derivation check found that 92 OpenStax literals duplicated the text that
follows a MathML element (Python's XML serialiser includes an element's tail). The literal rendering is fixed, the
corpus archive rebuilt, and no derived text changed.

## Stage A acceptance

**Engineering acceptance — met:**
- Phase I substrate regenerated; KJV benchmark rebuilt and reproduced within 0.1 points; verse-clustered bootstrap restored.
- Education corpus frozen with literal and derived text separated, revision-pinned sources, checksummed archive.
- Schema v1 classifier: reproduces Phase I labels exactly; KJV regression within 0.15 points (criterion 0.5).
- Contemporary benchmarks run in both representations.
- Sequence models trained (control and symbol-plus-residual, two seeds each), reloadable bit for bit.
- Education estate frozen with every literal unit certified and every certificate verified by exact round trip;
  export and restoration tests pass (`docs/STAGE_B.md`).

**Experimental results — reported as found, without retrospective optimisation:**
- Positive: composition beats enumeration on contemporary prose as on the KJV (+1.9 points); symbol prediction from
  symbol-plus-residual input is better and cheaper than from literal history.
- Negative: absolute resolution on diverse prose is far lower than on the KJV (37–47% against 58–70%); prospective
  word prediction through the count resolver is worse than the Phase I control (+0.25 bits/token), including after
  novel words; occurrence-specific labels do not improve retrospective resolution (−1.1 points against type
  majority) and cannot be used prospectively with the present tagger.
- Recorded limitations: Gutenberg is 45% of the corpus; contemporary dialogue is thin; practical instruction is
  short of plan.
