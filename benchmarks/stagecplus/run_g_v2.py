"""Stage C+ Track G, Phase 1, corrected run (v2). The first run (run_g.py, results/G) stopped at gate G1.
Two defects are corrected, nothing else: (1) withholding now covers the target's word family (the lexeme, its
regular plurals and possessives, -ies for -y), at test and in the dense arm's training windows; (2) K2 pooling is
restricted to each arm's own candidate set (classes outside it are excluded, not scored). Registration, thresholds,
sets and dev grids are unchanged.
Stage C+ Track G, Phase 1: endogenous classification of withheld familiar words. Run once, as registered
(docs/STAGE_CPLUS_PREREGISTRATION.md and Addendum A).
Usage: python3 run_g.py NLTK EDU SETS OUT
Implementation decisions fixed before scoring (recorded in the output):
 G-D1 K2 accumulation prior P(z): training type-symbol frequency over each arm's own candidate set, add-one.
 G-D2 the semantic and syntactic accuracies are those of the top-1 symbol's components.
 G-D3 the majority-class rate in U is the share of the most frequent semantic class among the K2 noun and verb types.
 G-D4 a gold symbol outside an arm's candidate set scores as wrong, with log-loss at -log(1e-12).
 G-D6 B2 offset-word features are hashed into 2^17 buckets (CRC32); Adam, learning rate 0.05, 3 epochs, batch 2048.
 G-D7 C2 softmax regression: Adam, learning rate 0.01, 8 epochs, batch 1024.
 G-D8 A1 computes the shared left context once and the candidate-dependent suffix in a batch (identical to the full
      forward within 2e-6, float rounding); results are checkpointed so that an interrupted run is resumed, not repeated.
 G-D5 the tagger (C1) reports syntactic accuracy only; at K2 it takes the majority tag over the k occurrences.
"""
import sys, os, json, time, random, hashlib, collections, re, math, zlib
import numpy as np, torch, torch.nn.functional as Fn
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'stagec')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
NL, EDU, SETS, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
import nltk; nltk.data.path.insert(0, NL)
import lib as Lb, classifier as C
from ingest import Machine
from seqmodel import FrozenModel
from store import unpack_ints
torch.set_grad_enabled(False); torch.manual_seed(0)
T0 = time.time(); SEED = 20261229
def log(*a): print('[%6.0fs]' % (time.time() - T0), *a, flush=True)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return [json.loads(l) for l in open(p)]
def save(name, obj): json.dump(obj, open(os.path.join(OUT, name + '.json'), 'w'), indent=1, default=float)
MODELS = [EDU + '/neural/spr_type_s0_n3000.safetensors', EDU + '/neural/control_type_s1_n3000.safetensors', '/home/claude/stagec/minilm/model.safetensors']
SEALED = '/home/claude/stagecplus/fresh_phase2_sealed.jsonl'; SEALED_SHA = '2d6b46664321b5cbff725ae2d145fe9345c0f9a353942ebdda445ac62a306a81'
FROZEN = json.load(open(EDU + '/FROZEN.json'))['files']
gates = dict(G2_before={os.path.basename(f): sha(f) for f in MODELS}, G4_before={f: sha(os.path.join(EDU, f)) == h for f, h in FROZEN.items()})

m = Machine(EDU, '/home/claude/stagec/gates-personal', NL); FM = FrozenModel(EDU + '/neural/spr_type_s0_n3000'); E = m.edu
def zstr(z): return '%s/%s' % z
def open_class(s): return s.split('/')[0].split('.')[0] in ('noun', 'verb', 'adj', 'adv') or s.startswith('name.')
def nounverb(s): return s.split('/')[0].split('.')[0] in ('noun', 'verb')
# ---------------------------------------------------------------- education training (counts only from training)
lexrev = {i: f for f, i in E._lex.items()}; symrev = {i: zstr(z) for z, i in E._sym.items()}; TRAIN = []
for (pid,) in E.lit.execute("SELECT id FROM passage WHERE split='train'"):
    lx, st = E.asc.execute('SELECT lex, type_symbols FROM thread WHERE passage=?', (pid,)).fetchone(); w_, z_ = [], []
    for l, z in zip(unpack_ints(lx), unpack_ints(st)):
        if lexrev[l] == '</p>':
            if w_: TRAIN.append((w_, z_))
            w_, z_ = [], []
        else: w_.append(lexrev[l]); z_.append(symrev[z])
    if w_: TRAIN.append((w_, z_))
