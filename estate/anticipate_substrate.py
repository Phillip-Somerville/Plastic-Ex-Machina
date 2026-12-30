"""Operational anticipation through the substrate (candidate for adoption; not operational until designated).

Same interface and response shape as estate/anticipate.py (Version 0.1), computed through estate/substrate.py with
Arm A as a pem-faculty/1 faculty. Selected only when the current designation entry says anticipation: substrate.

Approved, intentional behavioural differences from Version 0.1 (and nothing else):
  1. Historical cursors after teaching: evidence uses each admitted passage's type symbols as they stood at the
     cursor (thread history replayed by event); Version 0.1 used current symbols. Where any admitted passage has a
     reassignment, the evidence revision (and so the anticipation id) binds those symbols; otherwise it is the
     Version 0.1 revision, unchanged.
  2. Literals of exactly equal conditional probability are ordered by literal (deterministic); Version 0.1 used set order.
  3. A context anticipated at a historical cursor is classified with the instruction state of that cursor.
  4. state.implementation names this path (state is descriptive and not part of the anticipation).
"""
import os, json, hashlib, collections
from collections import OrderedDict
import numpy as np
import anticipate as V01
import substrate as S, faculty as FA
from substrate import (Index, View, contexts, sym_lift, lit_prob, unk_mass, total_bits, word_prob_only, implied_symbol, par_starts,
                       BOUND, LN2, SYMS, SYM_IX, K, ALPHA, LQ, NCP, D_ABS, LAMBDA, canon, _SRC, CORE_SHA256, _sha)
T = 64
CONFIG, CONFIG_HASH, LABEL, MACHINE_SOURCES, active = V01.CONFIG, V01.CONFIG_HASH, V01.LABEL, V01.MACHINE_SOURCES, V01.active
assert CORE_SHA256 == V01.CORE_SHA256, 'substrate core differs from the sealed operational core'
IMPLEMENTATION = 'substrate (pem-substrate/1) with Arm A through pem-faculty/1'
LIMITS = dict(max_personal=4, max_historical=8)
_ACQ = OrderedDict(); _HIST = OrderedDict()

def education_base(edu_root): return S.education_base(edu_root)
def personal_passages(per_root):
    """Version 0.1 shape: [(event, passage, lexemes, current type symbols)], excluded event ids, meta, last event."""
    ps, excl, meta, last = S.personal_history(per_root)
    return [(p['event'], p['passage'], p['lex'], p['states'][-1][1]) for p in ps], excl, meta, last
def _bound(d, n):
    while len(d) > n: d.popitem(last=False)
def acquisition(per_root, cursor=None):
    ps, excl, meta, last = S.personal_history(per_root)
    ident = _sha(os.path.realpath(per_root) + '\n' + meta)
    rev_now = _sha(json.dumps([[p['event'], p['passage']] for p in ps] + [last]))
    use = [(p, S._state_at(p, cursor)) for p in ps if cursor is None or p['event'] < cursor]
    ev = [(p['event'], p['passage']) for p, _ in use]
    reassigned = any(len(p['states']) > 1 and any(e is not None and (cursor is None or e < cursor) for e, _ in p['states'][1:]) for p, _ in use)
    sig = [(p['event'], p['passage'], _sha(json.dumps([list(z) for z in st]))) for p, st in use]
    revision = _sha(json.dumps([[e, pid, h] for e, pid, h in sig])) if reassigned else _sha(json.dumps(ev))
    if cursor is None:
        c = _ACQ.get(ident)
        if c is not None and len(c['sig']) <= len(sig) and c['sig'] == sig[:len(c['sig'])]:
            for p, st in use[len(c['sig']):]: c['index'].add_passage((p['passage'], p['lex'], st, par_starts(p['lex'])))
            c['sig'] = sig; built = 'incremental'; _ACQ.move_to_end(ident)
        else:
            idx = Index()
            for p, st in use: idx.add_passage((p['passage'], p['lex'], st, par_starts(p['lex'])))
            c = _ACQ[ident] = dict(sig=sig, index=idx); built = 'rebuilt'; _bound(_ACQ, LIMITS['max_personal'])
        idx = c['index']
    else:
        hk = (ident, _sha(json.dumps(sig))); idx = _HIST.get(hk); built = 'historical (cached)'
        if idx is None:
            idx = Index()
            for p, st in use: idx.add_passage((p['passage'], p['lex'], st, par_starts(p['lex'])))
            _HIST[hk] = idx; built = 'historical (built)'; _bound(_HIST, LIMITS['max_historical'])
        else: _HIST.move_to_end(hk)
    cur = cursor if cursor is not None else ((max([ps[-1]['event']] + excl) + 1) if (ps or excl) else 0)
    return idx, dict(estate_identity=ident, evidence_revision=revision, passages=len(use), machine_derived_excluded=sum(1 for e in excl if e < cur), cursor=cur), \
           dict(index=built, estate_revision_now=rev_now)

