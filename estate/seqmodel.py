"""Frozen sequence model for operation (inference only): the symbol-plus-residual model of stage A.

Loads neural/<name>.safetensors with its JSON config and the vocabulary and symbol maps it was trained with
(neural/<name>.maps.json). score(tokens, type_symbols) returns the prospective symbol bits per token: how
surprising each next symbol is given the history. It never updates a weight.
"""
import json, math, os, torch, torch.nn as nn, torch.nn.functional as Fn
from safetensors.torch import load_file
import classifier as C

class _Block(nn.Module):
    def __init__(s, d):
        super().__init__(); s.l1 = nn.LayerNorm(d); s.att = nn.MultiheadAttention(d, 4, dropout=.1, batch_first=True)
        s.l2 = nn.LayerNorm(d); s.ff = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d)); s.dr = nn.Dropout(.1)
    def forward(s, x, m):
        h = s.l1(x); x = x + s.dr(s.att(h, h, h, attn_mask=m, need_weights=False)[0]); return x + s.dr(s.ff(s.l2(x)))

class SPR(nn.Module):
    def __init__(s, V, K, d, T, layers, unk):
        super().__init__(); s.E = nn.Embedding(V + 1, d); s.S = nn.Embedding(K, d); s.pos = nn.Embedding(T, d)
        s.blocks = nn.ModuleList(_Block(d) for _ in range(layers)); s.ln = nn.LayerNorm(d); s.dr = nn.Dropout(.1); s.cout = nn.Linear(d, K)
        s.register_buffer('mask', torch.triu(torch.full((T, T), float('-inf')), 1)); s.unk = unk; s.T = T
    def forward(s, x, z):
        h = s.S(z) + s.E(x) * (x != s.unk).unsqueeze(-1); h = s.dr(h + s.pos(torch.arange(x.shape[1]))); m = s.mask[:x.shape[1], :x.shape[1]]
        for b in s.blocks: h = b(h, m)
        return s.cout(s.ln(h))

class FrozenModel:
    def __init__(self, path_stem):
        cfg = json.load(open(path_stem + '.json')); maps = json.load(open(path_stem + '.maps.json'))
        a = cfg['args']; self.vocab = {w: i for i, w in enumerate(maps['vocab'])}; self.sym = {tuple(z): i for i, z in enumerate(maps['symbols'])}
        self.unk = self.vocab['<unk>']; V = len(maps['vocab']); K = len(maps['symbols'])
        self.net = SPR(V, K, a['d'], a['T'], a['layers'], self.unk); self.net.load_state_dict(load_file(path_stem + '.safetensors')); self.net.eval()
        self.T = a['T']; self.name = os.path.basename(path_stem)
    def ids(self, flat, st):
        x, z = [], []
        for w, s in zip(flat, st):
            key = w if (w in C.P or w in C.PH or w == '</p>') else w.lower()
            x.append(self.vocab.get(key, self.unk)); z.append(self.sym.get(tuple(s), self.sym.get(('unknown', s[1]), 0)))
        return x, z
    @torch.no_grad()
    def score(self, flat, st):
        x, z = self.ids(flat, st); bits = []
        for s0 in range(0, max(1, len(x) - 1), self.T):
            xs, zs = x[s0:s0 + self.T + 1], z[s0:s0 + self.T + 1]
            if len(xs) < 2: break
            lg = self.net(torch.tensor([xs[:-1]]), torch.tensor([zs[:-1]]))
            bits += (Fn.cross_entropy(lg[0], torch.tensor(zs[1:]), reduction='none') / math.log(2)).tolist()
        return dict(model=self.name, symbol_bits=sum(bits) / max(1, len(bits)), per_token=bits, prospective=True)
