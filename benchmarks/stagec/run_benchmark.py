"""Stage C frozen benchmark: every registered measure (pre-registration de1e8ac + Addendum A d2ca6c4), run once.
Usage: python3 run_benchmark.py NLTK EDU SETS OUT_DIR
Sections write their own JSON; a section already written is loaded, not recomputed.

Implementation decisions fixed before any test query was scored (recorded in the output):
 D1 fusion weights: grid (0, .25, ..., 1)^3 over (BM25, symbolic, lexeme-in-context), all-zero excluded, chosen on the
    task's validation queries by recall at 10, ties by MRR, then by the smaller weight sum. R1 uses the mean over R1a
    and R1b; R2a the mean over ASV and WEB. A1b has no validation set and uses the R2b weights.
 D2 ties in every ranking take their average position.
 D3 A1b: the query's own probe paragraph is removed from the pool, as R2b removes its query.
 D4 A1a and C3: VSSM P1 contrasts use the VSSM combined arm; symbolic-only VSSM is reported beside it.
 D5 masked neighbours (another masked occurrence) are unknown contexts: the composition skips them (backs off).
 D6 targets are the exact lexeme at the masked position (nonce, plural, or a possessive form).
 D7 A1c and RI profiles group a word with its regular plurals (w, w+s, w+es; nonce and nonce+s); possessives excluded.
 D8 RI attachment change is measured as the change in percentile rank among candidates (positive = closer).
 D10 an acquisition paragraph whose literal is identical to one already held is conserved once (the stage B duplicate
    rule); the shuffled control ingests the same paragraphs that the post condition ingested, so frequencies match.
 D9 KJV type tags: majority tag of the archaic-setting tagger over both KJV pools; names fitted on the same pools.
"""
import sys, os, json, re, time, random, hashlib, collections, statistics
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
NL, EDU, SETS, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
import nltk; nltk.data.path.insert(0, NL)
import lib as Lb, classifier as C, store
from lib import zstr, is_punct_sym, EDGE_L, EDGE_R
from ingest import Machine
from seqmodel import FrozenModel
from store import Estate, unpack_ints
import reinterpret as RIm
import gates
T0 = time.time(); SEED = 20261229; RUN = time.strftime('%H%M%S')
def log(*a): print('[%6.0fs]' % (time.time() - T0), *a, flush=True)
def jl(p): return [json.loads(l) for l in open(os.path.join(SETS, p))]
def section(name, fn):
    p = os.path.join(OUT, name + '.json')
    if os.path.exists(p): log('loaded', name); return json.load(open(p))
    log('running', name); r = fn(); json.dump(r, open(p, 'w'), indent=1, default=float); log('done', name); return r

m = Machine(EDU, '/home/claude/stagec/gates-personal', NL)
FZ = Lb.Featurizer(m)
A1 = jl('A1.jsonl')
FM = FrozenModel(EDU + '/neural/spr_type_s0_n3000')

# ------------------------------------------------------------------ W1 before acquisition
w1_before = section('W1_before', gates.weights)

# ------------------------------------------------------------------ education training material (counts only from training)
log('loading education training threads')
E = m.edu; lexrev = {i: f for f, i in E._lex.items()}; symrev = {i: zstr(z) for z, i in E._sym.items()}
train_ids = [p for (p,) in E.lit.execute("SELECT id FROM passage WHERE split='train'")]
TRAIN = []   # list of paragraphs: (tokens, type symbol strings)
for pid in train_ids:
    lx, st = E.asc.execute('SELECT lex, type_symbols FROM thread WHERE passage=?', (pid,)).fetchone()
    L, Z = unpack_ints(lx), unpack_ints(st); seg_w, seg_z = [], []
    for l, z in zip(L, Z):
        if lexrev[l] == '</p>':
            if seg_w: TRAIN.append((seg_w, seg_z))
            seg_w, seg_z = [], []
        else: seg_w.append(lexrev[l]); seg_z.append(symrev[z])
    if seg_w: TRAIN.append((seg_w, seg_z))
train_words = sum(1 for ws, zs in TRAIN for z in zs if not is_punct_sym(z))
lit_edu = Lb.LitCounts()
for ws, zs in TRAIN: lit_edu.add(ws)
edu_counts = Lb.EstateCounts(E, 'education')
assert train_words == sum(v for (k, zs), v in edu_counts.tot.items() if k == 0), 'education counts are not exactly the training threads'
log('training paragraphs', len(TRAIN), 'word positions', train_words)

def personal_paras(Ep):
    lr = {i: f for f, i in Ep._lex.items()}; sr = {i: zstr(z) for z, i in Ep._sym.items()}; out = []
    for lx, st in Ep.asc.execute('SELECT lex, type_symbols FROM thread'):
        seg_w, seg_z = [], []
        for l, z in zip(unpack_ints(lx), unpack_ints(st)):
            if lr[l] == '</p>':
                if seg_w: out.append((seg_w, seg_z))
                seg_w, seg_z = [], []
            else: seg_w.append(lr[l]); seg_z.append(sr[z])
        if seg_w: out.append((seg_w, seg_z))
    return out
def lit_of(paras):
    L = Lb.LitCounts()
    for ws, zs in paras: L.add(ws)
    return L

# ------------------------------------------------------------------ A1 acquisition estates (fresh, on the frozen education estate)
INGESTED = set(); seen = set()
for it in A1:
    for a in it['acquisition']:
        if a['text'] not in seen: seen.add(a['text']); INGESTED.add(a['id'])
for it in A1: it['acquisition_all'] = it['acquisition']; it['acquisition'] = [a for a in it['acquisition'] if a['id'] in INGESTED]
def build_a1(cond):
    root = f'/home/claude/stagec/a1r2-{cond}'
    if os.path.exists(os.path.join(root, 'DONE')): return root
    Machine.create_personal(root, EDU); mm = Machine(EDU, root, NL, model=FM); n = 0
    for it in A1:
        for a in it['acquisition']:
            r = mm.ingest(a['text'] if cond == 'post' else a['shuffled'], title=a['id'], source='stagec-a1-' + cond); assert r['status'] == 'ingested', r; n += 1
    open(os.path.join(root, 'DONE'), 'w').write(str(n)); log('ingested', n, 'acquisition paragraphs into', cond); return root
ROOTS = {c: build_a1(c) for c in ('post', 'shuffled')}
DUPLICATES = sorted(a['id'] for it in A1 for a in it['acquisition_all'] if a['id'] not in INGESTED)
PER = {c: Estate(ROOTS[c]) for c in ROOTS}

