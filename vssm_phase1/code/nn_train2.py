"""VSSM neural pilot. One causal Transformer body for every model; only the output differs.
heads:
  lit_untied  P(w|h) with its own output matrix
  lit_tied    output tied to the input embedding
  lit_comp    factorised embedding (V x e, e x d), tied in and out
  asym        P(tuple|h) by a K-way softmax; P(w|tuple, w-1, w-2) from the static count resolver
  hier        P(class|h) x P(w|class,h), both neural (ordinary class-factored softmax), tied
Input is always the literal word history (+ optional cadence embedding)."""
import argparse, json, math, time, numpy as np, torch, torch.nn as nn, torch.nn.functional as Fn
ap = argparse.ArgumentParser()
ap.add_argument('--head'); ap.add_argument('--scheme', default='SY'); ap.add_argument('--cad', type=int, default=0)
ap.add_argument('--steps', type=int, default=1500); ap.add_argument('--seed', type=int, default=0)
ap.add_argument('--d', type=int, default=128); ap.add_argument('--layers', type=int, default=2)
ap.add_argument('--e', type=int, default=32); ap.add_argument('--T', type=int, default=64)
ap.add_argument('--B', type=int, default=32); ap.add_argument('--lr', type=float, default=2e-3)
ap.add_argument('--every', type=int, default=50); ap.add_argument('--tag', default='')
ap.add_argument('--split', type=int, default=0)
a = ap.parse_args()
torch.manual_seed(a.seed); np.random.seed(a.seed); torch.set_num_threads(2)
D = np.load(f'nn/data{a.split}.npz'); V = 12845; NIN = V + 1   # + BOS
d, T = a.d, a.T
cls = torch.tensor(D['cls_' + a.scheme], dtype=torch.long) if a.head in ('asym', 'hier') else None
K = int(cls.max()) + 1 if cls is not None else 0
if a.head == 'hier':
    MEM = [torch.nonzero(cls == k).flatten() for k in range(K)]
    POS = torch.zeros(V, dtype=torch.long)
    for k in range(K): POS[MEM[k]] = torch.arange(len(MEM[k]))
    # size buckets: classes with 2..8, ..32, ..128, ..512, ..2048, larger members; padded member tables
    SIZE = torch.tensor([len(m) for m in MEM]); EDGES = [1, 8, 32, 128, 512, 2048, 1 << 20]
    BK = torch.full((K,), -1, dtype=torch.long); LOC = torch.zeros(K, dtype=torch.long); MB = []
    for b in range(len(EDGES) - 1):
        ks = [k for k in range(K) if EDGES[b] < len(MEM[k]) <= EDGES[b + 1]]
        if not ks: MB.append(None); continue
        P = max(len(MEM[k]) for k in ks); tab = torch.full((len(ks), P), V, dtype=torch.long)
        for i, k in enumerate(ks): tab[i, :len(MEM[k])] = MEM[k]; BK[k] = b; LOC[k] = i
        MB.append(tab)

class Block(nn.Module):
    def __init__(s):
        super().__init__(); s.l1 = nn.LayerNorm(d); s.att = nn.MultiheadAttention(d, 4, dropout=.1, batch_first=True)
        s.l2 = nn.LayerNorm(d); s.ff = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d)); s.dr = nn.Dropout(.1)
    def forward(s, x, m):
        h = s.l1(x); x = x + s.dr(s.att(h, h, h, attn_mask=m, need_weights=False)[0]); return x + s.dr(s.ff(s.l2(x)))

