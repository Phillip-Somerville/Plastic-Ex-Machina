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