prior_counts = collections.Counter(z for ws, zs in TRAIN for z in zs if not Lb.is_punct_sym(z))
log('training paragraphs', len(TRAIN))
# ---------------------------------------------------------------- sets: tokens, symbols, withheld positions
def load(tag):
    P = {r['id']: r for r in jl(f'{SETS}/paragraphs_{tag}.jsonl')}
    for p in P.values():
        p['fold'] = [m.clf.fold(w) if w not in C.P and w not in C.PH else w for w in p['tokens']]; p['sym'] = [zstr(m.type_symbol(w)) for w in p['tokens']]
    return P, jl(f'{SETS}/K1_{tag}.jsonl'), jl(f'{SETS}/K2_{tag}.jsonl')
def k2_positions(K2): return [dict(paragraph=o['paragraph'], passage=o['passage'], index=o['index'], word=w['word'], symbol=w['symbol']) for w in K2 for o in w['occurrences']]
G1 = collections.Counter()
def family(w): return {w, w + 's', w + 'es', w + "'s", w + "s'", w + "'"} | ({w[:-1] + 'ies'} if w.endswith('y') else set())
def withheld(p, pos):
    f = p['fold'][pos['index']]; assert f == pos['word'], (p['id'], f, pos['word']); fam = family(f)
    return {j for j, g in enumerate(p['fold']) if g in fam}
# ---------------------------------------------------------------- A1: SPR posterior
CAND_IDS = [i for z, i in FM.sym.items() if z[0] != 'punct' and z[1] != 'PH' and z != ('punct', '</p>')]
CAND = [zstr(z) for z, i in sorted(FM.sym.items(), key=lambda x: x[1]) if i in set(CAND_IDS)]; CIX = {s: k for k, s in enumerate(CAND)}
CAND_T = torch.tensor(sorted(CAND_IDS)); Rmax = 8
def mha(att, xq, xkv, off):
    d = xq.shape[-1]; H = att.num_heads; hd = d // H; W, b = att.in_proj_weight, att.in_proj_bias
    q = xq @ W[:d].T + b[:d]; k = xkv @ W[d:2 * d].T + b[d:2 * d]; v = xkv @ W[2 * d:].T + b[2 * d:]
    B_, Lq, _ = q.shape; Lk = k.shape[1]
    q = q.view(B_, Lq, H, hd).transpose(1, 2); k = k.view(B_, Lk, H, hd).transpose(1, 2); v = v.view(B_, Lk, H, hd).transpose(1, 2)
    sc = (q @ k.transpose(-1, -2)) / math.sqrt(hd); sc = sc.masked_fill(torch.arange(Lk)[None, :] > (torch.arange(Lq)[:, None] + off), float('-inf'))
    return att.out_proj((torch.softmax(sc, -1) @ v).transpose(1, 2).reshape(B_, Lq, d))
def suffix_forward(x, z, f):
    """Final hidden states (after the last layer norm) for positions f.. ; columns before f are shared by every row."""
    net = FM.net; h = net.S(z) + net.E(x) * (x != net.unk).unsqueeze(-1); h = h + net.pos(torch.arange(x.shape[1])); hp = h[:1, :f]; hs = h[:, f:]
    for blk in net.blocks:
        a = blk.l1(hp); a2 = blk.l1(hs); kv = torch.cat([a.expand(hs.shape[0], -1, -1), a2], 1); as_ = mha(blk.att, a2, kv, f)
        if f: hp = hp + mha(blk.att, a, a, 0); hp = hp + blk.ff(blk.l2(hp))
        hs = hs + as_; hs = hs + blk.ff(blk.l2(hs))
    return net.ln(hs)
CK = os.path.join(OUT, 'checkpoints'); os.makedirs(CK, exist_ok=True)
def cached(name, fn):
    p = os.path.join(CK, name + '.npy')
    if os.path.exists(p): log('checkpoint', name); return np.load(p)
    v = np.asarray(fn()); np.save(p, v); return v