class M(nn.Module):
    def __init__(s):
        super().__init__()
        if a.head == 'lit_comp': s.E = nn.Embedding(NIN, a.e); s.P = nn.Linear(a.e, d, bias=False); s.Q = nn.Linear(d, a.e, bias=False)
        else: s.E = nn.Embedding(NIN, d)
        s.pos = nn.Embedding(T, d); s.cad = nn.Embedding(6, d) if a.cad else None
        s.blocks = nn.ModuleList(Block() for _ in range(a.layers)); s.ln = nn.LayerNorm(d); s.dr = nn.Dropout(.1)
        if a.head == 'lit_untied': s.out = nn.Linear(d, V)
        if a.head in ('lit_tied', 'lit_comp', 'hier'): s.bias = nn.Parameter(torch.zeros(V))
        if a.head in ('asym', 'hier'): s.cout = nn.Linear(d, K)
        s.register_buffer('mask', torch.triu(torch.full((T, T), float('-inf')), 1))
    def body(s, x, c):
        h = s.E(x)
        if a.head == 'lit_comp': h = s.P(h)
        h = h + s.pos(torch.arange(x.shape[1]))
        if s.cad is not None: h = h + s.cad(c)
        h = s.dr(h); m = s.mask[:x.shape[1], :x.shape[1]]
        for b in s.blocks: h = b(h, m)
        return s.ln(h)
    def word_logits(s, h):
        if a.head == 'lit_untied': return s.out(h)
        if a.head == 'lit_comp': return s.Q(h) @ s.E.weight[:V].T + s.bias
        return h @ s.E.weight[:V].T + s.bias
    def nll(s, x, c, y):
        """negative log2-likelihood of each target (the neural part only)."""
        h = s.body(x, c)
        if a.head.startswith('lit'): return Fn.cross_entropy(s.word_logits(h).flatten(0, 1), y.flatten(), reduction='none').view(y.shape) / math.log(2)
        t = cls[y]
        lc = Fn.cross_entropy(s.cout(h).flatten(0, 1), t.flatten(), reduction='none').view(y.shape)
        if a.head == 'asym': return lc / math.log(2)
        return (lc + s.inclass(h, y)) / math.log(2)
    def inclass(s, h, y):
        """Efficient class softmax, batched by class-size bucket: per bucket one batched matmul of
        [classes present, tokens per class (padded), d] x [classes present, d, members (padded)]."""
        hf = h.flatten(0, 1); yf = y.flatten(); tf = cls[yf]; out = torch.zeros(len(yf))
        Ew = torch.cat([s.E.weight[:V], torch.zeros(1, d)]); bw = torch.cat([s.bias, torch.full((1,), float('-inf'))])
        bt = BK[tf]
        for b, tab in enumerate(MB):
            if tab is None: continue
            sel = torch.nonzero(bt == b).flatten()
            if len(sel) == 0: continue
            lk = LOC[tf[sel]]; uq, inv = torch.unique(lk, return_inverse=True)
            order = torch.argsort(inv, stable=True); cnt = torch.bincount(inv)
            start = torch.cumsum(cnt, 0) - cnt; rank = torch.empty_like(inv); rank[order] = torch.arange(len(inv)) - start[inv[order]]
            Tp = int(cnt.max()); Hm = torch.zeros(len(uq), Tp, d).index_put((inv, rank), hf[sel])
            mem = tab[uq]; Em = Ew[mem]                                  # [C, P, d]
            lg = torch.bmm(Hm, Em.transpose(1, 2)) + bw[mem].unsqueeze(1)  # [C, Tp, P]
            lt = lg[inv, rank]                                           # [n, P]
            out = out.index_put((sel,), torch.logsumexp(lt, -1) - lt.gather(1, POS[yf[sel]][:, None]).squeeze(1))
        return out.view(y.shape)
    def inclass_loop(s, h, y):
        """Reference implementation: loop over classes present."""
        hf = h.flatten(0, 1); yf = y.flatten(); tf = cls[yf]
        order = torch.argsort(tf); uniq, cnt = torch.unique_consecutive(tf[order], return_counts=True)
        idxs, vals = [], []; st = 0
        for k, n in zip(uniq.tolist(), cnt.tolist()):
            idx = order[st:st + n]; st += n; m = MEM[k]
            if len(m) == 1: continue
            lg = hf[idx] @ s.E.weight[m].T + s.bias[m]
            vals.append(torch.logsumexp(lg, -1) - lg.gather(1, POS[yf[idx]][:, None]).squeeze(1)); idxs.append(idx)
        out = torch.zeros(len(yf))
        if idxs: out = out.index_put((torch.cat(idxs),), torch.cat(vals))
        return out.view(y.shape)
    def parts(s, x, c, y):
        """per-token (tuple-or-class bits, within-class neural bits); literal heads put everything in the second."""
        h = s.body(x, c)
        if a.head.startswith('lit'):
            return torch.zeros(y.shape), Fn.cross_entropy(s.word_logits(h).flatten(0, 1), y.flatten(), reduction='none').view(y.shape) / math.log(2)
        lc = Fn.cross_entropy(s.cout(h).flatten(0, 1), cls[y].flatten(), reduction='none').view(y.shape) / math.log(2)
        if a.head == 'asym': return lc, torch.zeros(y.shape)
        return lc, s.inclass(h, y) / math.log(2)

model = M()
for mod in model.modules():
    if isinstance(mod, nn.Embedding): nn.init.normal_(mod.weight, std=.02)
n_params = sum(p.numel() for p in model.parameters())
opt = torch.optim.AdamW(model.parameters(), lr=a.lr, betas=(.9, .98), weight_decay=.01)
warm = 100
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / warm) * (.1 + .9 * .5 * (1 + math.cos(math.pi * min(1, s / a.steps)))))

