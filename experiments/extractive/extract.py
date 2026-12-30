"""Extractive resolution, acquisition and symbolic lift (pre-registered; no training; read-only).

The frozen generator (isolated read-only copy) predicts the next type symbol; conserved evidence resolves the
literal through a fixed six-level ladder of joint-provenance contexts; acquisition admits the conserved threads of
earlier held-out passages at each historical cursor. Nothing is written to any estate or model.

Usage: python3 extract.py OUT_DIR [--check]
"""
import json, math, os, sys, time, collections, hashlib
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'geometry')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
import gcommon as G
from store import unpack_ints
OUT = sys.argv[1]; CHECK = '--check' in sys.argv; os.makedirs(OUT, exist_ok=True)
D_ABS, LAMBDA, LAMBDA_SENS, T = 0.75, 0.5, (0.25, 0.75), 64
EDGE, BOUND = '#', '</p>'
LN2 = math.log(2)

# ============================================================ conserved threads (read-only), aligned with the Stage A stream
import sqlite3
A = sqlite3.connect(f'file:{G.EDU}/associative.sqlite?mode=ro', uri=True); L_ = sqlite3.connect(f'file:{G.EDU}/literal.sqlite?mode=ro', uri=True)
LEXREV = dict(A.execute('SELECT id, form FROM lexeme')); SYMREV = {i: (s, y) for i, s, y in A.execute('SELECT id, sem, syn FROM symbol')}
TH = {p: (lx, st) for p, lx, st in A.execute('SELECT passage, lex, type_symbols FROM thread')}
PASS = [(p, s, src) for p, s, src in L_.execute('SELECT id, split, source FROM passage ORDER BY rowid')]
A.close(); L_.close()
LEX, SYM, PAR = [], [], []                       # per passage: lexeme strings, type symbols (sem, syn), paragraph start offsets
for p, s, src in PASS:
    lx = [LEXREV[i] for i in unpack_ints(TH[p][0])]; st = [SYMREV[i] for i in unpack_ints(TH[p][1])]
    start, ps = 0, []
    for o, w in enumerate(lx):
        ps.append(start)
        if w == BOUND: start = o + 1
    LEX.append(lx); SYM.append(st); PAR.append(ps)
OFFS = np.cumsum([0] + [len(x) for x in LEX])          # stream index of each passage's first token
SPLIT = [s for _, s, _ in PASS]; SOURCE = [src for _, _, src in PASS]
def locate(g):
    i = int(np.searchsorted(OFFS, g, 'right') - 1); return i, g - OFFS[i]
SYM_IX = {z: i for i, z in enumerate(G.SYMS)}
def special(z): return z[0] == 'punct' or z[1] == 'PH'        # deterministic one-literal classes

# ============================================================ spelling model for unknown literals (exactly normalised)
VOCAB_TRAIN = json.load(open(os.path.join(G.COPIES, 'maps.json')))['vocab']
ALPHA = sorted({c for w in VOCAB_TRAIN[11:] for c in w})            # training alphabet (characters of training word types)
ALPHA_SET = set(ALPHA); NA = len(ALPHA); NCP = 0x110000 - NA        # escaped code points: those outside the alphabet only
LQ = -math.log2(NA + 2)                                             # per-symbol log2 q over alphabet + escape + end
def log2_spell(s):
    """log2 P_spell(s): each character from the alphabet (q) or escape (q) then a code point outside the alphabet
    (1/NCP); then the end symbol (q). Sums to 1 over all finite strings (each string has one representation)."""
    n_esc = sum(1 for c in s if c not in ALPHA_SET)
    return (len(s) + 1) * LQ - n_esc * math.log2(NCP)
class SpellMass:
    """Renormalisation over ELIGIBLE unknown strings: the non-empty strings not already seen in the evidence."""
    def __init__(self): self.seen = set(); self.mass = 2 ** log2_spell('')
    def add(self, w):
        if w not in self.seen and w not in (EDGE,): self.seen.add(w); self.mass += 2 ** log2_spell(w)
    def log2_unknown(self, s): return log2_spell(s) - math.log2(1 - self.mass)