def a1_scores(p, pos):
    """Per-candidate log score terms: column 0 = log P(z_t | left), columns 1..8 = right-window terms (0 beyond the paragraph)."""
    t = pos['index']; mask = withheld(p, pos); toks = p['tokens']; n = len(toks)
    words = ['</p>'] + list(toks) + ['</p>']; syms = [('punct', '</p>')] + [tuple(s.split('/', 1)) for s in p['sym']] + [('punct', '</p>')]
    tt = t + 1; end = min(len(words), tt + Rmax + 1); start = max(0, end - FM.T)
    x, z = FM.ids(words[start:end], syms[start:end]); x = torch.tensor(x); z = torch.tensor(z); tl = tt - start
    msk = [j + 1 - start for j in mask if 0 <= j + 1 - start < len(x)]
    x[msk] = FM.unk
    fid = FM.vocab.get(pos['word'])
    fids = [FM.vocab[g] for g in family(pos['word']) if g in FM.vocab and FM.vocab[g] != FM.unk]
    if any((x == i).any() for i in fids): G1['A1_input_contains_target'] += 1
    Cn = len(CAND_T); X = x.unsqueeze(0).repeat(Cn, 1); Z = z.unsqueeze(0).repeat(Cn, 1)
    for j in msk: Z[:, j] = CAND_T
    f0 = min([tl] + msk); hs = suffix_forward(X, Z, f0 - 1 if f0 > 0 else 0); base = f0 - 1 if f0 > 0 else 0
    last = min(len(x) - 1, tl + Rmax); lp = Fn.log_softmax(FM.net.cout(hs[:, tl - 1 - base:last - base]), -1)   # only the positions that predict t .. t+R
    out = torch.zeros(Cn, Rmax + 1); ar = torch.arange(Cn)
    out[:, 0] = lp[ar, 0, CAND_T]
    for j in range(1, Rmax + 1):
        if tl + j >= len(x): break
        out[:, j] = lp[ar, j, Z[:, tl + j]]
    G1['A1_positions'] += 1; return out.numpy()
def a1_post(terms, R):
    s = terms[:, :R + 1].sum(1); s = s - s.max(); p = np.exp(s); return p / p.sum()
# ---------------------------------------------------------------- A2: symbolic counts
log('symbolic counts'); EC = Lb.EstateCounts(E, 'education')
agg = {k: collections.defaultdict(collections.Counter) for k in (0, 1, 2, 3, 4)}
for (kind, zs), tot in EC.tot.items():
    if kind == 0: agg[0][()][zs[0]] += tot
    elif kind == 1: agg[1][(zs[0],)][zs[1]] += tot
    elif kind == 2: agg[2][(zs[1],)][zs[0]] += tot
    elif kind == 3: agg[3][(zs[0], zs[1])][zs[2]] += tot
    elif kind == 4: agg[4][(zs[1], zs[2])][zs[0]] += tot
S0 = {z: n for z, n in agg[0][()].items() if z in CIX}; ST = sum(S0.values()); P0 = {z: (S0.get(z, 0) + 1) / (ST + len(CAND)) for z in CAND}
def a2_post(p, pos):
    t = pos['index']; mask = withheld(p, pos); Z = p['sym']
    def nb(k, edge): return None if k in mask else (Z[k] if 0 <= k < len(Z) else edge)
    l1, r1 = nb(t - 1, '<s>'), nb(t + 1, '</s>'); l2 = nb(t - 2, '<s>') if l1 else None; r2 = nb(t + 2, '</s>') if r1 else None
    def side(c1, c2, k1, k3):
        P = dict(P0)
        if c1: P = {z: v for z, v in Lb.lift({z: n for z, n in agg[k1][(c1,)].items() if z in CIX}, P).items()}
        if c1 and c2: P = Lb.lift({z: n for z, n in agg[k3][(c2, c1) if k3 == 3 else (c1, c2)].items() if z in CIX}, P)
        return P
    PL = side(l1, l2, 1, 3); PR = side(r1, r2, 2, 4)
    s = np.array([max(PL.get(z, 0), 1e-12) * max(PR.get(z, 0), 1e-12) / P0[z] for z in CAND]); return s / s.sum()
# ---------------------------------------------------------------- B1 naive Bayes and B2 softmax regression over offset words
def offsets(n): return [o for o in range(-n, n + 1) if o]
def feats(ws, t, n, mask=frozenset()):
    out = []
    for o in offsets(n):
        k = t + o
        if k in mask: continue
        out.append('%d:%s' % (o, ws[k] if 0 <= k < len(ws) else ('<s>' if k < 0 else '</s>')))
    return out
log('naive Bayes counts')
NB = {o: collections.defaultdict(collections.Counter) for o in offsets(4)}; NBV = {o: set() for o in offsets(4)}; NBT = collections.Counter()
for ws, zs in TRAIN:
    for t, z in enumerate(zs):
        if Lb.is_punct_sym(z): continue
        NBT[z] += 1
        for o in offsets(4):
            k = t + o; w = ws[k] if 0 <= k < len(ws) else ('<s>' if k < 0 else '</s>'); NB[o][z][w] += 1; NBV[o].add(w)
