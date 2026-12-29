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