# ============================================================ evidence index (counts of the six-level ladder)
def contexts(lx, st, ps, o):
    """Ladder keys for position o of a passage, from preceding tokens of the same paragraph only ('#' = outside)."""
    st0 = ps[o]
    w = [lx[o - k] if o - k >= st0 else EDGE for k in (1, 2, 3)]; z = [st[o - k] if o - k >= st0 else EDGE for k in (1, 2)]
    return [(1, w[2], w[1], w[0]), (2, w[1], w[0]), (3, z[1], w[0]), (4, w[0]), (5, z[0]), (6,)]
class Index:
    def __init__(self):
        self.c = collections.defaultdict(collections.Counter)   # key -> Counter(filler lexeme)
        self.symof = {}; self.tokens = 0; self.spell = SpellMass(); self.passages = []
    def add_passage(self, i):
        lx, st, ps = LEX[i], SYM[i], PAR[i]
        for o in range(len(lx)):
            for k in contexts(lx, st, ps, o): self.c[k][lx[o]] += 1
            self.symof[lx[o]] = st[o]; self.spell.add(lx[o])
        self.tokens += len(lx); self.passages.append(i)
class Agg:
    """Aggregates of one ladder key over the combined evidence: c(w), per-symbol n and t (sparse dicts keyed by symbol
    index), and totals N (fillers) and T (distinct fillers). Dense vectors are built only on demand."""
    __slots__ = ('cb', 'ca', 'n', 't', 'N', 'T', '_dn', '_dt')
    def get(self, w): return self.cb.get(w, 0) + (self.ca.get(w, 0) if self.ca else 0)
    def dense(self):
        if self._dn is None:
            n = np.zeros(G.K); t = np.zeros(G.K)
            for i, v in self.n.items(): n[i] = v
            for i, v in self.t.items(): t[i] = v
            self._dn, self._dt = n, t
        return self._dn, self._dt
def _sparse(counter, symof):
    n = {}; t = {}
    for w, c in counter.items():
        i = SYM_IX.get(symof(w))
        if i is not None: n[i] = n.get(i, 0) + c; t[i] = t.get(i, 0) + 1
    return n, t
class View:
    """Combined evidence: the static training index plus an acquisition index as of a cursor. The training part of
    each key is cached as sparse per-symbol aggregates (memory amendment; identical arithmetic)."""
    _base_cache = {}
    def __init__(self, base, acq=None):
        self.base, self.acq = base, acq; self._agg = {}
        self._mass = base.spell.mass + (sum(2 ** log2_spell(v) for v in acq.spell.seen if v not in base.spell.seen) if acq else 0.0)
    def symof(self, w):
        z = self.base.symof.get(w)
        return z if z is not None or self.acq is None else self.acq.symof.get(w)
    def seen(self, w): return w in self.base.spell.seen or (self.acq is not None and w in self.acq.spell.seen)
    def log2_unknown(self, s): return log2_spell(s) - math.log2(1 - self._mass)
    def agg(self, k):
        if k in self._agg: return self._agg[k]
        key = (id(self.base), k); bc = View._base_cache.get(key)
        if bc is None:
            cb = self.base.c.get(k, {}); n, t = _sparse(cb, self.base.symof.get); bc = (cb, n, t, sum(cb.values()), len(cb)); View._base_cache[key] = bc
        a = Agg(); a.cb, a.n, a.t, a.N, a.T = bc[0], bc[1], bc[2], bc[3], bc[4]; a.ca = None; a._dn = a._dt = None
        ca = self.acq.c.get(k) if self.acq is not None else None
        if ca:
            a.ca = ca; a.n = dict(a.n); a.t = dict(a.t); a.N += sum(ca.values())
            for w, c in ca.items():
                i = SYM_IX.get(self.symof(w))
                if i is not None: a.n[i] = a.n.get(i, 0) + c
                if w not in a.cb:
                    a.T += 1
                    if i is not None: a.t[i] = a.t.get(i, 0) + 1
        self._agg[k] = a; return a