NBCACHE = {}; NBC = [z for z in CAND if NBT[z]]; NBTA = np.array([NBT[z] for z in NBC], float); NBCI = {z: i for i, z in enumerate(NBC)}; NBlogp = np.log(np.array([NBT[z] for z in NBC], float) / sum(NBT[z] for z in NBC))
def b1_post(p, pos, alpha, n):
    t = pos['index']; mask = withheld(p, pos); ws = p['fold']; s = NBlogp.copy()
    for f in feats(ws, t, n, mask):
        o, w = f.split(':', 1); o = int(o)
        if w in family(pos['word']): G1['B_input_contains_target'] += 1
        if NBCACHE.get('_a') != alpha: NBCACHE.clear(); NBCACHE['_a'] = alpha
        key = (o, w)
        if key not in NBCACHE:
            V = len(NBV[o]) + 1; NBCACHE[key] = np.log(np.array([NB[o][z].get(w, 0) + alpha for z in NBC]) / (NBTA + alpha * V))
        s += NBCACHE[key]
    s -= s.max(); q = np.exp(s); q /= q.sum(); out = np.full(len(CAND), 0.0); out[[CIX[z] for z in NBC]] = q; return out
LR_CLASSES = sorted({z for ws, zs in TRAIN for z in zs if open_class(z)}); LRI = {z: i for i, z in enumerate(LR_CLASSES)}
HB = 1 << 17
def hf(f): return zlib.crc32(f.encode()) % HB   # hashed offset-word features (fixed before scoring)
def train_lr(n, l2, featfn=None, X=None, y=None, epochs=3):
    torch.manual_seed(0)
    if X is None:
        rows = []; ys = []
        for ws, zs in TRAIN:
            for t, z in enumerate(zs):
                if not open_class(z): continue
                rows.append([hf(f) for f in feats(ws, t, n)]); ys.append(LRI[z])
        W = torch.zeros(HB, len(LR_CLASSES), requires_grad=True); b = torch.zeros(len(LR_CLASSES), requires_grad=True)
        opt = torch.optim.Adam([W, b], lr=0.05); idx = list(range(len(rows))); rng = random.Random(0)
        with torch.enable_grad():
            for ep in range(epochs):
                rng.shuffle(idx)
                for s0 in range(0, len(idx), 2048):
                    bi = idx[s0:s0 + 2048]; flat = torch.tensor([f for i in bi for f in rows[i]]); offs = torch.tensor([0] + list(np.cumsum([len(rows[i]) for i in bi])[:-1]))
                    lg = Fn.embedding_bag(flat, W, offs, mode='sum') + b; loss = Fn.cross_entropy(lg, torch.tensor([ys[i] for i in bi])) + l2 * (W * W).sum()
                    opt.zero_grad(); loss.backward(); opt.step()
        return dict(kind='words', n=n, W=W.detach(), b=b.detach())
    Wt = torch.zeros(X.shape[1], len(LR_CLASSES), requires_grad=True); b = torch.zeros(len(LR_CLASSES), requires_grad=True); opt = torch.optim.Adam([Wt, b], lr=0.01)
    Xt = torch.tensor(X, dtype=torch.float32); yt = torch.tensor(y); rng = np.random.default_rng(0)
    with torch.enable_grad():
        for ep in range(8):
            perm = rng.permutation(len(Xt))
            for s0 in range(0, len(perm), 1024):
                bi = torch.tensor(perm[s0:s0 + 1024]); loss = Fn.cross_entropy(Xt[bi] @ Wt + b, yt[bi]) + l2 * (Wt * Wt).sum(); opt.zero_grad(); loss.backward(); opt.step()
    return dict(kind='dense', W=Wt.detach(), b=b.detach())
def lr_post(model, p, pos):
    t = pos['index']; mask = withheld(p, pos); ws = p['fold']; fs = feats(ws, t, model['n'], mask)
    if any(f.split(':', 1)[1] in family(pos['word']) for f in fs): G1['B_input_contains_target'] += 1
    ids = [hf(f) for f in fs]
    lg = (model['W'][ids].sum(0) if ids else torch.zeros(len(LR_CLASSES))) + model['b']; q = torch.softmax(lg, 0).numpy()
    out = np.zeros(len(CAND)); [out.__setitem__(CIX[z], q[i]) for i, z in enumerate(LR_CLASSES) if z in CIX]; return out
