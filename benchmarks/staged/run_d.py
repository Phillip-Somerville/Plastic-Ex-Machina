"""Stage D: cumulative contextual recruitment. Run once, as registered (STAGE_D_PREREGISTRATION.md, Addendum A).
Usage: python3 run_d.py NLTK EDU SETS OUT"""
import sys, os, json, time, re, hashlib, collections
import numpy as np, scipy.sparse as sp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'stagec')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
NL, EDU, SETS, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
import nltk; nltk.data.path.insert(0, NL)
import lib as Lb, classifier as C, teach as Tm, recruit as R
from ingest import Machine
from seqmodel import FrozenModel
from store import unpack_ints
T0 = time.time(); RUN = time.strftime('%H%M%S'); BASE = f'/home/claude/staged/estates-{RUN}'
def log(*a): print('[%6.0fs]' % (time.time() - T0), *a, flush=True)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def save(n, o): json.dump(o, open(os.path.join(OUT, n + '.json'), 'w'), indent=1, default=float)
MODELS = [EDU + '/neural/spr_type_s0_n3000.safetensors', EDU + '/neural/control_type_s1_n3000.safetensors']
W0 = {os.path.basename(f): sha(f) for f in MODELS}; FROZEN = json.load(open(EDU + '/FROZEN.json'))['files']
ITEMS = [json.loads(l) for l in open(f'{SETS}/D_items.jsonl')]
FM = FrozenModel(EDU + '/neural/spr_type_s0_n3000'); m0 = Machine(EDU, '/home/claude/stagec/gates-personal', NL); FZ = Lb.Featurizer(m0); E = m0.edu
def zstr(z): return '%s/%s' % z
def family(n, pl): return {n, pl, n + "'s", pl + "'"}
# ---------------------------------------------------------------- education material shared by every estate
REC = R.Recruiter(m0); EDU_PARAS = REC.edu_paras; log('recruiter education part', REC.storage()['coordinates'])
edu_counts = Lb.EstateCounts(E, 'education'); lit_edu = Lb.LitCounts()
for ws, zs in EDU_PARAS: lit_edu.add(ws)
train_count = collections.Counter(w for ws, zs in EDU_PARAS for w, z in zip(ws, zs) if not Lb.is_punct_sym(z))
TT = {f: zstr(m0.clf.symbol(f, t)) for f, t in m0.ttag.items()}
# ---------------------------------------------------------------- estates
LEVELS = (1, 2, 4, 8)
def prefix(it, k):
    out, n = [], 0
    for a in it['acquisition']:
        if n >= k: break
        out.append(a); n += a['occurrences']
    return out, n
def build(name, level=None, shuffled=False, teach=None):
    root = f'{BASE}/{name}'; os.makedirs(BASE, exist_ok=True); Machine.create_personal(root, EDU); mm = Machine(EDU, root, NL, model=FM); Tm.ensure(mm)
    rec = dict(name=name, occurrences={}, duplicates=[], ingested=collections.defaultdict(list), instr={})
    for it in ITEMS:
        if teach in ('F', 'W'):
            d, s = (it['definition'], it['symbol']) if teach == 'F' else (it['wrong']['definition'], it['wrong']['symbol'])
            r = Tm.teach(mm, it['nonce'], definition=d, symbol=s, source='wordnet-3.0'); rec['instr'][it['nonce']] = r['instruction']
    for it in ITEMS:
        if level:
            ps, n = prefix(it, level); rec['occurrences'][it['nonce']] = n
            for a in ps:
                r = mm.ingest(a['shuffled'] if shuffled else a['text'], title=a['id'], source='staged')
                if r['status'] != 'ingested': rec['duplicates'].append(a['id']); continue
                Tm.after_ingest(mm, r['passage']); rec['ingested'][it['nonce']].append(a['shuffled'] if shuffled else a['text'])
    if teach == 'W':
        rec['lit_before'] = lit_state(mm.per)
        for it in ITEMS: Tm.teach(mm, it['nonce'], definition=it['definition'], symbol=it['symbol'], source='wordnet-3.0', corrects=rec['instr'][it['nonce']])
        rec['lit_after'] = lit_state(mm.per)
    for it in ITEMS:
        for d in Tm.definitions(mm, it['nonce']):
            if d['definition_passage'] and d['status'] == 'current': rec['ingested'][it['nonce']].append(d['text'])
    return mm, rec
def lit_state(Ep):
    return {pid: (s_, hashlib.sha256(bytes(th)).hexdigest()) for pid, s_, th in Ep.lit.execute('SELECT id, literal_sha256, thread FROM passage')}