def windows(fold, limit=None):
    x = D[f'x{fold}']; c = D[f'cad{fold}']; g = D[f'tgt{fold}']
    res = D[f'res_{a.scheme}_{fold}'] if a.head == 'asym' else None
    W = []
    for s0 in range(0, len(x) - 1, T // 2):
        if s0 + 1 >= len(x): break
        e = min(s0 + T, len(x) - 1)
        W.append(s0)
        if e == len(x) - 1: break
    if limit: W = W[:limit]
    return x, c, g, res, W
def evaluate(fold, limit=None):
    x, c, g, res, W = windows(fold, limit); model.eval(); tot = 0.0; n = 0; nn_part = 0.0
    with torch.no_grad():
        for i in range(0, len(W), 64):
            bx, bc, by, bm, br = [], [], [], [], []
            for s0 in W[i:i + 64]:
                e = min(s0 + T, len(x) - 1); L = e - s0
                xi = np.zeros(T, np.int64); ci = np.zeros(T, np.int64); yi = np.zeros(T, np.int64); mi = np.zeros(T, bool); ri = np.zeros(T)
                xi[:L] = x[s0:e]; ci[:L] = c[s0:e]; mi[:L] = g[s0 + 1:e + 1] == 1; yi[:L] = np.where(mi[:L], x[s0 + 1:e + 1], 0)
                if s0 > 0: mi[:T // 2] = False
                if res is not None: ri[:L] = res[s0 + 1:e + 1]
                bx.append(xi); bc.append(ci); by.append(yi); bm.append(mi); br.append(ri)
            bx, bc, by = map(lambda z: torch.tensor(np.array(z)), (bx, bc, by)); bm = np.array(bm); br = np.array(br)
            l = model.nll(bx, bc, by).numpy()
            nn_part += l[bm].sum(); tot += l[bm].sum() - br[bm].sum(); n += bm.sum()
    model.train(); return dict(bits=tot / n, nn_bits=nn_part / n, n=int(n))

# analytic forward FLOPs per token (2 x multiply-adds)
body = a.layers * (12 * d * d + T * d)          # projections + ff + causal attention (avg T/2 each for QK, AV)
outs = {'lit_untied': d * V, 'lit_tied': d * V, 'lit_comp': d * a.e + a.e * V, 'asym': d * K}
cand = float(D['cand_' + a.scheme]) if ('cand_' + a.scheme) in D.files else None
if a.head == 'hier':
    cnt = np.bincount(D['x0'][D['tgt0'] == 1], minlength=V + 1)[:V]; sz = np.bincount(cls.numpy(), minlength=K)
    cand = float((cnt * sz[cls.numpy()]).sum() / cnt.sum())
    outs['hier'] = d * K + d * cand; impl_out = outs['hier']
inp = a.e * d if a.head == 'lit_comp' else 0
fwd = 2 * (body + outs[a.head] + inp); fwd_impl = 2 * (body + (impl_out if a.head == 'hier' else outs[a.head]) + inp)
x0 = D['x0']; c0 = D['cad0']; g0 = D['tgt0']; N0 = len(x0)
log = dict(args=vars(a), n_params=n_params, fwd_flops_tok=fwd, fwd_flops_tok_impl=fwd_impl, curve=[])
t_train = 0.0; t0 = time.time(); tb = dict(data=0.0, fwd=0.0, bwd=0.0, opt=0.0)
opt_flops_step = 14 * n_params   # AdamW update (~12/param) + grad clipping (~2/param)
for step in range(1, a.steps + 1):
    td = time.time()
    st = np.random.randint(0, N0 - T - 1, a.B)
    idx = st[:, None] + np.arange(T)[None]
    bx = torch.tensor(x0[idx], dtype=torch.long); bc = torch.tensor(c0[idx], dtype=torch.long)
    bm = torch.tensor(g0[idx + 1] == 1); by = torch.tensor(np.where(g0[idx + 1] == 1, x0[idx + 1], 0), dtype=torch.long)
    ts = time.time(); tb['data'] += ts - td
    loss = (model.nll(bx, bc, by) * bm).sum() / bm.sum(); t1 = time.time(); tb['fwd'] += t1 - ts
    opt.zero_grad(); loss.backward(); t2 = time.time(); tb['bwd'] += t2 - t1
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); sched.step(); t3 = time.time(); tb['opt'] += t3 - t2
    t_train += t3 - td
    if step % a.every == 0 or step == a.steps:
        ev = evaluate(1, limit=800)
        tokens = step * a.B * T
        log['curve'].append(dict(step=step, train_s=round(t_train, 1), tokens=tokens, flops=3 * fwd * tokens + opt_flops_step * step, flops_impl=3 * fwd_impl * tokens + opt_flops_step * step,
                                 loss=float(loss), **ev))
        print(json.dumps(log['curve'][-1]), flush=True)
log['final'] = {'val': evaluate(1), 'test': evaluate(2)}; log['train_s'] = t_train; log['time_breakdown'] = tb; log['opt_flops_step'] = opt_flops_step
print('FINAL', json.dumps(log['final']), n_params, flush=True)
name = f"{a.head}_{a.scheme if a.head in ('asym','hier') else 'LIT'}_cad{a.cad}_s{a.seed}_sp{a.split}_d{a.d}_n{a.steps}{a.tag}"
import os; os.makedirs('nn2', exist_ok=True)
json.dump(log, open(f'nn2/{name}.json', 'w')); torch.save(model.state_dict(), f'nn2/{name}.pt')
