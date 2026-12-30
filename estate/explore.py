"""Exploratory interrogation of the conserved procedural threads (read-only; operation, not training).

The iterator certifies; the threads are the substrate of exploration. This module adds nothing to any estate:
it opens every database read-only, builds a transient in-memory view of the aligned threads, and answers
symbolic configurations with continuations that actually occur in conserved experience.

Operations
 1 configuration grammar   slots (string form, space separated):
        word              literal lexeme (case-folded form)
        T:sem/syn         type symbol;            T:sem/*  T:*/syn  partial type symbol
        O:sem/syn         occurrence symbol (retrospective only); O:sem/*  O:*/syn
        *                 any one token in the paragraph
        ~k-m              bounded gap of k..m tokens (k, m >= 0)
        #                 paragraph edge (outside the paragraph; only at either end)
        ?  or ?SLOT       open slot to report (optionally constrained by one slot, e.g. ?T:*/NN)
 2 transient view          aligned arrays from conserved threads; rebuilt on demand; never stored
 3 matching                vectorised, anchored on the most selective concrete slot
 4 branch enumeration      fillers of the open slots (joint tuples), continuation trees, variable context depth
 5 read-only results       count, depth, support by estate and evidential kind, provenance, certified literals
 6 prospective guard       prospective interrogation: as of a cursor, type symbols only, nothing right of an open slot

Joint provenance: every branch carries the windows (actual conserved positions) that support it. A continuation is
extended only from those windows, so every reported path is a sequence that occurs, never a conjunction of
separately supported fragments.

Prospective cursor: (personal passage id, token position) or a timestamp. A prospective view contains the education
estate (frozen) and the personal passages ingested at or before the cursor (by insertion order). Their type symbols are
restored to the version current at the cursor: a thread revision (reinterpretation, instruction) whose supersession
time is at or after the cursor time is undone using thread_history. Supersession times have one-second resolution;
a revision in the cursor's second is treated as later (it may be dropped, it can never leak). Within the cursor's own
passage only tokens before the cursor position are visible. Occurrence symbols are never visible prospectively.
"""
import os, sys, sqlite3, json, re, collections, datetime
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from store import unpack_ints
import iterator as I, eligibility as EL

PAD = 64                                   # sentinel padding; the widest window is PAD tokens
BOUND = '</p>'

def ro(path): return sqlite3.connect(f'file:{path}?mode=ro', uri=True)
def ts(s): return datetime.datetime.strptime(s, '%Y-%m-%dT%H:%M:%S%z')

# ------------------------------------------------------------------ 1. configuration grammar
SLOT = re.compile(r'^(?:(?P<open>\?)(?P<inner>.*)|(?P<any>\*)|(?P<edge>#)|~(?P<k>\d+)-(?P<m>\d+)|(?P<lay>[TO]):(?P<sem>[^/]+)/(?P<syn>.+)|(?P<lit>.+))$')
def parse_slot(tok):
    g = SLOT.match(tok)
    if not g: raise ValueError(f'bad slot {tok!r}')
    if g['open'] is not None:
        inner = parse_slot(g['inner']) if g['inner'] else None
        if inner and inner['kind'] in ('open', 'gap', 'edge'): raise ValueError('an open slot may carry one token constraint only')
        return dict(kind='open', constraint=inner)
    if g['any']: return dict(kind='any')
    if g['edge']: return dict(kind='edge')
    if g['k'] is not None:
        k, m = int(g['k']), int(g['m'])
        if m < k: raise ValueError('gap ~k-m needs k <= m')
        return dict(kind='gap', k=k, m=m)
    if g['lay']:
        return dict(kind='sym', layer='type' if g['lay'] == 'T' else 'occ', sem=None if g['sem'] == '*' else g['sem'], syn=None if g['syn'] == '*' else g['syn'])
    return dict(kind='lit', form=g['lit'])
