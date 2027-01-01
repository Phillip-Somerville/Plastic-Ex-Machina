"""The Jabberwocky Test: arms and estimators (pre-registration 4.1 to 4.2, Addendum A4).

Chains arrive as (N, 8) arrays of symbol ids, far end first (column 7 is the nearest neighbour); a window n uses the
last n columns. Every arm sees the same chains, window, masking and dictionary.

  kNN arms (I, D, E, Gs, Gp, C): the reference is grouped into distinct points with their class counts. The k nearest
  reference occurrences give counts n_c; a group tied at the k-th place contributes in proportion to its own class
  counts (ties shared, not broken arbitrarily). P(c|s) = (n_c + beta*P0(c)) / (k + beta).
  Back-off arms (B, S): Witten-Bell interpolation over symmetric context levels, with (N_c + beta*P0(c)) / (N + beta)
  at the root.
"""
import time, math
import numpy as np, scipy.sparse as sp
from scipy.spatial import cKDTree
import common as K

V = K.V
MU = 0.379488                        # per-bit contraction, gate E3
LEX = 22                             # exact-recovery horizon in bits, gate E3 (Addendum A1)
QN = V.B - V.A                       # number of iterator lattice states: the affine arms are quantised to the same count
KMAX = 256

def cpu(): return time.process_time()

# ------------------------------------------------------------------ signatures
def digest_rows(C):
    """Open-loop digestion of each row of codes (far end first) by the frozen forward map. Distinct rows only, in
    lexicographic order, resuming from the state after the shared prefix: the arithmetic is unchanged."""
    C = np.ascontiguousarray(C, dtype=np.int64); n = C.shape[1]
    U, inv = np.unique(C, axis=0, return_inverse=True)
    fwd = V.fwd; out = np.empty(len(U), dtype=np.int64); states = [V.SEED] * (n + 1); prev = None
    for r, row in enumerate(U.tolist()):
        s = 0
        if prev is not None:
            while s < n and row[s] == prev[s]: s += 1
        h = states[s]
        for j in range(s, n):
            c = row[j]
            for k in (9, 8, 7, 6, 5, 4, 3, 2, 1, 0):
                h = fwd(h, 1096 if (c >> k) & 1 else 1094)
            states[j + 1] = h
        out[r] = h; prev = row
    return out[np.asarray(inv).ravel()]

def scale(h): return (h - V.A) / float(QN)

def affine_rows(C, signed):
    """Gs: x <- (1-mu)b + mu(1-x); Gp: x <- (1-mu)b + mu x; on the same bits, from the scaled canonical seed,
    rounded each step to the iterator's lattice count."""
    x = np.full(len(C), scale(V.SEED))
    for j in range(C.shape[1]):
        c = C[:, j]
        for k in range(9, -1, -1):
            b = ((c >> k) & 1).astype(np.float64)
            x = (1 - MU) * b + MU * ((1 - x) if signed else x)
            x = np.round(x * QN) / QN
    return x

def shuffle_rows(X, seed):
    r = np.random.default_rng(seed); idx = np.argsort(r.random(X.shape), axis=1)
    return np.take_along_axis(X, idx, axis=1)

# ------------------------------------------------------------------ labels
def count_tables(inv, labels, ks, U):
    return {kind: sp.csr_matrix((np.ones(len(inv)), (inv, labels[kind])), shape=(U, ks[kind])) for kind in labels}

def prior(labels, ks):
    return {kind: (np.bincount(labels[kind], minlength=ks[kind]) + 1.0) / (len(labels[kind]) + ks[kind]) for kind in labels}

# ------------------------------------------------------------------ kNN (Euclidean on signatures)
class KNN:
    def __init__(self, pts, labels, ks):
        t = cpu(); pts = np.ascontiguousarray(pts, dtype=np.float64)
        self.U, inv, self.size = np.unique(pts, axis=0, return_inverse=True, return_counts=True)
        inv = np.asarray(inv).ravel(); self.tree = cKDTree(self.U); self.C = count_tables(inv, labels, ks, len(self.U))
        self.index_cpu = cpu() - t
        self.index_bytes = self.U.size * 8 + len(self.U) * 4 + self.C['gram'].nnz * 6
    def query(self, q):
        t = cpu(); q = np.ascontiguousarray(q, dtype=np.float64)
        self.idx = self.tree.query(q, k=min(KMAX, len(self.U)))[1]
        if self.idx.ndim == 1: self.idx = self.idx[:, None]
        self.query_cpu = cpu() - t; return self
    def counts(self, kind, k): return _counts(self.idx, self.size, self.C[kind], k)

def _counts(idx, size, C, k):
    sz = size[idx].astype(np.float64); cs = np.cumsum(sz, axis=1); prev = cs - sz
    w = np.clip((k - prev) / sz, 0.0, 1.0)                           # 1 for whole groups, a share for the tied group
    Q = idx.shape[0]; W = sp.csr_matrix((w.ravel(), (np.repeat(np.arange(Q), idx.shape[1]), idx.ravel())), shape=(Q, C.shape[0]))
    return np.asarray((W @ C).todense())

# ------------------------------------------------------------------ kNN (cosine on exponentially weighted context vectors)
def ew_vectors(Lw, Rw, decay, ns):
    """Rows of (Lw | Rw), window n each, far end first; weight decay^(d-1) at distance d; L2-normalised; left and right
    in separate blocks of ns dimensions."""
    N, n = Lw.shape; w = decay ** (n - 1 - np.arange(n))                   # column j is at distance n-j
    rows = np.repeat(np.arange(N), 2 * n); cols = np.concatenate([Lw, Rw + ns], axis=1).ravel()
    vals = np.tile(np.concatenate([w, w]), N)
    M = sp.csr_matrix((vals, (rows, cols)), shape=(N, 2 * ns)); M.sum_duplicates()
    nrm = np.sqrt(np.asarray(M.multiply(M).sum(1)).ravel()); M = sp.diags(1 / nrm) @ M
    return M.astype(np.float32).tocsr()

