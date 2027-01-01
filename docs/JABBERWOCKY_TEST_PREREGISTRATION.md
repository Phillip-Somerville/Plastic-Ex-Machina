```
PLASTIC EX MACHINA: THE JABBERWOCKY TEST
Bidirectional symbolic fibre discrimination: pre-registration (DRAFT for joint review)
2 January 2027. Nothing has been implemented or scored. No change to the substrate, VSSM, iterator or release.

0. FEASIBILITY FINDINGS (read-only audit, 2 Jan 2027)
F1  The symbol inventory of education-gen2 is 868 symbols (70 semantic classes, 64 syntactic tags observed),
    so a fixed-width code needs 10 bits.
F2  Effective horizon. The iterator keeps only recent control history: the guaranteed recoverable suffix is
    about 26 control bits (the codon result), with per-step contraction about 0.38. At 10 bits per symbol that
    is about 2.6 symbols. Context windows of 4 and 8 symbols therefore probably add little beyond about three
    symbols. This is measured first (gate E3), not assumed.
F3  Expected mechanism. With contraction below 1/2 and binary branch selection, the terminal state behaves like
    a coordinate in which the nearest control bit is most significant. Nearness of two signatures then largely
    means a shared recent bit suffix, and partial matches within one symbol's code depend on how symbols are
    assigned to codes. The pivotal control is therefore G (below): an affine map with the same contraction, fed
    the same bits. It separates what the quadratic map contributes from what contraction alone contributes.
F4  Tagger leakage. The NLTK tagger tags each word using the words at +1, +2, -1 and -2. The occurrence symbols
    of a target's neighbours therefore carry information about the target itself. Primary chains use type
    symbols (context-free, per lexeme); occurrence symbols are used only after retagging with the target masked,
    and reported as secondary.
F5  Jabberwocky exposure: none. The estate's only Carroll source is Symbolic Logic (pg28696), and no Jabberwocky
    word occurs; a single substring hit is "stoves" in Grant's memoirs. The poem is clean as an external
    challenge.
F6  Prior work. Stage C+ Track G asked a closely related question: class inference for withheld words,
    accumulating over k = 1, 2, 4, 8. It stopped at gate G1 because plural and possessive forms leaked, and it
    had an accumulation defect: P(z)^(1-k) zeroed the baselines. Both faults are designed out below (3.3 and 4.4).
F7  Confirmatory material: the Stage C+ Phase 2 sealed set (64 passages, 77,712 words; sha256 2d6b46664321b5cb...,
    verified today). It has never been opened by any scoring code, so it is fresh for this test. Its sources are
    The Prince, Jane Eyre, Dorian Gray, Dracula, Wuthering Heights, Frankenstein, and 15 Wikipedia articles.

1. QUESTION AND OUTCOMES
Does bidirectional iterator digestion of neighbouring symbol chains give a coordinate that predicts the grammatical
(and semantic) class of an unfamiliar literal better, or more cheaply, than matched ordinary statistics?
  O1  Classification succeeds but the iterator gives no advantage over the matched controls.   -> close this mechanism
  O2  Comparable performance at materially lower storage or interrogation cost.                -> further work warranted
  O3  Additional transferable discrimination beyond the matched controls.                      -> further work warranted
Stated prior (recorded before scoring): given F2 and F3, O1 is the most likely outcome.

2. DATA
  Reference (fitting)  education-gen2 training partition (956 passages, 1.12M occurrences), read-only copy.
  Dev                  education validation partition and the Stage C+ Phase 1 fresh set (already scored once,
                       by Track G). Used only for the registered choices in 4.5; no evidence is drawn from it.
  Confirmatory         the Stage C+ Phase 2 sealed set, checksum verified at opening. Opened once.
  Challenge            Jabberwocky (section 6) and a generated nonce set (section 6).

3. CONSTRUCTION
3.1 Targets. Occurrences whose reference tag is open-class: NN, NNS, NNP, NNPS, VB, VBD, VBG, VBN, VBP, VBZ,
    JJ, JJR, JJS, RB, RBR, RBS (16 grammatical classes). Labels:
      grammatical = the tagger's tag in unmasked text (used as the label only);
      semantic    = the WordNet lexname in the target's symbol;
      joint       = the symbol.
3.2 Held-out identities. Lemma families (a lexeme with its regular plural, possessive and verb inflections)
    are split by a seeded hash: 20 per cent held out, stratified by frequency band. Reference statistics use
    visible families only. Scored targets are occurrences of held-out families, plus confirmatory words
    absent from the estate altogether (reported separately).
3.3 Masking. At the target position, the literal and its symbol are removed. Any neighbour belonging to the
    target's lemma family is replaced by the UNKNOWN code. Neighbours unknown to the estate also take the
    UNKNOWN code, in every arm alike.
3.4 Chains. Type symbols of the n nearest tokens on each side, n in {1, 2, 4, 8}. Tokens do not cross a
    paragraph boundary; where a window runs short, the reserved BOUNDARY code is used.
3.5 Encoding. Each symbol, plus UNKNOWN and BOUNDARY, gets a fixed 10-bit code. Four assignments are fixed
    now: E0, symbol-table order; E1 to E3, seeded permutations (seeds 1, 2, 3).
3.6 Digestion. The canonical forward map of verify.py (Encoder A') with seed 0.087801 on the exact 14-decimal
    lattice. It runs open-loop: one control bit per step selects the branch, with no J feedback. The left chain
    is digested from its far end towards the target, the right chain likewise from its far end. The signature
    is the pair (xL, xR) of terminal lattice integers.

4. ARMS, ESTIMATOR AND SCORING
4.1 Arms. Every arm receives the same chains, window and masking.
  I   Iterator, bidirectional (xL, xR)                              the test arm
  A   Unconditional class frequencies                               floor
  B   Symbol n-gram context counts (left a, right b), Witten-Bell interpolated back-off
  C   Exponentially weighted context vectors, both sides, decay per symbol matched to the measured iterator
      contraction (primary) and 0.5 (secondary)                     PRINCIPAL COMPARATOR
  D   Iterator, one side only (left; right reported)
  E   Iterator with (i) each of the four code assignments and (ii) window order shuffled, multiset kept
  F   Arm A, the frozen VSSM generator: its left-context symbol distribution marginalised to the class
      (inference only; compared with D)
  G   Affine map x <- mu*x + b*(1-mu) on the same bit stream, mu matched to the measured contraction
      (isolates the quadratic nonlinearity)
4.2 Estimator (I, D, E, G). k-nearest-neighbour in signature space (Euclidean on the lattice integers scaled to
    [0,1)), giving class counts n_c, smoothed towards the unconditional prior P0:
        P(c|s) = (n_c + beta*P0(c)) / (k + beta)
    Arm C uses the same form, with cosine kNN over its vectors. Arm B uses its back-off model, with the same
    beta prior at its root. Every probability is strictly positive.
4.3 Window per arm: chosen on dev from {1, 2, 4, 8}, then fixed.
4.4 Accumulation over m encounters of the same held-out literal, m in {1, 2, 4, 8}, identical for all arms:
        log P(c | e1..em) = sum_i log P(c|ei) - (m-1) log P0(c), renormalised.
    Positivity (4.2) prevents the Track G defect.
4.5 Registered dev choices (same grid for every arm): k in {16, 64, 256}, beta in {2, 8, 32}, window (4.3),
    and for arm C the secondary decay. Nothing else is tuned.

5. ENDPOINTS AND DECISION RULES (confirmatory set, held-out families, m = 1)
  Principal: held-out log loss, in bits per occurrence, of the 16-class grammatical label.
  Delta = LL(C) - LL(I). 95% confidence intervals by bootstrap over lemma families (10,000 resamples, seed 0).
  O3 if Delta >= 0.05 bits, the CI excludes 0, and both hold for all four code assignments (E0 to E3).
     The result is reported alongside G: if G matches I, the advantage is attributed to contraction, not to
     the quadratic map.
  O2 if Delta >= -0.02 bits with CI lower bound > -0.05 (non-inferiority), and I costs at most 50% of C in
     index bytes and interrogation time.
  O1 otherwise. The mechanism closes. No further search over encodings, seeds, windows or estimators.
  Informational pressure: DeltaC = LL(best of B and C) - LL(that arm log-linearly mixed with I). The mixture
  weight is fitted on dev only. Reported in bits per occurrence, net of the iterator's added index bytes per
  occurrence.
  Secondary, reported for every arm: accuracy; calibration (expected calibration error, 15 bins, and
  reliability curve); semantic and joint log loss; the accumulation curve at m = 1, 2, 4, 8; fibre separation
  (between-class to within-class variance ratio) and effective dimension (participation ratio); signature
  collisions (distinct chains, identical signature); storage, construction and interrogation costs; the
  results on absent-from-estate words.

6. JABBERWOCKY CHALLENGE (excluded from fitting and calibration)
6.1 The poem, in three variants:
      (a) original;
      (b) invented words replaced by seeded random nonce words, once with the original suffixes kept and once
          with suffixes stripped;
      (c) each window shuffled, symbol frequencies preserved.
    Invented neighbours are UNKNOWN. A separate oracle-assisted run gives them their true neighbouring symbols,
    and is reported as such. Reported as grammatical and semantic distributions per invented word. Qualitative.
6.2 The scored nonce set. From the confirmatory passages, sentences are seeded-sampled, and every open-class
    word is replaced by a length-matched nonce (suffix-kept and suffix-stripped variants). Target roles are the
    original tags. 2,000 targets. Generated and checksummed before any scoring. The same endpoints as section 5,
    reported separately.
    Success looks like: grammatical log loss well below the prior; a clear rise under shuffling (c); and semantic
    distributions that stay close to the prior (calibrated ignorance). Precise invented meanings are never
    treated as knowledge.

7. ENGINEERING GATES (dev only, before the confirmatory set is opened; any failure stops the run)
  E1 Leakage: no target-family token or symbol appears in any chain, and no arm reads occurrence symbols
     except the secondary masked-retag run.
  E2 Iterator conformance: open-loop digestion reproduces verify.py exactly on its published test vectors.
  E3 Horizon: the fraction of signature changes when one symbol at distance d = 1..8 is altered; the measured
     contraction mu (used by arms C and G) is fixed from it.
  E4 Determinism: two runs give byte-identical signatures and scores.
  E5 Conservation: the checks before and after the run are identical; the estate is read-only throughout.
  E6 The sealed-set checksum is verified at opening.

8. BUDGET
  CPU only; no GPU, no training (Arm A is used for inference only).
  Estimate: about 0.5 billion iterator steps (four windows, four encodings, two sides, about 400,000
  reference occurrences), plus kNN and baselines: 10 to 30 CPU-hours.
  Memory: at most 8 GB, within the current workspace.
  Storage: a few hundred MB of derived indices, in scratch only.

9. DISCIPLINE
  Read-only copies under the conservation protocol. Every result is reported, negative ones included. One
  confirmatory opening. No post-hoc arms. This document is checksummed once accepted, before any code is run.
```