def parse(config):
    slots = [parse_slot(t) for t in config.split()] if isinstance(config, str) else list(config)
    if not any(s['kind'] == 'open' for s in slots): raise ValueError('a configuration needs at least one open slot ?')
    inner = [i for i, s in enumerate(slots) if s['kind'] != 'edge']
    if not inner: raise ValueError('a configuration needs a slot inside the paragraph')
    if any(s['kind'] == 'edge' for s in slots[inner[0]:inner[-1] + 1]): raise ValueError('edges # may stand only at either end')
    if slots[0]['kind'] == 'gap' or slots[-1]['kind'] == 'gap': raise ValueError('a gap may not stand at either end')
    return slots
def slot_str(s):
    k = s['kind']
    if k == 'open': return '?' + (slot_str(s['constraint']) if s['constraint'] else '')
    if k == 'any': return '*'
    if k == 'edge': return '#'
    if k == 'gap': return '~%d-%d' % (s['k'], s['m'])
    if k == 'sym': return '%s:%s/%s' % ('T' if s['layer'] == 'type' else 'O', s['sem'] or '*', s['syn'] or '*')
    return s['form']
def config_str(slots): return ' '.join(slot_str(s) for s in slots)
def uses_occ(s): return (s['kind'] == 'sym' and s['layer'] == 'occ') or (s['kind'] == 'open' and s['constraint'] is not None and uses_occ(s['constraint']))

# ------------------------------------------------------------------ 2. transient view
class View:
    """Aligned token arrays, padded with boundary sentinels. Built from token lists (controlled estates, tests) or from
    estates (Explorer). Global ids: lexeme strings and symbol strings are unified across estates."""
    def __init__(self, records, lexemes, symbols, retrospective):
        # records: iterable of dict(estate, passage, kind, lex[list of lexeme strings], typ[list of 'sem/syn'], occ[list or None], start)
        self.lexemes = list(lexemes); self.lex_ix = {f: i for i, f in enumerate(self.lexemes)}
        self.symbols = list(symbols); self.sym_ix = {z: i for i, z in enumerate(self.symbols)}
        self.retrospective = retrospective
        L, T, O, E, P, Off, K, Para = [], [], [], [], [], [], [], []
        self.passages = []; self.estates = []; para = 0
        def pad(n):
            L.append(np.full(n, -1)); T.append(np.full(n, -1)); O.append(np.full(n, -1)); E.append(np.full(n, -1)); P.append(np.full(n, -1))
            Off.append(np.full(n, -1)); K.append(np.full(n, -1)); Para.append(np.full(n, -1))
        pad(PAD)
        for r in records:
            lx = np.asarray(r['lex'], np.int64); n = len(lx)
            if n == 0: continue
            pi = len(self.passages); self.passages.append((r['estate'], r['passage'])); bnd = lx == self.lex_ix.get(BOUND, -2)
            pid = np.where(bnd, -1, para + np.concatenate([[0], np.cumsum(bnd)[:-1]])); para += int(bnd.sum()) + 1
            L.append(lx); T.append(np.asarray(r['typ'], np.int64)); O.append(np.asarray(r['occ'], np.int64) if r.get('occ') is not None else np.full(n, -1))
            E.append(np.full(n, r['estate_id'])); P.append(np.full(n, pi)); Off.append(np.arange(r.get('start', 0), r.get('start', 0) + n)); K.append(np.full(n, r['kind_id']))
            Para.append(pid); pad(PAD)
        cat = lambda xs: np.concatenate(xs).astype(np.int64)
        self.lex, self.typ, self.occ, self.est, self.pas, self.off, self.kind, self.para = map(cat, (L, T, O, E, P, Off, K, Para))
        self.N = len(self.lex); self._mask = {}
        sem = np.array([z.split('/', 1)[0] for z in self.symbols] + ['']); syn = np.array([z.split('/', 1)[1] if '/' in z else '' for z in self.symbols] + [''])
        self.sym_sem, self.sym_syn = sem, syn
        self.punct = np.array([z.startswith('punct/') or z.endswith('/PH') for z in self.symbols] + [False])

    def mask(self, s):
        key = slot_str(s)
        if key in self._mask: return self._mask[key]
        inpara = self.para >= 0
        if s['kind'] in ('any', 'open') and (s['kind'] == 'any' or s['constraint'] is None): m = inpara
        elif s['kind'] == 'open': m = self.mask(s['constraint'])
        elif s['kind'] == 'lit':
            i = self.lex_ix.get(s['form']); m = (self.lex == i) & inpara if i is not None else np.zeros(self.N, bool)
        elif s['kind'] == 'sym':
            if s['layer'] == 'occ' and not self.retrospective: raise PermissionError('occurrence symbols are retrospective only')
            ok = np.ones(len(self.symbols), bool)
            if s['sem']: ok &= self.sym_sem[:-1] == s['sem']
            if s['syn']: ok &= self.sym_syn[:-1] == s['syn']
            arr = self.typ if s['layer'] == 'type' else self.occ
            m = np.zeros(self.N, bool); v = arr >= 0; m[v] = ok[arr[v]]; m &= inpara
        else: raise ValueError(s)
        self._mask[key] = m; return m

