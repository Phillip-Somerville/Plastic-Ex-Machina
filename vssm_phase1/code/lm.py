"""Count-based pilot for VSSM Phase I.
P(w|h) = P(tuple(w) | tuple history [, cadence]) * P(w | tuple(w) [, previous words])
Every word type has exactly one fixed tuple, so the product is a normalised word distribution
and total bits = symbolic bits + resolution bits exactly."""
import math, collections, sys, pickle, json, time

class KN:
    """Interpolated Kneser-Ney over integer outcomes. Contexts are tuples ordered from the
    first element to drop to the last; order k uses the last k elements."""
    def __init__(s, ctxs, ys, nY):
        s.m = len(ctxs[0]); s.nY = nY
        top = collections.Counter(zip(ctxs, ys))
        s.c = [None] * (s.m + 1); s.c[s.m] = top
        for k in range(s.m - 1, -1, -1):
            s.c[k] = collections.Counter((cx[1:], y) for (cx, y) in s.c[k + 1])
        s.tot, s.typ, s.D = [], [], []
        for k in range(s.m + 1):
            t = collections.Counter(); ty = collections.Counter(); cc = collections.Counter()
            for (cx, y), n in s.c[k].items():
                t[cx] += n; ty[cx] += 1
                if n <= 2: cc[n] += 1
            s.tot.append(t); s.typ.append(ty)
            s.D.append(cc[1] / (cc[1] + 2 * cc[2]) if cc[1] else .75)
    def p(s, cx, y):
        pr = 1.0 / s.nY
        for k in range(s.m + 1):
            ck = cx[s.m - k:] if k else ()
            t = s.tot[k].get(ck)
            if not t: break
            D = s.D[k]
            pr = max(s.c[k].get((ck, y), 0) - D, 0) / t + D * s.typ[k][ck] / t * pr
        return pr
    def entries(s):
        return sum(len(c) for c in s.c)

class Resolver:
    """P(w | tuple, last r words): absolute-discount backoff ending in a smoothed in-class
    unigram whose floor spreads mass over every dictionary member of the tuple."""
    def __init__(s, cls, members, seq, r):
        s.cls, s.r = cls, r
        s.size = collections.Counter(cls[w] for w in members)
        s.c = [collections.Counter() for _ in range(r + 1)]
        for i, (cx, w) in enumerate(seq):
            for k in range(r + 1): s.c[k][(cx[len(cx) - k:] if k else ()) + (w,)] += 1
        s.tot, s.typ, s.D = [], [], []
        for k in range(r + 1):
            t = collections.Counter(); ty = collections.Counter(); cc = collections.Counter()
            for key, n in s.c[k].items():
                g = key[:-1] + (cls[key[-1]],); t[g] += n; ty[g] += 1
                if n <= 2: cc[n] += 1
            s.tot.append(t); s.typ.append(ty)
            s.D.append(cc[1] / (cc[1] + 2 * cc[2]) if cc[1] else .75)
    def p(s, cx, w):
        g = s.cls[w]; pr = 1.0 / s.size[g]
        for k in range(s.r + 1):
            ck = cx[len(cx) - k:] if k else ()
            t = s.tot[k].get(ck + (g,))
            if not t: break
            D = s.D[k]
            pr = max(s.c[k].get(ck + (w,), 0) - D, 0) / t + D * s.typ[k][ck + (g,)] / t * pr
        return pr
    def entries(s):
        return sum(len(c) for c in s.c)

def cadbin(n):
    return 0 if n == 0 else 1 if n <= 2 else 2 if n <= 4 else 3 if n <= 7 else 4 if n <= 11 else 5

def build(stream, F, cls, syl, order, cad, fold):
    """Return (ctx, class, word, ctx-words) for every token of `fold`."""
    out = []; hc = []; hw = []; since = 0; prevF = None
    BOS = -1
    for x, f in zip(stream, F):
        if f != prevF: hc = [BOS] * 8; hw = [BOS] * 8; since = 0; prevF = f
        if f == fold:
            c = cls[x]
            cx = tuple(hc[len(hc) - (order - 1):]) if order > 1 else ()
            if cad: cx = cx[:-1] + (('cad', cadbin(since)),) + cx[-1:] if cx else (('cad', cadbin(since)),)
            out.append((cx, c, x, tuple(hw[-2:])))
        hc.append(cls[x]); hw.append(x); hc.pop(0); hw.pop(0)
        since = 0 if x < 7 else since + syl[x]
    return out
