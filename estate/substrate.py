"""Plastic Ex Machina substrate: model-independent interrogation of conserved experience (work package B1).

Contract version pem-substrate/1. No numerical faculty, no torch. Read-only on every estate and generation.

Provides, at a context and an evidence cursor:
  - evidence: the education training partition (956 passages) plus the experiential personal passages before the
    cursor, with machine-derived passages excluded; threads as they stood at the cursor (teaching history replayed);
  - distributions: the conserved symbolic distribution p_E(z), the conditional literal distribution P(w | z, context)
    under the sealed ladder, and the unseen-literal mass within each symbol;
  - attested support: conserved counts of each literal at each ladder context, by estate;
  - availability: occurrences of a literal through the explorer's constrained open slot (?w).
Faculties (estate/faculty.py) supply log p(z); combine() applies the sealed lift and resolution.

The block between the CORE markers is the sealed resolver code, copied verbatim from estate/anticipate.py (itself
bound to experiments/extractive/extract.py by gate A1); its hash must equal anticipate.CORE_SHA256.
Derivation: v1 only (the frozen derivation Arm A was trained on). Normalised lexical identity is a derived
convenience, never a claim of semantic equivalence.
"""
import os, json, math, hashlib, sqlite3, collections
from collections import OrderedDict
import numpy as np
from store import unpack_ints
import eligibility as EL
CONTRACT = 'pem-substrate/1'; DERIVATION = 'v1'
D_ABS, LAMBDA = 0.75, 0.5
EDGE, BOUND = '#', '</p>'
LN2 = math.log(2)
import paths as _PATHS; MAPS = _PATHS.anticipate_maps()   # PEM_ANTICIPATE_MAPS, else the estates directory (paths.py)
_M = None
def _maps():
    global _M
    if _M is None: _M = json.load(open(MAPS))
    return _M
SYMS = [tuple(z) for z in _maps()['symbols']]; K = len(SYMS); SYM_IX = {z: i for i, z in enumerate(SYMS)}
INVENTORY_SHA256 = hashlib.sha256(json.dumps([list(z) for z in SYMS]).encode()).hexdigest()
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
MACHINE_SOURCES = ('dialogue:machine',)
def _sha(b): return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
def _ro(p): return sqlite3.connect(f'file:{p}?mode=ro', uri=True)
def canon(z):
    """Symbol index as Arm A's maps.json maps it: the symbol, else ('unknown', syn), else index 0."""
    z = tuple(z); i = SYM_IX.get(z)
    if i is None: i = SYM_IX.get(('unknown', z[1]), 0)
    return i
def par_starts(lx):
    start, ps = 0, []
    for o, w in enumerate(lx):
        ps.append(start)
        if w == BOUND: start = o + 1
    return ps
def normalised(form):
    """Derived lexical identity (folded; enclosing quotes and a bare trailing apostrophe stripped). A retrieval
    convenience only: it does NOT assert semantic equivalence, and the exact literal form is always kept beside it."""
    return form.lower().strip("'\u2018\u2019\"\u201c\u201d")

# ------------------------------------------------------------ bounded evidence cache
class EvidenceCache:
    """Explicit limits: the education base (keyed by generation seal; one held), current personal indices (keyed by
    estate identity) and historical indices (keyed by estate identity and the exact admitted thread states), each LRU
    with an entry limit, plus a shared token budget over all personal and historical indices. Eviction never changes
    an answer: an evicted index is rebuilt exactly from the conserved estate on next use."""
    def __init__(self, max_personal=4, max_historical=8, max_tokens=5_000_000):
        self.limits = dict(max_personal=max_personal, max_historical=max_historical, max_tokens=max_tokens)
        self.base = OrderedDict(); self.personal = OrderedDict(); self.historical = OrderedDict(); self.log = collections.Counter()
    def _tokens(self): return sum(v.tokens for v in self.personal.values()) + sum(v.tokens for v in self.historical.values())
    def _trim(self):
        while len(self.base) > 1: self.base.popitem(last=False); self.log['evicted_base'] += 1
        while len(self.personal) > self.limits['max_personal']: self.personal.popitem(last=False); self.log['evicted_personal'] += 1
        while len(self.historical) > self.limits['max_historical']: self.historical.popitem(last=False); self.log['evicted_historical'] += 1
        while self._tokens() > self.limits['max_tokens'] and (self.historical or self.personal):
            (self.historical or self.personal).popitem(last=False); self.log['evicted_budget'] += 1
    def get(self, table, key, build):
        t = getattr(self, table)
        if key in t: t.move_to_end(key); self.log['hit_' + table] += 1; return t[key], 'cached'
        v = build(); t[key] = v; self.log['built_' + table] += 1; self._trim(); return v, 'built'
    def state(self):
        return dict(limits=self.limits, held=dict(base=len(self.base), personal=len(self.personal), historical=len(self.historical)),
                    tokens_held=self._tokens(), counters=dict(self.log))
