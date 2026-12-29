"""Build the inherited education estate from education corpus v1 (stage A freeze).

Literal layer: every source and passage, every literal unit certified (each certificate verified by exact round
trip), every passage's literal thread checked to rebuild its literal exactly.
Associative layer: schema v1 (rules, classifier checksum, fitted names, frozen type-majority tags); per-passage
symbol threads in both representations aligned to the literal occurrences; composition counts (S, L, R, L3, R3)
from training passages only, for both representations.

Usage: python3 build_education.py NLTK_DIR CORPUS_JSONL REGISTER_JSON ESTATE_DIR
"""
import sys, os, json, hashlib, collections, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
NL, CORPUS, REG, ROOT = sys.argv[1:5]
import nltk; nltk.data.path.insert(0, NL)
import store, classifier as C, iterator as I, derive as DV
from store import Estate, pack_ints, ctx_key, KIND

t0 = time.time()
if os.path.exists(ROOT): raise SystemExit('estate exists: ' + ROOT)
E = Estate(ROOT, create=True)
rs = [json.loads(l) for l in open(CORPUS, encoding='utf-8')]
reg = {r['id']: r for r in json.load(open(REG))['register']}
here = os.path.dirname(os.path.abspath(__file__))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
# ---------- literal layer
spans = {}; new_units = 0
for r in rs:
    src = dict(reg[r['source']]); src['role'] = 'education'
    r = dict(r); r['role'] = 'education-' + r['split']
    info = E.add_passage(r, src); spans[r['id']] = info['occ_spans']; new_units += info['new_units']
E.meta('literal', 'estate', dict(kind='education', generation='education-v1', corpus='education-corpus-v1', created=store.now(),
                                 iterator=dict(reference='canonical/verify.py', verify_sha256=I.VERIFY_FILE_SHA256, seed=I.SEED,
                                               format='N16|exit-A 39|jhang+1 2|flags N-2|last|esc')))
E.log('build', stage='literal', passages=len(rs), units=new_units)
E.lit.commit(); t_lit = time.time() - t0
# ---------- classification (schema v1)
clf = C.Classifier(NL, archaic=False, v1=True)
def derived_of(r):
    sf = ('html' if r['source_file'].endswith('.htm') else 'tex') if r.get('source_format') else None
    d = DV.derive(r['literal'], r['family'], sf)
    assert d == r['derived'], 'derived text not reproducible from literal: ' + r['id']
    return d
paras = {r['id']: [clf.tokenize(p) for p in derived_of(r).split('\n\n')] for r in rs}
paras = {k: [t for t in v if t] for k, v in paras.items()}
train = [r['id'] for r in rs if r['split'] == 'train']
clf.fit_names([t for pid in train for t in paras[pid]])
tags = {pid: [clf.tag(t) for t in ps] for pid, ps in paras.items()}
maj = collections.defaultdict(collections.Counter)
for pid in train:
    for ts, tg in zip(paras[pid], tags[pid]):
        for w, t in zip(ts, tg):
            if w not in C.P and w not in C.PH: maj[clf.fold(w)][t] += 1
ttag = {w: c.most_common(1)[0][0] for w, c in maj.items()}
BOUND = E.lexeme('</p>'); BSYM = E.symbol(('punct', '</p>'))
for w in sorted(ttag): E.asc.execute('INSERT INTO type_tag VALUES(?,?,?,?)', (E.lexeme(w), ttag[w], E.symbol(clf.symbol(w, ttag[w])), 'education training'))
rules = dict(version='v1', changes=C.V1_CHANGES, classifier_sha256=sha(os.path.join(here, 'classifier.py')),
             tagger='NLTK averaged_perceptron_tagger_eng', tagger_weights_sha256=sha(os.path.join(NL, 'taggers/averaged_perceptron_tagger_eng/averaged_perceptron_tagger_eng.weights.json')),
             wordnet='NLTK WordNet 3.0', names=sorted(clf.name), name_kinds=clf.name_kind, archaic=False, sense='majority',
             type_tags='type_tag table (education training passages)')
blob = json.dumps(rules, sort_keys=True, ensure_ascii=False)
E.asc.execute('INSERT INTO schema VALUES(?,?,?)', ('v1', blob, hashlib.sha256(blob.encode()).hexdigest()))
def symbols_for(ts, tg, mode):
    out = []
    for w, t in zip(ts, tg):
        if w in C.P: out.append(E.symbol(('punct', w))); continue
        if w in C.PH: out.append(E.symbol(C.PH[w])); continue
        f = clf.fold(w); tt = t if mode == 'occ' else (ttag.get(f) or clf.suffix_tag(f))
        out.append(E.symbol(clf.symbol(f, tt)))
    return out
