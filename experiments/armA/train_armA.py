"""Arm A (pre-registered): the inherited Stage A training script (estate/seq_train.py, sha 52ee646f) with one added
head, `sym`: the symbol-plus-residual head with the word-residual table removed (input = E_sym[z] only).
Other changes: (1) a phantom word table is drawn at the same point of initialisation and discarded, so every
shared tensor, the torch RNG state and hence the dropout sequence match the inherited spr run; (2) test evaluation
is removed (validation only); (3) logging of batch digest, RNG-state digests, optimiser time and peak memory;
(4) --init-only and --eval-checkpoint engineering modes (no training). Original docstring follows.

Stage A sequence models: the Phase I reference (control) and the symbol-plus-residual model.

Same causal Transformer body as VSSM Phase I (nn_train2.py: 2 layers, width 128, 4 heads, context 64,
AdamW 2e-3, warm-up 100, cosine), on the education corpus v1 streams from seq_prep.py.
  control  Phase I reference: literal word history (unseen words -> <unk>), P(type symbol | h) x
           P(word | symbol, h) by the bucketed within-class softmax, tied to the input embedding.
  spr      symbol-plus-residual: input = E_sym[z] + E_res[w] (E_res is zero for <unk>, so a novel word
           enters through its symbol alone); output P(symbol | h) only; the word is resolved from the
           associative store, P(w | z, w-1, w-2) (prospective count resolver, training counts only).
           --scheme type | occ selects type-majority or occurrence symbols, for input and target alike.
Word bits are reported on in-vocabulary targets (both models); symbol bits on all targets. For occurrence
symbols the reported word bits are the code length of the (word, symbol) pair, an upper bound on word bits.
Usage: python3 seq_train.py DATA_NPZ OUT_DIR --head control|spr [--scheme type|occ] [--seed S] [--steps N]
"""
import argparse, json, math, time, os, sys, numpy as np, torch, torch.nn as nn, torch.nn.functional as Fn
ap = argparse.ArgumentParser(); ap.add_argument('data'); ap.add_argument('out')
ap.add_argument('--head', required=True); ap.add_argument('--scheme', default='type'); ap.add_argument('--seed', type=int, default=0)
ap.add_argument('--steps', type=int, default=3000); ap.add_argument('--d', type=int, default=128); ap.add_argument('--layers', type=int, default=2)
ap.add_argument('--T', type=int, default=64); ap.add_argument('--B', type=int, default=32); ap.add_argument('--lr', type=float, default=2e-3)
ap.add_argument('--every', type=int, default=250)
ap.add_argument('--init-only', action='store_true'); ap.add_argument('--eval-checkpoint', default=None); ap.add_argument('--rng-probe', action='store_true')
a = ap.parse_args()
torch.manual_seed(a.seed); np.random.seed(a.seed); torch.set_num_threads(2)
D = np.load(a.data); X = D['x']; FOLD = D['fold']; V = int(D['V']); K = int(D['K']); UNK = int(D['unk']); NOV = D['novel']
Z = D['zt'] if a.scheme == 'type' else D['zo']; RES = D['resT'] if a.scheme == 'type' else D['resO']
d, T = a.d, a.T
cls = torch.tensor(D['clsT'], dtype=torch.long)
if a.head == 'control':
    MEM = [torch.nonzero(cls == k).flatten() for k in range(K)]
    POS = torch.zeros(V, dtype=torch.long)
    for k in range(K): POS[MEM[k]] = torch.arange(len(MEM[k]))
    EDGES = [1, 8, 32, 128, 512, 2048, 1 << 20]
    BK = torch.full((K,), -1, dtype=torch.long); LOC = torch.zeros(K, dtype=torch.long); MB = []
    for b in range(len(EDGES) - 1):
        ks = [k for k in range(K) if EDGES[b] < len(MEM[k]) <= EDGES[b + 1]]
        if not ks: MB.append(None); continue
        Pm = max(len(MEM[k]) for k in ks); tab = torch.full((len(ks), Pm), V, dtype=torch.long)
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
        if a.head == 'sym': s._phantom = [nn.Embedding(V + 1, d)]   # drawn and discarded: not a module, not trained
        else: s.E = nn.Embedding(V + 1, d)                   # literal word embedding (control) or word residual (spr)
        if a.head in ('spr', 'sym'): s.S = nn.Embedding(K, d)
        s.pos = nn.Embedding(T, d); s.blocks = nn.ModuleList(Block() for _ in range(a.layers)); s.ln = nn.LayerNorm(d); s.dr = nn.Dropout(.1)
        s.cout = nn.Linear(d, K)
        if a.head == 'control': s.bias = nn.Parameter(torch.zeros(V))
        s.register_buffer('mask', torch.triu(torch.full((T, T), float('-inf')), 1))
    def body(s, x, z):
        if a.head == 'spr': h = s.S(z) + s.E(x) * (x != UNK).unsqueeze(-1)
        elif a.head == 'sym': h = s.S(z)                     # word-blind: no tensor indexed by the word
        else: h = s.E(x)
        h = s.dr(h + s.pos(torch.arange(x.shape[1]))); m = s.mask[:x.shape[1], :x.shape[1]]
        for b in s.blocks: h = b(h, m)
        return s.ln(h)
    def parts(s, x, z, y, yz):
        """per-token bits: (symbol bits, within-symbol neural bits; zero for spr, whose word comes from the store)"""
        h = s.body(x, z)
        tgt = cls[y] if a.head == 'control' else yz
        lc = Fn.cross_entropy(s.cout(h).flatten(0, 1), tgt.flatten(), reduction='none').view(y.shape) / math.log(2)
        if a.head in ('spr', 'sym'): return lc, torch.zeros(y.shape)
        return lc, s.inclass(h, y) / math.log(2)
    def inclass(s, h, y):  # VSSM Phase I bucketed class softmax, unchanged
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
            mem = tab[uq]; Em = Ew[mem]
            lg = torch.bmm(Hm, Em.transpose(1, 2)) + bw[mem].unsqueeze(1)
            lt = lg[inv, rank]
            out = out.index_put((sel,), torch.logsumexp(lt, -1) - lt.gather(1, POS[yf[sel]][:, None]).squeeze(1))
        return out.view(y.shape)