CACHE = EvidenceCache()

# ------------------------------------------------------------ conserved threads, as they stood at a cursor
def education_threads(edu_root):
    A = _ro(os.path.join(edu_root, 'associative.sqlite')); L = _ro(os.path.join(edu_root, 'literal.sqlite'))
    lexf = dict(A.execute('SELECT id, form FROM lexeme')); symf = {i: (s, y) for i, s, y in A.execute('SELECT id, sem, syn FROM symbol')}
    th = {p: (lx, st) for p, lx, st in A.execute('SELECT passage, lex, type_symbols FROM thread')}
    out = [(pid, [lexf[i] for i in unpack_ints(th[pid][0])], [symf[i] for i in unpack_ints(th[pid][1])]) for pid, split in L.execute('SELECT id, split FROM passage ORDER BY rowid') if split == 'train']
    A.close(); L.close(); return out
def education_base(edu_root, cache=CACHE):
    seal = _sha(open(os.path.join(edu_root, 'FROZEN.json'), 'rb').read())
    def build():
        b = Index()
        for pid, lx, st in education_threads(edu_root): b.add_passage((pid, lx, st, par_starts(lx)))
        return b
    return cache.get('base', seal, build)[0], seal
def personal_history(per_root):
    """Every experiential passage in ingest-event order, with its thread's type symbols at ingestion and each later
    reassignment (thread_history) bound to the teach event that caused it.
    Returns (passages, machine_excluded_event_ids, estate meta, last event id)."""
    A = _ro(os.path.join(per_root, 'associative.sqlite')); L = _ro(os.path.join(per_root, 'literal.sqlite'))
    lexf = dict(A.execute('SELECT id, form FROM lexeme')); symf = {i: (s, y) for i, s, y in A.execute('SELECT id, sem, syn FROM symbol')}
    th = {p: (lx, st) for p, lx, st in A.execute('SELECT passage, lex, type_symbols FROM thread')}
    has = A.execute("SELECT name FROM sqlite_master WHERE name='thread_history'").fetchone()
    hist = A.execute('SELECT rowid, passage, type_symbols, superseded_at, reason FROM thread_history ORDER BY rowid').fetchall() if has else []
    events = L.execute('SELECT id, at, kind, details FROM event ORDER BY id').fetchall(); el = EL.eligible(L)   # fail-closed eligibility (I5)
    teach_events = [(e, at, json.loads(d)) for e, at, k, d in events if k == 'teach']
    by_pass = collections.defaultdict(list)
    for _, pid, old, at, note in hist:
        form = note.split(': ', 1)[1].split(' -> ')[0] if note and ': ' in note else None
        te = next((e for e, tat, d in teach_events if d.get('form') == form and tat >= at), None)
        by_pass[pid].append((te, old))
    out, excluded = [], []
    for eid, at, k, d in events:
        if k != 'ingest': continue
        pid = json.loads(d).get('passage')
        if pid not in th: continue
        if pid not in el: excluded.append(eid); continue
        lx = [lexf[i] for i in unpack_ints(th[pid][0])]; cur = [symf[i] for i in unpack_ints(th[pid][1])]
        ch = by_pass.get(pid, [])
        states = []                       # [(effective from event, type symbols)]: at ingestion, then each reassignment
        if ch:
            seq = [ [symf[i] for i in unpack_ints(old)] for te, old in ch ] + [cur]
            states = [(eid, seq[0])] + [(ch[j][0], seq[j + 1]) for j in range(len(ch))]
        else: states = [(eid, cur)]
        out.append(dict(event=eid, passage=pid, lex=lx, states=states))
    meta = L.execute("SELECT value FROM meta WHERE key='estate'").fetchone(); last = L.execute('SELECT MAX(id) FROM event').fetchone()[0]
    A.close(); L.close(); return out, excluded, (meta[0] if meta else ''), last
