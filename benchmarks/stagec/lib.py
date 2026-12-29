"""Stage C machinery: features for every arm, sparse BM25, LSA, dense, fusion, composition counts, literal counts,
ranks and cluster bootstrap."""
import math, collections, json, re, os, sys
import numpy as np, scipy.sparse as sp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
import classifier as C, store, derive as DV

ARCHAIC_MAP = {'V.3sg.eth': 'VBZ', 'V.2sg.est': 'VB'}
EDGE_L, EDGE_R = '<s>', '</s>'
def zstr(z): return '%s/%s' % z
def is_punct_sym(z): return z.startswith('punct/') or z.endswith('/PH')

# ------------------------------------------------------------------ tokens and type symbols for any text
class Featurizer:
    """Derived tokens (schema v1 tokeniser) and type-majority symbols, functions of each word alone.
    KJV text uses the archaic setting: archaic classifier, names fitted and tags majority-voted over the KJV pools,
    archaic verb classes mapped to their modern counterparts."""
    def __init__(self, machine, archaic_clf=None, archaic_ttag=None):
        self.m = machine; self.ac = archaic_clf; self.at = archaic_ttag or {}
    def seqs(self, text, archaic=False):
        """List of paragraphs, each (tokens folded, type symbol strings), punctuation kept."""
        out = []
        if archaic:
            for p in DV.derive(text, 'gutenberg').split('\n\n'):
                ts = self.ac.tokenize(p)
                if not ts: continue
                ws, zs = [], []
                for w in ts:
                    if w in C.P: ws.append(w); zs.append('punct/' + w); continue
                    if w in C.PH: ws.append(w); zs.append(zstr(C.PH[w])); continue
                    f = self.ac.fold(w); tt = self.at.get(f) or self.ac.suffix_tag(f); z = self.ac.symbol(f, tt)
                    ws.append(f.lower()); zs.append('%s/%s' % (z[0], ARCHAIC_MAP.get(z[1], z[1])))
                out.append((ws, zs))
            return out
        for ts in self.m.tokens(text):
            ws, zs = [], []
            for w in ts:
                z = self.m.type_symbol(w); ws.append(self.m.clf.fold(w) if w not in C.P and w not in C.PH else w); zs.append(zstr(z))
            out.append((ws, zs))
        return out
    def features(self, text, archaic=False):
        F = dict(words=[], lit=[], sym=[], lex=[])
        for ws, zs in self.seqs(text, archaic):
            W = [EDGE_L] + ws + [EDGE_R]; Z = [EDGE_L] + zs + [EDGE_R]
            for i in range(1, len(W) - 1):
                if is_punct_sym(Z[i]): continue
                F['words'].append(W[i])
                F['lit'].append('b:%s %s' % (W[i], W[i + 1])); F['lit'].append('t:%s|%s|%s' % (W[i - 1], W[i], W[i + 1]))
                F['sym'].append('%s|%s|%s' % (Z[i - 1], Z[i], Z[i + 1]))
                F['lex'].append('%s|%s|%s' % (Z[i - 1], W[i], Z[i + 1]))
        return F

# ------------------------------------------------------------------ one BM25 function for every bag-of-features arm
class BM25:
    def __init__(self, docs, k1=1.2, b=0.75):
        self.vocab = {}; rows, cols, tfs = [], [], []
        for i, d in enumerate(docs):
            for t, n in collections.Counter(d).items():
                j = self.vocab.setdefault(t, len(self.vocab)); rows.append(i); cols.append(j); tfs.append(n)
        N = len(docs); L = np.array([len(d) for d in docs], float); avg = L.mean() if N else 1.0
        tf = np.array(tfs, float); rows = np.array(rows); cols = np.array(cols)
        df = np.bincount(cols, minlength=len(self.vocab)); idf = np.log((N - df + .5) / (df + .5) + 1)
        w = idf[cols] * tf * (k1 + 1) / (tf + k1 * (1 - b + b * L[rows] / avg))
        self.W = sp.csr_matrix((w, (rows, cols)), shape=(N, len(self.vocab)))
        self.bytes = self.W.data.nbytes + self.W.indices.nbytes + self.W.indptr.nbytes
    def scores(self, queries):
        """Dense matrix (queries x docs). Each query term counts once per occurrence, as in BM25."""
        r, c, v = [], [], []
        for qi, q in enumerate(queries):
            for t, n in collections.Counter(q).items():
                j = self.vocab.get(t)
                if j is not None: r.append(qi); c.append(j); v.append(n)
        Q = sp.csr_matrix((v, (r, c)), shape=(len(queries), len(self.vocab)))
        return np.asarray((Q @ self.W.T).todense())

