# Exploratory faculty (explore.py)

Accepted as architecturally complete on 30 Dec 2026, at its registered engineering requirements (commit `987fd64`). This is architectural completion. It makes no claim of predictive advantage, and every earlier experimental verdict is unchanged.

## Division of labour

- **The iterator certifies.** Every literal the faculty returns can be checked against its Encoder A′ certificate: it decodes, closes on the canonical seed, and re-encodes identically.
- **The procedural threads are the substrate of exploration.** Sequence relations exist only in the aligned threads, so traversal runs on them directly.

## What it is

- **Read-only.** Every database is opened read-only, and the tests confirm that both estates stay byte-identical after any interrogation.
- **Adds no information.** It exposes only continuations that actually occur in conserved experience.
- **No new state.** There is no persistent structure, no training and no attention modulation. The existing postings, threads, certificates, reinterpretation and teaching are untouched.

## Configuration grammar

| Slot | Meaning |
| --- | --- |
| `word` | A literal lexeme (case-folded form) |
| `T:sem/syn`, `T:sem/*`, `T:*/syn` | A type symbol, full or partial |
| `O:sem/syn`, `O:sem/*`, `O:*/syn` | An occurrence symbol, full or partial (retrospective only) |
| `*` | Any one token in the paragraph |
| `~k-m` | A bounded gap of k to m tokens |
| `#` | A paragraph edge (only at either end) |
| `?` or `?SLOT` | An open slot to report, optionally constrained by one slot |

## Results

Each branch reports:

- the fillers and their type symbols;
- the count and the number of distinct supporting passages;
- the context depth and the continuation depth;
- support split by estate (education or personal);
- support split by evidential kind (experience, instruction, or superseded instruction, which is excluded unless asked for);
- sample provenance: estate, passage and the token offset of every slot;
- certificate verification of the returned words.

**Variable depth.** Context slots are dropped from the end farthest from the first open slot (the left end first on a tie). Every level is reported, together with the deepest supported level.

**Joint provenance.** A branch is extended only from its own supporting windows. So every reported continuation is a sequence that occurs in conserved experience, never a conjunction of fragments supported separately.

## Supporting windows: transient state for successive interrogation

A `Result` keeps its supporting windows (the actual conserved positions behind every branch) in memory for as long as the result is held:

- `Result.windows(level, fillers)` returns the positions.
- `Result.extend(fillers, steps)` continues one branch from its own windows only.
- `Result.branches(level, continuation)` regroups them.

These windows are deliberately transient. They are retained for successive interrogation by a caller, which is the basis for later work on reciprocal attention, evidential equivalence and local halting. They are never written to any estate, and they are recomputed exactly from the conserved threads whenever they are needed again.

## Prospective interrogation and the conservative timestamp rule

**What a prospective query sees.** A prospective query is answered from a view as of a cursor. A cursor is either a personal passage (optionally a token position within it) or a timestamp. The view contains:

1. **The education estate**, which is frozen.
2. **Personal passages ingested at or before the cursor**, ordered by insertion order (literal-database rowid). This ordering is exact.
3. **Type symbols restored to the version current at the cursor.** Any thread revision (reinterpretation or instruction) whose supersession time is at or after the cursor time is undone using `thread_history`. Of the revisions undone, the earliest one's stored version is used.
4. **Evidential kinds as of the cursor.** An instruction counts as current if its definition passage was ingested by the cursor and it had not yet been superseded at the cursor.
5. **Within the cursor's own passage, only tokens before the cursor position.**
6. **No occurrence symbols at all**, and no constraint to the right of an open slot.

**Conservative timestamp rule.** Thread revisions record their supersession time with one-second resolution (`%Y-%m-%dT%H:%M:%S%z`). A revision stamped in the same second as the cursor is therefore treated as later than the cursor. The effect:

- **Never a leak.** No information from after the cursor can enter a prospective view.
- **Possibly a drop.** A revision that really happened earlier in the cursor's second may be omitted. A timestamp cursor likewise means "strictly before this second".

This behaviour is deliberate and covered by tests. Equality with an exact copy of the estate taken at the cursor holds whenever no legitimate earlier revision falls in the cursor's second; the acceptance test separates its phases by more than one second to establish this. Finer resolution would need a schema change and is not part of this faculty.

## Requirements for future prospective experiments

Any experiment that uses the faculty prospectively must state the following in its pre-registration, before scoring:

1. **An explicit partition selection.** State the education splits used (`Explorer(..., education_splits=...)`), for example `('train',)` so that validation and test passages are kept out. The default (every conserved education passage) is for architectural interrogation only, not for experiments. State the personal passages admitted too.
2. **A historical cursor for every prospective query.** Use a personal passage and token position, or a timestamp, fixed in advance. Never use the current state. Retrospective views, including the occurrence-symbol layer, must not feed any prospective score.
3. **The conservative timestamp rule.** Acknowledge it, and either separate any events that must count as before the cursor by more than one second, or accept that same-second revisions are dropped.
4. **The faculty's mode and parameters.** Report `variable_depth`, `continuation`, `min_support` and `top`, and fix them before scoring.

## Acceptance tests

Run `estate/tests/explore_tests.py NLTK EDU WORK_ROOT`. The results are in `estate/tests/results_explore.json`, and all pass against the frozen education estate `education-gen1`.

| Test | Result |
| --- | --- |
| Equality with the postings at depth ≤ 2 | Exact on 525 sampled education contexts (training split, as the postings count) and all 500 personal contexts, in type and occurrence modes |
| New literal visibility | Found by literal slot immediately after ingestion, and by type symbol once taught; returned literals verified against their certificates |
| Read-only | Every file of both estates byte-identical after interrogation |
| Prospective guard | Refuses occurrence symbols, right context, a missing cursor, and a view whose mode disagrees |
| Exhaustive enumeration | Identical windows, levels, deepest depths and two-step continuation trees on 240 random configurations, context depths 0 to 8 |
| Joint provenance | With "a b x" and "y b c" both present, exploring from "a" gives only b → x |
| No indirect future leakage | Prospective results after later passages, a reinterpretation and an instruction are identical to those on a copy of the estate taken at the cursor, for whole passages and mid-passage; the retrospective view differs, so the test can detect leakage |