# ------------------------------------------------------------------ 3. matching
def match(view, slots):
    """All windows of the configuration: int array (W, len(slots)) of positions; a gap slot's column holds the
    position of its first covered token (or of the next slot when empty) and is informational only."""
    n = len(slots); conc = [i for i, s in enumerate(slots) if s['kind'] in ('lit', 'sym') or (s['kind'] == 'open' and s['constraint'])]
    inner = [i for i, s in enumerate(slots) if s['kind'] != 'edge']
    if conc: a = min(conc, key=lambda i: int(view.mask(slots[i]).sum()))
    else: a = next(i for i in inner if slots[i]['kind'] != 'gap')
    P = np.flatnonzero(view.mask(slots[a]) if slots[a]['kind'] != 'open' or slots[a]['constraint'] else view.para >= 0)
    P = P[(P >= PAD) & (P < view.N - PAD)]
    win = np.full((len(P), n), -1, np.int64); win[:, a] = P; anchor_para = view.para[P]
    def ok(cols_pos, s, ap):
        if s['kind'] == 'edge': return view.para[cols_pos] != ap
        return view.mask(s)[cols_pos] & (view.para[cols_pos] == ap)
    for direction in (+1, -1):
        idx = list(range(a + 1, n)) if direction > 0 else list(range(a - 1, -1, -1))
        cur = win[:, a].copy()
        for i in idx:
            s = slots[i]
            if s['kind'] == 'gap':
                reps, cur_new, ap_new = [], [], []
                for g in range(s['k'], s['m'] + 1):
                    reps.append(np.arange(len(win))); cur_new.append(cur + direction * g)
                r = np.concatenate(reps); first = cur[r] + direction; win = win[r]; anchor_para = anchor_para[r]; cur = np.concatenate(cur_new)
                win[:, i] = np.where(cur == first - direction, cur + direction, first)   # first covered token (next slot when empty)
                # every covered token must be inside the paragraph (a gap never crosses an edge)
                continue
            cur = cur + direction
            if len(cur) and (cur.min() < 0 or cur.max() >= view.N): raise ValueError('window wider than the padding allows')
            keep = ok(cur, s, anchor_para)
            win, cur, anchor_para = win[keep], cur[keep], anchor_para[keep]; win[:, i] = cur
    # gaps: covered tokens lie between in-paragraph neighbours and so are in the paragraph unless an edge follows the gap,
    # which the grammar forbids (edges only at the ends, gaps never at the ends)
    return win