def minmax_rows(S):
    lo = S.min(1, keepdims=True); hi = S.max(1, keepdims=True); d = hi - lo; d[d == 0] = 1
    out = (S - lo) / d; out[(hi - lo)[:, 0] == 0] = 0; return out

def rank_of(scores, targets):
    """1-based rank of the best target with ties at their average position."""
    best = None
    for t in targets:
        s = scores[t]; r = 1 + (scores > s).sum() + ((scores == s).sum() - 1) / 2
        best = r if best is None else min(best, r)
    return float(best)

class LSA:
    def __init__(self, train_docs, dims=300, seed=0):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.decomposition import TruncatedSVD
        self.vec = TfidfVectorizer(analyzer=lambda d: d, min_df=2, sublinear_tf=True)
        X = self.vec.fit_transform(train_docs); self.svd = TruncatedSVD(dims, random_state=seed).fit(X)
        self.vocab = self.vec.vocabulary_; self.terms = self.svd.components_.T * self.svd.singular_values_
    def embed(self, docs):
        Y = self.svd.transform(self.vec.transform(docs)); n = np.linalg.norm(Y, axis=1, keepdims=True); n[n == 0] = 1; return Y / n
    def raw(self, docs): return self.svd.transform(self.vec.transform(docs))

class Dense:
    def __init__(self, path):
        from sentence_transformers import SentenceTransformer
        self.m = SentenceTransformer(path, device='cpu')
    def embed(self, texts, bs=64): return np.asarray(self.m.encode(list(texts), batch_size=bs, normalize_embeddings=True, show_progress_bar=False))

# ------------------------------------------------------------------ statistics
def boot(values, clusters, n=2000, seed=0):
    x = np.asarray(values, float); _, cl = np.unique(np.asarray(clusters, dtype=object).astype(str), return_inverse=True); K = cl.max() + 1
    rng = np.random.default_rng(seed); s = np.bincount(cl, weights=x, minlength=K); c = np.bincount(cl, minlength=K).astype(float)
    b = np.empty(n)
    for i in range(n):
        w = np.bincount(rng.integers(0, K, K), minlength=K); b[i] = (w @ s) / max(w @ c, 1)
    return dict(mean=round(float(x.mean()), 4), lo=round(float(np.percentile(b, 2.5)), 4), hi=round(float(np.percentile(b, 97.5)), 4), n=len(x), clusters=int(K))

# ------------------------------------------------------------------ composition counts (type symbols), layered over estates
class EstateCounts:
    """All type postings (kinds 0-4) of one estate in memory, keyed by (kind, symbol strings) -> {lexeme form: n}."""
    def __init__(self, E, name):
        self.name = name; self.c = {}
        srev = {i: zstr(z) for z, i in E._sym.items()}; srev[-1] = EDGE_L; srev[4094] = EDGE_R
        lrev = {i: f for f, i in E._lex.items()}; nsym = {0: 1, 1: 2, 2: 2, 3: 3, 4: 3}
        for kind, b, blob in E.asc.execute('SELECT kind, ctx, entries FROM posting WHERE kind BETWEEN 0 AND 4'):
            for sub, d in store.decode_bucket(blob).items():
                ctx = (b << 12) | sub if kind in store.BUCKETED else b
                zs = []
                for _ in range(nsym[kind]): zs.insert(0, srev[(ctx & 0xFFF) - 1]); ctx >>= 12
                self.c[(kind, tuple(zs))] = {lrev[w]: n for w, n in d.items()}
        self.tot = {k: sum(v.values()) for k, v in self.c.items()}
        self.syms = sorted({k[1][0] for k in self.c if k[0] == 0})
class Layered:
    def __init__(self, layers): self.layers = layers; self.syms = sorted({z for L in layers for z in L.syms})
    def get(self, kind, zs):
        key = (kind, tuple(zs)); ds = [L.c[key] for L in self.layers if key in L.c]
        if len(ds) == 1: return ds[0]
        out = collections.Counter()
        for d in ds: out.update(d)
        return out
    def total(self, kind, zs): return sum(L.tot.get((kind, tuple(zs)), 0) for L in self.layers)
    def split(self, kind, zs, word=None):
        key = (kind, tuple(zs))
        return {L.name: (L.c.get(key, {}).get(word, 0) if word else L.tot.get(key, 0)) for L in self.layers}

def lift(c, back, D=0.75):
    tot = sum(c.values()) if c else 0
    if not tot: return back
    lam = D * len(c) / tot; out = {w: lam * p for w, p in back.items()}
    for w, n in c.items(): out[w] = out.get(w, 0) + max(n - D, 0) / tot
    return out

