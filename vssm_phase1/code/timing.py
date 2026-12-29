"""Measured computation, split 0, run alone. For each model at its validation-best order:
  score      - time to score the observed token (what perplexity needs)
  full       - time and elements touched to produce the complete word distribution
  two_stage  - for factored models: tuple distribution, sample a tuple, distribution over its
               members only (what sampling or greedy decoding needs)
Also the compressed (xz) size of the packed tables."""
import sys, json, time, random, lzma
import numpy as np
from lm2 import *
sp = 0
L = open(f'data/{sp}/stream.txt').read().split(); stream = list(map(int, L[0::2])); F = list(map(int, L[1::2]))
syl = list(map(int, open(f'data/{sp}/syl.txt').read().split())); nV = len(syl)
S = {l.split()[0]: list(map(int, l.split()[1:])) for l in open(f'data/{sp}/schemes.txt').read().split('\n')[1:] if l}
cfg = json.loads(sys.argv[1])   # list of [scheme, hist, target, order, r]
N = 1500; rng = np.random.default_rng(0); out = {}
for name, hist, target, o, r in cfg:
    cls = S[name] if name != 'LIT' else list(range(nV)); K = len(set(cls))
    tr = tokens(stream, F, cls, syl, 0, nV); te = tokens(stream, F, cls, syl, 2, nV)
    pos = random.Random(1).sample(range(len(te)), N); sub = [te[i] for i in pos]
    nY = nV if target == 'L' else K
    km = KN([ctx(t, hist, o, False) for t in tr], [t[3] if target == 'L' else t[4] for t in tr], nY)
    rs = Resolver(cls, nV, [(t[0], t[3]) for t in tr], r) if target == 'S' else None
    key = f'{name} {hist}{target} o{o}' + (f' r{r}' if rs else '')
    d = {}
    t0 = time.perf_counter()
    for t in sub:
        p = km.p(ctx(t, hist, o, False), t[3] if target == 'L' else t[4])
        if rs: p *= rs.p(t[0], t[3])
    d['score_us'] = (time.perf_counter() - t0) / N * 1e6
    km.index()
    if rs: rs.index()
    ops = 0; NF = 200; t0 = time.perf_counter()
    for t in sub[:NF]:
        v, o1 = km.dist(ctx(t, hist, o, False)); ops += o1
        if rs:   # complete word distribution: every tuple's member distribution, weighted
            full = np.empty(nV)
            for g in range(K):
                m, pv, o2 = rs.dist(t[0], g); full[m] = v[g] * pv; ops += o2
    d['full_us'] = (time.perf_counter() - t0) / NF * 1e6; d['full_ops'] = ops / NF
    if rs:
        ops = 0; t0 = time.perf_counter()
        for t in sub:
            v, o1 = km.dist(ctx(t, hist, o, False))
            g = int(np.searchsorted(np.cumsum(v), rng.random() * v.sum()))
            g = min(g, K - 1)
            m, pv, o2 = rs.dist(t[0], g); ops += o1 + o2
        d['two_stage_us'] = (time.perf_counter() - t0) / N * 1e6; d['two_stage_ops'] = ops / N
    raw = km.pack(); d['pred_packed'] = len(raw); d['pred_xz'] = len(lzma.compress(raw, preset=6))
    if rs:
        rr = rs.pack(); d['res_packed'] = len(rr); d['res_xz'] = len(lzma.compress(rr, preset=6))
        dm = np.array(cls, np.uint16).tobytes(); d['dict_packed'] = len(dm); d['dict_xz'] = len(lzma.compress(dm))
    out[key] = d; print(key, json.dumps(d), flush=True)
    del km, rs
json.dump(out, open('out4/timing.json', 'w'))
