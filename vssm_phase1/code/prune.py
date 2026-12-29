"""Storage curve on split 0: count-cutoff pruning of every configuration, so literal models
exist at small budgets too. Reports test bits against actual packed bytes."""
import sys, json
from lm2 import *
sp = 0
L = open(f'data/{sp}/stream.txt').read().split(); stream = list(map(int, L[0::2])); F = list(map(int, L[1::2]))
syl = list(map(int, open(f'data/{sp}/syl.txt').read().split())); nV = len(syl)
S = {l.split()[0]: list(map(int, l.split()[1:])) for l in open(f'data/{sp}/schemes.txt').read().split('\n')[1:] if l}
vocab_bytes = None
import pickle
V = pickle.load(open('data/common.pkl', 'rb'))['vocab']
vocab_bytes = sum(len(w.encode()) + 1 for w in V)   # needed by every model to emit words
out = dict(vocab_bytes=vocab_bytes, dict_map_bytes=2 * nV, pts=[])
cuts = (1, 2, 3, 5, 10, 25, 50)
for name in ('LIT', 'SY', 'SYP'):
    cls = S[name] if name != 'LIT' else list(range(nV)); K = len(set(cls))
    tr = tokens(stream, F, cls, syl, 0, nV); te = tokens(stream, F, cls, syl, 2, nV)
    res = {}
    if name != 'LIT':
        for cut in cuts:
            for r in (0, 1):
                if r == 0 and cut > 1: continue
                rs = Resolver(cls, nV, [(t[0], t[3]) for t in tr], r, cut)
                res[(r, cut)] = (H([rs.p(t[0], t[3]) for t in te]), rs.packed_bytes())
    cf = [('L', 'L')] if name == 'LIT' else [('L', 'S'), ('S', 'S'), ('S', 'L')]
    for hist, target in cf:
        for o in (2, 3, 4, 5):
            for cut in cuts:
                nY = nV if target == 'L' else K
                km = KN([ctx(t, hist, o, False) for t in tr], [t[3] if target == 'L' else t[4] for t in tr], nY, cut)
                b = H([km.p(ctx(t, hist, o, False), t[3] if target == 'L' else t[4]) for t in te])
                pb = km.packed_bytes()
                if target == 'L':
                    extra = 2 * nV if name != 'LIT' else 0
                    out['pts'].append(dict(m=f'{name} {hist}{target}', o=o, cut=cut, bits=b, bytes=pb + extra))
                else:
                    for (r, rc), (rb, rby) in res.items():
                        out['pts'].append(dict(m=f'{name} {hist}{target} r{r}', o=o, cut=cut, rcut=rc,
                                               bits=b + rb, sym=b, bytes=pb + rby + 2 * nV))
                print(name, hist + target, o, cut, round(b, 4), pb, flush=True)
json.dump(out, open('out4/prune.json', 'w'))
