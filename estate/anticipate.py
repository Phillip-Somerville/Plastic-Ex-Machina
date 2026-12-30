"""Stage 5 anticipation: a read-only prospective faculty (operational acceptance proposal, 30 Dec 2026).

At a cursor in a personal estate it gives the symbolic anticipation of the designated generator (Arm A) lifted by
conserved evidence (sealed lift, lambda = 0.5), the conditional resolution of literals within each symbol (sealed
six-level ladder, D = 0.75, Witten-Bell class base, normalised spelling model), and the directly attested support
of each literal: its conserved counts at each ladder context, by estate. Nothing is written anywhere.

Basis: the live route was productive on genuinely new text; equivalence to the admission route was NOT established
(availability gate and L5); the formula derivation difference between the corpus and personal rules remains.

Evidence: the education training partition (956 passages) plus the personal passages ingested before the cursor,
in event-id order, excluding machine-derived passages (source 'dialogue:machine'): the machine's own output is never
evidence. Anticipations are returned, never ingested.

The block between the CORE markers is the sealed resolver code of experiments/extractive/extract.py (lines 39, 42-57,
59-120, 122-177), copied verbatim except: VOCAB_TRAIN is not defined (the alphabet is taken from the operational
generator's maps.json, the same vocabulary); Index.add_passage takes (tag, lexemes, symbols, paragraph starts);
G.K and G.SYMS read K and SYMS. Gate A1 binds the copy to the sealed code by exact reproduction.
"""
import os, json, math, hashlib, sqlite3, collections, time
import numpy as np, torch
from store import unpack_ints
D_ABS, LAMBDA, T = 0.75, 0.5, 64
EDGE, BOUND = '#', '</p>'
LN2 = math.log(2)
MAPS = os.environ.get('PEM_ANTICIPATE_MAPS', '/home/claude/estates/education-gen2/neural/sym_type_s0_n3000.maps.json')
_M = None
def _maps():
    global _M
    if _M is None: _M = json.load(open(MAPS))
    return _M
SYMS = [tuple(z) for z in _maps()['symbols']]; K = len(SYMS); SYM_IX = {z: i for i, z in enumerate(SYMS)}
# ======== CORE (sealed, verbatim; see the docstring) ========
def special(z): return z[0] == 'punct' or z[1] == 'PH'        # deterministic one-literal classes
ALPHA = sorted({c for w in _maps()['vocab'][11:] for c in w})            # training alphabet (characters of training word types)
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
        i, lx, st, ps = i                      # (tag, lexeme forms, type symbols, paragraph starts)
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
            n = np.zeros(K); t = np.zeros(K)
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

SPECIAL_MASK = np.array([special(z) for z in SYMS])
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

# ======== END CORE ========
_SRC = open(__file__).read(); CORE_SHA256 = hashlib.sha256(_SRC[_SRC.index('# ======== CORE'):_SRC.index('# ======== END CORE')].encode()).hexdigest()
CONFIG = dict(faculty='anticipation', ladder='six-level joint-provenance (w-3 w-2 w-1 | w-2 w-1 | T:z-2 w-1 | w-1 | T:z-1 | base)', D=D_ABS,
              base='Witten-Bell class base', spelling='normalised character model over the training alphabet', lift_lambda=LAMBDA,
              education_evidence='training partition', personal_evidence='ingest events before the cursor; machine-derived excluded',
              core_sha256=CORE_SHA256, basis='live route productive; equivalence to admission not established; formula derivation difference remains')
CONFIG_HASH = hashlib.sha256(json.dumps(CONFIG, sort_keys=True).encode()).hexdigest()
LABEL = 'prospective, derived (not recall); live route productive, equivalence to admission not established'
MACHINE_SOURCES = ('dialogue:machine',)

def canon(z):
    """Symbol index as the operational generator maps it (seqmodel.FrozenModel.ids)."""
    z = tuple(z); i = SYM_IX.get(z)
    if i is None: i = SYM_IX.get(('unknown', z[1]), 0)
    return i
def par_starts(lx):
    start, ps = 0, []
    for o, w in enumerate(lx):
        ps.append(start)
        if w == BOUND: start = o + 1
    return ps
def _sha(b): return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
def _ro(p): return sqlite3.connect(f'file:{p}?mode=ro', uri=True)

