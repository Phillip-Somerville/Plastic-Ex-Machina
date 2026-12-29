"""Four-way pilot: history {literal, symbolic, mixed} x target {literal, symbolic}.
Same interpolated Kneser-Ney as lm.py, plus optional count cutoffs (pruning that keeps
normalisation exact), packed-byte storage accounting and full-distribution timing."""
import math, collections, time, lzma
import numpy as np

class KN:
    """Interpolated KN. Context tuples ordered from first-to-drop to last.
    cutoff: entries with count < cutoff are removed at every order >= 1; the freed mass goes
    to the backoff weight g, so every conditional distribution still sums to one."""
    def __init__(s, ctxs, ys, nY, cutoff=1):
        s.m = len(ctxs[0]) if ctxs else 0; s.nY = nY
        top = collections.Counter(zip(ctxs, ys))
        s.c = [None] * (s.m + 1); s.c[s.m] = top
        for k in range(s.m - 1, -1, -1):
            s.c[k] = collections.Counter((cx[1:], y) for (cx, y) in s.c[k + 1])
        s.tot, s.g, s.D = [], [], []
        for k in range(s.m + 1):
            cc = collections.Counter()
            for n in s.c[k].values():
                if n <= 2: cc[n] += 1
            D = cc[1] / (cc[1] + 2 * cc[2]) if cc[1] else .75
            t = collections.Counter(); kept = collections.Counter()
            for (cx, y), n in s.c[k].items(): t[cx] += n
            if k >= 1 and cutoff > 1:
                s.c[k] = collections.Counter({e: n for e, n in s.c[k].items() if n >= cutoff})
            for (cx, y), n in s.c[k].items(): kept[cx] += n - D
            g = {cx: 1 - kept[cx] / t[cx] for cx in kept}
            s.tot.append({cx: t[cx] for cx in kept}); s.g.append(g); s.D.append(D)
    def p(s, cx, y):
        pr = 1.0 / s.nY
        for k in range(s.m + 1):
            ck = cx[s.m - k:] if k else ()
            t = s.tot[k].get(ck)
            if t is None: continue
            pr = max(s.c[k].get((ck, y), 0) - s.D[k], 0) / t + s.g[k][ck] * pr
        return pr
    def n_entries(s): return sum(len(c) for c in s.c)
    def n_ctx(s): return sum(len(t) for t in s.tot)
    def packed_bytes(s):
        # entry: (k context ids + outcome) as uint16 + float32 discounted value
        # context: k uint16 ids + float32 total + float32 backoff weight
        b = 0
        for k in range(s.m + 1):
            b += len(s.c[k]) * (2 * (k + 1) + 4) + len(s.tot[k]) * (2 * k + 8)
        return b
    def pack(s):
        """Actual byte arrays (sorted), for compressed-size measurement."""
        out = []
        for k in range(s.m + 1):
            e = sorted(s.c[k].items())
            a = np.array([list(cx) + [y] for (cx, y), _ in e], dtype=np.uint16).reshape(len(e), k + 1)
            v = np.array([max(n - s.D[k], 0) for _, n in e], dtype=np.float32)
            cs = sorted(s.tot[k])
            ca = np.array([list(cx) for cx in cs], dtype=np.uint16).reshape(len(cs), k)
            cv = np.array([[s.tot[k][cx], s.g[k][cx]] for cx in cs], dtype=np.float32).reshape(len(cs), 2)
            out += [a.tobytes(), v.tobytes(), ca.tobytes(), cv.tobytes()]
        return b''.join(out)
    def index(s):
        s.ix = []
        for k in range(s.m + 1):
            d = collections.defaultdict(lambda: ([], []))
            for (cx, y), n in s.c[k].items():
                d[cx][0].append(y); d[cx][1].append(max(n - s.D[k], 0))
            s.ix.append({cx: (np.array(a, np.int32), np.array(b, np.float64) / s.tot[k][cx]) for cx, (a, b) in d.items()})
    def dist(s, cx):
        """Full normalised distribution over all nY outcomes. Returns (vector, ops) where
        ops = dense elements written + sparse entries touched."""
        coef = 1.0; parts = []
        for k in range(s.m, -1, -1):
            ck = cx[s.m - k:] if k else ()
            if ck not in s.tot[k]: continue
            if ck in s.ix[k]: parts.append((coef, s.ix[k][ck]))
            coef *= s.g[k][ck]
        v = np.full(s.nY, coef / s.nY); ops = s.nY
        for c, (ys, vals) in parts: v[ys] += c * vals; ops += len(ys)
        return v, ops