# ------------------------------------------------------------------ masking (built before any processing)
def nonce_rx(it): return re.compile(r'\b(%s|%s)\b' % (re.escape(it['nonce']), re.escape(it['plural'])), re.I)
MASKED = {}; ORIG_TOKENS = {}
for it in A1:
    for p in it['probe']:
        MASKED[p['id']] = nonce_rx(it).sub('MASKTOKEN', p['text'])
SCORER_INPUTS = []   # every text a scorer receives
def scorer_view(pid):
    t = MASKED[pid]; SCORER_INPUTS.append(t); return FZ.seqs(t)

# ------------------------------------------------------------------ M1
def m1():
    out = dict(masked_texts_clean=True, scorer_inputs_clean=None, probes_absent=True, counts_exact=True, nonce_absent_from_education=True, failures=[])
    for it in A1:
        rx = nonce_rx(it); trx = re.compile(r'\b(%s|%ss|%ses)\b' % ((re.escape(it['target']),) * 3), re.I)
        for p in it['probe']:
            if rx.search(MASKED[p['id']]) or trx.search(MASKED[p['id']]): out['masked_texts_clean'] = False; out['failures'].append(('masked text', p['id']))
        for f in (it['nonce'], it['plural']):
            if E.lit.execute("SELECT 1 FROM unit WHERE kind='word' AND form=?", (f,)).fetchone() or f in E._lex: out['nonce_absent_from_education'] = False; out['failures'].append(('in education', f))
    probe_sha = {hashlib.sha256(p['text'].encode()).hexdigest() for it in A1 for p in it['probe']} | {hashlib.sha256(t.encode()).hexdigest() for t in MASKED.values()}
    for c, Ep in PER.items():
        held = {h for (h,) in Ep.lit.execute('SELECT literal_sha256 FROM passage')}
        if held & probe_sha: out['probes_absent'] = False; out['failures'].append((c, 'probe ingested', len(held & probe_sha)))
        for it in A1:
            rx = nonce_rx(it); expect = sum(len(rx.findall(a['text' if c == 'post' else 'shuffled'])) for a in it['acquisition'])
            frx = re.compile(r"(%s|%s)('s|')?" % (re.escape(it['nonce']), re.escape(it['plural'])))
            ids = [i for f, i in Ep._lex.items() if frx.fullmatch(f)]; got = 0
            for kind, b, blob in Ep.asc.execute('SELECT kind, ctx, entries FROM posting WHERE kind=0'):
                for d in store.decode_bucket(blob).values(): got += sum(d.get(i, 0) for i in ids)
            if got != expect: out['counts_exact'] = False; out['failures'].append((c, it['nonce'], 'counted', got, 'expected', expect))
    out['duplicate_acquisition_paragraphs_conserved_once'] = DUPLICATES
    out['note'] = ('The education estate holds the held-out test passages as literal records (split=test), never counted. '
                   'They carry the original words, not the nonces. No scorer reads the education literal layer: VSSM reads postings, '
                   'which equal the training threads exactly (asserted above), and the literal arm reads training threads only.')
    return out
M1 = section('M1', m1)
if not all(M1[k] for k in ('masked_texts_clean', 'probes_absent', 'counts_exact', 'nonce_absent_from_education')):
    log('GATE M1 FAILED', M1['failures'][:10]); sys.exit(2)

# ------------------------------------------------------------------ retrieval tasks (R1, R2a, R2b, C2, A1b)
log('LSA on education training paragraphs')
LSA = Lb.LSA([[w for w, z in zip(ws, zs) if not is_punct_sym(z)] for ws, zs in TRAIN])
DENSE = Lb.Dense('/home/claude/stagec/minilm')
GRID = [(a, b, c) for a in (0, .25, .5, .75, 1) for b in (0, .25, .5, .75, 1) for c in (0, .25, .5, .75, 1) if a + b + c > 0]
ARMS = ['bm25', 'literal_context', 'lsa', 'dense', 'vssm_symbolic', 'vssm_lexeme', 'vssm_combined']

ac = None; at = {}
def kjv_setup():
    global ac, at
    if ac is not None: return
    ac = C.Classifier(NL, archaic=True, v1=True)
    verses = [r['text'] for f in ('R2a_pool_kjv.jsonl', 'R2a_pool_kjv_val.jsonl') for r in jl(f)]
    toks = [t for v in verses for p in __import__('derive').derive(v, 'gutenberg').split('\n\n') for t in [ac.tokenize(p)] if t]
    ac.fit_names(toks); maj = collections.defaultdict(collections.Counter)
    for t in toks:
        for w, g in zip(t, ac.tag(t)):
            if w not in C.P and w not in C.PH: maj[ac.fold(w)][g] += 1
    at = {w: c.most_common(1)[0][0] for w, c in maj.items()}
    FZ.ac, FZ.at = ac, at

def arm_scores(pool_texts, query_texts, pool_archaic=False, exclude=None):
    t = {}; S = {}; size = {}
    tt = time.time(); PF = [FZ.features(x, pool_archaic) for x in pool_texts]; QF = [FZ.features(x) for x in query_texts]; t['features'] = time.time() - tt
    for arm, key in (('bm25', 'words'), ('literal_context', 'lit'), ('vssm_symbolic', 'sym'), ('vssm_lexeme', 'lex')):
        tt = time.time(); B = Lb.BM25([f[key] for f in PF]); ti = time.time() - tt
        tt = time.time(); S[arm] = B.scores([f[key] for f in QF]); t[arm] = dict(index_s=round(ti, 3), query_ms=round(1000 * (time.time() - tt) / len(QF), 3)); size[arm] = B.bytes
    tt = time.time(); D = LSA.embed([f['words'] for f in PF]); ti = time.time() - tt; tt = time.time()
    S['lsa'] = LSA.embed([f['words'] for f in QF]) @ D.T; t['lsa'] = dict(index_s=round(ti, 3), query_ms=round(1000 * (time.time() - tt) / len(QF), 3)); size['lsa'] = D.nbytes
    tt = time.time(); D = Lb.Dense.embed(DENSE, pool_texts); ti = time.time() - tt; tt = time.time()
    S['dense'] = Lb.Dense.embed(DENSE, query_texts) @ D.T; t['dense'] = dict(index_s=round(ti, 3), query_ms=round(1000 * (time.time() - tt) / len(QF), 3)); size['dense'] = D.nbytes
    if exclude is not None:
        for a in S:
            for qi, ex in enumerate(exclude):
                for j in ex: S[a][qi, j] = -np.inf
    return S, t, size

def norm(S):
    X = np.where(np.isfinite(S), S, np.nan); lo = np.nanmin(X, 1, keepdims=True); hi = np.nanmax(X, 1, keepdims=True); d = hi - lo; d[d == 0] = 1
    Y = (X - lo) / d; return np.where(np.isfinite(S), Y, -np.inf)
