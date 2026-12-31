"""Write THIRD_PARTY_NOTICES.md from the sealed education generation's own source table (read-only).

    python3 scripts/third_party_notices.py EDUCATION_ROOT NLTK_DATA OUT.md
"""
import os, sys, sqlite3, json, collections
EDU, NL, OUT = sys.argv[1:4]
L = sqlite3.connect(f'file:{EDU}/literal.sqlite?mode=ro', uri=True)
src = L.execute('SELECT id, family, author, title, licence, url FROM source ORDER BY family, id').fetchall()
fam = {r[0]: r[1] for r in src}; pas = collections.Counter(); words = collections.Counter()
for s, n in L.execute('SELECT source, n_occ FROM passage'): pas[fam.get(s)] += 1; words[fam.get(s)] += n
lic = {f: next(r[4] for r in src if r[1] == f) for f in {r[1] for r in src}}
total = sum(words.values())
NAMES = dict(gutenberg='Project Gutenberg', wikipedia='Wikipedia', wikibooks='Wikibooks', openstax='OpenStax', brown='Brown Corpus', wikinews='Wikinews')
summary = '\n'.join(f'| {NAMES.get(f, f)} | {lic[f]} | {sum(1 for r in src if r[1] == f)} | {pas[f]:,} | {words[f]:,} ({100 * words[f] / total:.1f}%) |'
                    for f in sorted(lic, key=lambda f: -words[f]))
def rows(f): return '\n'.join(f"| {r[3]} | {r[2]} | {r[5]} |" for r in src if r[1] == f)
wordnet = open(os.path.join(NL, 'corpora', 'wordnet', 'LICENSE')).read().strip()
text = f"""# Third-party notices

The **software** in this repository is under the MIT licence (`LICENSE`). The **data** bundled in a release is not covered by that licence. That data is:

- the education estates (`ESTATES/education-gen1`, `ESTATES/education-gen2`);
- the experiential checkpoints (`ESTATES/exports`);
- the language data (`NLTK_DATA`).

Each data component keeps its own terms, set out below. This is a good-faith record of the terms as found. It is not legal advice.

## How the texts are changed

Every education text is changed in the same ways:

- it is converted from its source format to plain text, with markup removed;
- it is excerpted;
- it is split into paragraphs and passages;
- each word form and gap string is stored as a reversible iterator certificate, with each passage kept as a thread of addresses that rebuilds the excerpt exactly;
- derived symbol annotations and counts are added.

Once stored, each excerpt is reproduced exactly; it can be rebuilt and checked against its checksum.

## Education corpus: summary

These figures come from the sealed `education-gen2`. `education-gen1` has the same sources and passages.

| Source | Terms as recorded | Sources | Passages | Word occurrences |
|---|---|---|---|---|
{summary}

## Terms and attribution, by source

- **Project Gutenberg.** The texts are in the public domain in the USA; their status in other countries may differ. The stored passages carry no Project Gutenberg header, licence or trademark text (checked: 0 passages mention it).
- **Wikipedia and Wikibooks** are under CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/).
  - Authors: the Wikipedia or Wikibooks contributors; each article's history at its URL lists them.
  - Under ShareAlike, these passages and the annotations derived from them in the education estates are offered under CC BY-SA 4.0.
- **OpenStax** is under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
  - The textbooks are taken from pinned pre-2026 releases, with the commit in each URL. OpenStax has since moved its current library to CC BY-NC-SA 4.0. The pinned copies were obtained under CC BY 4.0, and those terms apply to them.
  - Attribution: OpenStax, the book title as listed, and a link to the free version at https://openstax.org.
- **Wikinews** is under CC BY 2.5 (https://creativecommons.org/licenses/by/2.5/). Authors: the Wikinews contributors.
- **The Brown Corpus** (W. N. Francis and H. Kucera, Brown University, 1964; revised 1971 and 1979) comes through the NLTK data distribution. **Its terms are unresolved.**
  - The corpus README in that distribution states: "Distributed with the permission of the copyright holder, redistribution permitted." That is the statement recorded in the estates.
  - The NLTK data index lists the same package as "May be used for non-commercial purposes", and NLTK's dataset licence summary groups it under non-commercial or educational use.
  - The original Brown Corpus manual is stricter still. It asks permission for reproduction beyond short extracts, and it treats the tagged version, the form NLTK distributes, as copyrighted as a whole by Francis and Kucera.
  - **This redistribution has not been confirmed with the rights holders.** The release is designated for non-commercial research and educational use (`NOTICE`), but that designation does not itself establish permission. Rights holders may ask for the material to be amended or withdrawn; contact details are in `NOTICE`.

### Wikipedia (CC BY-SA 4.0)

| Article | Authors | URL |
|---|---|---|
{rows('wikipedia')}

### Wikibooks (CC BY-SA 4.0)

| Book | Authors | URL |
|---|---|---|
{rows('wikibooks')}

### OpenStax (CC BY 4.0, pinned pre-2026 releases)

Free versions are at https://openstax.org.

| Book | Authors | Source (pinned) |
|---|---|---|
{rows('openstax')}

### Wikinews (CC BY 2.5)

| Collection | Authors | URL |
|---|---|---|
{rows('wikinews')}

### Brown Corpus (terms unresolved; see above)

| Category | Authors | Source |
|---|---|---|
{rows('brown')}

### Project Gutenberg (public domain in the USA)

| Title | Author | URL |
|---|---|---|
{rows('gutenberg')}

## Experiential checkpoints

The two checkpoints in `ESTATES/exports` hold text from Lewis Carroll, *Through the Looking-Glass* (1871), from Project Gutenberg eBook #12. It is in the public domain in the USA.

## Trained weights

The neural layer of each generation, including the Arm A generator, was trained on the education training partition. That partition includes CC BY-SA, CC BY and Brown Corpus text.

Whether trained weights are adaptations of their training data is legally unsettled. This record does not resolve it, and no licence beyond the MIT software licence is asserted for the weights.

## Language data (NLTK_DATA)

Only the two packages the classifier uses are bundled: `corpora/wordnet` and `taggers/averaged_perceptron_tagger_eng`.

- **Averaged perceptron tagger** (`averaged_perceptron_tagger_eng`): MIT licence, according to the NLTK data index.
- **WordNet 3.0**: under the following licence, which must appear on all copies:

```
{wordnet}
```
"""
open(OUT, 'w').write(text); print(OUT, len(src), 'sources')
