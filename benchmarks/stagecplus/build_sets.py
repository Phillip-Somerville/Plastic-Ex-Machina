"""Stage C+ Phase 1 sets: K1 (occurrence classification) and K2 (word-level accumulation), test and dev.
Test: fresh_phase1.jsonl (fresh, never seen). Dev (exploratory, for the few registered choices): the Stage C test and
validation paragraphs. Reads from the education estate only its type tags, names and training counts.
Usage: python3 build_sets.py NLTK EDU FRESH_DIR STAGEC_SETS OUT_DIR
"""
import sys, os, json, random, hashlib, collections, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
NL, EDU, FRESH, SC, OUT = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
import nltk; nltk.data.path.insert(0, NL)
from ingest import Machine
import classifier as C
from store import unpack_ints
SEED = 20261229; BANDS = (('A', 1, 9), ('B', 10, 99), ('C', 100, 10 ** 9)); K1_PER_BAND = 2000; K2_MAX = 450; K2_OCC = 8
m = Machine(EDU, '/home/claude/stagec/gates-personal', NL)
E = m.edu; lexrev = {i: f for f, i in E._lex.items()}
train = collections.Counter()
for (pid,) in E.lit.execute("SELECT id FROM passage WHERE split='train'"):
    for l in unpack_ints(E.asc.execute('SELECT lex FROM thread WHERE passage=?', (pid,)).fetchone()[0]): train[lexrev[l]] += 1
def band(n): return next(b for b, lo, hi in BANDS if lo <= n <= hi)
def open_class(z): return z[0].split('.')[0] in ('noun', 'verb', 'adj', 'adv') or z[0].startswith('name.')
def paragraphs(recs, text_key):
    out = []
    for r in recs:
        for k, p in enumerate(r[text_key].split('\n\n')):
            ts = m.clf.tokenize(p)
            if ts: out.append(dict(id=f"{r['id']}#{k}", passage=r['id'], source=r.get('source'), tokens=ts))
    return out
def build(paras, tag):
    occ = []; by_word = collections.defaultdict(list)
    for pi, p in enumerate(paras):
        for i, w in enumerate(p['tokens']):
            if w in C.P or w in C.PH or not w.isalpha(): continue
            f = m.clf.fold(w)
            if f not in m.ttag or train[f] < 1: continue
            z = m.type_symbol(w)
            if not open_class(z): continue
            rec = (pi, i); occ.append((f, z, rec)); by_word[f].append(rec)
    rng = random.Random(SEED); K1 = []
    for b, lo, hi in BANDS:
        pool = [o for o in occ if band(train[o[0]]) == b]; pick = rng.sample(pool, min(K1_PER_BAND, len(pool)))
        K1 += [dict(paragraph=paras[pi]['id'], passage=paras[pi]['passage'], index=i, word=f, symbol='%s/%s' % z, band=b, train_count=train[f]) for f, z, (pi, i) in pick]
    elig = sorted(f for f, v in by_word.items() if len(v) >= K2_OCC); per = collections.defaultdict(list)
    for f in elig: per[band(train[f])].append(f)
    K2 = []; quota = K2_MAX // 3; spare = 0
    for b, lo, hi in BANDS:
        ws = per[b]; rng.shuffle(ws); take = ws[:quota + spare]; spare = quota + spare - len(take)
        for f in sorted(take):
            occs = rng.sample(by_word[f], K2_OCC)
            K2.append(dict(word=f, symbol='%s/%s' % m.type_symbol(f), band=b, train_count=train[f],
                           occurrences=[dict(paragraph=paras[pi]['id'], passage=paras[pi]['passage'], index=i) for pi, i in occs]))
    used = {o['paragraph'] for o in K1} | {x['paragraph'] for w in K2 for x in w['occurrences']}
    P = [p for p in paras if p['id'] in used]
    for name, rows in (('paragraphs', P), ('K1', K1), ('K2', K2)):
        with open(f'{OUT}/{name}_{tag}.jsonl', 'w') as f:
            for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    return dict(open_class_occurrences=len(occ), K1=len(K1), K1_by_band=collections.Counter(o['band'] for o in K1), K2_types=len(K2),
                K2_by_band=collections.Counter(w['band'] for w in K2), K2_eligible_by_band={b: len(per[b]) for b, _, _ in BANDS}, paragraphs=len(P),
                passages=len({p['passage'] for p in P}))
fresh = [json.loads(l) for l in open(f'{FRESH}/fresh_phase1.jsonl')]
dev = [dict(id=r['id'], derived=r['text']) for f in ('pool_test_paragraphs.jsonl', 'pool_val_paragraphs.jsonl') for r in map(json.loads, open(f'{SC}/{f}'))]
for r in dev: r['passage'] = r['id'].split('#')[0]
dev_paras = []
for r in dev:
    ts = m.clf.tokenize(r['derived'])
    if ts: dev_paras.append(dict(id=r['id'], passage=r['passage'], source=None, tokens=ts))
man = dict(seed=SEED, bands=BANDS, test=build(paragraphs(fresh, 'derived'), 'test'), dev=build(dev_paras, 'dev'))
man['files'] = {f: hashlib.sha256(open(f'{OUT}/{f}', 'rb').read()).hexdigest() for f in sorted(os.listdir(OUT)) if f.endswith('.jsonl')}
man['fresh_files'] = {f: hashlib.sha256(open(f'{FRESH}/{f}', 'rb').read()).hexdigest() for f in ('fresh_phase1.jsonl', 'fresh_phase2_sealed.jsonl', 'fresh_report.json')}
man['builder_sha256'] = hashlib.sha256(open(__file__, 'rb').read()).hexdigest()
json.dump(man, open(f'{OUT}/sets_manifest.json', 'w'), indent=1); print(json.dumps({k: v for k, v in man.items() if k != 'files'}, indent=1, default=str))