def fuse(S, w):
    return w[0] * norm(S['bm25']) + w[1] * norm(S['vssm_symbolic']) + w[2] * norm(S['vssm_lexeme'])
def ranks(S, targets): return [Lb.rank_of(S[i], t) for i, t in enumerate(targets)]
def measures(rk):
    rk = np.array(rk); return dict(R1=float((rk <= 1).mean()), R10=float((rk <= 10).mean()), MRR=float((1 / rk).mean()))
def choose(list_of_S_targets):
    best = None
    for w in GRID:
        r10 = []; mrr = []
        for S, tg in list_of_S_targets:
            rk = np.array(ranks(fuse(S, w), tg)); r10.append((rk <= 10).mean()); mrr.append((1 / rk).mean())
        key = (np.mean(r10), np.mean(mrr), -sum(w))
        if best is None or key > best[0]: best = (key, w)
    return list(best[1]), dict(R10=round(best[0][0], 4), MRR=round(best[0][1], 4))

def report(S, targets, clusters, w, extra_arms=()):
    S = dict(S); S['vssm_combined'] = fuse(S, w); rk = {a: ranks(S[a], targets) for a in ARMS}
    out = dict(n=len(targets), arms={a: measures(rk[a]) for a in ARMS}, paired={})
    for a, b in (('vssm_combined', 'bm25'), ('vssm_combined', 'literal_context'), ('vssm_symbolic', 'literal_context'), ('vssm_lexeme', 'literal_context'),
                 ('vssm_combined', 'lsa'), ('vssm_combined', 'dense'), ('literal_context', 'bm25')):
        out['paired'][f'{a} - {b}'] = {k: Lb.boot(np.array([float(f(x)) for x in rk[a]]) - np.array([float(f(x)) for x in rk[b]]), clusters)
                                       for k, f in (('R1', lambda r: r <= 1), ('R10', lambda r: r <= 10), ('MRR', lambda r: 1 / r))}
    out['arm_intervals'] = {a: {k: Lb.boot([float(f(x)) for x in rk[a]], clusters) for k, f in (('R10', lambda r: r <= 10), ('MRR', lambda r: 1 / r))} for a in ARMS}
    return out, rk

def pool_of(fname, minn):
    P = [r for r in jl(fname) if r['n'] >= minn]; return P, {r['id']: i for i, r in enumerate(P)}

def retrieval():
    res = dict(decisions=__doc__.split('Implementation decisions')[1])
    # ---- R1
    def r1(split):
        P, ix = pool_of('pool_%s_paragraphs.jsonl' % split, 20); Q = jl('R1_%s.jsonl' % ('test' if split == 'test' else 'val'))
        Sa, ta, sz = arm_scores([p['text'] for p in P], [q['r1a'] for q in Q]); Sb, tb, _ = arm_scores([p['text'] for p in P], [q['r1b'] for q in Q])
        tg = [[ix[q['target']]] for q in Q]; cl = [q['target'].split('#')[0] for q in Q]; return Sa, Sb, tg, cl, ta, sz, len(P)
    Sa, Sb, tg, _, _, _, _ = r1('val'); w, sel = choose([(Sa, tg), (Sb, tg)])
    Sa, Sb, tg, cl, ta, sz, npool = r1('test')
    res['R1'] = dict(weights=w, validation=sel, pool=npool, timing=ta, index_bytes=sz, novelty='corpus-encoded',
                     R1a=report(Sa, tg, cl, w)[0], R1b=report(Sb, tg, cl, w)[0]); log('R1 done')
    # ---- R2a
    kjv_setup()
    def r2a(split):
        P = jl('R2a_pool_kjv.jsonl' if split == 'test' else 'R2a_pool_kjv_val.jsonl'); ix = {r['id']: i for i, r in enumerate(P)}
        Q = jl('R2a.jsonl' if split == 'test' else 'R2a_val.jsonl'); out = {}
        for tr in ('asv', 'web'):
            S, t, sz = arm_scores([p['text'] for p in P], [q[tr] for q in Q], pool_archaic=True); out[tr] = S
        return out, [[ix[q['target']]] for q in Q], [q['target'] for q in Q], t, sz, len(P)
    V, tg, _, _, _, _ = r2a('val'); w, sel = choose([(V['asv'], tg), (V['web'], tg)])
    V, tg, cl, t, sz, npool = r2a('test')
    res['R2a'] = dict(weights=w, validation=sel, pool=npool, timing=t, index_bytes=sz, novelty='corpus-encoded; dense arm dictionary or pretrained-encoded',
                      ASV=report(V['asv'], tg, cl, w)[0], WEB=report(V['web'], tg, cl, w)[0]); log('R2a done')
    # ---- R2b
    def r2b(split):
        P, ix = pool_of('pool_%s_paragraphs.jsonl' % split, 30); Q = jl('R2b_%s.jsonl' % ('test' if split == 'test' else 'val'))
        S, t, sz = arm_scores([p['text'] for p in P], [P[ix[q['query']]]['text'] for q in Q], exclude=[[ix[q['query']]] for q in Q])
        return S, [[ix[q['target']]] for q in Q], [q['query'].split('#')[0] for q in Q], t, sz, len(P)
    S, tg, _, _, _, _ = r2b('val'); w, sel = choose([(S, tg)]); res['_r2b_weights'] = w
    S, tg, cl, t, sz, npool = r2b('test')
    res['R2b'] = dict(weights=w, validation=sel, pool=npool, timing=t, index_bytes=sz, novelty='corpus-encoded', result=report(S, tg, cl, w)[0]); log('R2b done')
    # ---- C2
    def c2(split):
        P = jl('pool_%s_paragraphs.jsonl' % split); by = collections.defaultdict(list)
        for p in P: by[p['passage']].append(p)
        ids = sorted(by); ix = {k: i for i, k in enumerate(ids)}; texts = ['\n\n'.join(p['text'] for p in sorted(by[k], key=lambda p: p['k'])) for k in ids]
        Q = jl('C2_%s.jsonl' % ('test' if split == 'test' else 'val'))
        Sj, t, sz = arm_scores(texts, [q['cue1'] + '\n\n' + q['cue2'] for q in Q]); S1, _, _ = arm_scores(texts, [q['cue1'] for q in Q]); S2, _, _ = arm_scores(texts, [q['cue2'] for q in Q])
        return Sj, S1, S2, [[ix[q['target']]] for q in Q], [q['target'] for q in Q], t, sz, len(ids)
    Sj, S1, S2, tg, _, _, _, _ = c2('val'); w, sel = choose([(Sj, tg)])
    Sj, S1, S2, tg, cl, t, sz, npool = c2('test'); rep, rkj = report(Sj, tg, cl, w)
    _, rk1 = report(S1, tg, cl, w); _, rk2 = report(S2, tg, cl, w)
    rep['conjunction_gain'] = {a: dict(mean_rank_gain=Lb.boot([float(min(x, y) - z) for x, y, z in zip(rk1[a], rk2[a], rkj[a])], cl),
                                       share_joint_better=float(np.mean([z < min(x, y) for x, y, z in zip(rk1[a], rk2[a], rkj[a])])),
                                       share_joint_worse=float(np.mean([z > min(x, y) for x, y, z in zip(rk1[a], rk2[a], rkj[a])]))) for a in ARMS}
    res['C2'] = dict(weights=w, validation=sel, pool=npool, timing=t, index_bytes=sz, novelty='corpus-encoded', result=rep,
                     note='dense encoder truncates passages at 256 word pieces'); log('C2 done')
    # ---- A1b
    P = jl('pool_test_substituted.jsonl'); ix = {r['id']: i for i, r in enumerate(P)}; Q, tg, ex, cl = [], [], [], []
    for it in A1:
        drop = re.compile(r"\b(%s|%s)('s|')?\b" % (re.escape(it['nonce']), re.escape(it['plural'])), re.I)
        for p in it['probe']:
            Q.append(re.sub(r'\s{2,}', ' ', drop.sub('', p['text']))); tg.append([ix[a['id']] for a in it['acquisition_all']]); ex.append([ix[p['id']]]); cl.append(p['id'])
    S, t, sz = arm_scores([p['text'] for p in P], Q, exclude=ex); w = res['_r2b_weights']
    res['A1b'] = dict(weights=w, weights_from='R2b validation (D1)', pool=len(P) - 1, timing=t, index_bytes=sz, novelty='acquired; dense arm context possibly pretrained',
                      result=report(S, tg, cl, w)[0]); log('A1b done')
    return res
