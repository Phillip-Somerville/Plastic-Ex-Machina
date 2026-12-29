import sys, json, math, time, collections, pickle
from lm import *
sp = int(sys.argv[1]); mode = sys.argv[2]
L = open(f'data/{sp}/stream.txt').read().split(); stream = list(map(int, L[0::2])); F = list(map(int, L[1::2]))
syl = list(map(int, open(f'data/{sp}/syl.txt').read().split()))
lines = open(f'data/{sp}/schemes.txt').read().split('\n')
S = {l.split()[0]: list(map(int, l.split()[1:])) for l in lines[1:] if l}
nV = len(syl)
S['LIT'] = list(range(nV))
want = sys.argv[3].split(',')
orders = list(map(int, sys.argv[4].split(',')))
res = {}
def H(xs): return -sum(math.log2(p) for p in xs) / len(xs)
for name in want:
    base = name.replace('+cad', ''); cad = '+cad' in name
    cls = S[base]; K = len(set(cls))
    tr_w = [x for x, f in zip(stream, F) if f == 0]; wc = collections.Counter(tr_w)
    members = collections.defaultdict(list)
    for w, c in enumerate(cls): members[c].append(w)
    tst = [x for x, f in zip(stream, F) if f == 2]
    # residual ambiguity
    tc = collections.Counter(cls[w] for w in tr_w)
    Hwt = -sum(n / len(tr_w) * math.log2(n / tc[cls[w]]) for w, n in wc.items())
    amb = dict(K=K, types_per_tuple=nV / K, cand_tok=sum(len(members[cls[x]]) for x in tst) / len(tst),
               singleton_tok=sum(len(members[cls[x]]) == 1 for x in tst) / len(tst), H_w_given_t_train=Hwt)
    r = dict(amb=amb, runs={}, res={})
    if base != 'LIT':
        trn = build(stream, F, cls, syl, 1, False, 0)
        for rr in (0, 1, 2):
            rs = Resolver(cls, range(nV), [(hw, w) for _, _, w, hw in trn], rr)
            for fold in (1, 2):
                ev = build(stream, F, cls, syl, 1, False, fold)
                r['res'][f'{fold}_{rr}'] = H([rs.p(hw, w) for _, _, w, hw in ev])
            r['res'][f'entries_{rr}'] = rs.entries()
    for o in orders:
        t0 = time.time()
        trn = build(stream, F, cls, syl, o, cad, 0)
        km = KN([a for a, _, _, _ in trn], [b for _, b, _, _ in trn], K)
        t1 = time.time()
        out = {}
        for fold in (1, 2):
            ev = build(stream, F, cls, syl, o, cad, fold)
            out[str(fold)] = H([km.p(a, b) for a, b, _, _ in ev])
        out['pred_entries'] = km.entries(); out['secs'] = round(t1 - t0, 1)
        r['runs'][str(o)] = out
        print(sp, name, o, json.dumps(out), flush=True)
    print(sp, name, json.dumps(r['res']), flush=True)
    res[name] = r
json.dump(res, open(f'out/{sp}_{mode}.json', 'w'))
