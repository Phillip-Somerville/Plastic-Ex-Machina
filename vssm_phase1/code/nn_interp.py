"""Control: is the asymmetric gain just ensembling with count memory?
Per-token probabilities from a trained neural model, linearly interpolated with the order-6
count model for the same target (literal words, or tuples), weight tuned on validation."""
import sys, json, math, numpy as np, torch
torch.set_num_threads(2)
from lm2 import KN, Resolver, tokens, ctx
name, = sys.argv[1:]
log = json.load(open(f'nn/{name}.json')); args = log['args']
src = open('nn_train.py').read().split('model = M()')[0]
g = {}; sys.argv = ['x'] + sum([[f'--{k}', str(v)] for k, v in args.items()], []); exec(compile(src, 'nn_train', 'exec'), g)
model = g['M'](); model.load_state_dict(torch.load(f'nn/{name}.pt')); model.eval()
D = g['D']; T = args['T']; head = args['head']
L = open('data/0/stream.txt').read().split(); stream = list(map(int, L[0::2])); F = list(map(int, L[1::2]))
syl = list(map(int, open('data/0/syl.txt').read().split())); nV = len(syl)
cls = list(D['cls_' + args['scheme']]) if head == 'asym' else list(range(nV)); K = max(cls) + 1
def nn_probs(fold):
    x = D[f'x{fold}']; gg = D[f'tgt{fold}']; P = np.full(len(x), np.nan)
    W = list(range(0, len(x) - 1, T // 2))
    with torch.no_grad():
        for i in range(0, len(W), 64):
            bx, by, pos = [], [], []
            for s0 in W[i:i + 64]:
                e = min(s0 + T, len(x) - 1); Ln = e - s0
                xi = np.zeros(T, np.int64); yi = np.zeros(T, np.int64); xi[:Ln] = x[s0:e]
                yy = np.where(gg[s0 + 1:e + 1] == 1, x[s0 + 1:e + 1], 0); yi[:Ln] = yy
                bx.append(xi); by.append(yi); pos.append((s0, Ln))
            bx = torch.tensor(np.array(bx)); by = torch.tensor(np.array(by)); c = torch.zeros_like(bx)
            l = model.nll(bx, c, by).numpy()
            for (s0, Ln), row in zip(pos, l):
                lo = 0 if s0 == 0 else T // 2
                for j in range(lo, Ln):
                    if gg[s0 + 1 + j] == 1: P[s0 + 1 + j] = 2 ** -row[j]
    return P[gg == 1]
tr = tokens(stream, F, cls, syl, 0, nV)
km = KN([ctx(t, 'L', 6, False) for t in tr], [t[3] if head != 'asym' else t[4] for t in tr], nV if head != 'asym' else K)
res = {}
for fold in (1, 2):
    ev = tokens(stream, F, cls, syl, fold, nV)
    pk = np.array([km.p(ctx(t, 'L', 6, False), t[3] if head != 'asym' else t[4]) for t in ev])
    pn = nn_probs(fold); assert not np.isnan(pn).any() and len(pn) == len(pk)
    rb = -D[f'res_{args["scheme"]}_{fold}'][D[f'tgt{fold}'] == 1].mean() if head == 'asym' else 0.0
    res[fold] = (pn, pk, rb)
best = min(np.linspace(0, 1, 41), key=lambda lam: -np.log2(lam * res[1][0] + (1 - lam) * res[1][1]).mean())
out = {}
for fold in (1, 2):
    pn, pk, rb = res[fold]
    out[fold] = dict(neural=-np.log2(pn).mean() + rb, count=-np.log2(pk).mean() + rb,
                     interp=-np.log2(best * pn + (1 - best) * pk).mean() + rb)
out['lambda_neural'] = float(best)
print(name, json.dumps(out)); json.dump(out, open(f'nn/interp_{name}.json', 'w'))