class Resolver:
    """P(w | tuple, last r literal words). KN-style backoff whose floor is uniform over the
    dictionary members of the tuple. Same cutoff semantics as KN."""
    def __init__(s, cls, nV, seq, r, cutoff=1):
        s.cls, s.r = cls, r
        s.members = collections.defaultdict(list)
        for w in range(nV): s.members[cls[w]].append(w)
        s.size = {g: len(m) for g, m in s.members.items()}
        s.c = [collections.Counter() for _ in range(r + 1)]
        for cx, w in seq:
            for k in range(r + 1): s.c[k][(cx[len(cx) - k:] if k else ()) + (w,)] += 1
        s.tot, s.g, s.D = [], [], []
        for k in range(r + 1):
            cc = collections.Counter()
            for n in s.c[k].values():
                if n <= 2: cc[n] += 1
            D = cc[1] / (cc[1] + 2 * cc[2]) if cc[1] else .75
            t = collections.Counter(); kept = collections.Counter()
            for key, n in s.c[k].items(): t[key[:-1] + (cls[key[-1]],)] += n
            if k >= 1 and cutoff > 1:
                s.c[k] = collections.Counter({e: n for e, n in s.c[k].items() if n >= cutoff})
            for key, n in s.c[k].items(): kept[key[:-1] + (cls[key[-1]],)] += n - D
            s.tot.append({g: t[g] for g in kept}); s.g.append({g: 1 - kept[g] / t[g] for g in kept}); s.D.append(D)
    def p(s, cx, w):
        g = s.cls[w]; pr = 1.0 / s.size[g]
        for k in range(s.r + 1):
            ck = (cx[len(cx) - k:] if k else ()) + (g,)
            t = s.tot[k].get(ck)
            if t is None: continue
            pr = max(s.c[k].get(ck[:-1] + (w,), 0) - s.D[k], 0) / t + s.g[k][ck] * pr
        return pr
    def n_entries(s): return sum(len(c) for c in s.c)
    def n_ctx(s): return sum(len(t) for t in s.tot)
    def packed_bytes(s):
        b = 0
        for k in range(s.r + 1):
            b += len(s.c[k]) * (2 * (k + 1) + 4) + len(s.tot[k]) * (2 * (k + 1) + 8)
        return b
    def pack(s):
        out = []
        for k in range(s.r + 1):
            e = sorted(s.c[k].items())
            a = np.array([list(key) for key, _ in e], dtype=np.uint16).reshape(len(e), k + 1)
            v = np.array([max(n - s.D[k], 0) for _, n in e], dtype=np.float32)
            cs = sorted(s.tot[k])
            ca = np.array([list(c) for c in cs], dtype=np.uint16).reshape(len(cs), k + 1)
            cv = np.array([[s.tot[k][c], s.g[k][c]] for c in cs], dtype=np.float32).reshape(len(cs), 2)
            out += [a.tobytes(), v.tobytes(), ca.tobytes(), cv.tobytes()]
        return b''.join(out)
    def index(s):
        s.ix = []
        s.mem = {g: np.array(m, np.int32) for g, m in s.members.items()}
        for k in range(s.r + 1):
            d = collections.defaultdict(lambda: ([], []))
            for key, n in s.c[k].items():
                ck = key[:-1] + (s.cls[key[-1]],)
                d[ck][0].append(key[-1]); d[ck][1].append(max(n - s.D[k], 0))
            s.ix.append({ck: (np.array(a, np.int32), np.array(b, np.float64) / s.tot[k][ck]) for ck, (a, b) in d.items()})
    def dist(s, cx, g):
        """Distribution over the members of tuple g only (a dict-style sparse add on a
        dense member vector). Returns (word ids, probs, ops)."""
        m = s.mem[g]; coef = 1.0; parts = []
        for k in range(s.r, -1, -1):
            ck = (cx[len(cx) - k:] if k else ()) + (g,)
            if ck not in s.tot[k]: continue
            if ck in s.ix[k]: parts.append((coef, s.ix[k][ck]))
            coef *= s.g[k][ck]
        pos = {w: i for i, w in enumerate(m)} if parts else None
        v = np.full(len(m), coef / len(m)); ops = len(m)
        for c, (ys, vals) in parts:
            for y, x in zip(ys, vals): v[pos[y]] += c * x
            ops += len(ys)
        return m, v, ops

def cadbin(n):
    return 0 if n == 0 else 1 if n <= 2 else 2 if n <= 4 else 3 if n <= 7 else 4 if n <= 11 else 5

def tokens(stream, F, cls, syl, fold, nV):
    """Per token of `fold`: (lit history[6], tuple history[6], cadence bin, word, tuple).
    Integer coding so everything fits uint16: words 0..nV-1, tuples nV+t, cadence nV+2000+b,
    start-of-passage nV+2010."""
    BOS = nV + 2010; out = []; prevF = None
    for x, f in zip(stream, F):
        if f != prevF: hw = [BOS] * 6; ht = [BOS] * 6; since = 0; prevF = f
        if f == fold: out.append((tuple(hw), tuple(ht), nV + 2000 + cadbin(since), x, cls[x]))
        hw = hw[1:] + [x]; ht = ht[1:] + [nV + cls[x]]
        since = 0 if x < 7 else since + syl[x]
    return out

def ctx(tok, hist, o, cad):
    hw, ht, cb, _, _ = tok; n = o - 1
    if n == 0: c = ()
    elif hist == 'L': c = hw[6 - n:]
    elif hist == 'S': c = ht[6 - n:]
    else: c = ht[6 - n:5] + hw[5:]          # 'M': older context symbolic, last word literal
    if cad: c = c[:-1] + (cb,) + c[-1:] if c else (cb,)
    return c

def H(ps): return -sum(math.log2(p) for p in ps) / len(ps)