# ---------------------------------------------------------------- C1 tagger, C2 dense
def c1_syn(p, pos):
    mask = withheld(p, pos); toks = ['unk' if j in mask else w for j, w in enumerate(p['tokens'])]
    if family(pos['word']) & {m.clf.fold(w) for w in toks}: G1['C1_input_contains_target'] += 1
    return m.clf.syn('unk', m.clf.tag(toks)[pos['index']])
def window_text(tokens, fold, t, mask):
    a, b = max(0, t - 10), min(len(tokens), t + 11); return ' '.join('___' if j in mask else tokens[j] for j in range(a, b))
DENSE = Lb.Dense('/home/claude/stagec/minilm')
# ---------------------------------------------------------------- measures
def evaluate(post_rows, positions, prior_over=CAND):
    rows = []
    for P, pos in zip(post_rows, positions):
        g = pos['symbol']; top = np.argsort(-P)[:5]; t1 = CAND[top[0]]
        pg = P[CIX[g]] if g in CIX else 0.0
        rows.append(dict(correct=float(t1 == g), sem=float(t1.split('/')[0] == g.split('/')[0]), syn=float(t1.split('/', 1)[1] == g.split('/', 1)[1]),
                         top5=float(g in [CAND[i] for i in top]), logloss=-math.log(max(pg, 1e-12)), conf=float(P[top[0]]), nv=nounverb(g)))
    return rows
def ece(rows, bins=15):
    c = np.array([r['conf'] for r in rows]); a = np.array([r['correct'] for r in rows]); e = 0
    for i in range(bins):
        sel = (c > i / bins) & (c <= (i + 1) / bins)
        if sel.any(): e += sel.mean() * abs(c[sel].mean() - a[sel].mean())
    return float(e)
def summary(rows, positions):
    cl = [p['passage'] for p in positions]; nv = [i for i, r in enumerate(rows) if r['nv']]
    out = dict(n=len(rows), symbol=Lb.boot([r['correct'] for r in rows], cl), semantic=Lb.boot([r['sem'] for r in rows], cl), syntactic=Lb.boot([r['syn'] for r in rows], cl),
               top5=Lb.boot([r['top5'] for r in rows], cl), logloss=float(np.mean([r['logloss'] for r in rows])), ece=ece(rows),
               noun_verb_semantic=Lb.boot([rows[i]['sem'] for i in nv], [cl[i] for i in nv]) if nv else None, by_band={})
    for b in ('A', 'B', 'C'):
        ix = [i for i, p in enumerate(positions) if p.get('band') == b]
        if ix: out['by_band'][b] = dict(n=len(ix), symbol=float(np.mean([rows[i]['correct'] for i in ix])), semantic=float(np.mean([rows[i]['sem'] for i in ix])),
                                        noun_verb_semantic=float(np.mean([rows[i]['sem'] for i in ix if rows[i]['nv']] or [np.nan])))
    return out
def accumulate(P_list, prior):
    """Pooling over the arm's own candidate set only (v2 correction): classes with prior 0 are excluded."""
    sup = prior > 0; s = np.full(len(prior), -np.inf); lp = np.log(prior[sup]); acc = (1 - len(P_list)) * lp
    for P in P_list: acc = acc + np.log(np.maximum(P[sup], 1e-12))
    s[sup] = acc; s -= s[sup].max(); q = np.exp(s); return q / q.sum()
PRIOR = np.array([prior_counts.get(z, 0) + 1 for z in CAND], float); PRIOR /= PRIOR.sum()
def prior_for(P):  # G-D1: prior over the arm's own candidate set
    support = P > 0; pr = np.where(support, PRIOR, 0); return pr / pr.sum()

# ================================================================ dev: registered choices
log('dev'); Pd, K1d, K2d = load('dev')
A1d = list(cached('A1_dev', lambda: [a1_scores(Pd[p['paragraph']], p) for p in K1d])); log('A1 dev scored')
ll = {R: float(np.mean([-math.log(max(a1_post(t, R)[CIX[p['symbol']]] if p['symbol'] in CIX else 0, 1e-12)) for t, p in zip(A1d, K1d)])) for R in (0, 1, 2, 4, 8)}
R = min(ll, key=lambda r: (ll[r], r))
A2d = [a2_post(Pd[p['paragraph']], p) for p in K1d]
def acc(Ps, K): return float(np.mean([CAND[int(np.argmax(P))] == p['symbol'] for P, p in zip(Ps, K)]))
w_grid = {}
for w in (0, .25, .5, .75, 1):
    Ps = []
    for t, q2 in zip(A1d, A2d):
        s = w * np.log(np.maximum(a1_post(t, R), 1e-12)) + (1 - w) * np.log(np.maximum(q2, 1e-12)); s -= s.max(); e = np.exp(s); Ps.append(e / e.sum())
    w_grid[w] = acc(Ps, K1d)
