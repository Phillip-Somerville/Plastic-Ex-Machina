"""Plastic Ex Machina — education corpus source register (stage A, step 1).

Builds register.json: one entry per candidate work, with domain, source family, author, title, date,
licence, URL and a word target. Gutenberg works are resolved against the Gutenberg catalogue; OpenStax
books are pinned to their last CC BY 4.0 commits; Wikimedia pages are fetched later at a recorded revision.

Usage: python3 register.py RAW_DIR OUT_JSON
"""
import csv, json, sys, random, re, os, subprocess

RAW, OUT = sys.argv[1], sys.argv[2]
LIC_PG = 'Public domain in the USA (Project Gutenberg)'
LIC_WP = 'CC BY-SA 4.0 (Wikipedia)'
LIC_WB = 'CC BY-SA 4.0 (Wikibooks)'
LIC_WN = 'CC BY 2.5 (Wikinews)'
LIC_OS = 'CC BY 4.0 (OpenStax, pinned pre-2026 release)'
LIC_BR = 'Brown Corpus: distributed with permission of the copyright holder, redistribution permitted'

# (domain, author surname or '', title fragment, words)
GUT = [
 # narrative and description
 ('narrative', 'Austen', 'Pride and Prejudice', 7000), ('narrative', 'Dickens', 'Great Expectations', 7000),
 ('narrative', 'Twain', 'Adventures of Huckleberry Finn', 7000), ('narrative', 'Conrad', 'Heart of Darkness', 7000),
 ('narrative', 'Hardy', 'Tess of the d', 7000), ('narrative', 'Eliot', 'Middlemarch', 7000),
 ('narrative', 'Melville', 'Moby Dick', 7000), ('narrative', 'Wharton', 'The Age of Innocence', 7000),
 ('narrative', 'James', 'Washington Square', 7000), ('narrative', 'Chopin', 'The Awakening', 7000),
 ('narrative', 'Stevenson', 'Treasure Island', 7000), ('narrative', 'Doyle', 'Adventures of Sherlock Holmes', 7000),
 ('narrative', 'London', 'The Call of the Wild', 7000), ('narrative', '#242', '', 7000),
 ('narrative', 'Joyce', 'Dubliners', 7000), ('narrative', 'Fitzgerald', 'This Side of Paradise', 7000),
 ('narrative', 'Kipling', 'Kim', 7000), ('narrative', 'Gaskell', 'North and South', 7000),
 ('narrative', 'Montgomery', 'Anne of Green Gables', 7000), ('narrative', 'Hawthorne', 'The Scarlet Letter', 7000),
 ('narrative', 'Woolf', "Jacob's Room", 7000), ('narrative', 'Lewis', 'Main Street', 7000),
 # philosophy and reasoning
 ('philosophy', 'Hume', 'Enquiry Concerning Human Understanding', 7000), ('philosophy', 'Mill', 'On Liberty', 7000),
 ('philosophy', 'James', 'Pragmatism', 7000), ('philosophy', 'Russell', 'The Problems of Philosophy', 7000),
 ('philosophy', 'Descartes', 'Discourse on the Method', 7000), ('philosophy', 'Locke', 'Second Treatise of Government', 7000),
 ('philosophy', 'Berkeley', 'Three Dialogues', 7000), ('philosophy', 'Spinoza', 'Ethics', 7000),
 ('philosophy', 'Nietzsche', 'Beyond Good and Evil', 7000), ('philosophy', 'Kant', 'Metaphysic of Morals', 7000),
 ('philosophy', 'Plato', 'The Republic', 7000), ('philosophy', 'Aristotle', 'Ethics', 7000),
 ('philosophy', 'Dewey', 'How We Think', 7000), ('philosophy', 'Emerson', 'Essays', 7000),
 ('philosophy', '#3420', '', 7000), ('philosophy', 'Hobbes', 'Leviathan', 7000),
 ('philosophy', 'Aurelius', 'Meditations', 7000), ('philosophy', 'Schopenhauer', 'Essays', 7000),
 # practical instruction and procedure
 ('practical', 'Farmer', 'Boston Cooking-School Cook Book', 6000), ('practical', 'Esenwein', 'Art of Public Speaking', 6000),
 ('practical', 'Zerbe', 'Carpentry for Boys', 6000), ('practical', '#12655', '', 6000), ('practical', '#59977', '', 6000), ('practical', '#25278', '', 6000),
 ('practical', '#69488', '', 6000), ('practical', '#55705', '', 6000), ('practical', '#18097', '', 6000),
 # dialogue and contemporary expression (plays)
 ('dialogue', 'Wilde', 'Importance of Being Earnest', 6000), ('dialogue', 'Shaw', 'Pygmalion', 6000),
 ('dialogue', 'Ibsen', "A Doll's House", 6000), ('dialogue', 'Synge', 'Playboy of the Western World', 6000),
 ('dialogue', '#1756', '', 6000), ('dialogue', 'Barrie', 'Admirable Crichton', 6000),
 ('dialogue', '#10623', '', 6000), ('dialogue', "O'Neill", 'Beyond the Horizon', 6000),
 # history and biography
 ('history', 'Franklin', 'Autobiography of Benjamin Franklin', 6000), ('history', 'Douglass', 'Narrative of the Life of Frederick Douglass', 6000),
 ('history', 'Gibbon', 'Decline and Fall of the Roman Empire', 6000), ('history', 'Parkman', 'The Oregon Trail', 6000),
 ('history', 'Prescott', 'Conquest of Mexico', 6000), ('history', 'Carlyle', 'French Revolution', 6000),
 ('history', 'Grant', 'Personal Memoirs of U. S. Grant', 6000), ('history', 'Strachey', 'Eminent Victorians', 6000),
 ('history', 'Washington', 'Up from Slavery', 6000), ('history', 'Plutarch', "Lives", 6000),
 # mathematics and logical argument
 ('mathematics', 'Russell', 'Introduction to Mathematical Philosophy', 6000), ('mathematics', 'Boole', 'Laws of Thought', 6000),
 ('mathematics', 'Poincar', 'Science and Hypothesis', 6000),
 ('mathematics', 'De Morgan', 'Difficulties of Mathematics', 6000), ('mathematics', 'Thompson', 'Calculus Made Easy', 6000),
 ('mathematics', 'Carroll', 'Symbolic Logic', 6000), ('mathematics', 'Whitehead', 'Introduction to Mathematics', 6000),
 # natural history and observation
 ('natural', 'Darwin', 'Voyage of the Beagle', 7000), ('natural', 'Fabre', 'Insect', 7000),
 ('natural', 'Thoreau', 'Walden', 7000), ('natural', 'Burroughs', 'Wake-Robin', 7000),
 ('natural', 'Muir', 'My First Summer in the Sierra', 7000), ('natural', 'White', 'Natural History of Selborne', 7000),
 ('natural', 'Wallace', 'Malay Archipelago', 7000), ('natural', 'Bates', 'Naturalist on the River Amazons', 7000),
 ('natural', 'Seton', 'Wild Animals I Have Known', 7000), ('natural', 'Maeterlinck', 'Life of the Bee', 7000),
 # scientific explanation (supplement)
 ('science', 'Faraday', 'Chemical History of a Candle', 6000), ('science', '#30155', '', 6000),
 ('science', 'Huxley', 'Lay Sermons', 6000),
]