RET = section('retrieval', retrieval)

# ------------------------------------------------------------------ A1a, C3, C1
LIT_PER = {c: lit_of(personal_paras(PER[c])) for c in PER}
PER_COUNTS = {c: Lb.EstateCounts(PER[c], 'personal') for c in PER}
def models(cond):
    if cond == 'pre': return Lb.Layered([edu_counts]), Lb.LitModel([lit_edu])
    return Lb.Layered([edu_counts, PER_COUNTS[cond]]), Lb.LitModel([lit_edu, LIT_PER[cond]])

def contexts(Z, W, i):
    def g(seq, k, edge): return seq[k] if 0 <= k < len(seq) else edge
    l1 = g(Z, i - 1, EDGE_L); l2 = g(Z, i - 2, EDGE_L) if l1 is not None else None
    r1 = g(Z, i + 1, EDGE_R); r2 = g(Z, i + 2, EDGE_R) if r1 is not None else None
    return l2, l1, r1, r2, g(W, i - 1, EDGE_L), g(W, i + 1, EDGE_R)

def positions():
    """Mask positions from the scorer's view; targets from the evaluator's parallel tokens (never given to scorers)."""
    out = []
    for it in A1:
        for p in it['probe']:
            view = scorer_view(p['id']); orig = FZ.seqs(p['text'])
            assert [len(w) for w, _ in view] == [len(w) for w, _ in orig], p['id']
            for (vw, vz), (ow, oz) in zip(view, orig):
                W = [None if w.startswith('masktoken') else w for w in vw]; Z = [None if w is None else z for w, z in zip(W, vz)]
                for i, w in enumerate(vw):
                    if w.startswith('masktoken'): out.append(dict(nonce=it['nonce'], target_word=it['target'], probe=p['id'], W=W, Z=Z, i=i, target=ow[i], target_symbol=oz[i]))
    return out

def a1a():
    POS = positions(); res = dict(n_positions=len(POS), n_probe_paragraphs=len({p['probe'] for p in POS}), n_nonces=len({p['nonce'] for p in POS}), rows=[])
    acq = {}
    for c in ('post', 'shuffled'):
        trip, pl, pr = set(), set(), set()
        for ws, zs in personal_paras(PER[c]):
            Z = [EDGE_L] + zs + [EDGE_R]
            for k in range(1, len(Z) - 1): trip.add((Z[k - 1], Z[k], Z[k + 1])); pl.add((Z[k - 1], Z[k])); pr.add((Z[k], Z[k + 1]))
        acq[c] = (trip, pl, pr)
    for cond in ('pre', 'post', 'shuffled'):
        CM, LM = models(cond)
        for p in POS:
            l2, l1, r1, r2, lw, rw = contexts(p['Z'], p['W'], p['i'])
            dv, mix = Lb.vssm_repair(CM, l2, l1, r1, r2); P = LM.dist(lw, rw); dc = Lb.product(dv, LM.as_dict(P, dv))
            row = dict(cond=cond, probe=p['probe'], nonce=p['nonce'], target=p['target'], vssm_symbolic=Lb.rank_in(dv, p['target']),
                       literal_context=LM.rank(P, p['target']), vssm_combined=Lb.rank_in(dc, p['target']), phase1_control=None)
            if cond == 'post':
                trip, pl, pr = acq['post']; zn = p['target_symbol']
                row['C3'] = bool(l1 and r1 and (l1, zn, r1) not in trip and (l1, zn) in pl and (zn, r1) in pr)
                if row['vssm_combined'] and row['vssm_combined'] <= 10:
                    z = max(mix, key=lambda x: x[1] * (Lb.vssm_dist(CM, l2, l1, x[0], r1, r2).get(p['target'], 0)))[0]
                    lex = collections.Counter(); sel = collections.Counter()
                    for kind, zs in ((0, [z]), (1, [l1, z]), (2, [z, r1]), (3, [l2, l1, z]), (4, [z, r1, r2])):
                        if None in zs: continue
                        lex.update(CM.split(kind, zs, p['target']))
                        if kind in (1, 2): sel.update(CM.split(kind, zs))
                    row['provenance'] = dict(symbol=z, lexeme_support=dict(lex), symbol_selection_support=dict(sel))
            res['rows'].append(row)
        log('A1a', cond)
    return res
A1A = section('A1a_rows', a1a)