# ------------------------------------------------------------------ 4/5. branches and results
class Explorer:
    """Read-only exploration over an education estate and, optionally, a personal estate."""
    def __init__(self, education_root=None, personal_root=None, view=None, education_splits=None):
        """education_splits: None = every conserved education passage; e.g. ('train',) keeps held-out passages out."""
        self.edu_root, self.per_root = education_root, personal_root; self._edu = None; self._fixed = view
        self.education_splits = tuple(education_splits) if education_splits else None
    # ---- estate loading (read-only)
    def _estate_records(self, root, estate, as_of=None, retrospective=True, lex_glob=None, sym_glob=None):
        A = ro(os.path.join(root, 'associative.sqlite')); Lt = ro(os.path.join(root, 'literal.sqlite'))
        lexrev = {i: f for i, f in A.execute('SELECT id, form FROM lexeme')}
        symrev = {i: '%s/%s' % (s, y) for i, s, y in A.execute('SELECT id, sem, syn FROM symbol')}
        prow = {p: (r, ing) for r, p, ing in Lt.execute('SELECT rowid, id, ingested FROM passage')}
        split = dict(Lt.execute('SELECT id, split FROM passage')) if estate == 'education' and self.education_splits else None
        tables = {t for (t,) in Lt.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        atables = {t for (t,) in A.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        # evidential kinds: 1 current instruction, 2 superseded instruction, 0 experience
        kinds = {}
        if 'instruction' in tables:
            ins = list(Lt.execute('SELECT id, definition_passage, superseded_by, at FROM instruction'))
            by = {i: (d, s, at) for i, d, s, at in ins}
            for i, d, s, at in ins:
                if d is None: continue
                if as_of is None: cur = s is None
                else:
                    sup_after = True
                    if s is not None:
                        sd, _, sat = by[s]
                        sup_after = (prow[sd][0] > as_of['rowid']) if sd in prow else (ts(sat) >= as_of['time'])
                    cur = s is None or sup_after
                kinds[d] = 1 if cur else 2
        hist = collections.defaultdict(list)
        if as_of is not None and 'thread_history' in atables:
            for rid, p, st, at in A.execute('SELECT rowid, passage, type_symbols, superseded_at FROM thread_history'):
                if ts(at) >= as_of['time']: hist[p].append((rid, st))
        recs = []
        el = EL.eligible(Lt)                                 # experiential evidence only (I5); fail-closed policy
        for p, lx, so, st in A.execute('SELECT passage, lex, occ_symbols, type_symbols FROM thread'):
            if p not in el: continue
            if split is not None and split.get(p) not in self.education_splits: continue
            if as_of is not None:
                if prow[p][0] > as_of['rowid']: continue
                if hist.get(p): st = min(hist[p])[1]         # the version current at the cursor
            L = [lex_glob(lexrev[x]) for x in unpack_ints(lx)]; Tt = [sym_glob(symrev[x]) for x in unpack_ints(st)]
            Oo = [sym_glob(symrev[x]) for x in unpack_ints(so)] if retrospective else None
            if as_of is not None and as_of.get('passage') == p and as_of.get('position') is not None:
                k = as_of['position']; L, Tt = L[:k], Tt[:k]
            recs.append(dict(estate=estate, passage=p, lex=L, typ=Tt, occ=Oo, kind_id=kinds.get(p, 0), estate_id=0 if estate == 'education' else 1))
        A.close(); Lt.close(); return recs
    def cursor(self, passage=None, position=None, time=None):
        """A prospective cursor. passage: personal passage id (inclusive up to position); or time: ISO timestamp (strictly before)."""
        if passage is not None:
            Lt = ro(os.path.join(self.per_root, 'literal.sqlite'))
            r = Lt.execute('SELECT rowid, ingested FROM passage WHERE id=?', (passage,)).fetchone(); Lt.close()
            if r is None: raise KeyError(passage)
            return dict(passage=passage, position=position, rowid=r[0], time=ts(r[1]), label=f'{passage}@{position}')
        Lt = ro(os.path.join(self.per_root, 'literal.sqlite')); t = ts(time)
        rid = max([r for r, ing in Lt.execute('SELECT rowid, ingested FROM passage') if ts(ing) < t] or [0]); Lt.close()
        return dict(passage=None, position=None, rowid=rid, time=t, label=time)
    def view(self, mode='retrospective', as_of=None, estates=('education', 'personal'), include_superseded=False):
        if self._fixed is not None: return self._fixed
        if mode not in ('retrospective', 'prospective'): raise ValueError(mode)
        if mode == 'prospective' and as_of is None: raise PermissionError('prospective interrogation needs a cursor (as_of)')
        retro = mode == 'retrospective'; lexes, syms = {}, {}
        lg = lambda f: lexes.setdefault(f, len(lexes)); sg = lambda z: syms.setdefault(z, len(syms)); lg(BOUND)
        recs = []
        if 'education' in estates and self.edu_root: recs += self._estate_records(self.edu_root, 'education', None, retro, lg, sg)
        if 'personal' in estates and self.per_root: recs += self._estate_records(self.per_root, 'personal', as_of if not retro else None, retro, lg, sg)
        if not include_superseded: recs = [r for r in recs if r['kind_id'] != 2]     # conserved, never evidence
        v = View(recs, list(lexes), list(syms), retro); v.mode = mode; v.as_of = as_of; v.education_splits = self.education_splits; return v
    def certify(self, form):
        if not hasattr(self, '_cert'): self._cert = {}
        if form not in self._cert: self._cert[form] = self._certify(form)
        return self._cert[form]
    def _certify(self, form):
        """Certified literal check for a returned word: its unit certificate decodes to the form, closes on the seed and
        re-encodes identically. None when the token is not a word unit (punctuation, paragraph edge)."""
        for root in (self.edu_root, self.per_root):
            if not root: continue
            Lt = ro(os.path.join(root, 'literal.sqlite')); r = Lt.execute("SELECT certificate FROM unit WHERE kind='word' AND form=?", (form,)).fetchone(); Lt.close()
            if r: return bool(I.verify_unit(form, r[0]))
        return None

    def explore(self, config, mode='retrospective', as_of=None, view=None, variable_depth=True, continuation=0, min_support=1,
                top=50, sample=3, certify=True, estates=('education', 'personal')):
        """certify: True = the open-slot fillers of every level; 'all' = continuation tokens too; False = none."""
        slots = parse(config)
        if mode == 'prospective':
            if any(uses_occ(s) for s in slots): raise PermissionError('occurrence symbols are future-dependent: retrospective only')
            first_open = next(i for i, s in enumerate(slots) if s['kind'] == 'open')
            if any(s['kind'] != 'open' for s in slots[first_open:]): raise PermissionError('prospective: no constraint may stand right of an open slot')
            if as_of is None: raise PermissionError('prospective interrogation needs a cursor (as_of)')
        v = view or self.view(mode, as_of, estates)
        if v.retrospective != (mode == 'retrospective'): raise PermissionError('view and mode disagree')
        return Result(self, v, slots, mode, as_of, variable_depth, continuation, min_support, top, sample, certify)

def trims(slots):
    """Variable depth: the configuration and its reductions, dropping the context slot farthest from the first open
    slot (left first on a tie) until only open slots and their constraints remain. Depth = number of context slots."""
    out = [slots]; cur = list(slots)
    def depth(sl): return sum(1 for s in sl if s['kind'] not in ('open', 'gap'))
    while depth(cur) > 0:
        o = next(i for i, s in enumerate(cur) if s['kind'] == 'open'); last_o = max(i for i, s in enumerate(cur) if s['kind'] == 'open')
        dl, dr = o, len(cur) - 1 - last_o
        cur = cur[1:] if dl >= dr and dl > 0 else cur[:-1]
        while cur and cur[0]['kind'] == 'gap': cur = cur[1:]
        while cur and cur[-1]['kind'] == 'gap': cur = cur[:-1]
        out.append(cur)
    return [(sum(1 for s in sl if s['kind'] not in ('open', 'gap')), sl) for sl in out]

class Result:
    """Read-only answer. Holds the supporting windows in memory (never stored) so the VSSM can interrogate further:
    branches(), extend(), provenance(), to_dict()."""
    def __init__(self, ex, view, slots, mode, as_of, variable_depth, continuation, min_support, top, sample, certify):
        self.ex, self.v, self.slots, self.mode, self.as_of = ex, view, slots, mode, as_of
        self.min_support, self.top, self.sample, self.do_cert = min_support, top, sample, certify
        self.open_cols = [i for i, s in enumerate(slots) if s['kind'] == 'open']
        self.levels = []
        for d, sl in (trims(slots) if variable_depth else [(sum(1 for s in slots if s['kind'] not in ('open', 'gap')), slots)]):
            w = match(view, sl); oc = [i for i, s in enumerate(sl) if s['kind'] == 'open']
            self.levels.append(dict(depth=d, slots=sl, windows=w, open_cols=oc))
        self.continuation = continuation
    def _group(self, windows, cols):
        keys = self.v.lex[windows[:, cols]] if len(windows) else np.zeros((0, len(cols)), np.int64)
        if not len(keys): return []
        base = len(self.v.lexemes) + 1; code = np.zeros(len(keys), np.int64)
        if base ** keys.shape[1] < 2 ** 62:
            for c in range(keys.shape[1]): code = code * base + keys[:, c]
            uc, inv, cnt = np.unique(code, return_inverse=True, return_counts=True)
            u = np.stack([(uc // base ** (keys.shape[1] - 1 - c)) % base for c in range(keys.shape[1])], 1)
        else: u, inv, cnt = np.unique(keys, axis=0, return_inverse=True, return_counts=True)
        inv = inv.ravel(); srt = np.argsort(inv, kind='stable'); starts = np.concatenate([[0], np.cumsum(cnt)])
        order = np.argsort(-cnt, kind='stable')[:self.top]; out = []
        for j in order:
            if cnt[j] < self.min_support: break
            out.append((tuple(int(x) for x in u[j]), windows[srt[starts[j]:starts[j + 1]]]))
        return out
    def branch_record(self, key, wins, end_col, depth, cont_steps, path=(), cols=None, edge_end=False):
        cols = cols if cols is not None else [end_col]
        v = self.v; inpar = v.para[wins] >= 0                     # all in-paragraph positions of a window share one passage
        anchor = wins[np.arange(len(wins)), np.argmax(inpar, axis=1)]
        eb = np.bincount(v.est[anchor], minlength=2); kb = np.bincount(v.kind[anchor], minlength=3)
        est = {n: int(c) for n, c in zip(('education', 'personal'), eb) if c}
        kd = {n: int(c) for n, c in zip(('experience', 'instruction', 'superseded instruction'), kb) if c}
        forms = [v.lexemes[k] for k in key]
        def topsym(a):
            a = a[a >= 0]
            if not len(a): return []
            uu, cc = np.unique(a, return_counts=True); o = np.argsort(-cc, kind='stable')[:3]
            return [(v.symbols[int(uu[i])], int(cc[i])) for i in o]
        syms = [topsym(v.typ[wins[:, c]]) for c in cols]
        rec = dict(fillers=forms, type_symbols=syms, count=int(len(wins)), passages=int(len(np.unique(v.pas[anchor]))), context_depth=depth,
                   continuation_depth=len(path), by_estate=dict(est), by_kind=dict(kd),
                   provenance=[dict(estate=v.passages[int(v.pas[p])][0], passage=v.passages[int(v.pas[p])][1], offset=int(v.off[p]),
                                        offsets=[int(v.off[q]) if v.para[q] >= 0 else None for q in w])
                                   for p, w in zip(anchor[:self.sample], wins[:self.sample])])
        if self.do_cert == 'all' or (self.do_cert and not path): rec['certified'] = [self.ex.certify(f) if self.ex is not None else None for f in forms]
        if cont_steps > 0: rec['children'] = self._continue(wins, cont_steps, depth, path, edge_end)
        return rec
    def _continue(self, wins, steps, depth, path, edge_end=False):
        """Joint-provenance continuation: the next token after each supporting window, grouped; recursed on the
        same windows only. A paragraph end is reported as the branch '</p>' and not extended."""
        v = self.v; last = wins.max(axis=1); end = last + 1
        inside = (v.para[last] >= 0) & (v.para[end] == v.para[last]) & (not edge_end)   # a window closed by # ends the paragraph
        out = []
        nxt = np.where(inside, v.lex[end], v.lex_ix[BOUND])
        u, inv, cnt = np.unique(nxt, return_inverse=True, return_counts=True); inv = inv.ravel()
        srt = np.argsort(inv, kind='stable'); starts = np.concatenate([[0], np.cumsum(cnt)])
        for j in np.argsort(-cnt, kind='stable')[:self.top]:
            if cnt[j] < self.min_support: break
            sel = srt[starts[j]:starts[j + 1]]; w2 = np.concatenate([wins[sel], end[sel, None]], axis=1)
            stop = u[j] == v.lex_ix[BOUND]
            out.append(self.branch_record((int(u[j]),), w2, w2.shape[1] - 1, depth, 0 if stop else steps - 1, path + (int(u[j]),)) | dict(path=[v.lexemes[x] for x in path + (int(u[j]),)]))
        return out
    def branches(self, level=0, continuation=None):
        L = self.levels[level]; c = self.continuation if continuation is None else continuation
        ee = L['slots'][-1]['kind'] == 'edge'
        return [self.branch_record(k, w, L['open_cols'][0], L['depth'], c, cols=L['open_cols'], edge_end=ee) for k, w in self._group(L['windows'], L['open_cols'])[:self.top]]
    def deepest_supported(self):
        for i, L in enumerate(self.levels):
            if len(L['windows']) >= self.min_support: return i
        return None
    def windows(self, level=0, fillers=None):
        """Supporting windows (positions) of a level, optionally of one branch: for further interrogation."""
        L = self.levels[level]
        if fillers is None: return L['windows']
        ids = [self.v.lex_ix[f] for f in fillers]
        return L['windows'][np.all(self.v.lex[L['windows'][:, L['open_cols']]] == ids, axis=1)]
    def extend(self, fillers, steps=1, level=0):
        """Continue one branch by STEPS tokens, from its own supporting windows only."""
        w = self.windows(level, fillers); L = self.levels[level]
        return self._continue(w, steps, L['depth'], (), L['slots'][-1]['kind'] == 'edge')
    def to_dict(self, continuation_levels='deepest'):
        """All levels with their branches; continuation trees at the deepest supported level (or 'all')."""
        d = self.deepest_supported()
        return dict(config=config_str(self.slots), mode=self.mode, as_of=(self.as_of or {}).get('label'),
                    education_splits=list(getattr(self.v, 'education_splits', None) or []) or 'all',
                    deepest_supported_level=d, deepest_supported_depth=self.levels[d]['depth'] if d is not None else None,
                    levels=[dict(depth=L['depth'], config=config_str(L['slots']), support=int(len(L['windows'])),
                                 branches=self.branches(i, None if continuation_levels == 'all' or i == d else 0))
                            for i, L in enumerate(self.levels)])

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='Read-only exploration: python3 explore.py "CONFIG" [--mode prospective --passage ID --position K]')
    ap.add_argument('config'); ap.add_argument('--mode', default='retrospective'); ap.add_argument('--passage'); ap.add_argument('--position', type=int)
    ap.add_argument('--time'); ap.add_argument('--continuation', type=int, default=0); ap.add_argument('--min-support', type=int, default=1); ap.add_argument('--top', type=int, default=20)
    a = ap.parse_args(); ex = Explorer(os.environ['PEM_EDUCATION'], os.environ.get('PEM_PERSONAL'))
    cur = ex.cursor(a.passage, a.position, a.time) if a.mode == 'prospective' else None
    print(json.dumps(ex.explore(a.config, a.mode, cur, continuation=a.continuation, min_support=a.min_support, top=a.top).to_dict(), indent=1, ensure_ascii=False))
