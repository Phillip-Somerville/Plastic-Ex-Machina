```
PLASTIC EX MACHINA: THE JABBERWOCKY TEST. ADDENDUM A
Dated 2 January 2027. Written after the engineering gates and before the registered dev choices; before the
confirmatory set is opened. The sealed pre-registration (sha256 43b8819c...) is unchanged; this addendum records
clarifications requested by Phill and Chas, and fixes implementation details left open by the registration.

A1. SUFFIX LENGTH FOR COMPARATOR S
  L = 22 control bits (2.2 symbols) is the EMPIRICALLY SUPPORTED exact-recovery length, not a universal
  mathematical guarantee. Criterion: the canonical decoder (branch by the threshold T, inverse k_of, stopping only
  where k_of has no preimage) recovered the last 22 bits exactly in all 40,000 tested histories (20,000 random
  80-bit histories and 20,000 real dev chains). Longer suffixes are recovered less often: 24 bits in 99.64% of
  histories, 26 in 94.59%, 28 in 78.15%, 30 in 26.07%. Comparator S uses the last min(22, 10n) bits on each side.
  Discriminative persistence is distinct and shorter: about 1 symbol (gate E3).

A2. HOLD-OUT ELIGIBILITY (narrows the registered sampling population)
  Only lemma families whose majority tag in the reference (training) partition is open-class were eligible for
  hold-out: 30,593 of 32,324 families. The 20% stratified split held out 6,120 of them. Families that are mostly
  closed-class (for example "the", "of") were never held out. Holding them out would have made every arm's
  chains largely UNKNOWN. Consequence: the results describe unfamiliar words that are predominantly open-class.
  Occasional open-class uses of mostly closed-class words are outside the scored population.

A3. E5 (CONSERVATION) RECORDED AS ITS OWN GATE ENTRY
  benchmarks/jabberwocky/results/gates_E5.json: ok. The conservation checks before and after the clean gate run
  were identical, the seal check was ok both times, and the estate and checkpoint file checksums were unchanged.

A4. IMPLEMENTATION DETAILS FIXED BEFORE THE DEV CHOICES
  a. Failed engineering runs 1 to 4 are preserved (results/attempt*_gates.log, workspace attempt folders).
     1: the timer was missing. 2: k_of had no preimage. 3: the nonce generator could not terminate.
     4: stopped to restore the canonical recovery rule.
  b. Masking placeholder: "qzxv" (WordNet reads "xxx" as a Roman numeral).
  c. E3 displacement was measured by altering the left chain only.
  d. Nonce generator: lengthened by one letter after every 50 failed tries, to guarantee a word absent from the
     estate's lexicon.
  e. Arm C's secondary decay is fixed at 0.5 by section 4.1, so the "C's secondary decay" item in 4.5 is void.
     Nothing further is chosen for it.
  f. The bit-based ordinary comparators (S, Gs, Gp) depend on the code assignment. They are computed under each
     of E0 to E3, with their dev choices made under E0 and applied unchanged to E1 to E3, as for arm I.
     R is re-selected within each encoding.
  g. The affine comparators are quantised each step to the iterator's number of lattice states, (B - A), over
     [0, 1), so that finite precision is matched as well as contraction. mu = 0.379488 (gate E3).
  h. Arm C: exact cosine kNN (faiss, flat inner product on L2-normalised dense vectors). The dev choices for all
     arms use one seeded dev subsample of 12,000 held-out targets, because of arm C's cost. The identical
     subsample is used for every arm.
  i. Decision rules (5.2) apply to held-out families. Words absent from the estate are reported separately.
  j. Accumulation (4.4): one seeded sample of m encounters per eligible family (families with at least m
     confirmatory occurrences).
  k. Jabberwocky oracle run (6.1): invented neighbours take the symbol the classifier assigns to their tagged
     occurrence in the original poem.
```