W3 = max(w_grid, key=lambda w: (w_grid[w], -w))
b1_grid = {(a, n): acc([b1_post(Pd[p['paragraph']], p, a, n) for p in K1d], K1d) for a in (0.01, 0.1, 1) for n in (1, 2, 4)}; B1cfg = max(b1_grid, key=lambda k: (b1_grid[k], -k[1], k[0])); log('B1 dev', B1cfg)
b2_grid = {}; B2models = {}
for n in (1, 2, 4):
    for l2 in (1e-6, 1e-5, 1e-4):
        pth = os.path.join(CK, f'B2_{n}_{l2}.pt')
        if os.path.exists(pth): mdl = torch.load(pth); log('checkpoint B2', n, l2)
        else: mdl = train_lr(n, l2); torch.save(mdl, pth)
        b2_grid[(n, l2)] = acc([lr_post(mdl, Pd[p['paragraph']], p) for p in K1d], K1d); log('B2', n, l2, b2_grid[(n, l2)]); del mdl
B2cfg = max(b2_grid, key=lambda k: (b2_grid[k], -k[0], -k[1])); B2 = torch.load(os.path.join(CK, f'B2_{B2cfg[0]}_{B2cfg[1]}.pt'))
Bstar = 'B1' if b1_grid[B1cfg] >= b2_grid[B2cfg] else 'B2'
log('dense training positions')
rng = random.Random(SEED); tr_pos = [(i, t) for i, (ws, zs) in enumerate(TRAIN) for t, z in enumerate(zs) if open_class(z)]; tr_pos = rng.sample(tr_pos, 100000)
def train_window(i, t):
    ws = TRAIN[i][0]; a, b = max(0, t - 10), min(len(ws), t + 11); fam = family(ws[t]); return ' '.join('___' if (j == t or ws[j] in fam) else ws[j] for j in range(a, b))
Xtr = cached('dense_train', lambda: DENSE.embed([train_window(i, t) for i, t in tr_pos], bs=256)); ytr = np.array([LRI[TRAIN[i][1][t]] for i, t in tr_pos]); log('dense embedded')
def c2_rows(P, K):
    X = DENSE.embed([window_text(P[p['paragraph']]['tokens'], P[p['paragraph']]['fold'], p['index'], withheld(P[p['paragraph']], p)) for p in K], bs=256)
    for p in K:
        wt = window_text(P[p['paragraph']]['tokens'], None, p['index'], withheld(P[p['paragraph']], p))
        if re.search(r"\b%s(s|es|'s|s'|')?\b" % re.escape(p['word']), wt, re.I) or (p['word'].endswith('y') and re.search(r'\b%sies\b' % re.escape(p['word'][:-1]), wt, re.I)): G1['C2_input_contains_target'] += 1
    return X
Xd = c2_rows(Pd, K1d); c2_grid = {}; C2models = {}
for l2 in (1e-6, 1e-5, 1e-4):
    mdl = train_lr(None, l2, X=Xtr, y=ytr); C2models[l2] = mdl
    q = torch.softmax(torch.tensor(Xd, dtype=torch.float32) @ mdl['W'] + mdl['b'], 1).numpy(); c2_grid[l2] = float(np.mean([LR_CLASSES[int(np.argmax(r))] == p['symbol'] for r, p in zip(q, K1d)]))
C2cfg = max(c2_grid, key=lambda k: (c2_grid[k], -k)); C2m = C2models[C2cfg]
def c2_post(X):
    q = torch.softmax(torch.tensor(X, dtype=torch.float32) @ C2m['W'] + C2m['b'], 1).numpy(); out = np.zeros((len(X), len(CAND)))
    for i, z in enumerate(LR_CLASSES):
        if z in CIX: out[:, CIX[z]] = q[:, i]
    return out
choices = dict(A1_R=R, A1_dev_logloss=ll, A3_w=W3, A3_dev_accuracy=w_grid, B1=dict(alpha=B1cfg[0], n=B1cfg[1]), B1_dev=dict((f'{a},{n}', v) for (a, n), v in b1_grid.items()),
               B2=dict(n=B2cfg[0], l2=B2cfg[1]), B2_dev=dict((f'{n},{l}', v) for (n, l), v in b2_grid.items()), B_star=Bstar, C2_l2=C2cfg, C2_dev=c2_grid,
               decisions=__doc__.split('scoring (recorded in the output):')[1])
