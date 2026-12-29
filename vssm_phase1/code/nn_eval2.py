"""Per-token evaluation of a trained model, then:
  neural    : the model as trained (asym = neural tuple x static dictionary)
  hybrid    : class-softmax models only, P(t|h) * [lam * P_nn(w|t,h) + (1-lam) * P_dict(w|t,w-1,w-2)]
  +kn6      : every final word distribution mixed with the SAME order-6 literal count model,
              mu * P_model(w|h) + (1-mu) * P_kn6(w|h)   (symmetric explicit-memory control)
Mixing weights are tuned on validation and reported on test."""
import sys, json, time, numpy as np, torch
torch.set_num_threads(2)
name = sys.argv[1]
log = json.load(open(f'nn2/{name}.json')); args = log['args']
src = open('nn_train2.py').read().split('model = M()')[0]
g = {}; sys.argv = ['x'] + sum([[f'--{k}', str(v)] for k, v in args.items()], []); exec(compile(src, 'x', 'exec'), g)
model = g['M'](); model.load_state_dict(torch.load(f'nn2/{name}.pt')); model.eval()
D = g['D']; T = args['T']; head = args['head']; sch = args['scheme']
def per_token(fold):
    x = D[f'x{fold}']; gg = D[f'tgt{fold}']; c = D[f'cad{fold}']
    A = np.full(len(x), np.nan); B = np.full(len(x), np.nan)
    W = list(range(0, len(x) - 1, T // 2))
    with torch.no_grad():
        for i in range(0, len(W), 64):
            bx, bc, by, pos = [], [], [], []
            for s0 in W[i:i + 64]:
                e = min(s0 + T, len(x) - 1); L = e - s0
                xi = np.zeros(T, np.int64); ci = np.zeros(T, np.int64); yi = np.zeros(T, np.int64)
                xi[:L] = x[s0:e]; ci[:L] = c[s0:e]; yi[:L] = np.where(gg[s0 + 1:e + 1] == 1, x[s0 + 1:e + 1], 0)
                bx.append(xi); bc.append(ci); by.append(yi); pos.append((s0, L))
            a_, b_ = model.parts(*[torch.tensor(np.array(z)) for z in (bx, bc, by)])
            for (s0, L), ra, rb in zip(pos, a_.numpy(), b_.numpy()):
                lo = 0 if s0 == 0 else T // 2
                sl = slice(s0 + 1 + lo, s0 + 1 + L); A[sl] = ra[lo:L]; B[sl] = rb[lo:L]
    m = gg == 1; assert not np.isnan(A[m]).any()
    r = dict(cls=A[m], nn=B[m], kn6=-D[f'kn6_{fold}'][m])
    if head in ('asym', 'hier'): r['dict'] = -D[f'res_{sch}_{fold}'][m]
    return r
t0 = time.time(); P = {f: per_token(f) for f in (1, 2)}; eval_s = time.time() - t0
def lp(f, kind, lam=None):
    """log2 P(w|h) per token for a variant"""
    p = P[f]
    if head.startswith('lit'): return -p['nn']
    if head == 'asym': return -p['cls'] - p['dict']
    if kind == 'neural': return -p['cls'] - p['nn']
    return -p['cls'] + np.log2(lam * 2.0 ** -p['nn'] + (1 - lam) * 2.0 ** -p['dict'])
grid = np.linspace(0, 1, 41)
def tune(fn):
    return min(grid, key=lambda w: -fn(1, w).mean())
out = dict(name=name, args=args, eval_s=eval_s, n_params=log['n_params'], train_s=log['train_s'], time_breakdown=log['time_breakdown'],
           fwd_flops_tok=log['fwd_flops_tok'], opt_flops_step=log['opt_flops_step'], curve=log['curve'],
           build_s_dict=float(D[f'build_s_{sch}']) if head in ('asym', 'hier') else 0.0, build_s_kn6=float(D['build_s_kn6']),
           dict_bytes=int(D[f'meta_{sch}'][0]) if head in ('asym', 'hier') else 0, dict_xz=int(D[f'meta_{sch}'][1]) if head in ('asym', 'hier') else 0,
           kn6_bytes=int(D['kn6_bytes']))
variants = {'neural': None}
if head == 'hier': variants['hybrid'] = tune(lambda f, w: lp(f, 'hybrid', w))
for v, lam in variants.items():
    base = lambda f: lp(f, v, lam)
    mu = tune(lambda f, w: np.log2(w * 2.0 ** base(f) + (1 - w) * 2.0 ** -P[f]['kn6']))
    mix = lambda f: np.log2(mu * 2.0 ** base(f) + (1 - mu) * 2.0 ** -P[f]['kn6'])
    out[v] = dict(lam=lam, val=-base(1).mean(), test=-base(2).mean(), mu=float(mu), val_kn6=-mix(1).mean(), test_kn6=-mix(2).mean())
out['kn6_alone'] = dict(val=P[1]['kn6'].mean(), test=P[2]['kn6'].mean())
print(name, json.dumps({k: out[k] for k in variants}), flush=True)
json.dump(out, open(f'nn2/eval_{name}.json', 'w'))
