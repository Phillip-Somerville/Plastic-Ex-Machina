```
PLASTIC EX MACHINA: THE JABBERWOCKY TEST. ADDENDUM B
Dated 2 January 2027. Written after the registered dev choices and BEFORE the confirmatory set is opened. It records
one observation (no change made) and the implementation details that the pre-registration and Addendum A left open.
No amendment, no additional arm, no optimisation outside the registered dev grid.
Frozen dev choices: benchmarks/jabberwocky/results/choices.json, sha256 5162958e10721795dcd2b75a1f3dfbb1df2fbf60b1b39aa00fc63d709afaead6.

B1. OBSERVATION ON COMPARATOR S (no change made)
  Comparator S is run exactly as registered, with Witten-Bell interpolation at every recent-bit suffix length. On
  dev, this estimator degrades as the window lengthens, because it interpolates once per bit. Many deeper levels
  hold the same occurrences as their parent, and a context seen a few times is re-interpolated at each of up to 22
  levels, so the estimate becomes overconfident. At window 1 (10 bits) S scores below the prior. At windows 2 to 8
  (20 to 22 bits) it scores above the prior. The registered dev choice therefore gives S window 1. In practice S
  tests a 10-bit suffix, not the 22-bit horizon.
  Consequences. R is the best of the seven ordinary comparators, so a weak S cannot make R weaker. It cannot flatter
  the iterator in O2 or O3. Attribution (5.2) holds if EITHER Gs or S matches I within 0.02 bits. If attribution
  fails, it fails without a full-strength suffix test; this is reported as a limitation of the registered S.

B2. IMPLEMENTATION DETAILS
  Estimators
   a. kNN ties: reference occurrences with identical signatures (or identical context vectors, for C) form one
      group. A group that straddles the k-th place contributes in proportion to its class counts. Ties are shared,
      not broken arbitrarily.
   b. C's cosine kNN is exact: the similarity to every distinct reference vector is computed, and ties are ordered
      by similarity, then index.
   c. B and S: the root is (N_c + beta*P0(c)) / (N + beta) over the whole reference, with Witten-Bell at every
      deeper level. B's level j is the j nearest symbols on each side. S's level l is the l most recent bits on
      each side, for l = 0 to min(22, 10n). Context keys are 64-bit hashes (B) or exact bit strings (S).
   d. Gs and Gp start from the scaled canonical seed and are rounded at each step to the iterator's lattice count
      (B - A states).
   e. F: the generator's next-symbol distribution, marginalised to the 16 classes, is treated as k pseudo-counts in
      the registered estimator form, with D's frozen k and beta. This keeps it strictly positive (the generator has
      no NNPS symbol). UNKNOWN is passed as (unknown, NN), and BOUNDARY positions are omitted.
   f. 5.3 (a): the mixture weight of I, a grid of 0 to 1 in steps of 0.01, is fitted on dev for every comparator and
      every encoding, and frozen in the choices file.
  Measures
   g. Costs are CPU seconds (process time), reported separately for construction, indexing and interrogation.
      Interrogation includes query-side signature construction. Index bytes: 8 bytes per stored coordinate or key,
      4 bytes per group size, 6 bytes per stored (class, count) entry for the 16-class table, and 6 bytes per
      nonzero of a stored vector. A: 64 bytes. F: the size of the model file.
   h. Capacity (5.3 b): nested seeded subsamples (seed 0) of the reference occurrences. P0 is taken from the
      subsample, and each arm uses its frozen choices.
   i. Accumulation (4.4): one seeded sample (seed 44) of m encounters for each eligible family. The majority label
      is taken over the sampled encounters; ties go to the lower class index.
   j. Arm E with shuffled order: both the reference windows and the query windows are shuffled (seeds 101 and
      102), keeping each multiset. Jabberwocky variant (c) shuffles the poem's windows only; the reference is
      untouched.
   k. Secondary dictionaries and the derivational-masking run are scored at E0 only, with every arm's frozen
      choices. The occurrence-symbol dictionary retags 12 tokens on each side of the target, with the target
      replaced by the placeholder. Symbols outside the primary code set are appended to an extended E0 table (at
      most 1,024 codes); any beyond that count as UNKNOWN, and the number is reported.
   l. Nonce set (6.2): 2,000 targets sampled with seed 62 from all open-class occurrences in the confirmatory
      paragraphs. Every open-class word is replaced by a length-matched nonce (seed 63) that is absent from the
      lexicon and the dictionary. The set is written and checksummed before any scoring. Bootstrap units are the
      families of the original words.
   m. Secondary suffix-derived condition (6.3): an unknown word takes the majority dictionary symbol of its longest
      word-final suffix (4 to 1 letters) shared by at least 5 dictionary forms of open class; otherwise it takes
      UNKNOWN.
   n. Arm D_R (the right side, reported) uses D's frozen choices.

B3. REGISTERED CONSEQUENCES OF THE DEV CHOICES (recorded, not changed)
  I, Gs and Gp choose window 1, k = 16 (the edge of the registered grid) and beta = 2. With a one-symbol window
  there is no order to shuffle, so the shuffled-order control (arm E) and Jabberwocky variant (c) cannot change I,
  Gs or Gp. They can still change D (window 2) and C (window 8). The grid is not extended.

B4. ENGINEERING RUNS PRESERVED
  Dev attempt 1 was killed for memory at window 8 (the cosine similarity blocks, with a smoke test running beside
  it). Its log is kept. The block size was reduced and the arithmetic is unchanged; windows 1 to 4 reproduced
  exactly. The smoke tests of the dev stage and of the confirmatory pipeline ran on dev material with a reduced
  reference (the Phase 1 set stood in for the sealed set, which was not read). They are kept in scratch and are
  not results. The smoke test found that F's loss was infinite, which is fixed by e.
```