WIKI = {
 'science': ['Photosynthesis', 'Plate tectonics', 'Quantum mechanics', 'Black hole', 'Vaccine', 'Climate change',
             'DNA', 'Electricity', 'Antibiotic', 'Periodic table', 'Thermodynamics', 'Neuron', 'Volcano',
             'Semiconductor', 'Immune system', 'Big Bang', 'Greenhouse effect', 'Cell (biology)'],
 'philosophy': ['Epistemology', 'Ethics', 'Utilitarianism', 'Existentialism', 'Stoicism', 'Free will',
                'Philosophy of mind', 'Metaphysics', 'Social contract', 'Virtue ethics', 'Phenomenology (philosophy)',
                'Empiricism', 'Rationalism', 'Philosophy of science', 'Problem of evil', 'Consciousness', 'Aesthetics'],
 'history': ['French Revolution', 'Industrial Revolution', 'Roman Empire', 'Ming dynasty', 'Mali Empire',
             'Meiji Restoration', 'World War I', 'Cold War', 'Partition of India', 'Apollo program', 'Marie Curie',
             'Nelson Mandela', 'Ada Lovelace', 'Leonardo da Vinci', 'Mahatma Gandhi', 'Catherine the Great',
             'Ibn Battuta', 'Rosalind Franklin', 'Simón Bolívar', 'Federation of Australia', 'History of Australia'],
 'natural': ['Monarch butterfly', 'Great Barrier Reef', 'Platypus', 'Coral reef', 'Bird migration', 'Western honey bee',
             'Amazon rainforest', 'Kangaroo', 'Octopus', 'Tardigrade', 'Ant', 'Eucalyptus', 'Mangrove', 'Lichen', 'Wolf'],
 'mathematics': ['Prime number', 'Pythagorean theorem', 'Probability', 'Mathematical proof', 'Infinity',
                 'Fibonacci sequence', 'Mathematical induction', 'Game theory', 'Graph theory', 'Statistics'],
}
WIKI_WORDS = {'science': 3500, 'philosophy': 4000, 'history': 3500, 'natural': 3500, 'mathematics': 2500}

