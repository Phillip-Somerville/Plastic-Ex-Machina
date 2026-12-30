"""Live-ingestion validation: shared harness (read-only on every estate; no training; sealed machinery unchanged).

Imports the sealed extractive harness (experiments/extractive/extract.py) for its ladder, resolver, lift, spelling
model and Stage A protocol, and adds only what live threads need: reading threads from an experimental personal estate
in ingestion (event-id) order, an acquisition index fed by those threads (the sealed Index.add_passage loop, verbatim, on
given arrays), the registered token alignment, and the per-target loop over an arbitrary stream.
"""
import os, sys, json, math, sqlite3, hashlib, collections, difflib
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); EXT = os.path.join(HERE, '..', 'extractive')
sys.path.insert(0, EXT); _argv = sys.argv; sys.argv = ['extract.py', os.environ.get('LIVE_SCRATCH', '/home/claude/live/_extract_scratch')]
import extract as X_
sys.argv = _argv
G = X_.G; T = X_.T; LN2 = X_.LN2; BOUND = X_.BOUND
REGISTRATION = 'live-ingestion-2026-12-30'
GEN2 = '/home/claude/estates/education-gen2'
ARMA = '/home/claude/armA/models/sym_type_s0_n3000'            # sealed Arm A seed 0 (= the operational generator)

def canon(z):
    """Symbol index as the operational generator maps it (seqmodel.FrozenModel.ids): the symbol, else ('unknown', syn),
    else index 0. The model's symbol inventory equals G.SYMS (checked at the gates)."""
    z = tuple(z); i = X_.SYM_IX.get(z)
    if i is None: i = X_.SYM_IX.get(('unknown', z[1]), 0)
    return i
def resolver_symbol(z):
    """The symbol the resolver uses for a literal's class: the symbol itself if in the inventory, else as canon()."""
    return G.SYMS[canon(z)]

# ------------------------------------------------------------ threads of an experimental estate, in ingestion order
def estate_passages(root):
    """[(event_id, at, passage_id, lex forms, type symbols, paragraph starts, ingest details)] in event-id order."""
    L = sqlite3.connect(f'file:{root}/literal.sqlite?mode=ro', uri=True); A = sqlite3.connect(f'file:{root}/associative.sqlite?mode=ro', uri=True)
    lexf = dict(A.execute('SELECT id, form FROM lexeme')); symf = {i: (s, y) for i, s, y in A.execute('SELECT id, sem, syn FROM symbol')}
    th = {p: (lx, ts) for p, lx, ts in A.execute('SELECT passage, lex, type_symbols FROM thread')}
    out = []
    for eid, at, d in L.execute("SELECT id, at, details FROM event WHERE kind='ingest' ORDER BY id"):
        d = json.loads(d); pid = d['passage']; lx = [lexf[i] for i in X_.unpack_ints(th[pid][0])]; st = [symf[i] for i in X_.unpack_ints(th[pid][1])]
        out.append((eid, at, pid, lx, st, par_starts(lx), d))
    L.close(); A.close(); return out
def par_starts(lx):
    start, ps = 0, []
    for o, w in enumerate(lx):
        ps.append(start)
        if w == BOUND: start = o + 1
    return ps
def thread_hash(lx, st): return hashlib.sha256(json.dumps([lx, [list(z) for z in st]]).encode()).hexdigest()

class LiveIndex(X_.Index):
    """The sealed acquisition index, fed with given thread arrays (the loop of Index.add_passage, verbatim)."""
    def add_thread(self, tag, lx, st, ps):
        st = [resolver_symbol(z) for z in st]
        for o in range(len(lx)):
            for k in X_.contexts(lx, st, ps, o): self.c[k][lx[o]] += 1
            self.symof[lx[o]] = st[o]; self.spell.add(lx[o])
        self.tokens += len(lx); self.passages.append(tag)
    def contributions(self, lx, st, ps):
        """The multiset of (ladder key, filler) and the symbol assignments one passage adds (for the L3 comparison)."""
        st = [resolver_symbol(z) for z in st]; c = collections.Counter(); s = {}
        for o in range(len(lx)):
            for k in X_.contexts(lx, st, ps, o): c[(k, lx[o])] += 1
            s[lx[o]] = st[o]
        return c, s

def train_index():
    """Education training partition only (the sealed C1 evidence); asserts no held-out passage is in it."""
    tr = X_.Index()
    for i, s in enumerate(X_.SPLIT):
        if s == 'train': tr.add_passage(i)
    assert all(X_.SPLIT[i] == 'train' for i in tr.passages)
    return tr

# ------------------------------------------------------------ registered token alignment
def align(conserved, live):
    """Exact equality first; otherwise difflib.SequenceMatcher(autojunk=False) over the two lexeme-form sequences.
    Returns (map conserved offset -> live offset for matched positions, opcodes other than 'equal')."""
    if conserved == live: return {o: o for o in range(len(live))}, []
    sm = difflib.SequenceMatcher(None, conserved, live, autojunk=False); m = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n): m[a + k] = b + k
    return m, [op for op in sm.get_opcodes() if op[0] != 'equal']

