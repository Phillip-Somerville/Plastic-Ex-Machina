# Derivation v2: proposed design (for joint design and migration review)

A design only. Nothing is implemented, and no generation or estate is migrated.

## Aims and limits

**Aims:**
- correct quotation and possession;
- keep exact literal identity apart from a normalised lexical identity;
- version the derivation;
- let v2 stand **beside** v1 without changing it.

**Arm A keeps reading v1.** v2 serves the substrate and other faculties.

## Storage: beside, never in place

v2 lives in a separate database per estate, **`derived_v2.sqlite`**. `literal.sqlite` and `associative.sqlite` are unchanged and stay byte-identical.

| Table | Content |
|---|---|
| `derivation` | version, rules text and SHA-256, classifier identity and data versions |
| `lexeme_v2` | normalised lexical identity |
| `symbol_v2` | inventory v1 plus quotation tokens |
| `thread_v2` | (passage, derivation, classifier) → tokens: exact surface span (start, end) in the conserved literal, exact form, normalised identity, occurrence and type symbols, role (word, quote-open, quote-close, apostrophe, punctuation) |
| `posting_v2` | per derivation |

**Consequences:**
- **Each derivation is separately identifiable and interrogable.** Every substrate request names its derivation.
- **Counts are never pooled across versions,** so no experience is double-counted.
- **An education generation gets v2 as a new generation** (gen3 = gen2's files byte for byte, plus `derived_v2.sqlite`, with its own seal). gen2 stays sealed and unchanged.
- **A personal estate** gets `derived_v2.sqlite` added by an explicit, logged derivation step. It is rebuildable from the literal layer at any time.

## Quotation and possession rules (v2)

These apply to the **derived** text only. The conserved literal is untouched.

1. **Normalisation keeps the quote characters distinct:** ‘ ’ “ ” are not mapped to `'` or `"` before tokenisation.
2. **An apostrophe inside a word,** a letter on each side (for example *don’t*, *it’s*, *O’Brien*), joins the word, with clitics split as in v1.
3. **A word-initial ’ before a known elision** ('twas, 'tis, 'twere, 'em, 'gainst) is an apostrophe joined to the word. Otherwise a word-initial ‘ or ’ is an opening quote.
4. **A word-final ’ (or ASCII `'`) is a closing quote** when an opening single quote is open in the same paragraph. Otherwise it is a plural possessive only after `s` (*the boys’*); otherwise a closing quote.
5. **Possessive *’s*** is decided as in v1 (clitic hosts), after the quotes are resolved.
6. **Quote tokens are emitted** as `('punct', 'quote-open')` and `('punct', 'quote-close')`, distinguishing single from double in the exact form. They are excluded from ladder contexts by default, so that quoting does not fragment contexts. A flag in the derivation record lets a consumer include them.

**Expected effect on the Humpty Dumpty dialogue:** every quoted explained word (‘toves’, ‘rath’, ‘borogove’, ‘mimsy’, ‘slithy’, ‘outgrabing’, ‘miserable’) becomes the plain lexeme, between quote tokens. The explanations then share lexemes with the poem: `toves` and `toves` are one word, as are `rath` and `rath`.

## Two identities

| Identity | What it is |
|---|---|
| **Exact** | the surface span in the conserved literal and its unit; always kept |
| **Normalised** | case-folded, with quotes stripped |

Inflectional linkage (*rath* and *raths*) is **not** part of v2; it stays a later, separately versioned relation. The normalised identity is a retrieval key, never a statement of semantic equivalence.

## Classification

The same classifier as v1 (WordNet, Penn tags, suffix tags), pinned by version. Alternative and external classifiers may later add candidate symbols, each with its provenance (work package A6, deferred). Type symbols stay functions of the normalised identity unless taught.

## Formulas (A5, desirable)

v2 applies the corpus formula detector to personal text too, so both rules derive formulas alike. The v1 difference remains as recorded history.

## Acceptance tests (before any generation is built)

1. **Fixtures:**
   - quoted and unquoted words;
   - singular and plural possessives (*James’s*, *the boys’*);
   - clitics;
   - elisions ('twas);
   - nested quotation (“she said ‘no’”);
   - mixed ASCII and curly quotes;
   - unmatched quotes.
2. **Humpty Dumpty dialogue:** each quoted explained word derives as its plain lexeme.
3. **Exact alignment:** every v2 token's span reproduces its exact form from the conserved literal, and the spans cover all non-whitespace characters.
4. **Byte identity:** v1 `literal.sqlite` and `associative.sqlite` are byte-identical before and after v2 is added, in education and personal estates.
5. **Sealed results still reproduce:** the sealed Arm A and live-ingestion reproduction gates (exact arrays) and stage 5 gates A1–A11 pass unchanged.
6. **Separation:** substrate queries under v1 and v2 are separately reproducible, and no count is pooled.
7. **Reconstruction:** `derived_v2.sqlite` rebuilds exactly from the literal layer and the v2 rules.

## Decisions for the review

- The separate database (`derived_v2.sqlite`) rather than new tables in `associative.sqlite`. This is recommended, because it leaves both v1 files byte-identical.
- Quote tokens excluded from ladder contexts by default.
- The elision list.
- Whether v2 adopts the formula detector now (A5), or later.

## Implementation and engineering results (isolated)

`estate/derive_v2.py` writes `derived_v2.sqlite` beside an estate (tables `derivation`, `token`, `posting_v2`) and refuses to overwrite.

**Tokenisation.** The literal is tokenised directly, with exact spans (start, end) into the literal. Each token carries `exact`, `form` (v1-style surface) and `norm` as separate fields.

**Quote resolution.** Every resolved quote gets a certainty (certain, probable, ambiguous, unmatched) and a reason.
- An opening quote must not be attached to a preceding token.
- A quote attached to a mark closes an open quote, and is otherwise unmatched.
- A word-final quote closes an open quote. This is ambiguous if the word ends in s.
- Otherwise a word-final quote is a plural possessive after s (probable) or an elision after -in (ambiguous). Anything else is an unmatched close.
- Opening quotes that are never closed are marked unmatched.

**Other rules.**
- Elision list: twas, tis, twere, twould, twill, em, gainst, neath, tween, til, cause.
- Quote tokens become punctuation symbols and are left out of ladder contexts by default.
- Normalised identity is lexical only. Nothing in v2 asserts semantic equivalence.

### Seven acceptance tests

All pass (`estate/tests/devround2/derive_v2_tests.json`).

| Test | Result |
|---|---|
| T1: fixtures | 13 pass: ambiguous straight apostrophes, unmatched and nested quotes, contractions, elisions, singular and plural possessives. The contraction expectation was corrected to v1's own split (do + n't) |
| T2: Humpty Dumpty correction | Explained words become plain lexemes (brillig, slithy, toves, borogove, rath, …) with no stray quote lexemes. v1 still holds `brillig'` etc., unchanged. Closing quotes: 49 certain, 3 ambiguous. No claim is made beyond this passage |
| T3: span alignment, full education estate | 1,527,747 tokens, 0 span mismatches. Untokenised material is dashes, brackets, digits and text inside skipped notes |
| T4: v1 untouched | v1 files byte-identical in the personal estate and the education copy, and equal to the gen2 seal |
| T5: v1 behaviour | Substrate and Arm A anticipation unchanged |
| T6: separate populations | Counted separately: v1 personal 742 tokens and v2 742 (108 quote tokens excluded); training v1 1,117,924 and v2 1,197,712. No double counting |
| T7: rebuild | `derived_v2` rebuilds identically and equals a recount |

The education copy's `derived_v2.sqlite` is 281.6 MB.

### Proposed gen3 migration (not built)

- **Contents:** gen2's files copied byte for byte, plus `derived_v2.sqlite`.
- **Seal:** gen3 has its own seal. It records the derivation and classifier versions and the literal-store sha.
- **Arm A** stays on v1 only.
- **Designating gen3** needs separate acceptance.

### Open decisions

- The formula detector (A5).
- Whether to extend the elision list.
- Whether quote tokens should ever enter ladder contexts.