def summarise_a1a():
    rows = A1A['rows']; out = dict(n_positions=A1A['n_positions'], n_probe_paragraphs=A1A['n_probe_paragraphs'], n_nonces=A1A['n_nonces'])
    arms = ('vssm_symbolic', 'literal_context', 'vssm_combined')
    def hit(r, a, k): return 1.0 if r[a] is not None and r[a] <= k else 0.0
    post_keys = [(r['probe'], r['nonce'], r['target'], i) for i, r in enumerate(x for x in rows if x['cond'] == 'post')]
    for subset in ('A1a', 'C3'):
        S = {}
        for cond in ('pre', 'post', 'shuffled'):
            R = [r for r in rows if r['cond'] == cond]
            if subset == 'C3':
                keep = [x.get('C3') for x in rows if x['cond'] == 'post']; R = [r for r, k in zip(R, keep) if k]
            if not R: S[cond] = dict(n=0); continue
            cp = [r['probe'] for r in R]; ct = [r['nonce'] for r in R]
            S[cond] = dict(n=len(R), arms={a: {f'top{k}': dict(probe=Lb.boot([hit(r, a, k) for r in R], cp), target_word=Lb.boot([hit(r, a, k) for r in R], ct)) for k in (1, 10)} for a in arms},
                           phase1_control=dict(top1=0.0, top10=0.0, note='cannot produce an unseen word; 0 by construction'))
            S[cond]['paired'] = {}
            for a, b in (('vssm_combined', 'literal_context'), ('vssm_symbolic', 'literal_context'), ('vssm_combined', 'vssm_symbolic')):
                d = [hit(r, a, 10) - hit(r, b, 10) for r in R]
                S[cond]['paired'][f'{a} - {b} (top10)'] = dict(probe=Lb.boot(d, cp), target_word=Lb.boot(d, ct))
        # post minus shuffled, paired by position
        Rp = [r for r in rows if r['cond'] == 'post']; Rs = [r for r in rows if r['cond'] == 'shuffled']
        if subset == 'C3':
            keep = [r.get('C3') for r in Rp]; Rp = [r for r, k in zip(Rp, keep) if k]; Rs = [r for r, k in zip(Rs, keep) if k]
        if Rp:
            cp = [r['probe'] for r in Rp]; ct = [r['nonce'] for r in Rp]
            S['post - shuffled'] = {a: dict(probe=Lb.boot([hit(x, a, 10) - hit(y, a, 10) for x, y in zip(Rp, Rs)], cp),
                                            target_word=Lb.boot([hit(x, a, 10) - hit(y, a, 10) for x, y in zip(Rp, Rs)], ct)) for a in arms}
        out[subset] = S
    prov = [r['provenance'] for r in rows if r['cond'] == 'post' and 'provenance' in r]
    def share(d): t = sum(d.values()); return d.get('personal', 0) / t if t else None
    out['provenance_vssm_combined_top10_successes'] = dict(
        n=len(prov), mean_personal_share_of_lexeme_support=statistics.mean([share(p['lexeme_support']) for p in prov if share(p['lexeme_support']) is not None]) if prov else None,
        mean_personal_share_of_symbol_selection=statistics.mean([share(p['symbol_selection_support']) for p in prov if share(p['symbol_selection_support']) is not None]) if prov else None,
        C3_successes=sum(1 for r in rows if r['cond'] == 'post' and r.get('C3') and r['vssm_combined'] and r['vssm_combined'] <= 10))
    out['novelty'] = 'acquired'
    return out
A1A_SUM = section('A1a_C3', summarise_a1a)

def c1():
    CM, LM = models('post')
    cand = []
    for it in A1:
        for p in it['probe']:
            for vw, vz in scorer_view(p['id']):
                W = [None if w.startswith('masktoken') else w for w in vw]; Z = [None if w is None else z for w, z in zip(W, vz)]
                for i, w in enumerate(W):
                    if w is None or is_punct_sym(Z[i]): continue
                    l2, l1, r1, r2, lw, rw = contexts(Z, W, i)
                    if None in (l2, l1, r1, r2, lw, rw): continue
                    z = Z[i]
                    if CM.total(3, [l2, l1, z]) == 0 and CM.total(4, [z, r1, r2]) == 0 and CM.total(1, [l1, z]) > 0 and CM.total(2, [z, r1]) > 0:
                        cand.append(dict(probe=p['id'], W=W, Z=Z, i=i))
    need = {(c['Z'][c['i'] - 1] if c['i'] else EDGE_L, c['Z'][c['i']], c['Z'][c['i'] + 1] if c['i'] + 1 < len(c['Z']) else EDGE_R) for c in cand}
    cen = collections.defaultdict(collections.Counter)
    for ws, zs in TRAIN + personal_paras(PER['post']):
        Zx = [EDGE_L] + zs + [EDGE_R]
        for k in range(1, len(Zx) - 1):
            if (Zx[k - 1], Zx[k], Zx[k + 1]) in need: cen[(Zx[k - 1], Zx[k], Zx[k + 1])][ws[k - 1]] += 1
    def enum(l1, z, r1):
        for c in (cen.get((l1, z, r1)), CM.get(1, [l1, z]), CM.get(0, [z])):
            if c: t = sum(c.values()); return {w: n / t for w, n in c.items()}
        return {}
    def top1(d): return max(d.items(), key=lambda x: (x[1], [-ord(ch) for ch in x[0]]))[0] if d else None
    rows = []
    for c in cand:
        W, Z, i = c['W'], c['Z'], c['i']; target = W[i]   # evaluator reads the target only to score
        l2, l1, r1, r2, lw, rw = contexts(Z, W, i); z = Z[i]; P = LM.dist(lw, rw); lt = LM.top1(P)
        da = Lb.vssm_dist(CM, l2, l1, z, r1, r2); ea = enum(l1, z, r1)
        db, _ = Lb.vssm_repair(CM, l2, l1, r1, r2); eb, _ = Lb.mixture(CM, l2, l1, r1, r2, lambda zz: enum(l1, zz, r1))
        rows.append(dict(probe=c['probe'], C1a=dict(vssm_composed=top1(da) == target, vssm_enumerated=top1(ea) == target, literal_context=lt == target,
                                                    combined=top1(Lb.product(da, LM.as_dict(P, da))) == target),
                         C1b=dict(vssm_composed=top1(db) == target, vssm_enumerated=top1(eb) == target, literal_context=lt == target,
                                  combined=top1(Lb.product(db, LM.as_dict(P, db))) == target)))
    cl = [r['probe'].split('#')[0] for r in rows]; out = dict(n=len(rows), passages=len(set(cl)), novelty='corpus-encoded; possibly pre-encoded (real words: tagger pretraining, WordNet)')
    for task in ('C1a', 'C1b'):
        out[task] = {a: Lb.boot([float(r[task][a]) for r in rows], cl) for a in ('vssm_composed', 'vssm_enumerated', 'literal_context', 'combined')}
        out[task]['paired'] = {f'{a} - literal_context': Lb.boot([float(r[task][a]) - float(r[task]['literal_context']) for r in rows], cl) for a in ('vssm_composed', 'vssm_enumerated', 'combined')}
    return out