aligned = []
for r in rs:
    pid = r['id']; lex, so, st, flat = [], [], [], []
    for ts, tg in zip(paras[pid], tags[pid]):
        lex += [E.lexeme(clf.fold(w)) for w in ts] + [BOUND]; so += symbols_for(ts, tg, 'occ') + [BSYM]; st += symbols_for(ts, tg, 'type') + [BSYM]
        flat += ts + ['</p>']
    al = store.align(r['literal'], spans[pid], flat)
    words = [i for i, t in enumerate(flat) if t not in C.P and t not in C.PH and t != '</p>']
    share = sum(1 for i in words if al[i]) / max(1, len(words)); aligned.append((share, len(words)))
    E.asc.execute('INSERT INTO thread VALUES(?,?,?,?,?,?,?,?)', (pid, 'v1', pack_ints(lex), pack_ints(so), pack_ints(st), pack_ints(al), len(flat), share))
E.asc.commit(); t_cls = time.time() - t0 - t_lit
# ---------- composition counts, training passages only, both representations (type: kinds 0-4, occurrence: 10-14)
def count(mode_offset, col):
    cnt = collections.defaultdict(collections.Counter)
    for pid in train:
        lex, z = (store.unpack_ints(b) for b in E.asc.execute(f'SELECT lex, {col} FROM thread WHERE passage=?', (pid,)).fetchone())
        start = 0
        for i in range(len(lex) + 1):
            if i == len(lex) or lex[i] == BOUND:
                seg_l, seg_z = lex[start:i], z[start:i]
                for j, w in enumerate(seg_l):
                    zz = lambda k: seg_z[k] if 0 <= k < len(seg_z) else (-1 if k < 0 else 4094)  # -1 / 4094: paragraph edges
                    if E._sym_is_punct(seg_z[j]): continue
                    for kind, ks in (('S', (0,)), ('L', (-1, 0)), ('R', (0, 1)), ('L3', (-2, -1, 0)), ('R3', (0, 1, 2))):
                        cnt[(KIND[kind] + mode_offset, ctx_key(kind, [zz(j + k) for k in ks]))][w] += 1
                start = i + 1
    by = collections.defaultdict(dict)
    for (k, c), v in cnt.items():
        bk, sub = store.bucket(k, c); by[(k, bk)][sub] = v
    rows = [(k, bk, store.encode_bucket(subs), sum(sum(v.values()) for v in subs.values())) for (k, bk), subs in by.items()]
    E.asc.executemany('INSERT INTO posting VALUES(?,?,?,?)', rows)
    return sum(len(v) for v in cnt.values()), len(cnt)
punct_ids = {i for (s, y), i in E._sym.items() if s in ('punct',) or y == 'PH'}
E._sym_is_punct = lambda z: z in punct_ids
(n_type, c_type) = count(0, 'type_symbols'); (n_occ, c_occ) = count(10, 'occ_symbols'); E.asc.commit()
E.meta('associative', 'counts', dict(from_='education training passages', kinds={'type': 'S L R L3 R3 = 0..4', 'occurrence': '10..14'},
                                     entries=dict(type=n_type, occurrence=n_occ), contexts=dict(type=c_type, occurrence=c_occ), edge_codes=dict(start=-1, end=4094)))
E.log('build', stage='associative', lexemes=len(E._lex), symbols=len(E._sym), assoc_entries=n_type + n_occ)
E.lit.commit(); E.asc.commit()
for c in (E.lit, E.asc): c.execute('PRAGMA wal_checkpoint(TRUNCATE)'); c.execute('VACUUM')
sz = {f: os.path.getsize(os.path.join(ROOT, f)) for f in ('literal.sqlite', 'associative.sqlite')}
tot_w = sum(n for s, n in aligned)
print(json.dumps(dict(passages=len(rs), units=len(E._units), lexemes=len(E._lex), symbols=len(E._sym), assoc_type=n_type, assoc_occ=n_occ,
                      aligned_word_token_share=round(sum(s * n for s, n in aligned) / tot_w, 5), sizes=sz,
                      seconds=dict(literal=round(t_lit), classify=round(t_cls), total=round(time.time() - t0)))))