WIKIBOOKS = ['First Aid/', 'Knots/', 'Beekeeping/', 'How To Assemble A Desktop PC/', 'Woodworking/', 'Sewing/', 'Juggling/']
OPENSTAX = {  # book repo: (domain, words)
 'osbooks-biology-bundle': ('science', 30000), 'osbooks-chemistry-bundle': ('science', 25000),
 'osbooks-university-physics-bundle': ('science', 25000), 'osbooks-astronomy': ('science', 20000),
 'osbooks-psychology': ('science', 15000), 'osbooks-prealgebra-bundle': ('mathematics', 30000),
 'osbooks-introductory-statistics-bundle': ('mathematics', 30000)}
BROWN = {'narrative': ['fiction', 'mystery', 'science_fiction', 'adventure', 'romance', 'humor'],
         'dialogue': ['news', 'editorial', 'reviews']}

def norm(s): return re.sub(r'[^a-z0-9 ]', '', s.lower())

reg = []
cat = list(csv.DictReader(open(f'{RAW}/pg_catalog.csv', encoding='utf-8')))
cat = [r for r in cat if r['Type'] == 'Text' and r['Language'] == 'en']
missing = []
for dom, au, ti, w in GUT:
    if au.startswith('#'): c = [r for r in cat if r['Text#'] == au[1:]]
    else: c = [r for r in cat if norm(ti) in norm(r['Title']) and (not au or norm(au) in norm(r['Authors']))]
    c.sort(key=lambda r: (len(r['Title']), int(r['Text#'])))  # shortest title, oldest record: the plain edition
    if not c: missing.append((dom, au, ti)); continue
    r = c[0]
    reg.append(dict(id=f"pg{r['Text#']}", family='gutenberg', domain=dom, author=r['Authors'].split(';')[0].strip(),
                    title=' '.join(r['Title'].split()), date=r['Issued'], licence=LIC_PG, words=w,
                    url=f"https://www.gutenberg.org/cache/epub/{r['Text#']}/pg{r['Text#']}.txt"))
for dom, titles in WIKI.items():
    for t in titles:
        reg.append(dict(id='wp:' + t, family='wikipedia', domain=dom, author='Wikipedia contributors', title=t,
                        date=None, licence=LIC_WP, words=WIKI_WORDS[dom],
                        url='https://en.wikipedia.org/wiki/' + t.replace(' ', '_')))
for b in WIKIBOOKS:
    reg.append(dict(id='wb:' + b.rstrip('/'), family='wikibooks', domain='practical', author='Wikibooks contributors',
                    title=b.rstrip('/'), date=None, licence=LIC_WB, words=15000, url='https://en.wikibooks.org/wiki/' + b.replace(' ', '_')))
reg.append(dict(id='wb:Cookbook', family='wikibooks', domain='practical', author='Wikibooks contributors', title='Cookbook (sampled recipes)',
                date=None, licence=LIC_WB, words=30000, url='https://en.wikibooks.org/wiki/Cookbook:Recipes'))
reg.append(dict(id='wn:Interviews', family='wikinews', domain='dialogue', author='Wikinews contributors', title='Wikinews interviews (sampled)',
                date=None, licence=LIC_WN, words=40000, url='https://en.wikinews.org/wiki/Category:Interviews'))
reg.append(dict(id='wn:Published', family='wikinews', domain='dialogue', author='Wikinews contributors', title='Wikinews articles (sampled)',
                date=None, licence=LIC_WN, words=25000, url='https://en.wikinews.org/wiki/Category:Published'))
for repo, (dom, w) in OPENSTAX.items():
    p = f'{RAW}/openstax/{repo}'
    h = subprocess.run(['git', '-C', p, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    d = subprocess.run(['git', '-C', p, 'log', '-1', '--format=%ad', '--date=short'], capture_output=True, text=True).stdout.strip()
    reg.append(dict(id='os:' + repo, family='openstax', domain=dom, author='OpenStax', title=repo.replace('osbooks-', '').replace('-bundle', ''),
                    date=d, licence=LIC_OS, words=w, url=f'https://github.com/openstax/{repo}/tree/{h}', commit=h))
for dom, cats in BROWN.items():
    for c in cats:
        reg.append(dict(id='brown:' + c, family='brown', domain=dom, author='Brown Corpus (Francis and Kucera)', title=f'Brown corpus, {c}',
                        date='1961', licence=LIC_BR, words=8000 if dom == 'narrative' else 7000, url='nltk_data/corpora/brown'))
json.dump(dict(register=reg, unresolved=missing), open(OUT, 'w'), indent=1, ensure_ascii=False)
tot = {}
for r in reg: tot[r['domain']] = tot.get(r['domain'], 0) + r['words']
print(len(reg), 'sources; unresolved', missing)
print({k: v for k, v in sorted(tot.items())}, sum(tot.values()))
for r in reg:
    if r['family'] == 'gutenberg': print(r['id'], r['domain'], '|', r['author'][:30], '|', r['title'][:60])