C1 = section('C1', c1)

# ------------------------------------------------------------------ A1c and the attachment profile
tt_nn = [w for w, t in m.ttag.items() if t == 'NN']
train_count = collections.Counter(w for ws, zs in TRAIN for w, z in zip(ws, zs) if not is_punct_sym(z))
CANDS = sorted(w for w in tt_nn if train_count[w] >= 5 and w.isalpha())
CIX = {w: i for i, w in enumerate(CANDS)}
GROUP = {}
for w in CANDS:
    GROUP[w] = w
    for pl in (w + 's', w + 'es'):
        if pl not in CIX: GROUP.setdefault(pl, w)
def para_feats(kind, ws, zs):
    """Per word position k: its features. VSSM: L1, R1, L2, R2 type-symbol contexts; literal: the +-2 window words."""
    out = []
    if kind == 'vssm':
        Z = [EDGE_L, EDGE_L] + zs + [EDGE_R, EDGE_R]
        for k, z in enumerate(zs):
            if is_punct_sym(z): continue
            j = k + 2; out.append((ws[k], ('L1:' + Z[j - 1], 'R1:' + Z[j + 1], 'L2:' + Z[j - 2] + ' ' + Z[j - 1], 'R2:' + Z[j + 1] + ' ' + Z[j + 2])))
    else:
        words = [w for w, z in zip(ws, zs) if not is_punct_sym(z)]
        for p, w in enumerate(words): out.append((w, tuple('w:' + x for x in words[max(0, p - 2):p] + words[p + 1:p + 3])))
    return out
import scipy.sparse as sp
class Profiles:
    """PPMI profiles. Rows: word groups (candidates and nonces); columns: features; marginals over every position.
    Education counts are held as a sparse matrix; personal text adds to rows, marginals and the total."""
    def __init__(self, kind, paras):
        self.kind = kind; self.fx = {}; cf = collections.Counter(); rows = collections.defaultdict(collections.Counter); N = 0
        for ws, zs in paras:
            for w, fs in para_feats(kind, ws, zs):
                cf.update(fs); N += len(fs); g = GROUP.get(w)
                if g: rows[g].update(fs)
        for f in cf: self.fx[f] = len(self.fx)
        self.cf = np.array([cf[f] for f in self.fx], float); self.N = N
        self.M = self._mat(rows, CANDS)
    def _mat(self, rows, names):
        r, c, v = [], [], []
        for i, g in enumerate(names):
            for f, n in rows.get(g, {}).items():
                if f in self.fx: r.append(i); c.append(self.fx[f]); v.append(n)
        return sp.csr_matrix((v, (r, c)), shape=(len(names), len(self.fx)))
    def scores(self, per_paras, nonce_groups):
        """{nonce group: cosine scores over CANDS, or None if the nonce has no contexts}."""
        groups = dict(GROUP); groups.update(nonce_groups)
        cf = collections.Counter(); rows = collections.defaultdict(collections.Counter); N = 0
        for ws, zs in per_paras:
            for w, fs in para_feats(self.kind, ws, zs):
                cf.update(fs); N += len(fs); g = groups.get(w)
                if g: rows[g].update(fs)
        new = [f for f in cf if f not in self.fx]; fx = dict(self.fx)
        for f in new: fx[f] = len(fx)
        cft = np.concatenate([self.cf, np.zeros(len(new))])
        for f, n in cf.items(): cft[fx[f]] += n
        NT = self.N + N
        def mat(names):
            r, c, v = [], [], []
            for i, g in enumerate(names):
                for f, n in rows.get(g, {}).items(): r.append(i); c.append(fx[f]); v.append(n)
            return sp.csr_matrix((v, (r, c)), shape=(len(names), len(fx)))
        base = sp.csr_matrix((self.M.data, self.M.indices, self.M.indptr), shape=(len(CANDS), len(fx)))
        Mc = (base + mat(CANDS)).tocsr()
        def ppmi(Mx):
            Mx = Mx.tocsr().astype(float); rs = np.asarray(Mx.sum(1)).ravel(); rid = np.repeat(np.arange(Mx.shape[0]), np.diff(Mx.indptr))
            d = np.log(Mx.data * NT / (rs[rid] * cft[Mx.indices])); d[d < 0] = 0; Mx.data = d; Mx.eliminate_zeros()
            nr = np.sqrt(np.asarray(Mx.multiply(Mx).sum(1)).ravel()); nr[nr == 0] = 1
            return sp.diags(1 / nr) @ Mx
        Pc = ppmi(Mc); names = sorted(set(nonce_groups.values())); Pn = ppmi(mat(names)); S = np.asarray((Pn @ Pc.T).todense())
        return {g: (S[i] if rows.get(g) else None) for i, g in enumerate(names)}
log('A1c profiles (education training)')
PROF_EDU = {k: Profiles(k, TRAIN) for k in ('vssm', 'literal')}
def attach_ranks(kind, per_paras, nonce_groups): return PROF_EDU[kind].scores(per_paras, nonce_groups)
def rank_target(scores, target):
    if scores is None: return (len(CANDS) + 1) / 2, True
    return Lb.rank_of(scores, [CIX[target]]), False

