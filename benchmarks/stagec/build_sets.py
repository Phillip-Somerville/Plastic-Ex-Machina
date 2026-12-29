"""Stage C test sets, built exactly by the pre-registration's rules before any comparative result is computed.
Seed 20261229 throughout. Writes one JSONL per set plus sets_manifest.json with SHA-256 and realised counts.
Usage: python3 build_sets.py NLTK_DIR CORPUS_JSONL EDUCATION_ESTATE PHASE1_DATA BIBLES_DIR MINILM_DIR OUT_DIR
"""
import sys, os, json, re, random, hashlib, collections, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
NL, CORPUS, EDU, P1, BIB, MINI, OUT = sys.argv[1:8]
import nltk; nltk.data.path.insert(0, NL)
from nltk.corpus import wordnet as wn, cmudict
import store
SEED = 20261229; os.makedirs(OUT, exist_ok=False)
rs = [json.loads(l) for l in open(CORPUS, encoding='utf-8')]
words = lambda t: t.split()
def write(name, rows):
    p = os.path.join(OUT, name + '.jsonl')
    with open(p, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    return dict(rows=len(rows), sha256=hashlib.sha256(open(p, 'rb').read()).hexdigest())
man = {}
# ---------------------------------------------------------------- paragraph pools (derived text of test and validation passages)
def paras(split):
    out = []
    for r in rs:
        if r['split'] != split: continue
        for k, p in enumerate(r['derived'].split('\n\n')): out.append(dict(id=f"{r['id']}#{k}", passage=r['id'], k=k, domain=r['domain'], text=p, n=len(words(p))))
    return out
for split, tag in (('test', 'test'), ('validation', 'val')):
    P = paras(split); rng = random.Random(SEED)
    pool20 = [p for p in P if p['n'] >= 20]; man[f'pool_{tag}_paragraphs'] = write(f'pool_{tag}_paragraphs', P)
    # R1: exact fragments
    R1 = []
    for p in rng.sample(pool20, min(500, len(pool20))):
        w = words(p['text']); s = rng.randrange(0, len(w) - 12 + 1); frag = w[s:s + 12]
        keep = sorted(rng.sample(range(12), 12 - round(0.3 * 12)))
        R1.append(dict(target=p['id'], r1a=' '.join(frag), r1b=' '.join(frag[i] for i in keep)))
    man[f'R1_{tag}'] = write(f'R1_{tag}', R1)
    # R2b: consecutive paragraphs, both >= 30 words
    byp = collections.defaultdict(list)
    for p in P: byp[p['passage']].append(p)
    pairs = [(a, b) for ps in byp.values() for a, b in zip(ps, ps[1:]) if a['n'] >= 30 and b['n'] >= 30]
    man[f'R2b_{tag}'] = write(f'R2b_{tag}', [dict(query=a['id'], target=b['id']) for a, b in rng.sample(pairs, min(500, len(pairs)))])
    # C2: two cues from paragraphs at least one paragraph apart, passages with >= 3 paragraphs
    cand = [ps for ps in byp.values() if len(ps) >= 3 and sum(p['n'] >= 12 for p in ps) >= 2]
    C2 = []
    for ps in rng.sample(cand, min(300, len(cand))):
        ok = [p for p in ps if p['n'] >= 12]; pairs_ = [(a, b) for a in ok for b in ok if b['k'] - a['k'] >= 2]
        if not pairs_: continue
        a, b = rng.choice(pairs_); cues = []
        for p in (a, b):
            w = words(p['text']); s = rng.randrange(0, len(w) - 10 + 1); f = w[s:s + 10]; keep = sorted(rng.sample(range(10), 7))
            cues.append(' '.join(f[i] for i in keep))
        C2.append(dict(target=a['passage'], cue1=cues[0], cue2=cues[1], cue_paragraphs=[a['id'], b['id']]))
    man[f'C2_{tag}'] = write(f'C2_{tag}', C2)
# ---------------------------------------------------------------- R2a: KJV test fold against ASV and WEB
raw = open(os.path.join(NL, 'corpora/gutenberg/bible-kjv.txt')).read(); raw = raw[raw.index('1:1 In the beginning'):]
parts = re.split(r'(?<!\S)(\d+):(\d+)\s', raw); kjv = []; book = -1; prev = None
for i in range(1, len(parts), 3):
    c, v = int(parts[i]), int(parts[i + 1]); t = parts[i + 2]; t = re.split(r'\n\s*\n\s*\n', t)[0] if '\n\n\n' in t else t
    if (c, v) == (1, 1): book += 1
    kjv.append(dict(ref=(book, c, v), text=' '.join(t.strip().split('\n\n')[0].split())))
rx = re.compile(r"[A-Za-z]+(?:'[a-z]+|')?|[,;:.?!]")
st = [tuple(map(int, l.split())) for l in open(f'{P1}/0/stream.txt')]; i = 0
for k in kjv: k['fold'] = st[i][1]; i += len(rx.findall(k['text'])) + 1
assert i == len(st)
def load(code):
    out = {}; files = sorted(f for f in glob.glob(f'{BIB}/{code}/*_read.txt') if '_000_' not in f)
    books = []
    for f in files:
        b = os.path.basename(f).split('_')[2]
        if b not in books: books.append(b)
    for f in files:
        b = books.index(os.path.basename(f).split('_')[2]); ch = int(os.path.basename(f).split('_')[3])
        lines = [l.strip() for l in open(f, encoding='utf-8-sig')][2:]
        for v, l in enumerate(lines, 1):
            if l: out[(b, ch, v)] = l
    return out, books
asv, ab = load('asv'); web, wb = load('web')
assert len(ab) == 66 and len(wb) == 66, (len(ab), len(wb))
pool = [k for k in kjv if k['fold'] == 2 and len(rx.findall(k['text'])) >= 8]
rng = random.Random(SEED)
qs = [k for k in rng.sample(pool, len(pool)) if k['ref'] in asv and k['ref'] in web][:500]
man['R2a_pool_kjv'] = write('R2a_pool_kjv', [dict(id='%d:%d:%d' % k['ref'], text=k['text']) for k in pool])
man['R2a'] = write('R2a', [dict(target='%d:%d:%d' % k['ref'], asv=asv[k['ref']], web=web[k['ref']]) for k in qs])
valpool = [k for k in kjv if k['fold'] == 1 and len(rx.findall(k['text'])) >= 8]
vq = [k for k in random.Random(SEED + 1).sample(valpool, len(valpool)) if k['ref'] in asv and k['ref'] in web][:300]
man['R2a_pool_kjv_val'] = write('R2a_pool_kjv_val', [dict(id='%d:%d:%d' % k['ref'], text=k['text']) for k in valpool])
man['R2a_val'] = write('R2a_val', [dict(target='%d:%d:%d' % k['ref'], asv=asv[k['ref']], web=web[k['ref']]) for k in vq])
# ---------------------------------------------------------------- A1: nonce targets
E = store.Estate(EDU); rev = {i: z for z, i in E._sym.items()}
tt = {f: (t, rev[s]) for f, t, s in E.asc.execute('SELECT l.form, t.tag, t.symbol FROM type_tag t JOIN lexeme l ON l.id = t.lexeme')}
train_count = collections.Counter()
for z, sid in E._sym.items():
    for lid, n in E.get_posting(store.KIND['S'], store.ctx_key('S', [sid])).items(): train_count[lid] += n
lexf = {i: f for f, i in E._lex.items()}; tc = {lexf[i]: n for i, n in train_count.items()}
def plural(w): return w + ('es' if re.search(r'(s|x|z|ch|sh)$', w) else 's')
TP = paras('test')
def occ_re(w): return re.compile(r'\b(%s|%s)\b' % (re.escape(w), re.escape(plural(w))), re.I)
elig = []
for w, (t, z) in tt.items():
    if t != 'NN' or len(w) < 4 or not w.isalpha() or not z[0].startswith('noun.') or tc.get(w, 0) < 5 or not wn.synsets(w, 'n'): continue
    elig.append(w)
hits = {}
low = [p['text'].lower() for p in TP]
for w in elig:
    r_ = occ_re(w); ps = [i for i, t in enumerate(low) if (w in t or plural(w) in t) and r_.search(t)]
    if len(ps) >= 8 and len({TP[i]['passage'] for i in ps}) >= 2: hits[w] = ps
ranked = sorted(hits, key=lambda w: (len(hits[w]), w)); q = len(ranked) // 4
bins = [ranked[j * q:(j + 1) * q if j < 3 else len(ranked)] for j in range(4)]
rng = random.Random(SEED); chosen = []; used = set(); skipped_overlap = 0
for b in bins:
    order = rng.sample(b, len(b)); got = 0
    for w in order:
        if got == 10: break
        if used & set(hits[w]): skipped_overlap += 1; continue
        chosen.append(w); used |= set(hits[w]); got += 1
# nonce forms
banned = {l.name().lower() for s in wn.all_synsets() for l in s.lemmas()} | set(E._lex) | {f.lower() for (k, f) in E._units if k == 'word'}
banned |= set(cmudict.words()); banned |= {l.strip() for l in open(f'{MINI}/vocab.txt', encoding='utf-8')}
tagd = json.load(open(os.path.join(NL, 'taggers/averaged_perceptron_tagger_eng/averaged_perceptron_tagger_eng.tagdict.json'))); banned |= {k.lower() for k in tagd}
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
    def rep(m):
        s = m.group(0); base = n if s.lower() == w else plural(n)
        return base.upper() if s.isupper() and len(s) > 1 else (base.capitalize() if s[0].isupper() else base)
    return occ_re(w).sub(rep, text)
items = []; rng = random.Random(SEED + 11)
for w in chosen:
    n = nonces[w]; ps = hits[w]; byp = collections.defaultdict(list)
    for i in ps: byp[TP[i]['passage']].append(i)
    order = rng.sample(sorted(byp), len(byp)); tot = sum(len(occ_re(w).findall(TP[i]['text'])) for i in ps)
    acq, probe, got = [], [], 0
    for pid in order:
        if got < 0.6 * tot: acq += byp[pid]; got += sum(len(occ_re(w).findall(TP[i]['text'])) for i in byp[pid])
        else: probe += byp[pid]
    if len(acq) < 3 or len(probe) < 1: continue
    def shuffled(t):
        ws = sub(t, w, n).split(); keep = [x for x in ws if not re.fullmatch(r'\W*(%s|%s)\W*' % (n, plural(n)), x, re.I)]; k = len(ws) - len(keep)
        for _ in range(k): keep.insert(rng.randrange(len(keep) + 1), n)
        return ' '.join(keep)
    early = rng.choice(probe)
    items.append(dict(target=w, nonce=n, plural=plural(n), training_occurrences=tc[w], test_paragraphs=len(ps), test_occurrences=tot,
                      acquisition=[dict(id=TP[i]['id'], text=sub(TP[i]['text'], w, n), shuffled=shuffled(TP[i]['text'])) for i in acq],
                      probe=[dict(id=TP[i]['id'], text=sub(TP[i]['text'], w, n)) for i in probe], early=TP[early]['id']))
man['A1'] = write('A1', items)
man['A1_selection'] = dict(eligible=len(elig), eligible_in_test=len(hits), chosen=len(chosen), kept=len(items), skipped_for_overlap=skipped_overlap,
                           bins=[len(b) for b in bins], banned_forms=len(banned))
# substituted test pool for A1b
subst = {}
for it in items:
    for p in it['acquisition'] + it['probe']: subst[p['id']] = p['text']
man['pool_test_substituted'] = write('pool_test_substituted', [dict(id=p['id'], passage=p['passage'], text=subst.get(p['id'], p['text'])) for p in TP])
json.dump(man, open(os.path.join(OUT, 'sets_manifest.json'), 'w'), indent=1)
print(json.dumps(man, indent=1))