model = M()
if a.head == 'sym': nn.init.normal_(model._phantom[0].weight, std=.02); del model._phantom   # same draw as the spr E table
for mod in model.modules():
    if isinstance(mod, nn.Embedding): nn.init.normal_(mod.weight, std=.02)
import hashlib, resource
def rng_digest(): return hashlib.sha256(torch.get_rng_state().numpy().tobytes() + str(np.random.get_state()[1].tolist()).encode()).hexdigest()
INIT = dict(rng_after_init=rng_digest(), tensors={k: hashlib.sha256(v.detach().contiguous().numpy().tobytes()).hexdigest() for k, v in model.state_dict().items() if k != 'mask'})
n_params = sum(p.numel() for p in model.parameters())
opt = torch.optim.AdamW(model.parameters(), lr=a.lr, betas=(.9, .98), weight_decay=.01)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 100) * (.1 + .9 * .5 * (1 + math.cos(math.pi * min(1, s / a.steps)))))
idx0 = np.nonzero(FOLD == 0)[0]; X0, Z0 = X[idx0], Z[idx0]; N0 = len(X0)

def evaluate(fold, limit=None):
    ix = np.nonzero(FOLD == fold)[0]; x, z, nov, res = X[ix], Z[ix], NOV[ix], RES[ix]
    W = list(range(0, len(x) - 1, T // 2))
    if limit: W = W[:limit]
    model.eval(); acc = dict(sym=[], word=[], invocab=[], after_novel=[])
    with torch.no_grad():
        for i in range(0, len(W), 64):
            bx, bz, by, byz, bm, bn, br, ba = [], [], [], [], [], [], [], []
            for s0 in W[i:i + 64]:
                e = min(s0 + T, len(x) - 1); L = e - s0
                xi = np.full(T, UNK); zi = np.zeros(T, np.int64); yi = np.zeros(T, np.int64); yzi = np.zeros(T, np.int64); mi = np.zeros(T, bool)
                ni = np.zeros(T, bool); ri = np.zeros(T); ai = np.zeros(T, bool)
                xi[:L] = x[s0:e]; zi[:L] = z[s0:e]; yi[:L] = x[s0 + 1:e + 1]; yzi[:L] = z[s0 + 1:e + 1]; mi[:L] = True
                ni[:L] = nov[s0 + 1:e + 1] == 1; ri[:L] = res[s0 + 1:e + 1]
                for t in range(L): ai[t] = nov[max(0, s0 + t - 2):s0 + t + 1].any()
                if s0 > 0: mi[:T // 2] = False
                bx.append(xi); bz.append(zi); by.append(yi); byz.append(yzi); bm.append(mi); bn.append(ni); br.append(ri); ba.append(ai)
            tx = lambda q: torch.tensor(np.array(q), dtype=torch.long)
            ls, lw = model.parts(tx(bx), tx(bz), tx(by), tx(byz)); ls, lw = ls.numpy(), lw.numpy()
            bm, bn, br, ba = map(np.array, (bm, bn, br, ba))
            word = ls + (lw if a.head == 'control' else br)
            acc['sym'].append(ls[bm]); acc['word'].append(word[bm & ~bn]); acc['invocab'].append(bm[bm] & ~bn[bm]); acc['after_novel'].append(word[bm & ~bn & ba])
    model.train()
    cat = {k: np.concatenate(v) for k, v in acc.items()}
    return dict(symbol_bits=float(cat['sym'].mean()), word_bits_invocab=float(cat['word'].mean()), invocab_share=float(cat['invocab'].mean()),
                word_bits_after_novel=float(cat['after_novel'].mean()) if len(cat['after_novel']) else None, n_after_novel=int(len(cat['after_novel'])), n=int(len(cat['sym'])))

body = a.layers * (12 * d * d + T * d)
if a.head == 'control':
    cnt = np.bincount(X0, minlength=V)[:V]; sz = np.bincount(cls.numpy(), minlength=K); cand = float((cnt * sz[cls.numpy()]).sum() / cnt.sum())
    outf = d * K + d * cand
else: outf = d * K
fwd = 2 * (body + outf)
log = dict(args=vars(a), n_params=n_params, fwd_flops_tok=fwd, curve=[], init=INIT); t_train = 0.0
if a.init_only:
    os.makedirs(a.out, exist_ok=True); json.dump(log, open(f'{a.out}/init_{a.head}_s{a.seed}.json', 'w'), indent=1); print('init only', a.head, a.seed); sys.exit(0)
if a.eval_checkpoint:
    from safetensors.torch import load_file
    model.load_state_dict(load_file(a.eval_checkpoint)); print(json.dumps(dict(checkpoint=a.eval_checkpoint, val=evaluate(1)))); sys.exit(0)
BH = hashlib.sha256(); t_opt = 0.0
if a.rng_probe:   # one training-mode forward on the first batch, no backward or update: torch draws per step
    st = np.random.randint(0, N0 - T - 1, a.B); ii = st[:, None] + np.arange(T)[None]
    model.parts(torch.tensor(X0[ii], dtype=torch.long), torch.tensor(Z0[ii], dtype=torch.long), torch.tensor(X0[ii + 1], dtype=torch.long), torch.tensor(Z0[ii + 1], dtype=torch.long))
    print(json.dumps(dict(head=a.head, seed=a.seed, rng_after_first_forward=rng_digest()))); sys.exit(0)
for step in range(1, a.steps + 1):
    t1 = time.time()
    st = np.random.randint(0, N0 - T - 1, a.B); BH.update(st.astype(np.int64).tobytes()); ii = st[:, None] + np.arange(T)[None]
    bx = torch.tensor(X0[ii], dtype=torch.long); bz = torch.tensor(Z0[ii], dtype=torch.long)
    by = torch.tensor(X0[ii + 1], dtype=torch.long); byz = torch.tensor(Z0[ii + 1], dtype=torch.long)
    ls, lw = model.parts(bx, bz, by, byz); loss = (ls + lw).mean()
    opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); t2 = time.time(); opt.step(); t_opt += time.time() - t2; sched.step()
    t_train += time.time() - t1
    if step % a.every == 0 or step == a.steps:
        ev = evaluate(1, limit=600); tokens = step * a.B * T
        log['curve'].append(dict(step=step, train_s=round(t_train, 1), tokens=tokens, flops=3 * fwd * tokens + 14 * n_params * step, loss=float(loss), **ev))
        log['curve'][-1]['rng'] = rng_digest(); print(json.dumps(log['curve'][-1]), flush=True)
log['final'] = dict(val=evaluate(1)); log['train_s'] = t_train   # test fold is scored only at registered scoring
log.update(batch_sha256=BH.hexdigest(), optimiser_s=t_opt, peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
           optimiser_state_floats=2 * n_params, optimiser_flops_est=14 * n_params * a.steps)
name = f"{a.head}_{a.scheme if a.head in ('spr', 'sym') else 'type'}_s{a.seed}_n{a.steps}"
os.makedirs(a.out, exist_ok=True)
json.dump(log, open(f'{a.out}/{name}.json', 'w'), indent=1)
from safetensors.torch import save_file
save_file({k: v.contiguous() for k, v in model.state_dict().items()}, f'{a.out}/{name}.safetensors', metadata={'config': json.dumps(vars(a))})
print('FINAL', name, json.dumps(log['final']), n_params, round(t_train), flush=True)