# ============================================================ probabilities
SPECIAL_MASK = np.array([special(z) for z in G.SYMS])
def lit_prob(view, keys, w, z):
    """P(w | z, context) by interpolated absolute discounting down the ladder over a Witten-Bell class base."""
    if special(z): return 1.0
    zi = SYM_IX[z]; a6 = view.agg(keys[5]); n, t = a6.n.get(zi, 0), a6.t.get(zi, 0)
    p = a6.get(w) / (n + t) if n else 0.0
    for k in reversed(keys[:5]):
        a = view.agg(k); n_, t_ = a.n.get(zi, 0), a.t.get(zi, 0)
        if n_ == 0: continue
        p = max(a.get(w) - D_ABS, 0) / n_ + D_ABS * t_ / n_ * p
    return p
def unk_mass(view, keys):
    """U(z): probability of an unknown literal under every symbol z (vector over the K symbols)."""
    n, t = view.agg(keys[5]).dense()
    with np.errstate(divide='ignore', invalid='ignore'): U = np.where(n > 0, t / (n + t), 1.0)
    for k in keys[:5]:
        a = view.agg(k)
        for i, n_ in a.n.items():
            if n_ > 0: U[i] = U[i] * (D_ABS * a.t[i] / n_)
    U[SPECIAL_MASK] = 0.0
    return U
def sym_lift(view, keys):
    """p_E(z): the ladder over filler symbols; base = add-0.5 symbol distribution of the evidence (never zero)."""
    p = view.agg(keys[5]).dense()[0] + 0.5; p = p / p.sum()
    for k in reversed(keys[:5]):
        a = view.agg(k)
        if a.N == 0: continue
        m = a.dense()[0]; Tn = float((m > 0).sum()); p = np.maximum(m - D_ABS, 0) / a.N + D_ABS * Tn / a.N * p
    return p / p.sum()
def word_prob_only(view, keys, w):
    """Explorer-only P(w | context): word ladder over a Witten-Bell word base; unknown strings spelled."""
    a6 = view.agg(keys[5])
    p = (a6.get(w) / (a6.N + a6.T)) if view.seen(w) else (a6.T / (a6.N + a6.T)) * 2 ** view.log2_unknown(w)
    for k in reversed(keys[:5]):
        a = view.agg(k)
        if a.N == 0: continue
        p = max(a.get(w) - D_ABS, 0) / a.N + D_ABS * a.T / a.N * p
    return p
def implied_symbol(view, keys, zi):
    """Explorer-only implied symbol mass: sum over the seen literals of class zi of P(w | context), in closed form
    (sum over class members of max(c - D, 0) = n - D t). Unknown-literal mass is left unattributed."""
    a6 = view.agg(keys[5]); S = a6.n.get(zi, 0) / (a6.N + a6.T)
    for k in reversed(keys[:5]):
        a = view.agg(k)
        if a.N == 0: continue
        S = (a.n.get(zi, 0) - D_ABS * a.t.get(zi, 0)) / a.N + D_ABS * a.T / a.N * S
    return S
def total_bits(view, keys, w, logp_sym):
    """Word bits under log p(z): a literal seen in the evidence -> its unique class; an unseen string -> the marginal
    over every class's unknown mass. The observed word is used only here, after every query is fixed."""
    if view.seen(w):
        z = view.symof(w); pz = logp_sym[SYM_IX[z]]; pl = lit_prob(view, keys, w, z)
        return -(pz + math.log(max(pl, 1e-300))) / LN2
    U = unk_mass(view, keys); m = float((np.exp(logp_sym) * U).sum())
    return -(math.log(max(m, 1e-300)) / LN2 + view.log2_unknown(w))

