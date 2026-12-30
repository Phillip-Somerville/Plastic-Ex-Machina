"""Matched training programme (pre-registered Part II; run only after the frozen-model interrogation, Part I).

Three isolated experimental arms on the Stage A education streams, two seeds each. Outputs go to a separate
experimental directory; no existing model, estate or iterator file is read for writing.
  A  symbolic generator          input symbols only (no lexical residual)        -> output symbols
  B  lexical, symbol-supervised  input literal words                             -> output symbols
  C  purely lexical              input literal words                             -> output literal words (tied), no symbol supervision
Common: the Stage A / VSSM Phase I body (2 layers, width 128, 4 heads, context 64, pre-norm, GELU x4, dropout 0.1),
AdamW 2e-3 (0.9, 0.98), weight decay 0.01, warm-up 100, cosine to 0.1, 3000 steps of 32 x 64 tokens, gradient clip
1.0, N(0, 0.02) embedding initialisation. The seed fixes initialisation AND the training-window sample, so arms with
the same seed see identical batches.
Usage: python3 train_matched.py ARM SEED OUT_DIR
"""
import hashlib, json, math, os, sys, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as Fn
ARM, SEED, OUT = sys.argv[1], int(sys.argv[2]), sys.argv[3]; assert ARM in ('A', 'B', 'C')
DATA = os.environ.get('GEO_DATA', '/home/claude/stageA/seq/data.npz')
torch.manual_seed(SEED); np.random.seed(SEED); torch.set_num_threads(2)
Dz = np.load(DATA); X, FOLD, Z = Dz['x'], Dz['fold'], Dz['zt']; V, K, UNK = int(Dz['V']), int(Dz['K']), int(Dz['unk'])
d, T, B, LR = 128, 64, 32, 2e-3
STEPS = int(os.environ.get('GEO_SMOKE_STEPS', 3000))   # smoke test only; the registered value is 3000

class Block(nn.Module):
    def __init__(s):
        super().__init__(); s.l1 = nn.LayerNorm(d); s.att = nn.MultiheadAttention(d, 4, dropout=.1, batch_first=True)
        s.l2 = nn.LayerNorm(d); s.ff = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d)); s.dr = nn.Dropout(.1)
    def forward(s, x, m):
        h = s.l1(x); x = x + s.dr(s.att(h, h, h, attn_mask=m, need_weights=False)[0]); return x + s.dr(s.ff(s.l2(x)))
class M(nn.Module):
    def __init__(s):
        super().__init__()
        if ARM == 'A': s.S = nn.Embedding(K, d)
        else: s.E = nn.Embedding(V + 1, d)
        s.pos = nn.Embedding(T, d); s.blocks = nn.ModuleList(Block() for _ in range(2)); s.ln = nn.LayerNorm(d); s.dr = nn.Dropout(.1)
        if ARM in ('A', 'B'): s.cout = nn.Linear(d, K)
        else: s.bias = nn.Parameter(torch.zeros(V))
        s.register_buffer('mask', torch.triu(torch.full((T, T), float('-inf')), 1))
    def forward(s, x, z):
        h = s.S(z) if ARM == 'A' else s.E(x)
        h = s.dr(h + s.pos(torch.arange(x.shape[1]))); m = s.mask[:x.shape[1], :x.shape[1]]
        for b in s.blocks: h = b(h, m)
        h = s.ln(h)
        return s.cout(h) if ARM in ('A', 'B') else h @ s.E.weight[:V].T + s.bias
model = M()
for mod in model.modules():
    if isinstance(mod, nn.Embedding): nn.init.normal_(mod.weight, std=.02)
opt = torch.optim.AdamW(model.parameters(), lr=LR, betas=(.9, .98), weight_decay=.01)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda st: min(1, (st + 1) / 100) * (.1 + .9 * .5 * (1 + math.cos(math.pi * min(1, st / STEPS)))))
idx0 = np.nonzero(FOLD == 0)[0]; X0, Z0 = X[idx0], Z[idx0]; N0 = len(X0)
parts = {n: p.numel() for n, p in model.named_parameters()}
size = dict(total=sum(parts.values()), input_embedding=parts.get('S.weight', 0) + parts.get('E.weight', 0), positional=parts['pos.weight'],
            body=sum(v for n, v in parts.items() if n.startswith('blocks.') or n.startswith('ln.')),
            output_head=parts.get('cout.weight', 0) + parts.get('cout.bias', 0) + parts.get('bias', 0) + (parts['E.weight'] if ARM == 'C' else 0),
            output_head_tied_to_input=ARM == 'C')
body_flops = 2 * (12 * d * d + T * d); fwd = 2 * (body_flops + d * (K if ARM in ('A', 'B') else V))
BH = hashlib.sha256()                                    # addendum A5: digest of every training-window start
log = dict(arm=ARM, seed=SEED, steps=STEPS, batch=B, context=T, width=d, lr=LR, parameters=size, fwd_flops_per_token=fwd, curve=[]); t_train = 0.0
for step in range(1, STEPS + 1):
    t1 = time.time(); st = np.random.randint(0, N0 - T - 1, B); BH.update(st.astype(np.int64).tobytes()); ii = st[:, None] + np.arange(T)[None]
    bx = torch.tensor(X0[ii]); bz = torch.tensor(Z0[ii]); by = torch.tensor(X0[ii + 1]); byz = torch.tensor(Z0[ii + 1])
    lg = model(bx, bz); tgt = byz if ARM in ('A', 'B') else by
    loss = Fn.cross_entropy(lg.flatten(0, 1), tgt.flatten())
    opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); sched.step(); t_train += time.time() - t1
    if step % 250 == 0 or step == STEPS: log['curve'].append(dict(step=step, loss=float(loss), train_s=round(t_train, 1))); print(json.dumps(log['curve'][-1]), flush=True)
log['batch_sha256'] = BH.hexdigest(); log['train_s'] = t_train; log['train_flops'] = 3 * fwd * STEPS * B * T
os.makedirs(OUT, exist_ok=True); name = f'arm{ARM}_s{SEED}_n{STEPS}'
from safetensors.torch import save_file
save_file({k: v.contiguous() for k, v in model.state_dict().items()}, os.path.join(OUT, name + '.safetensors'), metadata={'arm': ARM, 'seed': str(SEED)})
json.dump(log, open(os.path.join(OUT, name + '.json'), 'w'), indent=1); print('saved', name, size, round(t_train))
