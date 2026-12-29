# VSSM Phase I — frozen reference (closed 27 Dec 2026)

Reference architecture: causal Transformer body (2 layers; widths 64/128/256), literal word history,
predicts linguistic tuple (semantic + syntactic, K = 434 on split 0) through an efficient bucketed
class softmax; the word within the tuple is resolved neurally (nn_train2.py --head hier --scheme SY).
Hybrid variant additionally mixes the static contextual dictionary (count resolver, previous two
words) into the within-tuple choice (nn_eval2.py, weight tuned on validation).

Headline (2 seeds x 6 configurations, test bits/token, vs the validation-chosen stronger literal model):
  class softmax, both mixed with the same order-6 count model: -0.035 +/- 0.014 (6/6 configurations)
  class softmax, neural only:                                 -0.029 +/- 0.021 (5/6; ties at width 64)
  hybrid, neural only:                                        -0.114 +/- 0.019 (6/6)
  linguistic vs Brown, class softmax, with 6-gram:            -0.034 +/- 0.017 (6/6)
  linguistic vs Brown, static dictionary, with 6-gram:        +0.041 +/- 0.013 (Brown better, 6/6)
Full tables: results/nn2/seed_summary.txt. Every file is listed with its SHA-256 in MANIFEST.sha256.