def taught_at(per_root, cursor):
    """{form: (sem, syn)} as instruction stood before the cursor: each teach event's applied symbol, in event order,
    over the same forms assimilation targets (form, plural, form's, plural'). Used to classify a historical context."""
    import sqlite3
    from teach import plural
    L = sqlite3.connect(f'file:{per_root}/literal.sqlite?mode=ro', uri=True); out = {}
    for eid, d in L.execute("SELECT id, details FROM event WHERE kind='teach' ORDER BY id"):
        if cursor is not None and eid >= cursor: break
        d = json.loads(d); ap = (d.get('assimilated') or {}).get('applied'); f = d.get('form')
        if not ap or not f: continue
        sem, syn = ap.split('/', 1)
        out.update({f: (sem, syn), plural(f): (sem, 'NNS'), f + "'s": (sem, 'NN.gen'), plural(f) + "'": (sem, 'NN.gen')})
    L.close(); return out

class _MachineFaculty(FA.FrozenFaculty):
    """Arm A as already loaded by the machine, through the contract (no second load)."""
    def __init__(self, model):
        self.m = model; inv = [None] * len(model.sym)
        for z, i in model.sym.items(): inv[i] = list(z)
        self.inv = hashlib.sha256(json.dumps(inv).encode()).hexdigest()

def anticipate(machine, context, top_symbols=5, top_literals=8, cursor=None, designation=None, require_active=True):
    on, entry = active(designation)
    if require_active and not on: return dict(kind='abstained', reason='stage 5 anticipation is not active in the current designation', designation=entry)
    m = machine; model = m.model
    if model is None or model.arch != 'sym': return dict(kind='abstained', reason='anticipation is defined only for the Arm A generator')
    paras = m.tokens(context)
    if not paras: return dict(kind='abstained', reason='no context')
    if cursor is None: flat, _, st, _ = m.classify(paras)
    else:                                          # classify the context with the instruction state of the cursor
        live = m.instructed; m.instructed = lambda: taught_at(m.per.root, cursor)
        try: flat, _, st, _ = m.classify(paras)
        finally: m.instructed = live
    flat, st = flat[:-1], st[:-1]
    lx = [w if w == BOUND else m.clf.fold(w) for w in flat]
    base, seal = education_base(m.edu_root if hasattr(m, 'edu_root') else m.edu.root)
    acq, ev, cache = acquisition(m.per.root, cursor); V = View(base, acq)
    ps = par_starts(lx + [None]); keys = contexts(lx + [None], [tuple(z) for z in st] + [None], ps, len(lx))
    ctx = dict(forms=flat, lexemes=lx, symbols=[tuple(z) for z in st], keys=keys)
    fac = _MachineFaculty(model); sub = S.Substrate(m.edu.root, m.per.root, m)
    FA.check_compatible(fac.declaration(), sub.declaration())
    res = fac.predict(FA.request(sub.declaration(), ctx, ev, reads_literals=False))
    if res.get('abstained'): return dict(kind='abstained', reason=res['abstained'])
    lg = FA.validate_logp(res['logp'])
    pe = sym_lift(V, keys); lmix = (1 - LAMBDA) * lg + LAMBDA * np.log(pe); lmix -= np.log(np.exp(lmix - lmix.max()).sum()) + lmix.max()
    p = np.exp(lmix); U = unk_mass(V, keys); order = np.argsort(-p)[:top_symbols]; out = []
    for zi in order:
        lits = [dict(literal=l['literal'], conditional=l['conditional'], overall=float(p[zi]) * l['conditional'], attested=l['attested'], support=l['support'])
                for l in sub.literals(V, base, acq, keys, SYMS[zi], top_literals)]
        out.append(dict(symbol='/'.join(SYMS[zi]), generator=float(np.exp(lg[zi])), evidence=float(pe[zi]), lifted=float(p[zi]),
                        unseen_literal_conditional=float(U[zi]), literals=lits))
    prov = dict(label=LABEL, generation=getattr(model, 'generation', None), generation_seal_sha256=seal, generator=model.name, generator_sha256=model.sha256,
                configuration_sha256=CONFIG_HASH, context_tokens=lx, evidence=dict(education_training_passages=len(base.passages), **ev))
    prov['anticipation_id'] = _sha(json.dumps([prov['generator_sha256'], CONFIG_HASH, lx, [list(z) for z in st], ev['evidence_revision'], ev['cursor'], ev['estate_identity'], seal]))
    state = dict(designation=dict(at=entry.get('at'), reciprocal=entry.get('reciprocal')) if entry else None, **cache, implementation=IMPLEMENTATION)
    return dict(kind='prospective', symbols=out, provenance=prov, state=state,
                note='conditional = P(literal | symbol, context); overall = P(symbol) x conditional; attested = conserved counts at each context level (education training, personal before the cursor). A literal without attested support in this context is a smoothed inference, not an occurrence.')