save('G_dev_choices', choices); log('choices', json.dumps({k: v for k, v in choices.items() if k in ('A1_R', 'A3_w', 'B1', 'B2', 'B_star', 'C2_l2')}))

# ================================================================ test, once
log('test'); Pt, K1t, K2t = load('test'); K2p = k2_positions(K2t)
def all_arms(P, K, tag):
    terms = list(cached('A1_' + tag, lambda: [a1_scores(P[p['paragraph']], p) for p in K]))
    A1 = [a1_post(t, R) for t in terms]; A2 = [a2_post(P[p['paragraph']], p) for p in K]
    A3 = []
    for q1, q2 in zip(A1, A2):
        s = W3 * np.log(np.maximum(q1, 1e-12)) + (1 - W3) * np.log(np.maximum(q2, 1e-12)); s -= s.max(); e = np.exp(s); A3.append(e / e.sum())
    B1 = [b1_post(P[p['paragraph']], p, *B1cfg) for p in K]; B2p = [lr_post(B2, P[p['paragraph']], p) for p in K]
    C2 = list(c2_post(c2_rows(P, K))); M_ = [prior_for(PRIOR * np.array([open_class(z) for z in CAND]))] * len(K)
    C1 = [c1_syn(P[p['paragraph']], p) for p in K]
    return dict(A1=A1, A2=A2, A3=A3, B1=B1, B2=B2p, C2=C2, M=M_), C1
ARMS1, C1k1 = all_arms(Pt, K1t, 'K1_test'); log('K1 scored')
K1res = {a: summary(evaluate(v, K1t), K1t) for a, v in ARMS1.items()}
K1res['C1'] = dict(syntactic=Lb.boot([float(s == p['symbol'].split('/', 1)[1]) for s, p in zip(C1k1, K1t)], [p['passage'] for p in K1t]), note='syntactic only (G-D5)')
rows = {a: evaluate(v, K1t) for a, v in ARMS1.items()}; cl = [p['passage'] for p in K1t]; nvix = [i for i, r in enumerate(rows['A1']) if r['nv']]
paired_k1 = {}
for a in ('A1', 'A2', 'A3'):
    for b in ('B1', 'B2', 'C2', 'M'):
        paired_k1[f'{a} - {b}'] = dict(symbol=Lb.boot([x['correct'] - y['correct'] for x, y in zip(rows[a], rows[b])], cl),
                                       noun_verb_semantic=Lb.boot([rows[a][i]['sem'] - rows[b][i]['sem'] for i in nvix], [cl[i] for i in nvix]))
# occurrence-symbol agreement (secondary): the symbol of the word in context, from the tagger with the word present
occ = []
for p in K1t:
    pp = Pt[p['paragraph']]; tg = m.clf.tag(pp['tokens'])[p['index']]; occ.append(zstr(m.clf.symbol(pp['fold'][p['index']], tg)))
K1occ = {a: float(np.mean([CAND[int(np.argmax(P))] == o for P, o in zip(v, occ)])) for a, v in ARMS1.items()}
save('G_K1', dict(results=K1res, paired=paired_k1, occurrence_symbol_agreement=K1occ))
# ---------------------------------------------------------------- K2 accumulation
ARMS2, C1k2 = all_arms(Pt, K2p, 'K2_test'); log('K2 scored')
K2res = {}; k2rows = collections.defaultdict(dict)
for a, Ps in ARMS2.items():
    res = {}
    for k in (1, 2, 4, 8):
        corr, sem, nvsem, nvw = [], [], [], []
        for wi, w in enumerate(K2t):
            Pl = Ps[wi * 8: wi * 8 + k]; q = accumulate(Pl, prior_for(Pl[0])); t1 = CAND[int(np.argmax(q))]
            corr.append(float(t1 == w['symbol'])); sem.append(float(t1.split('/')[0] == w['symbol'].split('/')[0]))
            if nounverb(w['symbol']): nvsem.append(sem[-1]); nvw.append(w['word'])
            k2rows[(a, k)][w['word']] = dict(c=corr[-1], s=sem[-1])
        words = [w['word'] for w in K2t]
        res[k] = dict(symbol=Lb.boot(corr, words), semantic=Lb.boot(sem, words), noun_verb_semantic=Lb.boot(nvsem, nvw),
                      by_band={b: dict(n=sum(1 for w in K2t if w['band'] == b), symbol=float(np.mean([c for c, w in zip(corr, K2t) if w['band'] == b])),
                                       noun_verb_semantic=float(np.mean([s for s, w in zip(sem, K2t) if w['band'] == b and nounverb(w['symbol'])] or [np.nan]))) for b in 'ABC'})
    K2res[a] = res