# ------------------------------------------------------------ evidence (read-only), with cache identity
_BASE = {}          # (generation seal sha256) -> Index over the education training partition
_ACQ = {}           # estate identity -> dict(events=[(event id, passage)], index=Index, key=revision key)
def education_base(edu_root):
    seal = _sha(open(os.path.join(edu_root, 'FROZEN.json'), 'rb').read())
    if seal in _BASE: return _BASE[seal], seal
    A = _ro(os.path.join(edu_root, 'associative.sqlite')); L = _ro(os.path.join(edu_root, 'literal.sqlite'))
    lexf = dict(A.execute('SELECT id, form FROM lexeme')); symf = {i: (s, y) for i, s, y in A.execute('SELECT id, sem, syn FROM symbol')}
    th = {p: (lx, st) for p, lx, st in A.execute('SELECT passage, lex, type_symbols FROM thread')}
    base = Index()
    for pid, split in L.execute('SELECT id, split FROM passage ORDER BY rowid'):
        if split != 'train': continue
        lx = [lexf[i] for i in unpack_ints(th[pid][0])]; st = [symf[i] for i in unpack_ints(th[pid][1])]
        base.add_passage((pid, lx, st, par_starts(lx)))
    A.close(); L.close(); _BASE.clear(); _BASE[seal] = base; return base, seal
def personal_passages(per_root):
    """[(event id, passage id, lexeme forms, type symbols)] of experience, in event-id order; machine-derived excluded."""
    A = _ro(os.path.join(per_root, 'associative.sqlite')); L = _ro(os.path.join(per_root, 'literal.sqlite'))
    lexf = dict(A.execute('SELECT id, form FROM lexeme')); symf = {i: (s, y) for i, s, y in A.execute('SELECT id, sem, syn FROM symbol')}
    th = {p: (lx, st) for p, lx, st in A.execute('SELECT passage, lex, type_symbols FROM thread')}
    src = dict(L.execute('SELECT id, source FROM passage')); out = []; excluded = []
    for eid, d in L.execute("SELECT id, details FROM event WHERE kind='ingest' ORDER BY id"):
        pid = json.loads(d).get('passage')
        if pid not in th: continue
        if src.get(pid) in MACHINE_SOURCES: excluded.append(eid); continue
        out.append((eid, pid, [lexf[i] for i in unpack_ints(th[pid][0])], [symf[i] for i in unpack_ints(th[pid][1])]))
    meta = L.execute("SELECT value FROM meta WHERE key='estate'").fetchone(); last = L.execute('SELECT MAX(id) FROM event').fetchone()[0]
    A.close(); L.close(); return out, excluded, (meta[0] if meta else ''), last
def revision(per_root):
    """Cache identity: the particular estate (real path and creation metadata) and its revision (every experiential
    ingest event and passage id, and the last event id). A restored or replaced estate has a different identity or
    revision and is never served a stale index."""
    ps, excl, meta, last = personal_passages(per_root)
    ident = _sha(os.path.realpath(per_root) + '\n' + meta)
    return ident, _sha(json.dumps([[e, p] for e, p, _, _ in ps] + [last])), ps, excl
_HIST = {}
def acquisition(per_root, cursor=None):
    """Index of the personal experience before the cursor (an ingest event id, exclusive; None = now).
    Now: one incremental index per estate identity, extended only when its events are a prefix of the estate's
    current events, otherwise rebuilt. Historical: an index keyed by estate identity and the exact admitted events."""
    ident, rev, ps, excl = revision(per_root)
    use = [p for p in ps if cursor is None or p[0] < cursor]; ev = [(e, p) for e, p, _, _ in use]
    if cursor is None:
        c = _ACQ.get(ident)
        if c is not None and len(c['events']) <= len(ev) and c['events'] == ev[:len(c['events'])]:
            for e, p, lx, st in use[len(c['events']):]: c['index'].add_passage((p, lx, st, par_starts(lx)))
            c['events'] = ev; built = 'incremental'
        else:
            idx = Index()
            for e, p, lx, st in use: idx.add_passage((p, lx, st, par_starts(lx)))
            c = _ACQ[ident] = dict(events=ev, index=idx); built = 'rebuilt'
        idx = c['index']
    else:
        hk = (ident, _sha(json.dumps(ev))); idx = _HIST.get(hk); built = 'historical (cached)'
        if idx is None:
            idx = Index()
            for e, p, lx, st in use: idx.add_passage((p, lx, st, par_starts(lx)))
            _HIST[hk] = idx; built = 'historical (built)'
    cur = cursor if cursor is not None else ((max([ps[-1][0]] + excl) + 1) if (ps or excl) else 0)
    return idx, dict(estate_identity=ident, evidence_revision=_sha(json.dumps(ev)), passages=len(use),
                     machine_derived_excluded=sum(1 for e in excl if e < cur), cursor=cur), dict(index=built, estate_revision_now=rev)