class COS:
    def __init__(self, Lw, Rw, labels, ks, decay, ns):
        t = cpu(); rows = np.concatenate([Lw, Rw], axis=1)
        Ur, inv, self.size = np.unique(rows, axis=0, return_inverse=True, return_counts=True); inv = np.asarray(inv).ravel()
        n = Lw.shape[1]; self.decay, self.ns, self.n = decay, ns, n
        self.M = ew_vectors(Ur[:, :n], Ur[:, n:], decay, ns); self.MT = self.M.T.tocsr()
        self.C = count_tables(inv, labels, ks, len(Ur)); self.index_cpu = cpu() - t
        self.index_bytes = self.M.nnz * 6 + len(Ur) * 8 + self.C['gram'].nnz * 6
        self.build_vectors_cpu = self.index_cpu
    def query(self, Lw, Rw, block=64):
        t = cpu(); Qm = ew_vectors(Lw, Rw, self.decay, self.ns); U = self.M.shape[0]; kk = min(KMAX, U); out = []
        for s in range(0, Qm.shape[0], block):
            S = np.ascontiguousarray((self.M @ Qm[s:s + block].toarray().T).T)   # (b, U) cosine similarities, float32
            part = np.argpartition(-S, kk - 1, axis=1)[:, :kk]
            val = np.take_along_axis(S, part, axis=1)
            o = np.lexsort((part, -val), axis=1)                               # similarity descending, then index
            out.append(np.take_along_axis(part, o, axis=1))
        self.idx = np.concatenate(out) if out else np.zeros((0, kk), int); self.query_cpu = cpu() - t; return self
    def counts(self, kind, k): return _counts(self.idx, self.size, self.C[kind], k)

# ------------------------------------------------------------------ Witten-Bell back-off (B over symbols, S over bits)
M1, M2 = np.uint64(0x9E3779B97F4A7C15), np.uint64(0xC2B2AE3D27D4EB4F)
def sym_keys(Lw, Rw):
    """Level j: the j nearest symbols each side (64-bit polynomial hash). Level 0 is the empty context."""
    n = Lw.shape[1]; keys = [np.zeros(len(Lw), np.uint64)]; h = np.zeros(len(Lw), np.uint64)
    with np.errstate(over='ignore'):
        for j in range(1, n + 1):
            h = h * M1 + (Lw[:, n - j].astype(np.uint64) + np.uint64(1)) * M2 + (Rw[:, n - j].astype(np.uint64) + np.uint64(1))
            keys.append(h.copy())
    return keys

def suffix_value(Cw):
    """The most recent bits of one side as an integer (bit 0 = the last control bit digested), up to LEX bits."""
    n = Cw.shape[1]; v = np.zeros(len(Cw), np.int64)
    for j in range(min(n, 3)): v |= Cw[:, n - 1 - j].astype(np.int64) << (10 * j)
    return v & ((1 << min(LEX, 10 * n)) - 1)

def bit_keys(Lc, Rc):
    n = Lc.shape[1]; vl, vr = suffix_value(Lc), suffix_value(Rc); keys = []
    for l in range(0, min(LEX, 10 * n) + 1):
        m = (1 << l) - 1; keys.append((((vl & m) << LEX) | (vr & m)).astype(np.uint64))
    return keys

class Backoff:
    def __init__(self, keys, labels, ks):
        t = cpu(); self.levels = []
        for kl in keys:
            Uk, inv = np.unique(kl, return_inverse=True); inv = np.asarray(inv).ravel()
            C = count_tables(inv, labels, ks, len(Uk))
            self.levels.append((Uk, {kind: (c, np.asarray(c.sum(1)).ravel(), np.asarray((c > 0).sum(1)).ravel()) for kind, c in C.items()}))
        self.index_cpu = cpu() - t
        self.index_bytes = sum(len(Uk) * 8 + d['gram'][0].nnz * 6 for Uk, d in self.levels)
    def query(self, qkeys):
        t = cpu(); self.rows = []
        for (Uk, _), qk in zip(self.levels, qkeys):
            pos = np.clip(np.searchsorted(Uk, qk), 0, len(Uk) - 1); self.rows.append(np.where(Uk[pos] == qk, pos, -1))
        self.query_cpu = cpu() - t; return self
    def probs(self, kind, beta, P0):
        c0, n0, _ = self.levels[0][1][kind]
        P = np.tile((np.asarray(c0.todense()).ravel() + beta * P0) / (n0[0] + beta), (len(self.rows[0]), 1))
        for (Uk, d), r in zip(self.levels[1:], self.rows[1:]):
            c, n, T = d[kind]; f = r >= 0
            if not f.any(): continue
            rr = r[f]; P[f] = (np.asarray(c[rr].todense()) + T[rr, None] * P[f]) / (n[rr] + T[rr])[:, None]
        return P

def knn_probs(counts, k, beta, P0): return (counts + beta * P0) / (k + beta)

def logloss(P, y): return -np.log2(P[np.arange(len(y)), y])

def ece(P, y, bins=15):
    conf = P.max(1); hit = (P.argmax(1) == y).astype(float); b = np.minimum((conf * bins).astype(int), bins - 1); e = 0.0; curve = []
    for i in range(bins):
        m = b == i
        if m.any(): e += m.mean() * abs(hit[m].mean() - conf[m].mean()); curve.append([i, int(m.sum()), float(conf[m].mean()), float(hit[m].mean())])
    return float(e), curve
