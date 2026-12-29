"""Stage C+ Track T (instructed vocabulary acquisition): fresh text, nonce targets, definitions and controls.
New sources, disjoint from the education corpus and from both Stage C+ Phase 1 and Phase 2 portions. Nonce rules
as Stage C A1 (benchmarks/stagec/build_sets.py), with the eligibility threshold scaled to the smaller text.
Definitions: the WordNet 3.0 gloss of the target's sense whose lexical class is its education semantic class
(highest lemma count among such senses), with the target's forms replaced by the nonce. The wrong-definition
control assigns each nonce another target's definition and classification by a seeded derangement.
Usage: python3 build_teach.py NLTK EDU RAW OUT
"""
import sys, os, json, random, hashlib, uuid, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'corpus')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
NL, EDU, RAW, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
import nltk; nltk.data.path.insert(0, NL)
from nltk.corpus import wordnet as wn, cmudict
import literal as LT, store
SEED = 20261230
GUT = [(98, 'Two Cities', 'narrative'), (158, 'Emma', 'narrative'), (1184, 'Monte Cristo', 'narrative'), (2591, 'Fairy Tales', 'narrative'),
       (815, 'Democracy in America', 'nonfiction'), (1404, 'Federalist', 'nonfiction')]
WIKI = ['Rainbow', 'Lightning', 'Magnet', 'Comet', 'Bacteria', 'Fungus', 'Dinosaur', 'Penguin', 'Shark', 'Wheat', 'Rice', 'Chocolate', 'Pyramid',
        'Castle', 'Violin', 'Bicycle', 'Telescope', 'Library', 'Olympic Games', 'Hospital']
NS = uuid.UUID('2c4e6a80-1b3d-4f5a-8c7e-9d0f1a2b3c4d'); recs = []; rep = dict(gutenberg=[], wikipedia=[])
def emit(sid, fam, dom, title, url, groups, extra, exact_doc=None):
    for i, g in enumerate(groups):
        der = LT.finish('\n\n'.join(p['der'] for p in g).strip())
        if len(der.split()) < 60: continue
        lit = exact_doc[g[0]['start']:g[-1]['end']] if exact_doc is not None else '\n\n'.join(p['lit'] for p in g)
        recs.append(dict(id=str(uuid.uuid5(NS, f'{sid}|{i}')), source=sid, family=fam, domain=dom, title=title, url=url, literal=lit,
                         literal_sha256=hashlib.sha256(lit.encode()).hexdigest(), derived=der, **extra))
for n, ex, dom in GUT:
    raw = LT.get(f'https://www.gutenberg.org/cache/epub/{n}/pg{n}.txt', f'{RAW}/gutenberg/pg{n}.txt')
    title = re.search(r'Title:\s*(.+)', raw).group(1).strip(); ok = ex.lower() in title.lower()
    rep['gutenberg'].append(dict(id=n, title=title, title_matches=ok, raw_sha256=hashlib.sha256(raw.encode()).hexdigest()))
    if ok: emit(f'pg{n}', 'gutenberg', dom, title, f'https://www.gutenberg.org/cache/epub/{n}/pg{n}.txt', LT.gutenberg_extracts(LT.gutenberg_pairs(raw), 7000), {}, raw)
got = LT.fetch_current('en.wikipedia.org', WIKI, RAW)
for t in WIKI:
    r = got.get(t)
    if not r: rep['wikipedia'].append(dict(title=t, missing=True)); continue
    vb = LT.Verbatim(); ps = LT.pairs_from_document(LT.wikitext_document(r['wikitext'], vb), vb)
    emit('wp:' + t, 'wikipedia', 'mixed', r['title'], r['url'], LT.chunk(ps, 2500), dict(revid=r['revid'], rev_timestamp=r['timestamp']))
    rep['wikipedia'].append(dict(title=t, revid=r['revid'], timestamp=r['timestamp']))