# ============================================================ Stage A count resolver (C0) and its all-string version
class StageA:
    """P(w | z, w-1, w-2), interpolated absolute discounting D = 0.75 from training counts, contexts from the global
    stream (as seq_prep.resolver_bits). Stage A form (base without unknown mass) for the reproduction gate; the
    all-string form replaces the base by Witten-Bell with spelled unknown literals."""
    def __init__(self):
        X, Z, F = G.X, G.ZT, G.FOLD; idx = np.nonzero(F == 0)[0]
        self.c1 = collections.defaultdict(collections.Counter); self.c2 = collections.defaultdict(collections.Counter); self.c3 = collections.defaultdict(collections.Counter)
        for i in idx:
            p1 = X[i - 1] if i > 0 else -1; p2 = X[i - 2] if i > 1 else -1
            self.c1[Z[i]][X[i]] += 1; self.c2[(Z[i], p1)][X[i]] += 1; self.c3[(Z[i], p1, p2)][X[i]] += 1
        self.spell = SpellMass()
        for w in VOCAB_TRAIN: self.spell.add(w)
    def stagea_bits(self, i):
        X, Z = G.X, G.ZT; p1 = X[i - 1] if i > 0 else -1; p2 = X[i - 2] if i > 1 else -1; w = X[i]; b = self.c1.get(Z[i])
        if not b: return math.log2(1e5)
        p = b.get(w, 0) / sum(b.values())
        for c in (self.c2.get((Z[i], p1)), self.c3.get((Z[i], p1, p2))):
            if c: T_ = sum(c.values()); p = D_ABS * len(c) / T_ * p + max(c.get(w, 0) - D_ABS, 0) / T_
        return -math.log2(max(p, 1e-5))
    def lit_prob_allstring(self, i, z, wid):
        X = G.X; p1 = X[i - 1] if i > 0 else -1; p2 = X[i - 2] if i > 1 else -1; b = self.c1.get(z)
        if special(G.SYMS[z]): return 1.0
        if not b: return 0.0
        n, t = sum(b.values()), len(b); p = b.get(wid, 0) / (n + t)
        for c in (self.c2.get((z, p1)), self.c3.get((z, p1, p2))):
            if c: T_ = sum(c.values()); p = D_ABS * len(c) / T_ * p + max(c.get(wid, 0) - D_ABS, 0) / T_
        return p
    def unk_vec(self, i):
        X = G.X; p1 = X[i - 1] if i > 0 else -1; p2 = X[i - 2] if i > 1 else -1; U = np.zeros(G.K)
        for z in range(G.K):
            if special(G.SYMS[z]): continue
            b = self.c1.get(z)
            if not b: U[z] = 1.0; continue
            n, t = sum(b.values()), len(b); u = t / (n + t)
            for c in (self.c2.get((z, p1)), self.c3.get((z, p1, p2))):
                if c: u *= D_ABS * len(c) / sum(c.values())
            U[z] = u
        return U