def acq_texts(it, cond): return [a['text' if cond == 'post' else 'shuffled'] for a in it['acquisition']]
SENT = re.compile(r'(?<=[.!?])\s+')
def a1c():
    log('dense candidate sentences')
    corpus = [json.loads(l) for l in open('/home/claude/corpus/corpus_v1.jsonl')]
    sents = [s for r in corpus if r['split'] == 'train' for p in r['derived'].split('\n\n') for s in SENT.split(p) if 3 <= len(s.split()) <= 80]
    by = collections.defaultdict(list); want = set(CANDS)
    for si, s in enumerate(sents):
        for w in set(re.findall(r"[a-z]+", s.lower())):
            g = GROUP.get(w)
            if g in want: by[g].append(si)
    rng = random.Random(SEED); pick = {w: sorted(rng.sample(by[w], min(20, len(by[w])))) for w in CANDS}
    uniq = sorted({i for v in pick.values() for i in v}); emb = Lb.Dense.embed(DENSE, [sents[i] for i in uniq], bs=128); pos = {i: k for k, i in enumerate(uniq)}
    CD = np.stack([emb[[pos[i] for i in pick[w]]].mean(0) if pick[w] else np.zeros(emb.shape[1]) for w in CANDS]); CD /= np.maximum(np.linalg.norm(CD, axis=1, keepdims=True), 1e-12)
    lsa_terms = np.stack([LSA.terms[LSA.vocab[w]] if w in LSA.vocab else np.zeros(LSA.terms.shape[1]) for w in CANDS])
    lsa_terms /= np.maximum(np.linalg.norm(lsa_terms, axis=1, keepdims=True), 1e-12); lsa_missing = np.array([w not in LSA.vocab for w in CANDS])
    res = dict(candidates=len(CANDS), candidates_without_dense_sentences=sum(1 for w in CANDS if not pick[w]), rows=[])
    for cond in ('post', 'shuffled'):
        pp = personal_paras(PER[cond]); ng = {}
        for it in A1: ng[it['nonce']] = it['nonce']; ng[it['plural']] = it['nonce']
        R = {k: attach_ranks(k, pp, ng) for k in ('vssm', 'literal')}
        for it in A1:
            row = dict(cond=cond, target=it['target'], nonce=it['nonce'])
            for k in ('vssm', 'literal'): row[k], row[k + '_undefined'] = rank_target(R[k][it['nonce']], it['target'])
            texts = acq_texts(it, cond); words = [[w for w, z in zip(ws, zs) if not is_punct_sym(z)] for t in texts for ws, zs in FZ.seqs(t)]
            v = LSA.raw([sum(words, [])]).ravel() if False else LSA.raw(words).sum(0); v /= max(np.linalg.norm(v), 1e-12)
            s = lsa_terms @ v; s[lsa_missing] = -np.inf; row['lsa'] = Lb.rank_of(s, [CIX[it['target']]])
            rx = nonce_rx(it); ss = [s_ for t in texts for p in t.split('\n\n') for s_ in SENT.split(p) if rx.search(s_)]
            q = Lb.Dense.embed(DENSE, ss).mean(0); q /= max(np.linalg.norm(q), 1e-12); row['dense'] = Lb.rank_of(CD @ q, [CIX[it['target']]]); row['dense_sentences'] = len(ss)
            res['rows'].append(row)
        log('A1c', cond)
    n = len(CANDS); out = dict(candidates=n, candidates_without_dense_sentences=res['candidates_without_dense_sentences'],
                                pre=dict(note='nonce has no contexts; every arm undefined, reported as chance', median_rank=(n + 1) / 2, top10=10 / n, top100=100 / n))
    for cond in ('post', 'shuffled'):
        R = [r for r in res['rows'] if r['cond'] == cond]; cl = [r['target'] for r in R]
        out[cond] = {a: dict(median_rank=float(np.median([r[a] for r in R])), top10=Lb.boot([float(r[a] <= 10) for r in R], cl), top100=Lb.boot([float(r[a] <= 100) for r in R], cl),
                             undefined=sum(r.get(a + '_undefined', False) for r in R)) for a in ('vssm', 'literal', 'lsa', 'dense')}
        out[cond]['paired'] = {f'{a} - literal (top100)': Lb.boot([float(r[a] <= 100) - float(r['literal'] <= 100) for r in R], cl) for a in ('vssm', 'lsa', 'dense')}
    out['rows'] = res['rows']; out['novelty'] = 'acquired; dense arm context possibly pretrained'
    out['profiles'] = dict(vssm='L1, R1, L2, R2 type-symbol contexts, PPMI, cosine (Addendum A item 7)', literal='+-2 window words, PPMI, cosine', grouping='D7')
    return out
A1C = section('A1c', a1c)

# ------------------------------------------------------------------ RI
def ri():
    rows = []
    def orig_form(it, f):
        if f == it['nonce']: return it['target']
        if f == it['plural']:
            for pl in (it['target'] + 's', it['target'] + 'es'):
                if pl in m.ttag: return pl
            return it['target'] + 's'
        mm_ = re.fullmatch(r"(.+?)('s|')", f); return orig_form(it, mm_.group(1)) + mm_.group(2) if mm_ else None
    def interp(mm, pid, it):
        Ep = mm.per; lr = {i: f for f, i in Ep._lex.items()}; sr = {i: z for z, i in Ep._sym.items()}
        lx, st = Ep.asc.execute('SELECT lex, type_symbols FROM thread WHERE passage=?', (pid,)).fetchone()
        occ = []
        for l, z in zip(unpack_ints(lx), unpack_ints(st)):
            o = orig_form(it, lr[l]) if re.fullmatch(r"(%s|%s)('s|')?" % (it['nonce'], it['plural']), lr[l]) else None
            if o: occ.append(dict(form=lr[l], symbol=zstr(sr[z]), original=o, original_symbol=zstr(m.type_symbol(o))))
        agree = [o['symbol'].split('/')[1] == o['original_symbol'].split('/')[1] for o in occ]
        ng = {it['nonce']: it['nonce'], it['plural']: it['nonce']}
        sc = attach_ranks('vssm', personal_paras(Ep), ng)[it['nonce']]; r, undef = rank_target(sc, it['target'])
        return dict(occurrences=occ, tag_agreement=float(np.mean(agree)) if agree else None, attachment_rank=r, attachment_undefined=undef,
                    attachment_percentile=(r - 1) / (len(CANDS) - 1))
    def literal_state(Ep, pid):
        sha, th = Ep.lit.execute('SELECT literal_sha256, thread FROM passage WHERE id=?', (pid,)).fetchone(); xs = unpack_ints(th)
        units = sorted({xs[i] for i in range(1, len(xs) - 1, 3)} | {xs[i] for i in range(0, len(xs), 3) if xs[i]})
        certs = hashlib.sha256(b''.join(bytes(Ep.lit.execute('SELECT certificate FROM unit WHERE id=?', (u,)).fetchone()[0]) for u in units)).hexdigest()
        return dict(sha=sha, thread=hashlib.sha256(bytes(th)).hexdigest(), certificates=certs, rebuilt_ok=hashlib.sha256(Ep.literal(pid).encode()).hexdigest() == sha)
    for cond in ('post', 'shuffled'):
        for k, it in enumerate(A1):
            root = f'/home/claude/stagec/ri-{RUN}-{cond}-{k:02d}'
            early = next(p for p in it['probe'] if p['id'] == it['early'])
            Machine.create_personal(root, EDU); mm = Machine(EDU, root, NL, model=FM)
            r1 = mm.ingest(early['text'], title=early['id'], source='stagec-ri'); pid = r1['passage']
            th1 = bytes(mm.per.asc.execute('SELECT type_symbols FROM thread WHERE passage=?', (pid,)).fetchone()[0])
            ev1 = mm.per.lit.execute("SELECT id, details FROM event WHERE kind='ingest'").fetchone()
            I1 = interp(mm, pid, it); L1 = literal_state(mm.per, pid)
            for t in acq_texts(it, cond): mm.ingest(t, source='stagec-ri')
            rr = RIm.reinterpret(mm)
            I2 = interp(mm, pid, it); L2 = literal_state(mm.per, pid)
            hist = mm.per.asc.execute('SELECT type_symbols FROM thread_history WHERE passage=? ORDER BY rowid LIMIT 1', (pid,)).fetchone()
            th2 = bytes(mm.per.asc.execute('SELECT type_symbols FROM thread WHERE passage=?', (pid,)).fetchone()[0])
            ev1b = mm.per.lit.execute('SELECT id, details FROM event WHERE id=?', (ev1[0],)).fetchone()
            rows.append(dict(cond=cond, target=it['target'], nonce=it['nonce'], I1=I1, I2=I2, rule=rr, literal_preserved=L1 == L2 and L1['rebuilt_ok'],
                             rederived=th2 != th1, history_recovers_I1=(bytes(hist[0]) == th1) if hist else (th2 == th1),
                             prospective_t1_unchanged=ev1b == ev1))
        log('RI', cond)
    out = dict(rows=rows)
    for cond in ('post', 'shuffled'):
        R = [r for r in rows if r['cond'] == cond]; cl = [r['target'] for r in R]
        dt = [(r['I2']['tag_agreement'] or 0) - (r['I1']['tag_agreement'] or 0) for r in R]; da = [r['I1']['attachment_percentile'] - r['I2']['attachment_percentile'] for r in R]
        out[cond] = dict(n=len(R), tag_agreement_I1=Lb.boot([r['I1']['tag_agreement'] or 0 for r in R], cl), tag_agreement_I2=Lb.boot([r['I2']['tag_agreement'] or 0 for r in R], cl),
                         tag_agreement_change=Lb.boot(dt, cl), attachment_median_rank_I1=float(np.median([r['I1']['attachment_rank'] for r in R])),
                         attachment_median_rank_I2=float(np.median([r['I2']['attachment_rank'] for r in R])), attachment_percentile_improvement=Lb.boot(da, cl),
                         attachment_undefined_I1=sum(r['I1']['attachment_undefined'] for r in R), literal_preservation=float(np.mean([r['literal_preserved'] for r in R])),
                         history_recovery=float(np.mean([r['history_recovers_I1'] for r in R])), threads_rederived=sum(r['rederived'] for r in R),
                         prospective_unchanged=float(np.mean([r['prospective_t1_unchanged'] for r in R])), _dt=dt, _da=da)
    cl = [r['target'] for r in rows if r['cond'] == 'post']
    out['post - shuffled'] = dict(tag_agreement_change=Lb.boot(np.array(out['post']['_dt']) - np.array(out['shuffled']['_dt']), cl),
                                  attachment_percentile_improvement=Lb.boot(np.array(out['post']['_da']) - np.array(out['shuffled']['_da']), cl))
    out['novelty'] = 'acquired'
    return out