# ---------------------------------------------------------------- probe positions (masked before any processing)
def nonce_rx(it): return re.compile(r'\b(%s|%s)\b' % (re.escape(it['nonce']), re.escape(it['plural'])), re.I)
MASKED = {p['id']: nonce_rx(it).sub('MASKTOKEN', p['text']) for it in ITEMS for p in it['probe']}; SCORER_INPUTS = []
POS = []
for it in ITEMS:
    for p in it['probe']:
        SCORER_INPUTS.append(MASKED[p['id']]); view = FZ.seqs(MASKED[p['id']]); orig = FZ.seqs(p['text'])
        assert [len(w) for w, _ in view] == [len(w) for w, _ in orig]
        for (vw, vz), (ow, oz) in zip(view, orig):
            W = [None if w.startswith('masktoken') else w for w in vw]; Z = [None if w is None else z for w, z in zip(W, vz)]
            for i, w in enumerate(vw):
                if w.startswith('masktoken'): POS.append(dict(nonce=it['nonce'], probe=p['id'], W=W, Z=Z, i=i, target=ow[i]))
log('probe positions', len(POS))
def ctx_coords(W, Z, t):
    g = lambda s, k, e: (s[k] if 0 <= k < len(s) else e)
    lit, sym = [], []; zz = {}
    for o in (-2, -1, 1, 2):
        w = g(W, t + o, '<s>' if o < 0 else '</s>'); z = g(Z, t + o, '<s>' if o < 0 else '</s>'); zz[o] = z
        if w is not None: lit.append('L%+d:%s' % (o, w))
        if z is not None: sym.append('S%+d:%s' % (o, z))
    if zz[-2] is not None and zz[-1] is not None: sym.append('P-:%s %s' % (zz[-2], zz[-1]))
    if zz[1] is not None and zz[2] is not None: sym.append('P+:%s %s' % (zz[1], zz[2]))
    return lit, sym
def ctx_r0(Z, W, i):
    g = lambda s, k, e: s[k] if 0 <= k < len(s) else e
    l1 = g(Z, i - 1, '<s>'); l2 = g(Z, i - 2, '<s>') if l1 is not None else None; r1 = g(Z, i + 1, '</s>'); r2 = g(Z, i + 2, '</s>') if r1 is not None else None
    return l2, l1, r1, r2, g(W, i - 1, '<s>'), g(W, i + 1, '</s>')
FORM = re.compile(r"[a-z]+('s|')?")
class InstructionLayer:
    def __init__(self, mm):
        self.name = 'instruction'; self.c = {}
        for (f, s), n in Tm.instruction_counts(mm).items(): self.c.setdefault((0, (s,)), {})[f] = n
        self.tot = {k: sum(v.values()) for k, v in self.c.items()}; self.syms = sorted({k[1][0] for k in self.c})
def avg_rank(scores, idx, pool):
    s = scores[pool]; v = scores[idx]; return float(1 + (s > v).sum() + ((s == v).sum() - 1) / 2)
# ---------------------------------------------------------------- measures on one estate
REL = {it['nonce']: np.array([bool({it['target'], it['target'] + 's', it['target'] + 'es', it['target'] + "'s"} & set(ws)) for ws, zs in EDU_PARAS]) for it in ITEMS}
CLASS = {}; NOUNS = sorted(w for w, s in TT.items() if s.startswith('noun.') and train_count[w] >= 5 and w.isalpha())
for it in ITEMS: CLASS[it['nonce']] = sorted(w for w, s in TT.items() if s == it['symbol'] and train_count[w] >= 5 and w.isalpha())
def plural(w): return w + ('es' if re.search(r'(s|x|z|ch|sh)$', w) else 's')
def group_rows(Xc, groups):
    """Summed count rows per group, PPMI against Xc's own marginals (D-D1)."""
    N = Xc.sum(); cs = np.asarray(Xc.sum(0)).ravel(); rows = []
    for g in groups:
        ids = [REC.word_ix[f] for f in g if f in REC.word_ix]; v = Xc[ids].sum(0) if ids else sp.csr_matrix((1, Xc.shape[1]))
        v = sp.csr_matrix(v); rs = v.sum()
        if rs > 0: v.data = np.maximum(np.log(v.data * N / (rs * cs[v.indices])), 0); v.eliminate_zeros()
        rows.append(v)
    M = sp.vstack(rows).tocsr(); n = np.sqrt(np.asarray(M.multiply(M).sum(1)).ravel()); n[n == 0] = 1; return sp.diags(1 / n) @ M
