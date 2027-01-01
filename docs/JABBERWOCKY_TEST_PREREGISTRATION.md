```
PLASTIC EX MACHINA: THE JABBERWOCKY TEST
Bidirectional symbolic fibre discrimination: pre-registration
Drafted 2 January 2027. Amended the same day with Chas's seven amendments (section 10), then sealed (sha256 in
JABBERWOCKY_TEST_PREREGISTRATION.sha256). Nothing implemented or scored. No change to the deployed machine,
VSSM, the iterator specification or the release. Measure before constructing.

0. FEASIBILITY FINDINGS (read-only audit, 2 Jan 2027)
F1  The symbol inventory of education-gen2 is 868 symbols (70 semantic classes, 64 syntactic tags observed),
    so a fixed-width code needs 10 bits.
F2  The iterator keeps only recent control history: exact recovery is guaranteed for about 26 control bits
    (the codon result), with contraction about 0.38 per bit. Exact recoverability and discriminative
    persistence are distinct, and E3 measures both.
F3  With per-bit contraction below 1/2 and binary branch selection, the terminal state behaves like a coordinate
    in which the most recent bits weigh most, so nearness may reduce to a shared recent-bit suffix. The quadratic
    map is locally orientation-reversing (derivative -2x). Comparators G (signed and positive affine maps) and S
    (recent-bit suffix) separate numerical geometry from contraction and from plain suffix matching.
F4  The NLTK tagger tags each word from the words at -2, -1, +1 and +2, so occurrence symbols of neighbours carry
    information about the target.
F5  Dictionary provenance: all 43,407 type tags come from the education training partition, as the majority
    tagger output. They were therefore computed with held-out words visible as tagger context. This is addressed
    in 3.4.
F6  Jabberwocky exposure: none. The estate's only Carroll source is Symbolic Logic (pg28696), and no Jabberwocky
    word occurs; a single substring hit is "stoves" in Grant's memoirs.
F7  Prior work: Stage C+ Track G stopped at its leakage gate because plural and possessive forms leaked, and it
    had an accumulation defect. Both are designed out (3.3, 4.2, 4.4).
F8  Confirmatory material: the Stage C+ Phase 2 sealed set (64 passages, 77,712 words; sha256 2d6b46664321b5cb...).
    It has never been opened by any scoring code.

1. QUESTION, OUTCOMES, SECONDARY OBJECTIVE
Does bidirectional iterator digestion of neighbouring symbol chains give a coordinate that predicts the grammatical
(and semantic) class of an unfamiliar literal better, or more cheaply, than the strongest ordinary comparator?
  O1  Classification succeeds but the iterator gives no advantage.                  -> this mechanism closes
  O2  Comparable performance at materially lower representational or computational cost.
  O3  Additional transferable discrimination.
  O2 or O3 would warrant further investigation.
Stated prior (recorded before scoring, and shared by Chas): contraction and recent-suffix discrimination probably
explain most, if not all, of the iterator's apparent competence; O1 is the most likely outcome.
Secondary objective: a parsimonious, reusable method for measuring the informational utility of a prospective
associative binding (section 5.3), valid whatever the iterator's verdict.

2. DATA
  Reference (fitting)  education-gen2 training partition (956 passages, 1.12M occurrences), read-only copy.
  Dev                  education validation partition and the Stage C+ Phase 1 fresh set (already scored once).
                       Used only for the choices listed in 4.5; no evidence is drawn from it.
  Confirmatory         the Stage C+ Phase 2 sealed set, checksum verified at opening. Opened once.
  Challenge            Jabberwocky and a generated nonce set (section 6).

3. CONSTRUCTION
3.1 Targets: occurrences tagged open-class in unmasked text (NN, NNS, NNP, NNPS, VB, VBD, VBG, VBN, VBP, VBZ, JJ,
    JJR, JJS, RB, RBR, RBS: 16 grammatical classes). Labels:
      occurrence grammatical = the tag of that occurrence;
      semantic               = the WordNet lexname of the target's symbol;
      joint                  = the symbol.
3.2 Held-out identities. Lemma families (a lexeme with its regular plural, possessive and verb inflections) are
    split by a seeded hash: 20% held out, stratified by frequency band. Reference statistics use visible families
    only. Scored targets are held-out families, plus confirmatory words absent from the estate (reported
    separately).
3.3 Masking and leakage classes. At the target position, the literal and its symbol are removed. In chains:
      (i)   members of the target's lemma family are replaced by UNKNOWN (must then count 0, gate E1);
      (ii)  derivationally related forms sharing the target's stem are counted; a sensitivity run masks them too;
      (iii) neighbours that share the target's class but not its identity are legitimate evidence; they are
            counted and not masked.
    Words unknown to the dictionary take UNKNOWN in every arm alike.
3.4 Dictionary (neighbour classes).
      Primary:   type classes re-derived, in scratch only, from the training partition after every held-out-family
                 token has been replaced by a fixed placeholder before tagging. No class then depends on a
                 held-out word.
      Secondary: the original type_tag table.
      Secondary: occurrence symbols, retagged with the target masked.
    All differences are reported.
3.5 Chains: dictionary classes of the n nearest tokens each side, n in {1, 2, 4, 8}. Tokens do not cross a
    paragraph boundary; short windows are filled with the BOUNDARY code.
3.6 Encoding: each symbol, plus UNKNOWN and BOUNDARY, gets a fixed 10-bit code. Four assignments: E0, symbol-table
    order; E1 to E3, seeded permutations (seeds 1, 2, 3).
3.7 Digestion: the canonical forward map of verify.py (Encoder A') with seed 0.087801 on the exact 14-decimal
    lattice. Open-loop: one control bit per step selects the branch, with no J feedback. Each side is digested
    from its far end towards the target. Signature = (xL, xR).

4. ARMS, ESTIMATOR, SCORING
4.1 Arms. Every arm gets the same chains, window, masking and dictionary.
  Iterator arms:
    I    Iterator, bidirectional                                   the test arm
    D    Iterator, one side only (left; right reported)
    E    I under each code assignment E0 to E3, and with window order shuffled (multiset kept)
  Ordinary comparators (eligible for the decision rules):
    A    unconditional class frequencies
    B    symbol n-gram contexts, Witten-Bell interpolated back-off
    C    exponentially weighted context vectors, both sides; decay per symbol mu^10 (primary) and 0.5 (secondary),
         mu being the measured per-bit contraction
    Gs   signed affine map  x <- (1-mu)*b + mu*(1-x)  on the same bits (orientation-reversing, as the quadratic
         map is; primary affine comparator)
    Gp   positive affine map  x <- (1-mu)*b + mu*x  (secondary)
    S    direct recent-bit suffix: the last L bits each side, L the measured exact-recovery horizon, with
         Witten-Bell back-off over suffix length
  Qualified comparator (reported, excluded from the decision rules):
    F    the frozen Arm A generator, its left-context distribution marginalised to the class (compared with D).
         Arm A's education included occurrences of held-out families, so F is not held-out-clean.
4.2 Estimator for the signature arms (I, D, E, Gs, Gp): kNN in signature space (Euclidean, lattice integers scaled
    to [0,1)) gives counts n_c, and
        P(c|s) = (n_c + beta*P0(c)) / (k + beta).
    C uses the same form with cosine kNN; B and S use their back-off, with beta*P0 at the root. The prior is itself
    smoothed: P0(c) = (N_c + 1) / (N + 16), from visible reference occurrences. Every probability is strictly
    positive.
4.3 Window per arm: chosen on dev from {1, 2, 4, 8}.
4.4 Accumulation, over m in {1, 2, 4, 8} encounters of a held-out family.
    Identity labels only: the family's semantic class, and its dominant grammatical class (the majority tag over
    its sampled encounters). Occurrence-specific roles are scored at m = 1 only.
    Two pooling rules, both reported for every arm:
      product (assumes conditionally independent evidence about one latent class):
          log P(c|e1..em) = sum_i log P(c|ei) - (m-1) log P0(c), renormalised;
      linear pool: the mean of the per-encounter posteriors.
    Calibration is assessed for each (ECE, reliability). No decision rule depends on accumulation.
4.5 Dev choices, the same grid for every arm: k in {16, 64, 256}; beta in {2, 8, 32}; window; C's secondary decay.
    mu and L are fixed by gate E3. Nothing else is tuned.

5. ENDPOINTS AND DECISION RULES (confirmatory set, held-out families, m = 1, primary dictionary)
5.1 Principal endpoint: held-out log loss, in bits per occurrence, of the 16-class occurrence grammatical label.
    Strongest ordinary comparator, R = the arm among A, B, C (both decays), Gs, Gp and S with the lowest
    confirmatory log loss. Delta = LL(R) - LL(I). The 95% CI is a bootstrap over lemma families (10,000
    resamples, seed 0), re-selecting R inside each resample to account for the selection.
5.2 Rules:
    O3  Delta >= 0.05 bits with CI excluding 0, in every one of E0 to E3.
    O2  non-inferiority (Delta >= -0.02 bits and CI lower bound > -0.05) in every one of E0 to E3, AND a material
        cost advantage over R: at most 50% of R's index bytes, or at most 50% of R's total computational cost
        (signature construction plus indexing plus interrogation). Each cost is reported separately.
    O1  otherwise. The mechanism closes. No further search over encodings, seeds, windows or estimators.
    Attribution: if Gs or S matches I within 0.02 bits, any advantage is attributed to contraction or suffix
    discrimination, not to the quadratic map.
5.3 Informational utility (the secondary objective).
    (a) Incremental informational utility:
            DeltaC = LL(R) - LL(R log-linearly mixed with I),
        in bits per occurrence; the mixture weight is fitted on dev only.
    (b) Capacity response: for every arm, log loss C(B) at index capacity B = 1/8, 1/4, 1/2 and all of the
        reference occurrences. Finite differences -dC/dB are reported in bits per occurrence per MB of index,
        between successive capacities.
    (c) Interrogation time: reported separately, in ms per query.
    No storage bytes are subtracted from predictive bits: no amortisation model is assumed.
5.4 Secondary measures, reported for every arm:
      accuracy; calibration (ECE, 15 bins, and reliability curves);
      semantic and joint log loss;
      accumulation curves (4.4);
      fibre separation (between-class to within-class variance ratio) and effective dimension (participation ratio);
      signature collisions;
      construction, indexing and interrogation costs;
      the secondary dictionaries (3.4) and the derivational-masking sensitivity run (3.3 ii);
      words absent from the estate.

6. JABBERWOCKY CHALLENGE (excluded from fitting and calibration)
6.1 The poem, in three variants:
      (a) original;
      (b) invented words replaced by seeded random nonce words, once with the original suffixes kept and once
          with suffixes stripped;
      (c) each window shuffled, symbol frequencies preserved.
    Invented neighbours take UNKNOWN. An oracle-assisted run, giving them their true neighbouring symbols, is
    reported separately. Reported as per-word grammatical and semantic distributions; qualitative.
6.2 A scored nonce set: 2,000 seeded targets from confirmatory sentences, with every open-class word replaced by a
    length-matched nonce; target roles are the original tags. Generated and checksummed before scoring. Scored on
    the section 5 endpoints, reported separately.
6.3 Nonce invariance check. Under the primary UNKNOWN encoding, the suffix-kept and suffix-stripped variants must
    yield identical chains, signatures and scores (gate E7). This is a check, not independent evidence.
    Morphological cues are tested only in a secondary condition, where unknown neighbours take suffix-derived
    classes; there the two variants are expected to differ.
6.4 Success looks like: grammatical loss well below the prior; a clear rise under shuffling; and semantic
    distributions that stay close to the prior. Invented meanings are never treated as established knowledge.

7. ENGINEERING GATES (dev only, before the confirmatory set is opened; any failure stops the run)
  E1  Leakage: 3.3 (i) counts 0; (ii) and (iii) are reported; no arm reads an unmasked occurrence symbol.
  E2  Iterator conformance: open-loop digestion reproduces verify.py exactly on its published test vectors.
  E3  Horizon, for each distance d = 1..8 (altering one symbol at distance d):
        (a) the probability that the signature changes at all (exact recoverability horizon, giving L);
        (b) the distribution of displacement magnitude, as a ratio to the median distance to the k-th nearest
            reference neighbour (k = 64), the ordinary between-signature variation (discriminative persistence
            horizon: the largest d with median ratio >= 1);
        (c) the per-bit contraction mu = exp(mean log |local derivative|) along reference trajectories.
  E4  Determinism: two runs give byte-identical signatures and scores.
  E5  Conservation: identical checks before and after; read-only throughout.
  E6  The sealed-set checksum is verified at opening.
  E7  Nonce invariance (6.3).

8. BUDGET
  CPU only; no GPU, no training (Arm A is used for inference only).
  Estimate: about 0.5 billion iterator steps plus the affine and suffix arms, kNN, baselines, re-tagging (3.4)
  and capacity runs: 10 to 30 CPU-hours. Memory at most 8 GB. Derived indices go in scratch only.

9. DISCIPLINE
  Read-only copies under the conservation protocol. Every result reported, negative ones included. One
  confirmatory opening. No post-hoc arms. Any change after sealing is a dated addendum, made before the
  confirmatory set is opened.

10. AMENDMENTS ADOPTED BEFORE SEALING (Chas, 2 Jan 2027)
  1 Horizon: exact recoverability vs discriminative persistence .......... F2, E3 (a)-(b)
  2 Contraction: per-bit mu vs per-symbol mu^10; signed affine Gs primary,
    positive Gp secondary; recent-bit suffix comparator S .................. F3, 4.1, E3 (c)
  3 Informational pressure: DeltaC retained; -dC/dB finite differences;
    interrogation time separate; no bytes subtracted from bits ............ 5.3
  4 Leakage and calibration: dictionary provenance audit and re-derivation;
    smoothed prior; leakage classes (i)-(iii); Arm A qualified ............. F5, 3.3, 3.4, 4.1, 4.2
  5 Accumulation: identity labels vs occurrence roles; product and linear
    pools with calibration assessed ........................................ 4.4
  6 Decisions: against the strongest ordinary comparator, re-selected per
    resample; O2 across all four encodings; full cost accounting .......... 5.1, 5.2
  7 Nonce invariance as a check, not evidence .............................. 6.3, E7
```
