# Plastic Ex Machina: Stage C+ pre-registration, endogenous symbolic classification

29 Dec 2026. Written, and its fresh test sets built and checksummed, before any Stage C+ arm was implemented or run.

## Question

Stage C closed negative (H0 retained, commit `5b05737`). Its nonce diagnostic located one cause: under the frozen schema, a word without a WordNet entry has the semantic class "unknown". C1 showed a second: composition was strong when the true symbol was supplied (40.7%) and weak when the symbol had to be inferred (1.7%).

Stage C+ asks the reciprocal question: **can the educated machine classify a word from its contexts, and so educate its own dictionary?**

It runs in two phases, and the second is opened only if the first succeeds.

- **Phase 1 (registered here).** Can the frozen symbolic sequence model classify familiar words whose identity and spelling are withheld, better than matched literal-context classifiers trained on the same data?
- **Phase 2 (not registered; sealed).** Assimilation of genuinely novel literals:
  - probabilistic personal dictionary entries with uncertainty, provenance and revision history;
  - soft marginalisation over candidate symbols in repair;
  - retrospective reclassification and re-derivation, with no change to conserved literals or model weights.

  It is registered separately, only if Phase 1 meets its criterion, on text sealed now.

**H1 (Phase 1).** With identity and spelling withheld, the frozen symbol-plus-residual (SPR) model classifies open-class words better than the best matched literal-context classifier. Its evidence also accumulates usefully over several occurrences of the same word.

**H0.** The symbolic model's classification is no better than literal word-context statistics from the same training data.

## Fresh held-out material

Fresh text was built by `benchmarks/stagecplus/build_fresh.py`. None of it is in the education corpus, and none was seen by any model or count. A check of 12-word shingles against all 1,230 education passages found 0 shared.

**Sources** (fixed before any arm existed):

- 12 Project Gutenberg works not in the corpus register. Each gives two extracts of 3,500 words, at 20% and 60% of the book (the corpus rule).
- 30 Wikipedia articles, each fetched once on 29 Dec 2026, pinned by revision ID and capped at 2,500 words.

**Seeded split by source, within family:**

| Portion | Passages | Words | Sources |
| --- | --- | --- | --- |
| Phase 1 test | 63 | 77,966 | Household Management, Origin of Species, Common Sense, The Story of My Life, Wealth of Nations, The Time Machine; Wikipedia: Agriculture, Bread, Calculus, Democracy, Earthquake, Elephant, Enzyme, Koala, Mitochondrion, Printing press, Silk Road, Skepticism, Steam engine, Tide, Wombat |
| Phase 2, sealed | 64 | 77,712 | The Prince, Jane Eyre, Dorian Gray, Dracula, Wuthering Heights, Frankenstein; 15 Wikipedia articles |

- The sealed portion is not opened by any Phase 1 code. Its SHA-256 is recorded (`2d6b4666…`) and is checked again at Phase 1 closure.
- Phase 1 test text is mostly expository: only The Time Machine is narrative. This is recorded, not corrected.

**Dev material** (exploratory, permitted by the commission): the Stage C test and validation paragraphs. It is used only for the registered choices listed under the arms below. It provides no confirmatory evidence.

## Tasks

**Targets.**

- Open-class tokens: those whose education type symbol has a WordNet lexical class (noun.\*, verb.\*, adj.\*, adv.\*) or a name class (name.\*).
- Each target word must be familiar: it has an education type tag and at least 1 training occurrence.
- The gold label is the word's education type symbol, its dictionary entry, as (semantic class, syntactic class).

**Frequency bands** (training occurrences): A 1 to 9, B 10 to 99, C 100 or more.

**K1: occurrence classification.**

- 6,000 positions, 2,000 per band, sampled with seed 20261229 from 36,115 eligible positions in the Phase 1 test text.
- There are 177 distinct gold symbols and 47 semantic classes. The majority symbol, adj.all/JJ, holds 13.4%.

**K2: word-level accumulation.**

- 450 word types with at least 8 occurrences in the Phase 1 test text: 79 in band A (all that qualify), 221 in band B and 150 in band C.
- Each type has 8 seeded occurrences. Classification uses the first k of them, for k = 1, 2, 4 and 8.

**Withholding.**

- At every target position, the word is withheld: it is replaced by the unknown token, and no arm sees its spelling.
- Every other occurrence of the same lexeme inside the arm's context window is withheld too.
- The masked positions are the only change. Each arm sees the remaining tokens of the paragraph as written.

## Arms

| Arm | Family | Method | Registered choice made on dev |
| --- | --- | --- | --- |
| A1 SPR posterior (primary) | VSSM, frozen neural | See below | Right window R ∈ {0, 1, 2, 4, 8}, by K1 dev log-loss |
| A2 Symbolic counts | VSSM, counts | P(z \| z₋₂ z₋₁) · P(z \| z₊₁ z₊₂) / P(z), from type postings, absolute discount 0.75, backoff L3 → L → S. Withheld neighbours are unknown (backed off) | None |
| A3 VSSM combined | VSSM | Log-linear w·A1 + (1 − w)·A2, renormalised | w ∈ {0, .25, .5, .75, 1}, by K1 dev accuracy |
| B1 Literal naive Bayes | Matched literal | P(z) · Π P(word at offset o \| z) over offsets ±1 … ±n, add-α. Counts from education training, labelled with education type symbols | α ∈ {0.01, 0.1, 1}; n ∈ {1, 2, 4} |
| B2 Literal logistic regression | Matched, conventional | Softmax regression on offset-word features ±n, trained on every open-class position in education training (labels as B1) | L2 ∈ {1e-6, 1e-5, 1e-4}; n ∈ {1, 2, 4} |
| C1 Tagger | Unmatched, pretrained | NLTK perceptron tagger with the target replaced by "unk"; syntactic class only | None |
| C2 Dense | Unmatched, pretrained | all-MiniLM-L6-v2 embedding of the ±10-token window with the target as "___", plus softmax regression on 100,000 seeded education training positions | L2 as B2 |
| M Majority | Floor | Training-frequency prior over open-class symbols | None |