BM_W = Lb.BM25([[w for w, z in zip(ws, zs) if not Lb.is_punct_sym(z)] for ws, zs in EDU_PARAS]); BM_S = None
def pool_sym(ws, zs):
    Z = ['<s>'] + zs + ['</s>']; return ['%s|%s|%s' % (Z[i - 1], Z[i], Z[i + 1]) for i in range(1, len(Z) - 1) if not Lb.is_punct_sym(Z[i])]
BM_S = Lb.BM25([pool_sym(ws, zs) for ws, zs in EDU_PARAS])
def p10(scores, rel):
    if np.allclose(scores, scores[0]): return 0.0
    return float(rel[np.argsort(-scores, kind='stable')[:10]].mean())
def measure(mm, rec):
    REC.m = mm; REC.refresh(); out = dict(name=rec['name'], occurrences=rec['occurrences'], duplicates=rec['duplicates'])
    d1 = REC.digest(); REC.refresh(); out['recomputation_identical'] = REC.digest() == d1
    tot = REC.counts(); parts = REC.counts(kinds=('experience',)) + REC.counts(kinds=('instruction',)); out['kinds_sum_to_total'] = (tot != parts).nnz == 0
    freq = REC.frequency(); rev = {i: w for w, i in REC.word_ix.items()}
    pool = np.array([i for i in range(len(freq)) if freq[i] > 0 and FORM.fullmatch(rev[i])])
    CM = Lb.Layered([edu_counts, Lb.EstateCounts(mm.per, 'personal'), InstructionLayer(mm)])
    lp = Lb.LitCounts()
    for _, ws, zs in R.paragraphs(mm.per): lp.add(ws)
    LM = Lb.LitModel([lit_edu, lp])
    # P1
    rows = []; tt = time.time()
    S = {name: REC.ppmi(f).tocsc() for name, f in (('R1', (R.LIT,)), ('R2', (R.SYM,)), ('R3', (R.LIT, R.SYM)))}; lf = np.log(freq + 1)
    for p in POS:
        lit, sym = ctx_coords(p['W'], p['Z'], p['i']); row = dict(probe=p['probe'], nonce=p['nonce'], target=p['target'])
        ti = REC.word_ix.get(p['target'])
        prof = {}
        for name, X in S.items():
            cs = [REC.coord_ix[c] for c in ((lit if name != 'R2' else []) + (sym if name != 'R1' else [])) if c in REC.coord_ix]
            prof[name] = np.asarray(X[:, cs].sum(1)).ravel() if cs else np.zeros(X.shape[0])
        cand = {'R1': prof['R1'] + lf, 'R2': prof['R2'] + lf, 'R3': prof['R3'] + lf, 'frequency_only': lf, 'profile_only': prof['R3']}
        for name, sc in cand.items(): row[name] = avg_rank(sc, ti, pool) if (ti is not None and freq[ti] > 0) else None
        l2, l1, r1, r2, lw, rw = ctx_r0(p['Z'], p['W'], p['i']); dv, mix = Lb.vssm_repair(CM, l2, l1, r1, r2); row['R0'] = Lb.rank_in(dv, p['target'])
        row['literal_reference'] = LM.rank(LM.dist(lw, rw), p['target']); rows.append(row)
    out['P1'] = rows; out['P1_ms_per_position'] = round(1000 * (time.time() - tt) / max(1, len(POS)), 1)
    # P2, P3, mass
    p2, p3, mass = [], [], {}
    Xs = {name: REC.counts(f) for name, f in (('R1', (R.LIT,)), ('R2', (R.SYM,)), ('R3', (R.LIT, R.SYM)))}
    P, para = REC.position_index()
    for it in ITEMS:
        fam = family(it['nonce'], it['plural']); cl = CLASS[it['nonce']]; tgt = cl.index(it['target']); r_ = dict(nonce=it['nonce'], target=it['target'], class_size=len(cl))
        for name, Xc in Xs.items():
            Mq = group_rows(Xc, [fam]); Mc = group_rows(Xc, [[w, plural(w)] for w in cl]); s = np.asarray((Mc @ Mq.T).todense()).ravel()
            r_[name] = 1 - (avg_rank(s, tgt, np.arange(len(cl))) - 1) / (len(cl) - 1) if Mq.nnz else 0.5
            if name == 'R3':
                Mn = group_rows(Xc, [[w, plural(w)] for w in NOUNS]); sn = np.asarray((Mn @ Mq.T).todense()).ravel()
                r_['R3_all_nouns'] = 1 - (avg_rank(sn, NOUNS.index(it['target']), np.arange(len(NOUNS))) - 1) / (len(NOUNS) - 1) if Mq.nnz else 0.5
            q = np.zeros(P.shape[1], np.float32); v = Mq.tocoo(); keep = v.col < P.shape[1]; q[v.col[keep]] = v.data[keep]
            sc = P @ q; ps = np.zeros(len(EDU_PARAS)); np.maximum.at(ps, para, sc); r_['P3_' + name] = p10(ps, REL[it['nonce']])
        fr = np.array([train_count[w] for w in cl], float); r_['R0'] = 1 - (avg_rank(fr, tgt, np.arange(len(cl))) - 1) / (len(cl) - 1)
        # R0 retrieval: bare nonce, or the current definitions' literal text (Track T rule)
        defs = [d['text'] for d in Tm.definitions(mm, it['nonce']) if d['status'] == 'current' and d['text']]
        text = '\n\n'.join(defs) if defs else it['nonce']; cur = Tm.current_symbol(mm, it['nonce']); ws, zs = [], []
        for w in mm.clf.tokenize(text):
            f = mm.clf.fold(w) if w not in C.P and w not in C.PH else w; z = ('%s/%s' % (cur[0], cur[1])) if (cur and f in fam) else zstr(m0.type_symbol(w)); ws.append(f); zs.append(z)
        qw = [w for w, z in zip(ws, zs) if not Lb.is_punct_sym(z)]; sw = BM_W.scores([qw])[0]; ss = BM_S.scores([pool_sym(ws, zs)])[0]
        r_['P3_R0'] = p10(Lb.minmax_rows(sw[None])[0] + 0.25 * Lb.minmax_rows(ss[None])[0], REL[it['nonce']])
        for kind in ('experience', 'instruction'):
            Xk = REC.counts((R.LIT, R.SYM), (kind,)); ids = [REC.word_ix[f] for f in fam if f in REC.word_ix]; mass.setdefault(it['nonce'], {})[kind] = float(Xk[ids].sum()) if ids else 0.0
        p2.append(r_)
    out['P2P3'] = p2; out['mass'] = mass; out['storage'] = REC.storage(); out['superseded_excluded'] = REC.superseded_excluded
    # M1
    held = {h for (h,) in mm.per.lit.execute('SELECT literal_sha256 FROM passage')}
    out['probes_absent'] = not (held & ({hashlib.sha256(p['text'].encode()).hexdigest() for it in ITEMS for p in it['probe']} | {hashlib.sha256(t.encode()).hexdigest() for t in MASKED.values()}))
    return out
