# Stage 5 anticipation: implementation and engineering acceptance results

30 Dec 2026, under the stage 5 implementation authorisation. Returned for final activation review.

**Stage 5 is operationally inactive.** The operational designation (`OPERATIONAL.json`, two entries) is unchanged and does not activate it. Every activation test used isolated scratch designations.

**Scope of what was done:**
- **No new predictive scoring.** Gate A1 recomputes sealed values only.
- **No training, teaching change, classifier change, formula normalisation or optimisation.** The resolver, discount, spelling model and lift are the sealed ones.

**The live-ingestion verdict stands:** productivity was demonstrated; equivalence was not established.

## Implementation

| Item | Where |
|---|---|
| Read-only anticipation faculty | `estate/anticipate.py` |
| Optional `reciprocal` field in append-only designations (absent means off) | `estate/generation.py` |
| `/api/anticipate`, `/api/anticipate/status` | `app/server.py` (existing routes untouched) |
| Anticipate pane | `app/static/index.html` |
| `pem.py anticipate "context" [--cursor EVENT]` | `estate/pem.py` |
| Gates | `estate/tests/anticipate_tests.py`; results in `estate/tests/stage5/` |

**Sealed core.** The resolver and lift code is copied verbatim from the sealed harness, with five listed substitutions:
- the alphabet is read from the generator's own `maps.json`, which holds the same vocabulary;
- `add_passage` takes a thread directly;
- `G.K` and `G.SYMS` read `K` and `SYMS`.

The core's text is hashed into the configuration hash `c92f118b…`.

**The safeguards:**

1. **Three distinct quantities.** Each literal carries:
   - its **conditional** probability within the symbol, P(w | z, context);
   - its **overall** probability, P(z) × conditional;
   - its **directly attested support**: the conserved counts at each context level, by estate (education training; personal before the cursor).

   A literal with no attested occurrence in the context is labelled "no conserved occurrence in this context (smoothed)", and is never given an occurrence. Each symbol also reports the generator's share, the evidence share, the lifted share and the unseen-literal mass.
2. **Cache identity** is the estate's real path and creation metadata, plus its revision (every experiential ingest event and passage, and the last event id). The training base is keyed by the generation seal.
3. **Binding.** Each anticipation id is bound to the generator sha, configuration hash, context tokens and symbols, the evidence revision and cursor, the estate identity and the generation seal. Descriptive state (cache path, designation entry) is reported separately and is not part of the anticipation.
4. **Machine output is never evidence.** Passages with machine provenance (`dialogue:machine`), even when conserved by designation, are excluded and counted. Anticipations are only returned; nothing records or ingests them.
5. **Drills used scratch designations only.**
6. **A11 is descriptive.** Capacity, scaling and procedural-weight management stay deferred.

## Acceptance gates

All passed.

| Gate | Result |
|---|---|
| **A1**, code identity | The core text is identical to the sealed source after the listed substitutions. Alphabet, inventory, spelling constants, D and λ are equal. Fed the conserved threads, the operational code reproduces the sealed Arm A arrays (C1, C2, C2s, C3, symbol component of C3) with maximum difference 0.0. Training base: 956 passages. |
| **A2**, boundary-complete availability | Through the explorer interface, `?w` equals the occurrences of all 28 literals of a constructed passage, including passage-initial, mid-paragraph, paragraph-final, single-token-paragraph and passage-final cases. The old probe `w ?` missed the paragraph-final and passage-final cases. |
| **A3**, extraction update | After an ingest, the acquisition index has gained exactly that passage's (key, filler) multiset and symbol assignments. Earlier counts are unchanged, and the incremental index equals a full rebuild. |
| **A4**, lift update | At three probe contexts, p_E equals a recomputation from scratch, bit for bit, before and after the ingest. All three changed with the new evidence. |
| **A5**, historical cursors | An anticipation at a cursor is identical after two further ingests. Only passages before the cursor are admitted. |
| **A6**, cache identity and invalidation | No cross-estate contamination: two estates give different outputs, and the first is unchanged afterwards. An older export restored at the same path is rebuilt, never served the newer cache, and equals the original at that revision. The base is keyed by the generation seal. A new ingest changes the evidence revision. |
| **A7**, writes nothing | Every file of the scratch estates, both seals and the operational designation are byte-identical across all anticipation calls. |
| **A8**, off means unchanged | With stage 5 off, every existing API route (13, including status, symbols, associate, passages, passage, history, unit, capacity, verify and turns) gives byte-identical responses on the pre-stage-5 code (`87c1792`, separate worktree) and the new code, on identical estate copies. The page itself differs only by the added pane. Regression suites all pass: estate (gen2; 10 of 10, test 8 deferred as before), migration, teach, recruit, explore, and UI (25 checks; the pane abstains with "not active"). |
| **A9**, provenance | Every output carries the label "prospective, derived (not recall); live route productive, equivalence to admission not established", plus generation, seal, generator sha, configuration hash, context, evidence and anticipation id. A machine turn conserved as a passage is excluded (1 excluded). Of 1,353 listed literals, 67 are marked smoothed with no invented occurrence, and every attested count equals the conserved count. |
| **A10**, activation and rollback (scratch) | off → abstains; on → anticipates; ingest → updated; off → abstains; on again → the same-cursor anticipation is identical to before; gen1 (SPR) rollback → abstains, because the faculty is defined only for Arm A. Command line: anticipates under the scratch "on" designation and abstains under the operational one. UI under a scratch "on" designation: 25 checks, the pane labelled, with conserved support and the evidence cursor shown. Scratch entries are append-only. The operational designation is unchanged. |
| **A11**, resources (descriptive; retained estates, read-only, unchanged) | Training base: 9.2 s to build, 1.47 million keys, about 570 MB. Personal indices for the 115–146-passage estates: 0.6–1.8 s, 0.24–0.28 million keys, about 75–100 MB each, held in memory per estate. Anticipation: 0.13–0.26 s per call once warm; the first call in a process about 3.6 s. |

**Conservation:** ok before and after the gates. Both generation seals and the operational designation match their values at freeze. The retained live-ingestion estates and logs are unchanged.

## Disclosed engineering retries (scratch only; moved aside, never deleted)

- The first gate run failed A5 and A10. Outputs mixed binding content with descriptive state: the current estate revision, the cache-build note and the designation timestamp. These are now separated (the anticipation itself, and `state`).
- A10 had a miscounted entry check in the test.
- A9 was widened to 300 literals, so the smoothed-labelling path is exercised.
- Three stray scratch files were moved out of the repository.

## Acknowledgements

- **Equivalence between the live and admission routes was not established.**
- **The formula derivation difference remains, unharmonised.**
- **Stage 5 acceptance adds no new predictive evidence.**

## For final activation review

1. **Activation.** Appending `reciprocal: on` to the operational designation (same generation, `education-gen2` with Arm A) would make anticipation available through all three surfaces. Deactivation is a later `off` entry.
2. **The machine turn conserved as a passage.** It is excluded from evidence as machine-derived even when the operator designates it for conservation. This is a choice for review.
3. **Memory.** Cached personal indices are held per estate in a server process: about 0.6 GB baseline plus about 0.1 GB per estate.
