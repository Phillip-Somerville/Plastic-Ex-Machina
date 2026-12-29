"""Stage C+: build the fresh held-out corpus (never in the education corpus, never seen by any model or count).

Sources are fixed in SOURCES below, chosen before any Stage C+ arm existed. Each source is assigned, by a seeded
shuffle within family, to Phase 1 (endogenous classification of familiar words) or to Phase 2 (sealed: assimilation
of novel literals, opened only if Phase 1 meets its criterion). Gutenberg: two extracts of 3,500 words (at 20% and
60% of the book), the corpus rule. Wikipedia: current revision fetched once and pinned by revision ID, up to
2,500 words. Literal and derived text as in corpus/literal.py.
Usage: python3 build_fresh.py RAW_DIR OUT_DIR
"""
import sys, os, json, random, hashlib, uuid, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'corpus'))
import literal as LT
RAW, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); os.makedirs(f'{RAW}/gutenberg', exist_ok=True)
SEED = 20261229
GUTENBERG = [  # (id, expected title word, domain)
    (84, 'Frankenstein', 'narrative'), (345, 'Dracula', 'narrative'), (174, 'Dorian', 'narrative'), (1260, 'Jane Eyre', 'narrative'),
    (768, 'Wuthering', 'narrative'), (35, 'Time Machine', 'narrative'), (1228, 'Origin of Species', 'science'), (3300, 'Wealth of Nations', 'nonfiction'),
    (1232, 'Prince', 'nonfiction'), (147, 'Common Sense', 'nonfiction'), (2397, 'Story of My Life', 'nonfiction'), (10136, 'Household Management', 'practical')]
WIKIPEDIA = {'science': ['Mitochondrion', 'Earthquake', 'Glacier', 'Tide', 'Enzyme', 'Atom'], 'philosophy': ['Logic', 'Skepticism'],
             'history': ['Ottoman Empire', 'Renaissance', 'Silk Road', 'Black Death', 'Inca Empire'],
             'biography': ['Charles Darwin', 'Isaac Newton', 'Florence Nightingale', 'James Cook'], 'nature': ['Koala', 'Emu', 'Wombat', 'Elephant'],
             'mathematics': ['Calculus', 'Logarithm', 'Euclidean geometry'], 'society': ['Printing press', 'Steam engine', 'Democracy', 'Agriculture', 'Bread', 'Tea']}
NS = uuid.UUID('9b1d6a52-3c8e-4f0a-b7d2-5e6f7a8b9c0d')
recs = []; report = dict(gutenberg=[], wikipedia=[])
def emit(sid, fam, dom, title, url, groups, extra, exact_doc=None):
    for i, g in enumerate(groups):
        der = LT.finish('\n\n'.join(p['der'] for p in g).strip())
        if len(der.split()) < 60: continue
        lit = exact_doc[g[0]['start']:g[-1]['end']] if exact_doc is not None else '\n\n'.join(p['lit'] for p in g)
        recs.append(dict(id=str(uuid.uuid5(NS, f'{sid}|{i}')), source=sid, family=fam, domain=dom, title=title, url=url, literal=lit,
                         literal_sha256=hashlib.sha256(lit.encode()).hexdigest(), derived=der, normaliser=LT.NORMALISER, **extra))
for n, expect, dom in GUTENBERG:
    raw = LT.get(f'https://www.gutenberg.org/cache/epub/{n}/pg{n}.txt', f'{RAW}/gutenberg/pg{n}.txt')
    title = (re.search(r'Title:\s*(.+)', raw) or re.search(r'(.*)', raw)).group(1).strip()
    ok = expect.lower() in title.lower(); report['gutenberg'].append(dict(id=n, title=title, title_matches=ok, raw_sha256=hashlib.sha256(raw.encode()).hexdigest()))
    if not ok: continue
    emit(f'pg{n}', 'gutenberg', dom, title, f'https://www.gutenberg.org/cache/epub/{n}/pg{n}.txt', LT.gutenberg_extracts(LT.gutenberg_pairs(raw), 7000), {}, exact_doc=raw)
titles = [t for v in WIKIPEDIA.values() for t in v]; got = LT.fetch_current('en.wikipedia.org', titles, RAW)
for dom, ts in WIKIPEDIA.items():
    for t in ts:
        r = got.get(t)
        if not r: report['wikipedia'].append(dict(title=t, missing=True)); continue
        vb = LT.Verbatim(); doc = LT.wikitext_document(r['wikitext'], vb); ps = LT.pairs_from_document(doc, vb)
        emit('wp:' + t, 'wikipedia', dom, r['title'], r['url'], LT.chunk(ps, 2500), dict(revid=r['revid'], rev_timestamp=r['timestamp']))
        report['wikipedia'].append(dict(title=t, revid=r['revid'], timestamp=r['timestamp']))
# ---- assignment to phases, seeded, within family
rng = random.Random(SEED); phase = {}
for fam in ('gutenberg', 'wikipedia'):
    srcs = sorted({r['source'] for r in recs if r['family'] == fam}); rng.shuffle(srcs)
    for i, s in enumerate(srcs): phase[s] = 'phase1' if i < (len(srcs) + 1) // 2 else 'phase2_sealed'
for r in recs: r['phase'] = phase[r['source']]
# ---- disjointness from the education corpus: no shared paragraph, no shared 12-word shingle
edu = [json.loads(l) for l in open('/home/claude/corpus/corpus_v1.jsonl')]
def shingles(t, n=12):
    w = re.findall(r"[a-z']+", t.lower()); return {' '.join(w[i:i + n]) for i in range(len(w) - n + 1)}
E = set()
for r in edu: E |= shingles(r['derived'])
overlap = {}
for r in recs:
    s = shingles(r['derived']); k = len(s & E)
    if k: overlap[r['id']] = k
report['education_overlap_12gram'] = dict(passages_with_any=len(overlap), shingles=sum(overlap.values()), detail=overlap)
for ph in ('phase1', 'phase2_sealed'):
    R = [r for r in recs if r['phase'] == ph]
    with open(f'{OUT}/fresh_{ph}.jsonl', 'w') as f:
        for r in R: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    report[ph] = dict(passages=len(R), words=sum(len(r['derived'].split()) for r in R), sources=sorted({r['source'] for r in R}))
json.dump(report, open(f'{OUT}/fresh_report.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in report.items() if k != 'education_overlap_12gram'}, indent=1, ensure_ascii=False)[:3000]); print('overlap', report['education_overlap_12gram']['passages_with_any'], report['education_overlap_12gram']['shingles'])