# ============================================================ generator: Stage A evaluation protocol
def stagea_targets(fold):
    """(fold-local target index, window start, position) for every target scored by Stage A's evaluate():
    windows every T/2; the first window scores all its positions, later windows the second half."""
    n = len(G.FOLD_IX[fold]); out = []
    for s0 in range(0, n - 1, T // 2):
        e = min(s0 + T, n - 1)
        for t in range(e - s0):
            if s0 == 0 or t >= T // 2: out.append((s0 + t + 1, s0, t))
    return out
def generator_logp(model, fold, residual, targets):
    """log p_M(z) for every target (rows aligned with TARGETS)."""
    ix = G.FOLD_IX[fold]; x = G.X[ix]; z = G.ZT[ix]; by = collections.defaultdict(list)
    for r, (j, s0, t) in enumerate(targets): by[s0].append((r, t))
    out = np.zeros((len(targets), G.K), np.float32); starts = sorted(by)
    for b in range(0, len(starts), 64):
        ss = starts[b:b + 64]; Lmax = max(min(s + T, len(x) - 1) - s for s in ss)
        xb = np.full((len(ss), Lmax), G.UNK); zb = np.zeros((len(ss), Lmax), np.int64)
        for k, s in enumerate(ss):
            e = min(s + T, len(x) - 1); xb[k, :e - s] = x[s:e]; zb[k, :e - s] = z[s:e]
        lg = torch.log_softmax(model.forward(torch.tensor(xb), torch.tensor(zb), residual=residual)['logits'], -1).numpy()
        for k, s in enumerate(ss):
            for r, t in by[s]: out[r] = lg[k, t]
    return out

# ============================================================ run
def cluster(x, g, alpha=0.05): return G.cluster_ci(x, g, alpha)
def main():
    t0 = time.time(); out = dict(lambda_=LAMBDA, discount=D_ABS, alphabet_size=NA)
    fold = 1 if CHECK else 2; ix = G.FOLD_IX[fold]; targets = stagea_targets(fold)     # check mode: validation only
    if CHECK: targets = targets[:3000]
    REL, UNREL = ('validation', 'test') if CHECK else ('test', 'validation')
    gidx = np.array([ix[j] for j, _, _ in targets]); loc = [locate(int(g)) for g in gidx]
    test_order = [i for i, s in enumerate(SPLIT) if s == REL]; test_sources = {SOURCE[i] for i in test_order}
    unrel_order = [i for i, s in enumerate(SPLIT) if s == UNREL and SOURCE[i] not in test_sources]
    out['test_passages'] = len(test_order); out['unrelated_pool_passages'] = len(unrel_order)
    out['unrelated_pool_tokens'] = int(sum(len(LEX[i]) for i in unrel_order))
    # static training evidence
    train = Index()
    for i, s in enumerate(SPLIT):
        if s == 'train': train.add_passage(i)
    out['train_tokens'] = train.tokens
    stagea = StageA(); out['build_seconds'] = round(time.time() - t0, 1)
    nov = G._D['novel'][gidx]; invocab = nov == 0
    words = [LEX[i][o] for i, o in loc]; zt = np.array([SYM_IX[SYM[i][o]] for i, o in loc])
    keys_all = [contexts(LEX[i], SYM[i], PAR[i], o) for i, o in loc]
    passage_of = np.array([i for i, _ in loc])
    out['alignment_symbols_equal_stream'] = bool((zt == G.ZT[gidx]).all())
    vw = [VOCAB_TRAIN[x] for x in G.X[gidx]]
    out['alignment_literals_equal_stream'] = bool(all(a == b for a, b, n in zip(words, vw, nov) if n == 0 and b not in ('<URL>', '<FORMULA>', '<CODE>')))
    res = {}
    for seed in ('spr0', 'spr1'):
        m = G.load(G.FROZEN[seed]); r = {}
        for residual in (True, False):
            tag = 'intact' if residual else 'zeroed'
            lp = generator_logp(m, fold, residual, targets)                    # float32 rows; promoted per use
            symb = -lp[np.arange(len(targets)), zt].astype(np.float64) / LN2
            if residual:   # Stage A reproduction gate (separate from the all-string accounting)
                resT = np.array([stagea.stagea_bits(int(g)) for g in gidx])
                r['stagea_gate'] = dict(word_bits_invocab=float((symb + resT)[invocab].mean()), symbol_bits=float(symb.mean()),
                                        resolver_matches_stored=float(np.abs(resT - G._D['resT'][gidx]).max()))
            conds = {k: np.zeros(len(targets)) for k in ('C0', 'C1', 'C2', 'C2s', 'C3', 'C3_l25', 'C3_l75', 'C4a', 'C4b')}
            symc = {k: np.zeros(len(targets)) for k in ('C3', 'C4a', 'C4b')}
            rel = Index(); unrel = Index(); up = 0; cur_passage = None; Vt = View(train); vol_ratio = np.ones(len(targets))
            for r_i in range(len(targets)):
                i = passage_of[r_i]
                if i != cur_passage:                 # historical cursor: acquire every earlier test passage first
                    for q in test_order:
                        if q >= i: break
                        if q not in rel.passages: rel.add_passage(q)
                    while up < len(unrel_order) and unrel.tokens + len(LEX[unrel_order[up]]) <= rel.tokens:
                        unrel.add_passage(unrel_order[up]); up += 1
                    Vr = View(train, rel); Vu = View(train, unrel); cur_passage = i
                    ratio = unrel.tokens / rel.tokens if rel.tokens else 1.0
                w, keys, lpz = words[r_i], keys_all[r_i], lp[r_i].astype(np.float64); vol_ratio[r_i] = ratio
                # C0 all-string (Stage A resolver; same unknown treatment)
                wid = int(G.X[gidx[r_i]]); g = int(gidx[r_i])
                if nov[r_i] == 0 and wid != G.UNK and not w in ('<URL>',):
                    z = int(zt[r_i]); conds['C0'][r_i] = -(lpz[z] + math.log(max(stagea.lit_prob_allstring(g, z, wid), 1e-300))) / LN2
                else:
                    Uv = stagea.unk_vec(g); conds['C0'][r_i] = -(math.log(max(float((np.exp(lpz) * Uv).sum()), 1e-300)) / LN2 + stagea.spell.log2_unknown(w))
                conds['C1'][r_i] = total_bits(Vt, keys, w, lpz)
                conds['C2'][r_i] = total_bits(Vr, keys, w, lpz)
                conds['C2s'][r_i] = total_bits(Vu, keys, w, lpz)
                pe = sym_lift(Vr, keys)
                for name, lam in (('C3', LAMBDA), ('C3_l25', 0.25), ('C3_l75', 0.75)):
                    lmix = (1 - lam) * lpz + lam * np.log(pe); lmix -= np.log(np.exp(lmix - lmix.max()).sum()) + lmix.max()
                    conds[name][r_i] = total_bits(Vr, keys, w, lmix)
                    if name == 'C3': symc['C3'][r_i] = -lmix[zt[r_i]] / LN2
                conds['C4a'][r_i] = -math.log2(max(word_prob_only(Vt, keys, w), 1e-300))
                conds['C4b'][r_i] = -math.log2(max(word_prob_only(Vr, keys, w), 1e-300))
                symc['C4a'][r_i] = -math.log2(max(implied_symbol(Vt, keys, zt[r_i]), 1e-300)); symc['C4b'][r_i] = -math.log2(max(implied_symbol(Vr, keys, zt[r_i]), 1e-300))
            # components: symbol bits under each condition's symbol distribution (C3 uses the lifted one)
            sym_of = {k: (symc[k] if k in symc else symb) for k in conds}
            comp = {k: dict(symbol_bits=float(sym_of[k].mean()), literal_bits=float((conds[k] - sym_of[k]).mean()), total=float(conds[k].mean())) for k in conds if k in ('C0', 'C1', 'C2', 'C2s', 'C3', 'C4a', 'C4b')}
            first = {}
            for q in test_order:
                for w_ in LEX[q]: first.setdefault(w_, q)
            acquired = np.array([(words[k] not in train.spell.seen) and first.get(words[k], 10 ** 9) < passage_of[k] for k in range(len(targets))])
            r[tag] = dict(conds={k: dict(all=float(v.mean()), invocab=float(v[invocab].mean()), acquired=float(v[acquired].mean()) if acquired.any() else None)
                                 for k, v in conds.items()},
                          n_tokens=len(targets), n_invocab=int(invocab.sum()), n_acquired=int(acquired.sum()), components=comp)
            np.savez_compressed(os.path.join(OUT, f'bits_{seed}_{tag}.npz'), passage=passage_of, vol_ratio=vol_ratio, invocab=invocab, acquired=acquired, symbol_bits=symb, **conds, **{'sym_' + k: v for k, v in symc.items()})
            if not CHECK and residual:
                d = lambda a, b, al=0.05: cluster(conds[a] - conds[b], passage_of, al)
                e = dict(E1=d('C1', 'C0'), E2=d('C2', 'C1'), E2s=d('C2', 'C2s'), E3=d('C3', 'C2'))
                ok = lambda ci, th: ci[0] <= th and ci[2] < 0
                v = dict(E1=ok(e['E1'], -0.10), E2=ok(e['E2'], -0.02), E2s=ok(e['E2s'], -0.02), E3=ok(e['E3'], -0.02))
                cands = ['C2'] + (['C3'] if v['E3'] else []); e4 = {c: d(c, 'C4b', 0.05 / 2) for c in cands}       # Bonferroni across candidates
                best = min(cands, key=lambda c: conds[c].mean())
                v['E4'] = ok(e4[best], -0.10); v['E4_candidate'] = best
                keep = vol_ratio >= 0.95                     # registered descriptive robustness: volume-matched cursors only
                rob = cluster((conds['C2'] - conds['C2s'])[keep], passage_of[keep]) if keep.any() else None
                r['endpoints'] = dict(intervals=e, E4_intervals_bonferroni=e4, met=v,
                                      E2s_robustness_volume_matched=dict(targets=int(keep.sum()), interval=rob))
        res[seed] = r
        if not CHECK: print(seed, 'done', flush=True)
    out['results'] = res; out['seconds'] = round(time.time() - t0, 1)
    json.dump(out, open(os.path.join(OUT, 'extract.json'), 'w'), indent=1, default=float)
    if CHECK: print(json.dumps({k: v for k, v in out.items() if k != 'results'}, indent=1))   # structure and timing only

if __name__ == '__main__': main()