def vssm_dist(CM, l2, l1, z, r1, r2):
    """Composed triples (the benchmark mechanism): words for symbol z between neighbour symbols (None = unknown)."""
    S = CM.get(0, [z]); T = sum(S.values())
    if not T: return {}
    base = {w: n / T for w, n in S.items()}
    PL = lift(CM.get(1, [l1, z]), base) if l1 else base; PR = lift(CM.get(2, [z, r1]), base) if r1 else base
    if l1 and l2: PL = lift(CM.get(3, [l2, l1, z]), PL)
    if r1 and r2: PR = lift(CM.get(4, [z, r1, r2]), PR)
    P = {w: base[w] * (PL.get(w, 1e-12) / base[w]) ** 0.75 * (PR.get(w, 1e-12) / base[w]) ** 0.75 for w in base}
    s = sum(P.values()); return {w: p / s for w, p in P.items()}

def symbol_scores(CM, l1, r1):
    sc = {}
    for z in CM.syms:
        if is_punct_sym(z): continue
        s = CM.total(0, [z])
        if not s: continue
        a = CM.total(1, [l1, z]) if l1 else s; b = CM.total(2, [z, r1]) if r1 else s
        if a and b: sc[z] = a * b / s
    return sc

def mixture(CM, l2, l1, r1, r2, dist_fn, top=5):
    sc = symbol_scores(CM, l1, r1)
    if not sc: return {}, []
    Z = sum(sc.values()); best = sorted(sc.items(), key=lambda x: (-x[1], x[0]))[:top]; out = collections.Counter()
    for z, v in best:
        for w, p in dist_fn(z).items(): out[w] += v / Z * p
    return dict(out), [(z, v / Z) for z, v in best]

def vssm_repair(CM, l2, l1, r1, r2, top=5):
    """Symbol unknown: candidate symbols by L x R / S attestation, then words by composition (as Query.repair)."""
    return mixture(CM, l2, l1, r1, r2, lambda z: vssm_dist(CM, l2, l1, z, r1, r2), top)

def rank_in(dist, target):
    """Average-tie rank of target in a candidate distribution (dict or numpy array with index); None if absent."""
    if target not in dist: return None
    p = dist[target]; vals = np.fromiter(dist.values(), float)
    return float(1 + (vals > p).sum() + ((vals == p).sum() - 1) / 2)

# ------------------------------------------------------------------ literal word-context counts
class LitCounts:
    def __init__(self): self.uni = collections.Counter(); self.L = collections.defaultdict(collections.Counter); self.R = collections.defaultdict(collections.Counter); self.LR = collections.defaultdict(collections.Counter)
    def add(self, toks):
        """toks: one paragraph's folded tokens, punctuation kept; counts at word positions only."""
        W = [EDGE_L] + toks + [EDGE_R]
        for i in range(1, len(W) - 1):
            w = W[i]
            if w in C.P or w in C.PH: continue
            self.uni[w] += 1; self.L[W[i - 1]][w] += 1; self.R[W[i + 1]][w] += 1; self.LR[(W[i - 1], W[i + 1])][w] += 1
class LitModel:
    """P(w | left token, right token) with absolute-discount backoff to each side alone, then the unigram, over layers."""
    def __init__(self, layers, D=0.75):
        self.layers = layers; self.D = D
        uni = collections.Counter()
        for L in layers: uni.update(L.uni)
        self.words = sorted(uni); self.ix = {w: i for i, w in enumerate(self.words)}
        u = np.array([uni[w] for w in self.words], float); self.base = u / u.sum()
    def _get(self, attr, key):
        out = collections.Counter()
        for L in self.layers:
            d = getattr(L, attr).get(key)
            if d: out.update(d)
        return out
    def _lift(self, c, back):
        tot = sum(c.values())
        if not tot: return back
        out = back * (self.D * len(c) / tot)
        idx = np.array([self.ix[w] for w in c]); out[idx] += np.maximum(np.array(list(c.values()), float) - self.D, 0) / tot
        return out
    def dist(self, l, r):
        PL = self._lift(self._get('L', l), self.base) if l else self.base
        PR = self._lift(self._get('R', r), self.base) if r else self.base
        mid = 0.5 * (PL + PR)
        return self._lift(self._get('LR', (l, r)), mid) if l and r else mid
    def rank(self, P, target):
        if target not in self.ix: return None
        p = P[self.ix[target]]; return float(1 + (P > p).sum() + ((P == p).sum() - 1) / 2)
    def top1(self, P): return self.words[int(np.argmax(P))]
    def as_dict(self, P, words): return {w: float(P[self.ix[w]]) if w in self.ix else 0.0 for w in words}

def product(dv, dl):
    P = {w: p * dl.get(w, 0.0) for w, p in dv.items()}; s = sum(P.values())
    return {w: v / s for w, v in P.items() if v > 0} if s > 0 else {}