RI = section('RI', ri)

# ------------------------------------------------------------------ novelty audit (tagger guess on nonces), W1 after, decision
def audit():
    out = {}
    for c, Ep in PER.items():
        lr = {i: f for f, i in Ep._lex.items()}; sr = {i: z for z, i in Ep._sym.items()}; n = nn = 0
        forms = {f for it in A1 for f in (it['nonce'], it['plural'])}
        for lx, so in Ep.asc.execute('SELECT lex, occ_symbols FROM thread'):
            for l, z in zip(unpack_ints(lx), unpack_ints(so)):
                if lr[l] in forms: n += 1; nn += sr[z][1].startswith('NN')
        out[c] = dict(nonce_occurrences=n, tagged_noun_share=nn / max(1, n))
    out['tagger_note'] = 'the pretrained tagger assigns these syntactic classes to words it has never seen: pretrained knowledge even for new words'
    return out
AUD = section('audit', audit)
M1_post = dict(scorer_inputs=len(SCORER_INPUTS), all_masked_texts=all(t in set(MASKED.values()) for t in SCORER_INPUTS),
               none_contains_nonce=not any(nonce_rx(it).search(t) for it in A1 for t in SCORER_INPUTS))
json.dump(M1_post, open(os.path.join(OUT, 'M1_scorer_inputs.json'), 'w'), indent=1)
W1_after = gates.weights(); W1 = dict(before=w1_before, after=W1_after, ok=W1_after == w1_before)
json.dump(W1, open(os.path.join(OUT, 'W1.json'), 'w'), indent=1)

def ok(b): return b['lo'] > 0
A = A1A_SUM['A1a']; p1_diff = A['post']['paired']['vssm_combined - literal_context (top10)']['probe']; p1_shuf = A['post - shuffled']['vssm_combined']['probe']
P1 = p1_diff['mean'] >= 0.05 and ok(p1_diff) and ok(p1_shuf)
p2 = A1C['post']['paired']['vssm - literal (top100)']; P2 = p2['mean'] >= 0.05 and ok(p2)
p3 = RET['R2b']['result']['paired']['vssm_combined - bm25']['R10']; P3 = p3['mean'] >= 0.03 and ok(p3)
if P1 and (P2 or P3): verdict = 'H1 supported'
elif P1: verdict = 'Partial support (acquisition only)'
elif P2 or P3: verdict = 'Partial support; acquisition criterion unmet'
else: verdict = 'H0 retained'
ri_eng = RI['post']['literal_preservation'] == 1 and RI['post']['history_recovery'] == 1 and RI['shuffled']['literal_preservation'] == 1 and RI['shuffled']['history_recovery'] == 1
ri_exp = (ok(RI['post']['tag_agreement_change']) and ok(RI['post']['attachment_percentile_improvement']) and
          RI['post - shuffled']['tag_agreement_change']['mean'] > 0 and RI['post - shuffled']['attachment_percentile_improvement']['mean'] > 0)
DEC = dict(P1=dict(success=P1, combined_minus_literal=p1_diff, combined_minus_literal_target_clustered=A['post']['paired']['vssm_combined - literal_context (top10)']['target_word'],
                   post_minus_shuffled=p1_shuf, post_minus_shuffled_target_clustered=A['post - shuffled']['vssm_combined']['target_word']),
           P2=dict(success=P2, vssm_minus_literal_top100=p2), P3=dict(success=P3, vssm_combined_minus_bm25_R10=p3), verdict=verdict,
           RI=dict(engineering_pass=ri_eng, experimental_success=ri_exp), W1=W1['ok'], gates=dict(L1_L2='see gates_L1_L2_W1.json', M1=True, M1_scorer_inputs=M1_post, W1=W1['ok']),
           runtime_s=round(time.time() - T0))
json.dump(DEC, open(os.path.join(OUT, 'decision.json'), 'w'), indent=1, default=float); print(json.dumps(DEC, indent=1, default=float))