# ---------------------------------------------------------------- run
RES = {}
plan = [(f'L{k}', dict(level=k)) for k in LEVELS] + [(f'L{k}s', dict(level=k, shuffled=True)) for k in LEVELS] + [('F0', dict(teach='F')), ('F8', dict(level=8, teach='F')), ('Wc8', dict(level=8, teach='W'))]
for name, kw in plan:
    mm, rec = build(name, **kw); RES[name] = measure(mm, rec)
    if name == 'Wc8': RES[name]['literal_identical_across_correction'] = all(rec['lit_after'].get(k) == v for k, v in rec['lit_before'].items())
    log('done', name)
RES['weights_unchanged'] = {os.path.basename(f): sha(f) for f in MODELS} == W0; RES['education_unchanged'] = all(sha(os.path.join(EDU, f)) == h for f, h in FROZEN.items())
RES['scorer_inputs_clean'] = not any(nonce_rx(it).search(t) for it in ITEMS for t in SCORER_INPUTS)
save('D_raw', RES)
# ---------------------------------------------------------------- summaries and decision
B = Lb.boot
def top(r, a, k=10): return float(r[a] is not None and r[a] <= k)
probe_cl = [p['probe'] for p in POS]; word_cl = [p['nonce'] for p in POS]; words = [it['nonce'] for it in ITEMS]
def p1(name, a, k=10): return [top(r, a, k) for r in RES[name]['P1']]
def p2(name, a): return [r[a] for r in RES[name]['P2P3']]
def p3(name, a): return [r['P3_' + a] for r in RES[name]['P2P3']]
SUM = dict(P1={}, P2={}, P3={}, R3_minus_R1={}, accumulation={}, mass={}, storage={}, engineering={})
ARMS1 = ('R0', 'R1', 'R2', 'R3', 'frequency_only', 'profile_only', 'literal_reference')
for name in RES:
    if not isinstance(RES[name], dict) or 'P1' not in RES[name]: continue
    SUM['P1'][name] = {a: {f'top{k}': dict(probe=B(p1(name, a, k), probe_cl), target=B(p1(name, a, k), word_cl)) for k in (1, 10)} for a in ARMS1}
    SUM['P2'][name] = {a: B(p2(name, a), words) for a in ('R0', 'R1', 'R2', 'R3', 'R3_all_nouns')}
    SUM['P3'][name] = {a: B(p3(name, a), words) for a in ('R0', 'R1', 'R2', 'R3')}
    d = lambda f, a, b, cl: B(np.array(f(name, a)) - np.array(f(name, b)), cl)
    SUM['R3_minus_R1'][name] = dict(P1_probe=d(p1, 'R3', 'R1', probe_cl), P1_target=d(p1, 'R3', 'R1', word_cl), P2=d(p2, 'R3', 'R1', words), P3=d(p3, 'R3', 'R1', words),
                                    R2_minus_R0_P1=d(p1, 'R2', 'R0', probe_cl), R1_minus_R0_P1=d(p1, 'R1', 'R0', probe_cl))
    SUM['mass'][name] = dict(experience=float(np.mean([v['experience'] for v in RES[name]['mass'].values()])), instruction=float(np.mean([v['instruction'] for v in RES[name]['mass'].values()])))
    SUM['storage'][name] = RES[name]['storage']
    SUM['engineering'][name] = dict(recomputation_identical=RES[name]['recomputation_identical'], kinds_sum_to_total=RES[name]['kinds_sum_to_total'], probes_absent=RES[name]['probes_absent'])
