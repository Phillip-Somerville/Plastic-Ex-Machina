```
PLASTIC EX MACHINA: THE JABBERWOCKY TEST. CAPACITY RESPONSE AND COST ACCOUNTING
2 January 2027. An independently addressable section of the experimental record, kept for later architectural
consideration as an instrument for measuring informational pressure. Every figure is extracted from the single
confirmatory run (confirm.json); nothing was re-run. Full machine-readable record:
benchmarks/jabberwocky/results/capacity_and_cost.json.

1. METHOD (pre-registration 5.3 b and c; Addendum B2 g and h)
  For each arm at its frozen dev choice, the log loss C(B) is measured at index capacity B = 1/8, 1/4, 1/2 and all of
  the 445,654 reference occurrences. The subsamples are nested and seeded (seed 0), and P0 is taken from each
  subsample. Queries are the 8,480 confirmatory held-out-family targets.
  Informational pressure is the finite difference -dC/dB between successive capacities, in bits per occurrence per
  MB of index. No storage bytes are subtracted from predictive bits: no amortisation model is assumed.
  Index bytes: 8 bytes per stored coordinate or key, 4 bytes per group size, 6 bytes per (class, count) entry,
  6 bytes per nonzero of a stored vector.
  CPU time is process seconds, split into construction, indexing and interrogation. Interrogation includes
  query-side signature construction.

2. CAPACITY RESPONSE (bits per occurrence; index in MB; -dC/dB in bits per occurrence per MB)
  arm        C(1/8)  C(1/4)  C(1/2)  C(1)    MB at 1/8   MB at 1   -dC/dB: 1/8-1/4  1/4-1/2  1/2-1
  I          2.478   2.366   2.276   2.206     0.278      0.777            0.908    0.551    0.330
  Gs         2.476   2.363   2.274   2.206     0.278      0.777            0.913    0.550    0.320
  Gp         2.462   2.350   2.258   2.203     0.278      0.777            0.908    0.560    0.260
  B          2.413   2.324   2.250   2.191     0.171      0.508            1.104    0.674    0.399
  D          2.373   2.337   2.308   2.281     0.185      0.533            0.415    0.262    0.179
  S          3.190   2.906   2.732   2.558     0.791      2.066            0.874    0.418    0.326
  C 0.5      2.333   2.258   2.200   2.142     5.317     42.306            0.014    0.006    0.003
  C mu^10    2.374   2.305   2.256   2.219     5.317     42.306            0.013    0.005    0.002
  A (prior)  3.332   3.334   3.337   3.337     0          0                  -        -        -

3. COST AT FULL CAPACITY (principal run, E0; CPU seconds)
  arm        index bytes   construct   index   interrogate   ms per query   log loss
  A                   64       0        0        0.014          0.002       3.337
  B              508,386       0.008    0.145    0.120          0.014       2.191
  C 0.5       42,306,334       0        1.265   55.754          6.575       2.142
  C mu^10     42,306,334       0        1.255  121.391         14.315       2.219
  I              777,370       0.487    0.436    0.954          0.113       2.206
  Gs             777,370       0.062    0.440    0.941          0.111       2.206
  Gp             777,370       0.058    0.438    0.939          0.111       2.203
  S            2,065,662       0.031    0.786    0.910          0.107       2.558
  D              533,190       1.033    0.372    0.816          0.096       2.281
  F (qualified) 2,532,660      0        0        9.555          1.127       2.278
  Iterator against R (C 0.5), in every encoding: 1.8% of the index bytes and 3.3% of the total CPU.
  Iterator digestion costs about 8 times the affine arms' construction (Python big integers against numpy).
  The costs of the absent-word, nonce and secondary-dictionary runs are in the JSON record.

4. WHAT THE MEASUREMENTS SHOW
  - Regimes. The compact arms (two numbers per occurrence, or a short symbol context) gain about 0.3 to 0.4 bits
    per MB over the last doubling. The exhaustive context-vector arm gains about 0.003. This two-orders-of-magnitude
    difference in informational pressure is invisible in log loss alone.
  - Frontier. The symbol n-gram (B) dominates the iterator at every capacity: fewer bytes and lower loss. At full
    capacity, B and C 0.5 are the two ends of the measured cost-performance frontier: B the cheapest good
    predictor, C the lowest loss at about 83 times B's index. Every other full-capacity arm is dominated by B.
    Across all capacities, the frontier is B's curve, one D point (1/8: 0.185 MB, 2.373 bits) and C 0.5 at full
    capacity.
  - No curve has saturated at 445,654 occurrences. Every arm would still gain from more reference material.
  - The contraction arms (I, Gs, Gp) have indistinguishable curves: the quadratic map leaves no trace in
    capacity response either.

5. PROGRAMME RESOURCES
  Confirmatory run 1,436 s. Whole programme, gates to results, about one CPU-hour on two cores, against the
  registered 10 to 30 CPU-hours. One dev attempt was killed for memory (preserved).
```
