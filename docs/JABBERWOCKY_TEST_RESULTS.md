```
PLASTIC EX MACHINA: THE JABBERWOCKY TEST. RESULTS
2 January 2027. Pre-registration sha256 43b8819c..., Addendum A 4141dce3..., Addendum B 0ab85b6b...
Dev choices frozen and committed (abc3fa6; choices sha256 5162958e...) before the opening. The sealed set was opened
once, at 2027-01-01T23:20:24Z (10:20 on 2 January, AEDT); its checksum (2d6b4666...) was verified from its bytes. The
nonce set was generated and checksummed (5c1a9794...) before scoring. Conservation checks were identical before and
after, the seals were ok, and the estate, checkpoint, generator and sealed files were unchanged.
Machine-readable record: benchmarks/jabberwocky/results/confirm.json.

VERDICT: O1. THE MECHANISM CLOSES.
The iterator classifies unfamiliar words well above the prior, but the strongest ordinary comparator beats it in
every encoding. The iterator is not non-inferior, so its large cost advantage does not qualify it for O2. Its
competence is attributable to contraction: the signed affine map Gs matches it to within 0.0012 bits in every
encoding.

1. PRINCIPAL ENDPOINT (confirmatory, held-out families, m = 1, primary dictionary)
   8,480 targets in 1,323 held-out lemma families. Log loss of the 16-class grammatical label, in bits.
     A prior 3.337    B 2.191    C mu^10 2.219    C 0.5 2.142    Gs 2.206    Gp 2.203    S 2.558
     I: E0 2.206   E1 2.202   E2 2.203   E3 2.217
   R = C (decay 0.5) in every encoding. It was selected in 82% of bootstrap resamples (B in the other 18%).
            Delta = LL(R) - LL(I)   95% CI (family bootstrap, R re-selected)
     E0     -0.064                  [-0.095, -0.036]
     E1     -0.060                  [-0.105, -0.020]
     E2     -0.061                  [-0.097, -0.029]
     E3     -0.075                  [-0.114, -0.041]
   O3 fails: Delta is negative. Non-inferiority fails in all four encodings: Delta is below -0.02 and the CI lower
   bound is below -0.05. The cost condition alone would be met: I uses 1.8% of R's index bytes (0.78 MB against
   42.3 MB) and 3.3% of its total CPU. But O2 requires both conditions, so the verdict is O1.
   Attribution: LL(Gs) - LL(I) = -0.0004, -0.0005, +0.0011 and -0.0001 bits (E0 to E3). This is contraction, not
   the quadratic map. S (10-bit suffix at its registered window; Addendum B1) is 0.34 to 0.35 bits worse than I.
   Accuracy: I 49.0%, C 0.5 50.1%, B 49.2%, prior 29.2%. ECE: I 0.025, C 0.5 0.020.

2. INFORMATIONAL UTILITY (5.3; the secondary objective)
   (a) Incremental utility. Mixing I log-linearly into R, with the weight fitted on dev, gains 0.036, 0.038, 0.038
       and 0.031 bits per occurrence (E0 to E3). I adds 0.0002 bits to Gs, so this increment is the contraction
       coordinate's, not the iterator's specifically.
   (b) Capacity response, C(B), bits per occurrence, at 1/8, 1/4, 1/2 and 1 of the reference (55.7k to 445.7k
       occurrences), with -dC/dB between successive capacities in bits per occurrence per MB of index:
         arm      C(1/8)  C(1/4)  C(1/2)  C(1)   index at 1   -dC/dB: 1/8->1/4  1/4->1/2  1/2->1
         I        2.478   2.366   2.276   2.206   0.78 MB            0.908     0.551     0.330
         Gs       2.476   2.363   2.274   2.206   0.78 MB            0.913     0.550     0.320
         Gp       2.462   2.350   2.258   2.203   0.78 MB            0.908     0.560     0.260
         B        2.413   2.324   2.250   2.191   0.51 MB            1.104     0.674     0.399
         D        2.373   2.337   2.308   2.281   0.53 MB            0.415     0.262     0.179
         S        3.190   2.906   2.732   2.558   2.07 MB            0.874     0.418     0.326
         C 0.5    2.333   2.258   2.200   2.142  42.31 MB            0.014     0.006     0.003
         C mu^10  2.374   2.305   2.256   2.219  42.31 MB            0.013     0.005     0.002
       Informational pressure per MB is about 100 times higher for the compact arms than for C. None of the
       curves has saturated. B dominates I on both axes: fewer bytes (0.51 against 0.78 MB) and lower loss at
       every capacity. The iterator's coordinate is therefore not on the bytes-loss frontier, even among the
       compact arms. C reaches the lowest loss, at about 54 times I's bytes.
   (c) Interrogation, in ms per query: I 0.11, Gs 0.11, B 0.014, S 0.11, C 0.5 6.6, C mu^10 14.3, F 1.1.
   No bytes were subtracted from bits.

3. SECONDARY MEASURES
   Semantic and joint labels. I's loss is lower than R's: semantic 4.78 against C 0.5's 4.81 bits, joint 7.64
   against 7.82. B is lower still on the semantic label (4.68), and Gp is lowest on the joint label (7.63). Gs
   matches I on both (semantic 4.78, joint 7.64), so the advantage is contraction's. No decision rule rests on
   these.
   Accumulation (identity labels). The linear pool is stable: I's dominant-class loss is 2.01, 1.85, 1.85 and 1.85
   bits at m = 1, 2, 4, 8, against C 0.5 at 1.94, 1.79, 1.81 and 1.82. The product pool gains at m = 2 and is
   overconfident by m = 8 (ECE 0.2 to 0.35 for every arm; S collapses to 7.4 bits). Conditional independence
   does not hold for neighbouring contexts. I and Gs agree at every m.
   Geometry. Fibre separation (between-class to within-class variance): I 0.030, Gs 0.030, Gp 0.025, D 0.040,
   C mu^10 0.047, C 0.5 0.041. Participation ratio: I 2.00 (of 2), C about 47 to 54. No signature collisions among
   22,424 distinct reference chains.
   The one-sided arms and F. D (left) 2.281 bits; the right side alone 2.987. The frozen Arm A generator (F,
   qualified) 2.278, about equal to D.
   Dictionaries and masking. Derivational masking changes every arm by about 0.001 bits or less. The leakier
   secondary dictionaries lower the loss of every arm by 0.01 to 0.05 bits (type_tag table: C 0.5 2.093, I 2.180),
   except A (unchanged) and S (about 0.09 bits worse). R's lead does not change.
   Words absent from the estate (2,089 targets): B 1.815, C 0.5 1.818, I 1.834, Gs 1.836, prior 2.248.
   Shuffled window order (arm E) is identical to I, because the window is 1 (Addendum B3).

4. CHALLENGE SETS (reported separately; excluded from fitting and calibration)
   Nonce set (6.2; 2,000 targets, every open-class word replaced by a nonce). R = B (2.403 bits); I 2.407 to
   2.413. Delta -0.004 to -0.010, CI lower bounds -0.020 to -0.026. Here I is non-inferior in all four encodings,
   but it uses 1.5 times B's bytes, so it has no cost advantage. Gs gives 2.413 (E0), the same as I.
   Jabberwocky (6.1; 42 scored occurrences of 28 invented words; qualitative).
     Grammatical loss against the poem's own tags (prior 2.597 bits): I 2.103, Gs 2.103, Gp 2.102, B 2.154,
     C 2.21 to 2.24, S 2.337, D 2.551. The three contraction arms are lowest and indistinguishable.
     Shuffling the poem's windows raises C to 2.86 to 3.04 bits and D to 2.71; arms with a one-symbol window are
     unchanged (B3). The nonce variants are invariant with suffixes kept or stripped, as gate E7 required; under
     suffix-derived classes the two differ, as expected. Neither suffix condition helped: I 2.36 to 2.38 bits.
     Giving invented neighbours their true (oracle) symbols helped C (to 2.14 and 2.19 bits), left B about the
     same (2.17), and made I worse (2.288).
     Semantic distributions do not stay near the prior. The divergence from the prior is 0.85 bits for I and 0.79
     to 0.95 for the other comparators (S 1.23). The neighbours impose semantic classes that the nonsense does not
     support, and these meanings are not established knowledge (6.4).
     Per word: the iterator's top class matches the poem's tag for 13 of 28 words (Gs 13, C 14, B 12, S 12,
     D 10). Those tags are themselves the tagger's guesses: it tags "manxome" and "tulgey" as nouns, where the
     iterator's top class is adjective. Clear cases: "chortled" VBD 0.73, "wabe" NN 0.75, "jabberwock" NN 0.70,
     "beamish" JJ 0.66, "vorpal" JJ 0.49. "galumphing" and "whiffling" lean adverb (0.57 and 0.56), and "frabjous"
     is spread (NN 0.26, RBR 0.20, JJ 0.18). Full profiles for every arm and variant are in confirm.json.

5. WHAT THE TEST ESTABLISHES
   - Bidirectional digestion gives a compact coordinate, two numbers per occurrence, that recovers about 1.13
     of the 1.20 bits of grammatical information that the best ordinary comparator recovers from unfamiliar
     contexts. It does so at 1.8% of the index and 3% of the compute, but not within the non-inferiority margin.
   - Every part of that competence is reproduced by a signed affine contraction with the same per-bit factor
     (Gs) and by its positive twin (Gp). The quadratic map adds nothing measurable, as the stated prior expected.
   - The discriminative horizon is one symbol (gate E3). The dev choice of window 1 for I, Gs and Gp reflects this.
   - The informational-pressure method (5.3 b) works as a parsimonious instrument whatever the verdict. It
     separates arms of different storage regimes by two orders of magnitude and exposes frontier dominance (B over
     I) that log loss alone hides.

6. LIMITATIONS
   Comparator S degrades beyond 10 bits under the registered estimator (Addendum B1). The 22-bit suffix was not
   given a full-strength test. Attribution did not depend on it, because Gs matched. The Jabberwocky set is 42
   occurrences, so its results are qualitative. Costs are CPU time for this Python implementation; the iterator's
   big-integer digestion would be cheaper in a compiled form, which could not change O1 because the
   non-inferiority condition failed.

7. DISCIPLINE AND RESOURCES
   One opening. No post-hoc arms. Every registered measure is reported, and failed runs are preserved: gate
   attempts 1 to 4, dev attempt 1 (killed for memory) and the smoke tests on dev material. CPU time for the whole
   programme, gates to results, was about one hour on two cores, against the registered 10 to 30 CPU-hours.
   Memory stayed within the session limit except in the killed attempt. No change was made to the deployed machine, VSSM, the
   iterator specification, the release or any estate.
```
