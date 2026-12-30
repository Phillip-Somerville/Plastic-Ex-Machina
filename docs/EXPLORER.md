# The exploratory faculty: configuration grammar and semantics

`estate/explore.py`: read-only, with transient views, never stored.

## Grammar

A configuration is space-separated slots:

| Slot | Matches |
|---|---|
| `word` | the literal lexeme (case-folded form) |
| `T:sem/syn`, `T:sem/*`, `T:*/syn` | a type symbol, full or partial |
| `O:sem/syn` (and partials) | an occurrence symbol; **retrospective only** |
| `*` | any one token **inside the paragraph** |
| `~k-m` | a bounded gap of k to m tokens |
| `#` | the paragraph edge; allowed only at either end |
| `?` | an open slot to report |
| `?SLOT` | an open slot constrained by one slot, for example `?T:*/NN` or `?word` |

## Boundary semantics

An open or wildcard slot never matches the paragraph boundary token. This matters:

- **`w ?` cannot see the last word of a paragraph**, because nothing inside the paragraph follows it. This blind spot caused the live-ingestion availability gate failure (9 of 1,585 checks).
- **`?w`**, a constrained open slot, matches every occurrence of `w` wherever it falls: paragraph-initial, mid-paragraph, paragraph-final, single-token paragraph or passage-final. **Use it for availability.**
- **`# ? `** and **`? #`** report paragraph-initial and paragraph-final fillers.

## Joint provenance

Every reported branch carries the windows, the actual conserved positions, that support it. A continuation is extended only from those windows, so a path always occurs as a whole, never as a conjunction of separately supported fragments.

## Modes and cursors

- **Retrospective** (the default): all conserved experience, with current symbols and occurrence symbols available.
- **Prospective:** set with `explorer.cursor(passage=..., position=...)` or `cursor(time=...)`. It sees the frozen education estate plus personal passages up to the cursor.
  - Type symbols are restored to their state at the cursor, through `thread_history`.
  - Within the cursor's own passage, only tokens before the position are visible.
  - Occurrence symbols are never visible.
  - Revisions in the cursor's own second are treated as later, so they are dropped rather than allowed to leak.

## Results

Each result gives counts, depth, support by estate and evidential kind (experience, instruction, superseded instruction), the windows, and, optionally, certified literals.

## Relation to the substrate

`substrate.Substrate.availability` uses `?w`. The substrate's own evidence index takes cursors as ingest event ids, and replays teaching history by event. That is a finer-grained rule than the explorer's one-second one, and both are conservative.