# ---- disjointness: education corpus and both earlier fresh portions
def sh(t, n=12):
    w = re.findall(r"[a-z']+", t.lower()); return {' '.join(w[i:i + n]) for i in range(len(w) - n + 1)}
other = set()
for p in ['/home/claude/corpus/corpus_v1.jsonl', '/home/claude/stagecplus/fresh_phase1.jsonl', '/home/claude/stagecplus/fresh_phase2_sealed.jsonl']:
    for l in open(p): other |= sh(json.loads(l)['derived'])
rep['overlap_12gram'] = sum(1 for r in recs if sh(r['derived']) & other)
with open(f'{OUT}/fresh_teach.jsonl', 'w') as f:
    for r in recs: f.write(json.dumps(r, ensure_ascii=False) + '\n')
# ---- paragraphs and nonce targets
TP = [dict(id=f"{r['id']}#{k}", passage=r['id'], text=p) for r in recs for k, p in enumerate(r['derived'].split('\n\n')) if len(p.split()) >= 5]
E = store.Estate(EDU); rev = {i: z for z, i in E._sym.items()}
tt = {f: (t, rev[s]) for f, t, s in E.asc.execute('SELECT l.form, t.tag, t.symbol FROM type_tag t JOIN lexeme l ON l.id = t.lexeme')}
cnt = collections.Counter(); lexf = {i: f for f, i in E._lex.items()}
for z, sid in E._sym.items():
    for lid, n in E.get_posting(store.KIND['S'], store.ctx_key('S', [sid])).items(): cnt[lexf[lid]] += n
def plural(w): return w + ('es' if re.search(r'(s|x|z|ch|sh)$', w) else 's')
def occ_re(w): return re.compile(r'\b(%s|%s)\b' % (re.escape(w), re.escape(plural(w))), re.I)
def sense(w, lexname):
    ss = [s for s in wn.synsets(w, 'n') if s.lexname() == lexname]
    if not ss: return None
    return max(ss, key=lambda s: (sum(l.count() for l in s.lemmas() if l.name().lower() == w), -wn.synsets(w, 'n').index(s)))
elig = [w for w, (t, z) in tt.items() if t == 'NN' and len(w) >= 4 and w.isalpha() and z[0].startswith('noun.') and cnt[w] >= 5 and sense(w, z[0])]
low = [p['text'].lower() for p in TP]; hits = {}
for w in elig:
    r_ = occ_re(w); ps = [i for i, t in enumerate(low) if w in t and r_.search(t)]
    if len(ps) >= 6 and len({TP[i]['passage'] for i in ps}) >= 2: hits[w] = ps
ranked = sorted(hits, key=lambda w: (len(hits[w]), w)); q = len(ranked) // 4
bins = [ranked[j * q:(j + 1) * q if j < 3 else len(ranked)] for j in range(4)]
rng = random.Random(SEED); chosen = []; used = set(); skipped = 0
for b in bins:
    got_ = 0
    for w in rng.sample(b, len(b)):
        if got_ == 10: break
        if used & set(hits[w]): skipped += 1; continue
        chosen.append(w); used |= set(hits[w]); got_ += 1
banned = {l.name().lower() for s in wn.all_synsets() for l in s.lemmas()} | set(E._lex) | {f.lower() for (k, f) in E._units if k == 'word'} | set(cmudict.words())
banned |= {l.strip() for l in open('/home/claude/stagec/minilm/vocab.txt', encoding='utf-8')}
banned |= {k.lower() for k in json.load(open(os.path.join(NL, 'taggers/averaged_perceptron_tagger_eng/averaged_perceptron_tagger_eng.tagdict.json')))}
banned |= {json.loads(l)['nonce'] for l in open('/home/claude/stagec/sets/A1.jsonl')}
for p in ['/home/claude/stagecplus/fresh_phase1.jsonl', '/home/claude/stagecplus/fresh_phase2_sealed.jsonl']:
    for l in open(p): banned |= set(re.findall(r'[a-z]+', json.loads(l)['derived'].lower()))