# ------------------------------------------------------------ activation
def active(designation=None):
    """(on, entry): stage 5 is on only when the current designation entry says reciprocal 'on' for a generation whose
    designated generator is Arm A ('sym')."""
    import generation as GEN
    path = designation or GEN.DESIGNATION
    if not os.path.exists(path): return False, None
    root, cur = GEN.designated(path); g = GEN.resolve(root)
    sym = json.load(open(g['operational_generator'] + '.json'))['args'].get('head') == 'sym' if g['operational_generator'] else False
    return (cur.get('reciprocal') == 'on' and sym), dict(cur, education_root=root)

# ------------------------------------------------------------ anticipation
def anticipate(machine, context, top_symbols=5, top_literals=8, cursor=None, designation=None, require_active=True):
    """Read-only. machine: an ingest.Machine on the designated generation with its operational generator."""
    on, entry = active(designation)
    if require_active and not on: return dict(kind='abstained', reason='stage 5 anticipation is not active in the current designation', designation=entry)
    m = machine; model = m.model
    if model is None or model.arch != 'sym': return dict(kind='abstained', reason='anticipation is defined only for the Arm A generator')
    paras = m.tokens(context)
    if not paras: return dict(kind='abstained', reason='no context')
    flat, _, st, _ = m.classify(paras); flat, st = flat[:-1], st[:-1]          # continue the last paragraph
    lx = [w if w == BOUND else m.clf.fold(w) for w in flat]
    base, seal = education_base(m.edu_root if hasattr(m, 'edu_root') else m.edu.root)
    acq, ev, cache = acquisition(m.per.root, cursor); V = View(base, acq)
    ps = par_starts(lx + [None]); o = len(lx)
    keys = contexts(lx + [None], [tuple(z) for z in st] + [None], ps, o)
    x, z = model.ids(flat[-(T - 1):] if len(flat) >= T else flat, st[-(T - 1):] if len(st) >= T else st)
    with torch.no_grad(): lg = torch.log_softmax(model.net(torch.tensor([x]), torch.tensor([z])), -1)[0, -1].numpy().astype(np.float64)
    pe = sym_lift(V, keys); lmix = (1 - LAMBDA) * lg + LAMBDA * np.log(pe); lmix -= np.log(np.exp(lmix - lmix.max()).sum()) + lmix.max()
    p = np.exp(lmix); U = unk_mass(V, keys); order = np.argsort(-p)[:top_symbols]; out = []
    for zi in order:
        zz = SYMS[zi]; cands = set()
        for k in keys[:5]:
            a = V.agg(k)
            for w in list(a.cb) + (list(a.ca) if a.ca else []):
                if V.symof(w) == zz: cands.add(w)
        a6 = V.agg(keys[5]); cands |= {w for w, _ in sorted(((w, a6.get(w)) for w in list(a6.cb) + (list(a6.ca) if a6.ca else []) if V.symof(w) == zz), key=lambda t: -t[1])[:200]}
        lits = []
        for w in cands:
            pc = lit_prob(V, keys, w, zz); sup = []
            for lvl, k in enumerate(keys[:5], 1):
                ce = base.c.get(k, {}).get(w, 0); cp = acq.c.get(k, {}).get(w, 0)
                if ce or cp: sup.append(dict(level=lvl, context=list(k[1:]), education_training=ce, personal=cp))
            lits.append(dict(literal=w, conditional=pc, overall=float(p[zi]) * pc, attested=sup,
                             support=('attested in this context' if sup else 'no conserved occurrence in this context: smoothed from the class base')))
        lits.sort(key=lambda d: -d['conditional'])
        out.append(dict(symbol='/'.join(zz), generator=float(np.exp(lg[zi])), evidence=float(pe[zi]), lifted=float(p[zi]),
                        unseen_literal_conditional=float(U[zi]), literals=lits[:top_literals]))
    prov = dict(label=LABEL, generation=getattr(model, 'generation', None), generation_seal_sha256=seal, generator=model.name, generator_sha256=model.sha256,
                configuration_sha256=CONFIG_HASH, context_tokens=lx, evidence=dict(education_training_passages=len(base.passages), **ev))
    prov['anticipation_id'] = _sha(json.dumps([prov['generator_sha256'], CONFIG_HASH, lx, [list(z) for z in st], ev['evidence_revision'], ev['cursor'], ev['estate_identity'], seal]))
    state = dict(designation=dict(at=entry.get('at'), reciprocal=entry.get('reciprocal')) if entry else None, **cache)   # descriptive, not part of the anticipation
    return dict(kind='prospective', symbols=out, provenance=prov, state=state,
                note='conditional = P(literal | symbol, context); overall = P(symbol) x conditional; attested = conserved counts at each context level (education training, personal before the cursor). A literal without attested support in this context is a smoothed inference, not an occurrence.')
