# Live-ingestion validation: closure

Sealed by joint review, 30 Dec 2026.

**Record:**
- registration `dff91a1`;
- results `5abd3bf` (`docs/LIVE_INGESTION_RESULTS.md`);
- raw arrays, cursor-snapshot logs and the four experimental estates, retained read-only (checksums in `experiments/live/results/retained_raw.sha256`).

## Verdict, accepted without qualification or retrospective adjustment

**Live ingestion is productive, but registered equivalence to admission was not demonstrated.**

## Failures, retained

- **The immediate-availability gate failed** in 9 of 1,585 checks, all on paragraph-final occurrences that the registered probe `w ?` could not see.
- **L5 was not met.** Live C3 minus admitted C3 was +0.0042 [−0.0023, +0.0108], against the ±0.01 margin.

## Properties and diagnostics, kept as they are

- **The formula-tokenisation difference between the two derivation pathways** is preserved as an observed property. It is not harmonised. The corpus rule writes the `<FORMULA>` placeholder; the personal rule writes the raw formula tokens. It occurs in 46 of 126 test passages, with 664 alignment differences.
- **The post-hoc diagnostics** stay labelled as diagnostics and change no verdict:
  - the availability located in the cursor view;
  - L4 and L5 split by thread identity.

## Positive findings, retained

- **Met:** L1, L4, L6, L7 (with robustness support), and N1–N4 on genuinely new text.
- **Relevant contextual acquisition on previously known words** on new text: acquisition −0.212, relevance −0.153.

## Status

- **No further equivalence experiment** is planned at this point.
- **Stage 5 stays inactive** until a separate operational acceptance proposal is reviewed and accepted. That proposal must rest on the demonstrated productivity of the live route, not on equivalence.
- **All previous verdicts, the iterator paths and both generation seals** are unchanged.
