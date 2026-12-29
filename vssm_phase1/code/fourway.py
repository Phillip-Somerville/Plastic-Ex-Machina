import sys, json, time, collections
from lm2 import *
sp = int(sys.argv[1]); schemes = sys.argv[2].split(','); orders = list(map(int, sys.argv[3].split(',')))
L = open(f'data/{sp}/stream.txt').read().split(); stream = list(map(int, L[0::2])); F = list(map(int, L[1::2]))
syl = list(map(int, open(f'data/{sp}/syl.txt').read().split())); nV = len(syl)
S = {l.split()[0]: list(map(int, l.split()[1:])) for l in open(f'data/{sp}/schemes.txt').read().split('\n')[1:] if l}

def kn_run(tr, ev, hist, target, o, cad, nY):
    t0 = time.time()
    km = KN([ctx(t, hist, o, cad) for t in tr], [t[3] if target == 'L' else t[4] for t in tr], nY)
    build = time.time() - t0
    r = dict(n_entries=km.n_entries(), n_ctx=km.n_ctx(), bytes=km.packed_bytes(), build_s=round(build, 2))
    for fold, e in ev.items():
        t0 = time.time()
        r[fold] = H([km.p(ctx(t, hist, o, cad), t[3] if target == 'L' else t[4]) for t in e])
        r['us_per_tok'] = round((time.time() - t0) / len(e) * 1e6, 2)
    return r

def go(name, configs, rmax):
    out = {}
    cls = S[name] if name != 'LIT' else list(range(nV)); K = len(set(cls))
    tr = tokens(stream, F, cls, syl, 0, nV)
    ev = {'val': tokens(stream, F, cls, syl, 1, nV), 'test': tokens(stream, F, cls, syl, 2, nV)}
    if rmax >= 0:
        res = {}
        for r in range(rmax + 1):
            rs = Resolver(cls, nV, [(t[0], t[3]) for t in tr], r)
            res[r] = dict(n_entries=rs.n_entries(), n_ctx=rs.n_ctx(), bytes=rs.packed_bytes(),
                          **{f: H([rs.p(t[0], t[3]) for t in e]) for f, e in ev.items()})
        out['res'] = res
    out['K'] = K
    for hist, target, cads in configs:
        for cad in cads:
            for o in orders:
                k = f'{hist}{target} o{o}{" cad" if cad else ""}'
                out[k] = kn_run(tr, ev, hist, target, o, cad, nV if target == 'L' else K)
                print(sp, name, k, json.dumps(out[k]), flush=True)
    json.dump(out, open(f'out4/{sp}_{name}.json', 'w'))

for name in schemes:
    if name == 'LIT': go('LIT', [('L', 'L', (False, True))], -1)
    elif name in ('S', 'SY', 'SYP'):
        cf = [('S', 'L', (False, True)), ('S', 'S', (False, True)), ('L', 'S', (False, True))]
        if name != 'S': cf += [('M', 'L', (False, True)), ('M', 'S', (False, True))]
        go(name, cf, 5)
    else:
        go(name, [('S', 'L', (False,)), ('S', 'S', (False,)), ('L', 'S', (False,))], 5)
