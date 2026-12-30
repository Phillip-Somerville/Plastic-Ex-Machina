"""Cumulative contextual recruitment (Stage D registration). Operation, not training: no parameters, no persisted
profile store, no change to the frozen model. Every profile is recomputed from conserved threads.

An occurrence of word w contributes coordinates:
  literal   'L-2:x' 'L-1:x' 'L+1:x' 'L+2:x'   neighbouring lexemes (punctuation kept; '<s>' '</s>' paragraph edges)
  symbolic  'S-2:z' 'S-1:z' 'S+1:z' 'S+2:z' and 'P-:z z' 'P+:z z'   neighbouring current type symbols and pairs
tagged by evidential kind: 'experience' (education training, and personal passages) or 'instruction' (a personal
definition passage whose instruction is current). Superseded definitions contribute nothing (they stay conserved).
w's profile is the sum over its occurrences; PPMI weights it against the marginals of every position.
"""
import os, sys, collections, hashlib
import numpy as np, scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classifier as C
from store import unpack_ints
EDGE_L, EDGE_R = '<s>', '</s>'
LIT, SYM = 'literal', 'symbolic'

def is_punct(z): return z[0] == 'punct' or z[1] == 'PH'
def coords(ws, zs, t):
    """Coordinates of position t in one paragraph (ws lexemes, zs symbol strings), split by family."""
    g = lambda s, k, e: s[k] if 0 <= k < len(s) else e
    lit = ['L%+d:%s' % (o, g(ws, t + o, EDGE_L if o < 0 else EDGE_R)) for o in (-2, -1, 1, 2)]
    z = {o: g(zs, t + o, EDGE_L if o < 0 else EDGE_R) for o in (-2, -1, 1, 2)}
    sym = ['S%+d:%s' % (o, z[o]) for o in (-2, -1, 1, 2)] + ['P-:%s %s' % (z[-2], z[-1]), 'P+:%s %s' % (z[1], z[2])]
    return lit, sym

def paragraphs(E, pids=None):
    """(passage, words, symbols) per paragraph from an estate's conserved threads, current type symbols."""
    lr = {i: f for f, i in E._lex.items()}; sr = {i: '%s/%s' % z for z, i in E._sym.items()}
    q = 'SELECT passage, lex, type_symbols FROM thread' + (' WHERE passage IN (%s)' % ','.join('?' * len(pids)) if pids is not None else '')
    for pid, lx, st in E.asc.execute(q, tuple(pids) if pids is not None else ()):
        w_, z_ = [], []
        for l, z in zip(unpack_ints(lx), unpack_ints(st)):
            if lr[l] == '</p>':
                if w_: yield pid, w_, z_
                w_, z_ = [], []
            else: w_.append(lr[l]); z_.append(sr[z])
        if w_: yield pid, w_, z_