def _state_at(p, cursor):
    st = p['states'][0][1]
    for e, s in p['states'][1:]:
        if e is not None and (cursor is None or e < cursor): st = s
    return st
def personal_evidence(per_root, cursor=None, cache=CACHE):
    """Index of experiential passages ingested before the cursor (event id, exclusive; None = now), each with its
    type symbols as they stood at the cursor."""
    ps, excl, meta, last = personal_history(per_root)
    ident = _sha(os.path.realpath(per_root) + '\n' + meta)
    use = [(p, _state_at(p, cursor)) for p in ps if cursor is None or p['event'] < cursor]
    snap = _sha(json.dumps([[p['event'], p['passage'], [list(z) for z in st]] for p, st in use]))
    def build():
        idx = Index()
        for p, st in use: idx.add_passage((p['passage'], p['lex'], st, par_starts(p['lex'])))
        return idx
    idx, how = cache.get('personal' if cursor is None else 'historical', (ident, snap), build)
    cur = cursor if cursor is not None else ((max([ps[-1]['event']] + excl) + 1) if (ps or excl) else 0)
    return idx, dict(estate_identity=ident, evidence_revision=snap, passages=len(use), machine_derived_excluded=sum(1 for e in excl if e < cur), cursor=cur), how

# ------------------------------------------------------------ the substrate
class Substrate:
    def __init__(self, edu_root, per_root, classifier_machine=None, cache=CACHE):
        """classifier_machine: an ingest.Machine used only to tokenise and classify text contexts (no faculty needed);
        omit it to pass pre-classified contexts."""
        self.edu_root, self.per_root, self.m, self.cache = edu_root, per_root, classifier_machine, cache
    def declaration(self):
        return dict(contract=CONTRACT, derivation=DERIVATION, inventory_sha256=INVENTORY_SHA256, inventory_size=K, core_sha256=CORE_SHA256,
                    ladder='six-level joint-provenance', D=D_ABS, lift_lambda=LAMBDA, education_evidence='training partition',
                    personal_evidence='experiential ingest events before the cursor; machine-derived excluded; threads as at the cursor',
                    evidence_eligibility=EL.POLICY)
    def context(self, text=None, forms=None, symbols=None):
        if text is not None:
            if self.m is None: raise ValueError('a text context needs a classifier; pass forms and symbols instead')
            paras = self.m.tokens(text)
            if not paras: return None
            flat, _, st, _ = self.m.classify(paras); flat, st = flat[:-1], st[:-1]
        else: flat, st = list(forms), [tuple(z) for z in symbols]
        lx = [w if w == BOUND else w.lower() for w in flat]
        ps = par_starts(lx + [None]); keys = contexts(lx + [None], [tuple(z) for z in st] + [None], ps, len(lx))
        return dict(forms=flat, lexemes=lx, symbols=[tuple(z) for z in st], keys=keys)
    def view(self, cursor=None):
        base, seal = education_base(self.edu_root, self.cache); acq, ev, how = personal_evidence(self.per_root, cursor, self.cache)
        return View(base, acq), base, acq, dict(generation_seal_sha256=seal, education_training_passages=len(base.passages), **ev), how
    def support(self, base, acq, keys, w):
        out = []
        for lvl, k in enumerate(keys[:5], 1):
            ce = base.c.get(k, {}).get(w, 0); cp = acq.c.get(k, {}).get(w, 0)
            if ce or cp: out.append(dict(level=lvl, context=list(k[1:]), education_training=ce, personal=cp))
        return out
    def literals(self, V, base, acq, keys, z, top):
        cands = set()
        for k in keys[:5]:
            a = V.agg(k)
            for w in list(a.cb) + (list(a.ca) if a.ca else []):
                if V.symof(w) == z: cands.add(w)
        a6 = V.agg(keys[5]); cands |= {w for w, _ in sorted(((w, a6.get(w)) for w in list(a6.cb) + (list(a6.ca) if a6.ca else []) if V.symof(w) == z), key=lambda t: -t[1])[:200]}
        lits = []
        for w in cands:
            pc = lit_prob(V, keys, w, z); sup = self.support(base, acq, keys, w)
            lits.append(dict(literal=w, normalised=normalised(w), conditional=pc, attested=sup,
                             support=('attested in this context' if sup else 'no conserved occurrence in this context: smoothed from the class base')))
        lits.sort(key=lambda d: (-d['conditional'], d['literal'])); return lits[:top]
    def distribution(self, ctx, cursor=None, top_symbols=5, top_literals=8):
        """Model-independent: the conserved symbolic distribution and literal resolution at a context."""
        V, base, acq, ev, how = self.view(cursor); keys = ctx['keys']; pe = sym_lift(V, keys); U = unk_mass(V, keys)
        order = sorted(range(K), key=lambda i: (-pe[i], i))[:top_symbols]
        syms = [dict(symbol='/'.join(SYMS[i]), evidence=float(pe[i]), unseen_literal_conditional=float(U[i]), literals=self.literals(V, base, acq, keys, SYMS[i], top_literals)) for i in order]
        return dict(kind='substrate distribution', symbols=syms, evidence_sum=float(pe.sum()), provenance=dict(substrate=self.declaration(), context_lexemes=ctx['lexemes'], evidence=ev),
                    state=dict(index=how, cache=self.cache.state()))
    def availability(self, literal):
        import explore as EX
        ex = EX.Explorer(self.edu_root, self.per_root)
        n = {e: len(ex.explore('?' + literal, estates=(e,), variable_depth=False, top=10 ** 9, certify=False).levels[0]['windows']) for e in ('education', 'personal')}
        return dict(literal=literal, probe='?w (constrained open slot; boundary-complete)', occurrences=n)
    # ---------------- faculty combination (sealed lift and resolution)
    def combine(self, faculty, ctx, cursor=None, top_symbols=5, top_literals=8):
        import faculty as FA
        dec = faculty.declaration(); FA.check_compatible(dec, self.declaration())
        V, base, acq, ev, how = self.view(cursor)
        req = FA.request(self.declaration(), ctx, ev, reads_literals=dec['reads_literals'])
        res = faculty.predict(req)
        if res.get('abstained'): return dict(kind='abstained', reason=res['abstained'], faculty=dec)
        lg = FA.validate_logp(res['logp'])
        keys = ctx['keys']; pe = sym_lift(V, keys); U = unk_mass(V, keys)
        if dec['uses_substrate_evidence']:
            lmix = lg.copy(); lift = 'not applied: the faculty is itself derived from substrate evidence (no double counting)'
        else:
            lmix = (1 - LAMBDA) * lg + LAMBDA * np.log(pe); lmix -= np.log(np.exp(lmix - lmix.max()).sum()) + lmix.max(); lift = f'sealed lift, lambda = {LAMBDA}'
        p = np.exp(lmix); order = np.argsort(-p)[:top_symbols]; out = []
        for zi in order:
            zz = SYMS[zi]; lits = self.literals(V, base, acq, keys, zz, top_literals)
            for l in lits: l['overall'] = float(p[zi]) * l['conditional']
            out.append(dict(symbol='/'.join(zz), generator=float(np.exp(lg[zi])), evidence=float(pe[zi]), lifted=float(p[zi]), unseen_literal_conditional=float(U[zi]), literals=lits))
        prov = dict(label='prospective, derived (not recall)', substrate=self.declaration(), faculty=dec, lift=lift, context_lexemes=ctx['lexemes'], evidence=ev)
        prov['anticipation_id'] = _sha(json.dumps([dec['model_sha256'], CORE_SHA256, ctx['lexemes'], [list(z) for z in ctx['symbols']], ev['evidence_revision'], ev['cursor'], ev['estate_identity'], ev['generation_seal_sha256'], lift]))
        return dict(kind='prospective', symbols=out, provenance=prov, state=dict(index=how, cache=self.cache.state()))