**A1 in full.**

- For each candidate symbol z (the 869 model symbols, less punctuation, placeholders and the paragraph mark), the score is:
  - log P(z at t | left context), plus
  - the sum over j = 1 … R of log P(z at t+j | the same history, with z at t).
- The left context is the paragraph's preceding tokens, after a paragraph mark, up to the model's 64-token window.
- At t, and at any withheld occurrence of the same lexeme in the window, the input is the unknown word (so its residual is zero) with symbol z.
- Context tokens enter with their own word and education type symbol, as in training.
- The posterior is the softmax over candidates. No weight changes (gate G2).

**Matched baseline B\*.** This is B1 or B2, whichever has the higher K1 dev accuracy. It is fixed before any test position is scored.

**Accumulation (every arm, same rule, no choice).** The word posterior is proportional to P(z)^(1−k) · Π P_i(z) over the k occurrences, each scored independently. This is the naive-Bayes combination of independent context evidence.

## Measures

**K1:**

- top-1 accuracy of the full symbol, of its semantic component and of its syntactic component;
- top-5 accuracy;
- log-loss, and expected calibration error over 15 bins;
- each by band;
- semantic accuracy on noun and verb targets, the classes where WordNet's lexical class carries real semantic content (adjectives map to adj.all whatever their sense).

**K2:**

- accuracy at k = 1, 2, 4 and 8, for the symbol and for noun and verb semantic class;
- each by band.

**Secondary:** agreement with the occurrence symbol, a retrospective tag in context, in place of the type symbol.

## Endpoints, decision and closure

**Statistics.** Paired cluster bootstrap, 2,000 resamples, seed 0. Clusters are passages for K1 and word types for K2.

| Endpoint | Measure | Threshold |
| --- | --- | --- |
| E1 | K1 symbol top-1 accuracy, A1 − B\* | ≥ +3 points, 95% interval excluding 0 |
| E2 | K2 symbol accuracy at k = 8, A1 − B\*; and A1 at k = 8 − A1 at k = 1 | ≥ +5 points, interval excluding 0; gain interval excluding 0 |
| E3 | K1 noun and verb semantic accuracy, A1 − B\* | ≥ +3 points, interval excluding 0 |
| U (usefulness floor) | K2 noun and verb semantic accuracy at k = 8, A1 | ≥ 40% with lower bound ≥ 30%, and at least twice the majority-class rate |

**Decision.**

- **Proceed to Phase 2** only if E2 succeeds, at least one of E1 and E3 succeeds, and U is met.
- **Otherwise endogenous classification closes.** No Phase 2, and no further architectural embellishment. The results are reported in full whichever endpoints succeed.

**Power.**

- K1 has 6,000 positions in 63 passage clusters. The expected standard error of a paired difference is about 1 to 1.5 points, adequate for +3.
- K2 has 450 types, a standard error of about 2 to 3 points. It is adequate for +5 only with an effect of about 6 points or more.
- Band A in K2 (79 types) is reported but underpowered.

**Gates, run first; any failure stops the run and is reported.**

- **G1, withholding.** Every arm's input for every position is logged. None may contain the target word, its other occurrences in the window, or any spelling feature.
- **G2, weights.** The SHA-256 of every model file is the same before and after.
- **G3, fresh disjointness.** No shared 12-word shingle with the education corpus. This has already been checked: 0 shared.
- **G4, estates untouched.** The education estate files equal FROZEN.json before and after. Phase 1 writes no estate.
- **G5, seal.** The Phase 2 file's SHA-256 is unchanged, and no Phase 1 code path opens it.

**Closure.**

1. The gates pass first.
2. Every measure is run once on the Phase 1 test sets.
3. Everything is reported against this document, negative results included.
4. Nothing is tuned on test.

## Limitations stated in advance

- **Familiar, not novel.** Phase 1 classifies familiar words. Their training contexts shaped the SPR model and the count-based arms alike, so success is necessary for assimilation but does not demonstrate it. Phase 2 exists for that.
- **The gold label is the frozen dictionary itself.** The sense-majority WordNet class and the type-majority tag are the targets. The question is whether the machine can reproduce, from context, the classification it was given.
- **Classification is retrospective:** it uses right context. Nothing here enters a prospective path.

## Frozen sets

Built by `benchmarks/stagecplus/build_sets.py` (SHA-256 `0cc681c7…`). The manifest is `sets_manifest.json`.

| File | SHA-256 |
| --- | --- |
| fresh\_phase1.jsonl | `2279031019125e2c…` |
| fresh\_phase2\_sealed.jsonl | `2d6b46664321b5cb…` |
| K1\_test, K2\_test, paragraphs\_test; the dev counterparts | in the manifest |