class Recruiter:
    def __init__(self, machine):
        self.m = machine; E = machine.edu
        train = [p for (p,) in E.lit.execute("SELECT id FROM passage WHERE split='train'")]
        self.edu_paras = [(w_, z_) for _, w_, z_ in paragraphs(E, train)]
        self.word_ix = {}; self.coord_ix = {}
        self._edu = self._collect(self.edu_paras, 'experience')
        self.refresh()
    def _w(self, w):
        i = self.word_ix.get(w)
        if i is None: i = self.word_ix[w] = len(self.word_ix)
        return i
    def _c(self, c):
        i = self.coord_ix.get(c)
        if i is None: i = self.coord_ix[c] = len(self.coord_ix)
        return i
    def _collect(self, paras, kind):
        """Arrays (word, coord, family) of every word occurrence in paras; family 0 literal, 1 symbolic."""
        W, Cc, F = [], [], []
        for ws, zs in paras:
            for t, (w, z) in enumerate(zip(ws, zs)):
                if z.startswith('punct/') or z.endswith('/PH'): continue
                wi = self._w(w); lit, sym = coords(ws, zs, t)
                for c in lit: W.append(wi); Cc.append(self._c(c)); F.append(0)
                for c in sym: W.append(wi); Cc.append(self._c(c)); F.append(1)
        return dict(w=np.array(W, np.int64), c=np.array(Cc, np.int64), f=np.array(F, np.int8), kind=kind)
    def current_definitions(self):
        P = self.m.per
        try:
            cur = {d for (d,) in P.lit.execute('SELECT definition_passage FROM instruction WHERE definition_passage IS NOT NULL AND superseded_by IS NULL')}
            allp = {d for (d,) in P.lit.execute('SELECT definition_passage FROM instruction WHERE definition_passage IS NOT NULL')}
        except Exception: cur, allp = set(), set()
        return cur, allp - cur
    def refresh(self):
        """Rebuild the personal part from the personal estate's threads, as they stand now."""
        cur, sup = self.current_definitions(); exp, ins = [], []
        el = self.m.per.eligible()
        for pid, w_, z_ in paragraphs(self.m.per):
            if pid in sup: continue                        # superseded instruction: conserved, never evidence
            if pid not in el: continue                     # conserved but not experiential evidence (I5)
            (ins if pid in cur else exp).append((w_, z_))
        self._per = [self._collect(exp, 'experience'), self._collect(ins, 'instruction')]
        self._mats = {}; self.superseded_excluded = len(sup)
        return self
    def counts(self, families=(LIT, SYM), kinds=('experience', 'instruction')):
        key = (tuple(families), tuple(kinds))
        if key in self._mats: return self._mats[key]
        fam = {LIT: 0, SYM: 1}; want = {fam[f] for f in families}; parts = []
        for a in [self._edu] + self._per:
            if a['kind'] not in kinds: continue
            sel = np.isin(a['f'], list(want)); parts.append((a['w'][sel], a['c'][sel]))
        w = np.concatenate([p[0] for p in parts]) if parts else np.zeros(0, np.int64); c = np.concatenate([p[1] for p in parts]) if parts else np.zeros(0, np.int64)
        X = sp.csr_matrix((np.ones(len(w)), (w, c)), shape=(len(self.word_ix), len(self.coord_ix)))
        X.sum_duplicates(); self._mats[key] = X; return X
    def ppmi(self, families=(LIT, SYM), kinds=('experience', 'instruction')):
        key = ('ppmi', tuple(families), tuple(kinds))
        if key in self._mats: return self._mats[key]
        X = self.counts(families, kinds).tocsr().astype(float); N = X.sum(); rs = np.asarray(X.sum(1)).ravel(); cs = np.asarray(X.sum(0)).ravel()
        rid = np.repeat(np.arange(X.shape[0]), np.diff(X.indptr))
        X.data = np.maximum(np.log(X.data * N / (rs[rid] * cs[X.indices])), 0); X.eliminate_zeros(); self._mats[key] = X; return X
    def frequency(self):
        """Occurrences of each word (experience and instruction), from the literal coordinate count / 4."""
        return np.asarray(self.counts((LIT,)).sum(1)).ravel() / 4.0
    def profile(self, form, families=(LIT, SYM), kinds=('experience', 'instruction')):
        i = self.word_ix.get(form)
        if i is None: return {}
        row = self.counts(families, kinds)[i].tocoo(); rev = {v: k for k, v in self.coord_ix.items()}
        return {rev[c]: float(v) for c, v in zip(row.col, row.data)}
    # ---------- recruitment
    def score_position(self, lit_ctx, sym_ctx, families=(LIT, SYM), use_freq=True):
        """s(w) = log f(w) + sum of w's PPMI over the coordinates present at a position (others omitted)."""
        cs = [self.coord_ix[c] for c in (lit_ctx if LIT in families else []) + (sym_ctx if SYM in families else []) if c in self.coord_ix]
        X = self.ppmi(families).tocsc(); s = np.asarray(X[:, cs].sum(1)).ravel() if cs else np.zeros(X.shape[0])
        if use_freq: s = s + np.log(self.frequency() + 1)
        return s
    def similarity(self, form, candidates, families=(LIT, SYM)):
        X = self.ppmi(families); i = self.word_ix.get(form)
        if i is None: return None
        ids = [self.word_ix[c] for c in candidates]; Q = X[i]; M = X[ids]
        num = np.asarray((M @ Q.T).todense()).ravel(); den = np.sqrt(np.asarray(M.multiply(M).sum(1)).ravel()) * np.sqrt(Q.multiply(Q).sum())
        return np.where(den > 0, num / np.maximum(den, 1e-12), 0.0)
    def position_index(self):
        """Education training positions x coordinates (binary), and each position's paragraph, for retrieval."""
        if getattr(self, '_pos', None) is not None: return self._pos     # education only; unaffected by refresh
        rows, cols, para = [], [], []; k = 0
        for pi, (ws, zs) in enumerate(self.edu_paras):
            for t, z in enumerate(zs):
                if z.startswith('punct/') or z.endswith('/PH'): continue
                lit, sym = coords(ws, zs, t)
                for c in lit + sym: rows.append(k); cols.append(self.coord_ix[c])
                para.append(pi); k += 1
        P = sp.csr_matrix((np.ones(len(rows), np.float32), (rows, cols)), shape=(k, len(self.coord_ix)))
        self._pos = (P, np.array(para)); return self._pos
    def retrieve(self, form, families=(LIT, SYM)):
        """Paragraph scores: the best position's summed PPMI of FORM's profile over that position's coordinates."""
        i = self.word_ix.get(form); P, para = self.position_index()
        if i is None: return np.zeros(len(self.edu_paras))
        q = self.ppmi(families)[i]; qd = np.zeros(P.shape[1], np.float32); qd[q.indices[q.indices < P.shape[1]]] = q.data[q.indices < P.shape[1]]
        s = P @ qd; out = np.full(len(self.edu_paras), 0.0); np.maximum.at(out, para, s); return out
    def storage(self):
        X = self.counts(); per = sum(len(a['w']) for a in self._per)
        return dict(words=len(self.word_ix), coordinates=len(self.coord_ix), profile_entries=int(X.nnz), in_memory_bytes=int(X.data.nbytes + X.indices.nbytes + X.indptr.nbytes),
                    personal_coordinate_occurrences=int(per), persisted_index_bytes_if_stored=int(X.nnz * 12), note='recomputed from threads; nothing persisted')
    def digest(self):
        X = self.counts(); return hashlib.sha256(X.indptr.tobytes() + X.indices.tobytes() + X.data.tobytes()).hexdigest()