def lev(a, b):
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1): p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[-1]
C_, V_ = 'bdfgklmnprstvz', 'aeiou'; rng = random.Random(SEED + 7); nonces = {}; taken = set()
for w in chosen:
    while True:
        n = ''.join(rng.choice(C_) + rng.choice(V_) for _ in range(rng.choice((2, 3)))) + rng.choice(['', rng.choice(C_)])
        if 5 <= len(n) <= 8 and n not in banned and plural(n) not in banned and n not in taken and lev(n, w) >= 2: break
    nonces[w] = n; taken.add(n)
def sub(text, w, n):
    def rp(m):
        s = m.group(0); base = n if s.lower() == w else plural(n)
        return base.upper() if s.isupper() and len(s) > 1 else (base.capitalize() if s[0].isupper() else base)
    return occ_re(w).sub(rp, text)
items = []; rng = random.Random(SEED + 11)
for w in chosen:
    n = nonces[w]; ps = hits[w]; byp = collections.defaultdict(list)
    for i in ps: byp[TP[i]['passage']].append(i)
    tot = sum(len(occ_re(w).findall(TP[i]['text'])) for i in ps); acq, probe, g = [], [], 0
    for pid in rng.sample(sorted(byp), len(byp)):
        if g < 0.6 * tot: acq += byp[pid]; g += sum(len(occ_re(w).findall(TP[i]['text'])) for i in byp[pid])
        else: probe += byp[pid]
    if len(acq) < 3 or len(probe) < 1: continue
    s = sense(w, tt[w][1][0]); forms = {l.name().lower().replace('_', ' ') for l in s.lemmas()} | {w}
    gloss = s.definition()
    for f_ in sorted(forms, key=len, reverse=True): gloss = re.sub(r'\b%s\b' % re.escape(f_), n, gloss, flags=re.I)
    items.append(dict(target=w, nonce=n, plural=plural(n), training_occurrences=cnt[w], paragraphs=len(ps), occurrences=tot,
                      symbol='%s/%s' % tt[w][1], synset=s.name(), definition=f'{n}: {gloss}', definition_source='WordNet 3.0 gloss (NLTK), target forms replaced by the nonce',
                      acquisition=[dict(id=TP[i]['id'], text=sub(TP[i]['text'], w, n)) for i in acq],
                      probe=[dict(id=TP[i]['id'], text=sub(TP[i]['text'], w, n)) for i in probe], early=TP[rng.choice(probe)]['id']))
# wrong-definition control: seeded derangement
rng = random.Random(SEED + 13); idx = list(range(len(items)))
while True:
    perm = rng.sample(idx, len(idx))
    if all(a != b for a, b in zip(idx, perm)): break
for it, j in zip(items, perm):
    o = items[j]; it['wrong'] = dict(from_target=o['target'], definition=it['nonce'] + o['definition'][len(o['nonce']):], symbol=o['symbol'])
with open(f'{OUT}/T_items.jsonl', 'w') as f:
    for it in items: f.write(json.dumps(it, ensure_ascii=False) + '\n')
rep.update(paragraphs=len(TP), words=sum(len(r['derived'].split()) for r in recs), eligible=len(elig), eligible_in_text=len(hits), chosen=len(chosen), kept=len(items),
           skipped_for_overlap=skipped, banned_forms=len(banned),
           files={f: hashlib.sha256(open(f'{OUT}/{f}', 'rb').read()).hexdigest() for f in ('fresh_teach.jsonl', 'T_items.jsonl')},
           builder_sha256=hashlib.sha256(open(__file__, 'rb').read()).hexdigest())
json.dump(rep, open(f'{OUT}/teach_manifest.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in rep.items() if k not in ('gutenberg', 'wikipedia')}, indent=1))
print([(g['id'], g['title_matches']) for g in rep['gutenberg']], [w['title'] for w in rep['wikipedia'] if w.get('missing')])
print([(it['target'], it['nonce'], it['symbol'], it['definition'][:70]) for it in items][:12])