c1acc = {}
for k in (1, 2, 4, 8):
    v = []
    for wi, w in enumerate(K2t):
        tags = collections.Counter(C1k2[wi * 8: wi * 8 + k]); v.append(float(sorted(tags.items(), key=lambda x: (-x[1], x[0]))[0][0] == w['symbol'].split('/', 1)[1]))
    c1acc[k] = Lb.boot(v, [w['word'] for w in K2t])
K2res['C1'] = dict(syntactic=c1acc)
words = [w['word'] for w in K2t]; nvw = [w['word'] for w in K2t if nounverb(w['symbol'])]
paired_k2 = {}
for a in ('A1', 'A2', 'A3'):
    for b in ('B1', 'B2', 'C2', 'M'):
        paired_k2[f'{a} - {b}'] = {k: dict(symbol=Lb.boot([k2rows[(a, k)][x]['c'] - k2rows[(b, k)][x]['c'] for x in words], words),
                                           noun_verb_semantic=Lb.boot([k2rows[(a, k)][x]['s'] - k2rows[(b, k)][x]['s'] for x in nvw], nvw)) for k in (1, 2, 4, 8)}
gain = {a: Lb.boot([k2rows[(a, 8)][x]['c'] - k2rows[(a, 1)][x]['c'] for x in words], words) for a in ARMS2}
nv_classes = collections.Counter(w['symbol'].split('/')[0] for w in K2t if nounverb(w['symbol'])); majority_rate = max(nv_classes.values()) / sum(nv_classes.values())
save('G_K2', dict(results=K2res, paired=paired_k2, gain_k8_minus_k1=gain, majority_class_rate=majority_rate, majority_class=nv_classes.most_common(1)[0][0], noun_verb_types=len(nvw)))
# ---------------------------------------------------------------- gates after, endpoints
gates.update(G1=dict(G1, A1_positions=G1['A1_positions'], ok=sum(v for k, v in G1.items() if 'contains' in k) == 0, spelling_features='none in any arm (by construction)'),
             G2_after={os.path.basename(f): sha(f) for f in MODELS}, G4_after={f: sha(os.path.join(EDU, f)) == h for f, h in FROZEN.items()},
             G5=dict(sealed_sha_unchanged=sha(SEALED) == SEALED_SHA, opened_by_phase1_code=False), G3='0 shared 12-word shingles (registration)')
gates['G2_ok'] = gates['G2_before'] == gates['G2_after']; gates['G4_ok'] = all(gates['G4_after'].values()) and all(gates['G4_before'].values())
gates['all_ok'] = gates['G1']['ok'] and gates['G2_ok'] and gates['G4_ok'] and gates['G5']['sealed_sha_unchanged']
save('G_gates', gates)
def okd(b, thr): return b['mean'] >= thr and b['lo'] > 0
e1 = paired_k1[f'A1 - {Bstar}']['symbol']; e3 = paired_k1[f'A1 - {Bstar}']['noun_verb_semantic']; e2 = paired_k2[f'A1 - {Bstar}'][8]['symbol']; g2 = gain['A1']
U = K2res['A1'][8]['noun_verb_semantic']
E1, E2, E3 = okd(e1, 0.03), okd(e2, 0.05) and g2['lo'] > 0, okd(e3, 0.03)
Uok = U['mean'] >= 0.40 and U['lo'] >= 0.30 and U['mean'] >= 2 * majority_rate
dec = dict(B_star=Bstar, E1=dict(success=E1, A1_minus_Bstar=e1), E2=dict(success=E2, A1_minus_Bstar_k8=e2, A1_gain_k8_minus_k1=g2), E3=dict(success=E3, A1_minus_Bstar=e3),
           U=dict(met=Uok, A1_k8_noun_verb_semantic=U, majority_class_rate=majority_rate),
           verdicts=dict(absolute_capacity='met' if Uok else 'not met', comparative_advantage='E1 %s, E2 %s, E3 %s' % tuple('succeeds' if x else 'fails' for x in (E1, E2, E3)),
                         phase2='open' if (E2 and (E1 or E3) and Uok) else 'closed: endogenous classification closes'), gates_ok=gates['all_ok'], runtime_s=round(time.time() - T0))
save('G_decision', dec); print(json.dumps(dec, indent=1, default=float))