# ------------------------------------------------------------ Stage A protocol on an arbitrary stream; generator
def targets_for(n):
    """(stream index, window start, position) exactly as extract.stagea_targets, for a stream of n tokens."""
    out = []
    for s0 in range(0, n - 1, T // 2):
        e = min(s0 + T, n - 1)
        for t in range(e - s0):
            if s0 == 0 or t >= T // 2: out.append((s0 + t + 1, s0, t))
    return out
def generator_logp(model, z, targets):
    """log p_M(z) for every target of the stream z (symbol indices), Arm A (word ids are not used)."""
    by = collections.defaultdict(list)
    for r, (j, s0, t) in enumerate(targets): by[s0].append((r, t))
    out = np.zeros((len(targets), G.K), np.float32); starts = sorted(by); n = len(z)
    for b in range(0, len(starts), 64):
        ss = starts[b:b + 64]; Lmax = max(min(s + T, n - 1) - s for s in ss)
        xb = np.full((len(ss), Lmax), G.UNK); zb = np.zeros((len(ss), Lmax), np.int64)
        for k, s in enumerate(ss):
            e = min(s + T, n - 1); zb[k, :e - s] = z[s:e]
        with torch.no_grad(): lg = torch.log_softmax(model.forward(torch.tensor(xb), torch.tensor(zb), residual=True)['logits'], -1).numpy()
        for k, s in enumerate(ss):
            for r, t in by[s]: out[r] = lg[k, t]
    return out

# ------------------------------------------------------------ the per-target loop over a stream of passages
def score_stream(passages, unrel, lp, base, want_c4=True):
    """passages: [(tag, lx, st, ps)] in cursor order (the scored stream); unrel: [(tag, lx, st, ps)] the unrelated pool in
    its order. Evidence at a target of passage k: base (training) + the passages before k (C2, C3) or the unrelated
    passages admitted by the sealed volume rule (C2s). Returns per-target arrays aligned with targets_for(stream)."""
    lens = [len(p[1]) for p in passages]; offs = np.cumsum([0] + lens); n = int(offs[-1]); tg = targets_for(n)
    names = ('C1', 'C2', 'C2s', 'C3') + (('C4a', 'C4b') if want_c4 else ())
    conds = {k: np.zeros(len(tg)) for k in names}; symc = {k: np.zeros(len(tg)) for k in ('C3',) + (('C4a', 'C4b') if want_c4 else ())}
    symb = np.zeros(len(tg)); pass_of = np.zeros(len(tg), int); off_of = np.zeros(len(tg), int); vol = np.ones(len(tg)); zts = []
    rel = LiveIndex(); un = LiveIndex(); up = 0; cur = None; Vt = X_.View(base)
    for r, (j, s0, t) in enumerate(tg):
        k = int(np.searchsorted(offs, j, 'right') - 1); o = j - offs[k]; tag, lx, st, ps = passages[k]
        if k != cur:
            while len(rel.passages) < k: q = passages[len(rel.passages)]; rel.add_thread(q[0], q[1], q[2], q[3])
            while up < len(unrel) and un.tokens + len(unrel[up][1]) <= rel.tokens: q = unrel[up]; un.add_thread(q[0], q[1], q[2], q[3]); up += 1
            Vr = X_.View(base, rel); Vu = X_.View(base, un); cur = k; ratio = un.tokens / rel.tokens if rel.tokens else 1.0
        w = lx[o]; keys = X_.contexts(lx, [resolver_symbol(z) for z in st], ps, o); lpz = lp[r].astype(np.float64); zi = canon(st[o])
        conds['C1'][r] = X_.total_bits(Vt, keys, w, lpz); conds['C2'][r] = X_.total_bits(Vr, keys, w, lpz); conds['C2s'][r] = X_.total_bits(Vu, keys, w, lpz)
        pe = X_.sym_lift(Vr, keys); lam = X_.LAMBDA
        lmix = (1 - lam) * lpz + lam * np.log(pe); lmix -= np.log(np.exp(lmix - lmix.max()).sum()) + lmix.max()
        conds['C3'][r] = X_.total_bits(Vr, keys, w, lmix); symc['C3'][r] = -lmix[zi] / LN2
        if want_c4:
            conds['C4a'][r] = -math.log2(max(X_.word_prob_only(Vt, keys, w), 1e-300)); conds['C4b'][r] = -math.log2(max(X_.word_prob_only(Vr, keys, w), 1e-300))
            symc['C4a'][r] = -math.log2(max(X_.implied_symbol(Vt, keys, zi), 1e-300)); symc['C4b'][r] = -math.log2(max(X_.implied_symbol(Vr, keys, zi), 1e-300))
        symb[r] = -lpz[zi] / LN2; pass_of[r] = k; off_of[r] = o; vol[r] = ratio
    return dict(targets=tg, conds=conds, symc=symc, symb=symb, passage=pass_of, offset=off_of, vol_ratio=vol, offs=offs)
def cluster(v, g): return G.cluster_ci(v, g)
def ok(ci, th): return ci[0] <= th and ci[2] < 0
def equiv(ci, m): return -m <= ci[1] and ci[2] <= m