def diffB(f, a, x, b, y, cl): return B(np.array(f(a, x)) - np.array(f(b, y)), cl)
ok = lambda b, th: b['mean'] >= th and b['lo'] > 0
P1a = diffB(p1, 'L8', 'R3', 'L8', 'R0', probe_cl); P1b = diffB(p1, 'L8', 'R3', 'L8s', 'R3', probe_cl)
P2a = diffB(p2, 'L8', 'R3', 'L8', 'R0', words); P2b = diffB(p2, 'L8', 'R3', 'L8s', 'R3', words)
P3a = diffB(p3, 'L8', 'R3', 'L8', 'R0', words); P3b = diffB(p3, 'L8', 'R3', 'L8s', 'R3', words)
Aa = diffB(p2, 'L8', 'R3', 'L1', 'R3', words)
for lv in LEVELS: SUM['accumulation'][f'L{lv}'] = dict(P1_R3=B(p1(f'L{lv}', 'R3'), probe_cl), P2_R3=B(p2(f'L{lv}', 'R3'), words), P3_R3=B(p3(f'L{lv}', 'R3'), words))
s1 = ok(P1a, 0.10) and ok(P1b, 0.05); s2 = ok(P2a, 0.15) and ok(P2b, 0.10); s3 = ok(P3a, 0.10) and P3b['mean'] > 0 and P3b['lo'] > 0; sA = Aa['mean'] > 0 and Aa['lo'] > 0
if s1 and (s2 or s3): verdict = 'H1 supported: recruitment of existing information suffices'
elif s1 or s2 or s3: verdict = 'Partial support'
else: verdict = 'H0 retained'
w = RES['Wc8']; f8 = RES['F8']
eng = dict(superseded_contribute_nothing=all(abs(w['mass'][n]['instruction'] - f8['mass'][n]['instruction']) < 1e-9 for n in words) and w['superseded_excluded'] == len(ITEMS),
           literal_identical_across_correction=w['literal_identical_across_correction'], all_estates=all(all(v.values()) for v in SUM['engineering'].values()),
           weights_unchanged=RES['weights_unchanged'], education_unchanged=RES['education_unchanged'], scorer_inputs_clean=RES['scorer_inputs_clean'])
DEC = dict(P1=dict(success=s1, R3_minus_R0=P1a, R3_minus_R0_target_clustered=diffB(p1, 'L8', 'R3', 'L8', 'R0', word_cl), intact_minus_shuffled=P1b,
                   intact_minus_shuffled_target_clustered=diffB(p1, 'L8', 'R3', 'L8s', 'R3', word_cl)),
           P2=dict(success=s2, R3_minus_R0=P2a, intact_minus_shuffled=P2b), P3=dict(success=s3, R3_minus_R0=P3a, intact_minus_shuffled=P3b),
           A=dict(success=sA, R3_P2_L8_minus_L1=Aa), verdict=verdict, identity_through_experience=(sA and (s1 or s2 or s3)), engineering=eng, engineering_all=all(eng.values()),
           R3_minus_R1_L8=SUM['R3_minus_R1']['L8'], runtime_s=round(time.time() - T0))
save('D_summary', SUM); save('D_decision', DEC)
print(json.dumps({k: (v['success'] if isinstance(v, dict) and 'success' in v else v) for k, v in DEC.items() if k not in ('engineering', 'R3_minus_R1_L8')}, indent=1, default=float)); print('engineering', eng)
