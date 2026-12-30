"""Common machinery for the VSSM tensor-geometry investigation (pre-registered; interrogation only).

Models are loaded from ISOLATED READ-ONLY COPIES of the Stage A checkpoints (never from the estate). Every intervention
(residual zeroing, subspace projection, head ablation, context masking) acts on transient tensors inside a manual
forward pass; no parameter is changed and nothing is written back. The manual forward pass is checked against the
original implementation (seq_train / seqmodel) before use.
"""
import json, math, os, sys, hashlib
import numpy as np, torch, torch.nn.functional as Fn
from safetensors.torch import load_file
torch.set_num_threads(2); torch.set_grad_enabled(False)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
COPIES = os.environ.get('GEO_COPIES', '/home/claude/geometry/models_frozen_copies')
DATA = os.environ.get('GEO_DATA', '/home/claude/stageA/seq/data.npz')
EDU = os.environ.get('GEO_EDU', '/home/claude/estates/education-gen1')
T, D, H = 64, 128, 4
DH = D // H

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

class Model:
    """Weights of one checkpoint as plain tensors. kind: 'spr' (symbol + word residual -> symbol) or 'control'
    (word -> symbol x word-in-class). Arms of the matched programme reuse the same body ('A','B','C')."""
    def __init__(self, path_stem, kind=None):
        self.name = os.path.basename(path_stem); self.w = load_file(path_stem + '.safetensors'); self.sha = sha(path_stem + '.safetensors')
        self.kind = kind or ('spr' if 'S.weight' in self.w else 'control')
        self.layers = len({k.split('.')[1] for k in self.w if k.startswith('blocks.')})
    def embed(self, x, z, residual=True, s_proj=None, pos_ids=None):
        """Input vectors. s_proj: (P) projection removed from the symbol table rows used (S' = S - S P)."""
        w = self.w; h = 0
        if 'S.weight' in w:
            S = w['S.weight']
            if s_proj is not None: S = S - S @ s_proj
            h = h + S[z]
        if 'E.weight' in w and residual:
            e = w['E.weight'][x]
            if self.kind == 'spr': e = e * (x != UNK).unsqueeze(-1)
            h = h + e
        return h + (w['pos.weight'][pos_ids] if pos_ids is not None else w['pos.weight'][:x.shape[1]])
    def block(self, i, h, mask, ablate_heads=(), want_attn=False):
        w = self.w; p = f'blocks.{i}.'
        x = Fn.layer_norm(h, (D,), w[p + 'l1.weight'], w[p + 'l1.bias'])
        qkv = x @ w[p + 'att.in_proj_weight'].T + w[p + 'att.in_proj_bias']
        q, k, v = qkv.split(D, -1)
        B_, L = x.shape[:2]
        q = q.view(B_, L, H, DH).transpose(1, 2); k = k.view(B_, L, H, DH).transpose(1, 2); v = v.view(B_, L, H, DH).transpose(1, 2)
        a = (q @ k.transpose(-1, -2)) / math.sqrt(DH) + mask
        a = torch.softmax(a, -1); o = a @ v                                    # B,H,L,DH
        for hd in ablate_heads: o[:, hd] = 0
        o = o.transpose(1, 2).reshape(B_, L, D) @ w[p + 'att.out_proj.weight'].T + w[p + 'att.out_proj.bias']
        h = h + o
        y = Fn.layer_norm(h, (D,), w[p + 'l2.weight'], w[p + 'l2.bias'])
        y = Fn.gelu(y @ w[p + 'ff.0.weight'].T + w[p + 'ff.0.bias']) @ w[p + 'ff.2.weight'].T + w[p + 'ff.2.bias']
        return h + y, (a if want_attn else None)
    def forward(self, x, z, residual=True, s_proj=None, band=None, ablate=None, stream_proj=None, want=(), pos_ids=None):
        """Logits over symbols, final hidden h (the vector entering the output projection), optional attention and
        per-layer states. band: keys restricted to the last BAND positions (positions/embeddings unchanged).
        ablate: {layer: [heads]}. stream_proj: (layer_after, P) removes P from the residual stream after that layer."""
        L = x.shape[1]; i = torch.arange(L)
        mask = torch.where(i[None, :] <= i[:, None], 0.0, float('-inf'))
        if band is not None: mask = torch.where(i[:, None] - i[None, :] < band, mask, torch.tensor(float('-inf')))
        h = self.embed(x, z, residual, s_proj, pos_ids); out = dict(states=[h] if 'states' in want else None, attn=[])
        if stream_proj is not None and stream_proj[0] == 0: h = h - h @ stream_proj[1]
        for li in range(self.layers):
            h, a = self.block(li, h, mask, (ablate or {}).get(li, ()), 'attn' in want)
            if stream_proj is not None and stream_proj[0] == li + 1: h = h - h @ stream_proj[1]
            if 'attn' in want: out['attn'].append(a)
            if 'states' in want: out['states'].append(h)
        hf = Fn.layer_norm(h, (D,), self.w['ln.weight'], self.w['ln.bias'])
        out['h'] = hf; out['logits'] = hf @ self.w['cout.weight'].T + self.w['cout.bias']
        return out

# ---------------------------------------------------------------- data
_D = np.load(DATA); X, FOLD, ZT = _D['x'], _D['fold'], _D['zt']; UNK = int(_D['unk']); K = int(_D['K']); V = int(_D['V'])
META = json.load(open(os.path.join(COPIES, 'maps.json'))); SYMS = [tuple(z) for z in META['symbols']]
SEM = np.array([z[0] for z in SYMS]); SYN = np.array([z[1] for z in SYMS])
SEMS, SEM_ID = np.unique(SEM, return_inverse=True); SYNS, SYN_ID = np.unique(SYN, return_inverse=True)

def passage_ids():
    """Passage id of every stream token: the stream is the concatenation of the education threads in insertion order
    (verified token for token at registration)."""
    import sqlite3; from store import unpack_ints
    A = sqlite3.connect(f'file:{EDU}/associative.sqlite?mode=ro', uri=True); L = sqlite3.connect(f'file:{EDU}/literal.sqlite?mode=ro', uri=True)
    n = dict(A.execute('SELECT passage, n_tokens FROM thread'))
    out = []
    for i, (p,) in enumerate(L.execute('SELECT id FROM passage ORDER BY rowid')): out += [i] * n[p]
    A.close(); L.close(); return np.array(out)
PASSAGE = passage_ids(); assert len(PASSAGE) == len(X)

FOLD_IX = {f: np.flatnonzero(FOLD == f) for f in (0, 1, 2)}
def windows(fold, stride=32):
    """Windows of T tokens (+1 target) over the concatenation of FOLD's passages (as Stage A evaluated); scored
    positions 32..63, so each token is scored once with at least 32 tokens of history. Returns (fold, start) pairs."""
    n = len(FOLD_IX[fold]); return [(fold, s) for s in range(0, n - T - 1, stride)]

def batch(starts):
    f = starts[0][0]; s = np.array([b for _, b in starts]); ii = FOLD_IX[f][s[:, None] + np.arange(T + 1)[None]]
    x = torch.tensor(X[ii[:, :-1]]); z = torch.tensor(ZT[ii[:, :-1]]); y = torch.tensor(ZT[ii[:, 1:]])
    return x, z, y, ii[:, 1:]

def symbol_bits(logits, y):
    """Joint, marginal syntactic, marginal semantic and conditional semantic|syntactic bits per target."""
    lp = torch.log_softmax(logits, -1)                                          # ..., K
    joint = -lp.gather(-1, y.unsqueeze(-1)).squeeze(-1) / math.log(2)
    p = lp.exp()
    syn_idx = torch.tensor(SYN_ID); sem_idx = torch.tensor(SEM_ID)
    psyn = torch.zeros(*p.shape[:-1], len(SYNS)).index_add_(-1, syn_idx, p)
    psem = torch.zeros(*p.shape[:-1], len(SEMS)).index_add_(-1, sem_idx, p)
    syn = -torch.log2(psyn.gather(-1, syn_idx[y].unsqueeze(-1)).squeeze(-1).clamp_min(1e-30))
    sem = -torch.log2(psem.gather(-1, sem_idx[y].unsqueeze(-1)).squeeze(-1).clamp_min(1e-30))
    return dict(joint=joint, syn=syn, sem=sem, sem_given_syn=joint - syn)

def evaluate(model, fold, max_windows=None, **kw):
    """Mean bits over scored positions (32..63) of every window in FOLD, with per-token arrays and passage ids."""
    st = windows(fold)
    if max_windows: st = st[:max_windows]
    acc = {k: [] for k in ('joint', 'syn', 'sem', 'sem_given_syn')}; pas = []
    for i in range(0, len(st), 64):
        x, z, y, tgt = batch(st[i:i + 64])
        o = model.forward(x, z, **kw); b = symbol_bits(o['logits'][:, 32:], y[:, 32:])
        for k in acc: acc[k].append(b[k].reshape(-1).numpy())
        pas.append(PASSAGE[tgt[:, 32:]].reshape(-1))
    return {k: np.concatenate(v) for k, v in acc.items()} | dict(passage=np.concatenate(pas))

def cluster_ci(x, groups, alpha=0.05, B=4000, seed=0):
    x = np.asarray(x, float); g = np.asarray(groups); u, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x); n = np.bincount(inv); rng = np.random.default_rng(seed); m = []
    for _ in range(B):
        pick = rng.integers(0, len(u), len(u)); m.append(s[pick].sum() / n[pick].sum())
    return float(x.mean()), float(np.quantile(m, alpha / 2)), float(np.quantile(m, 1 - alpha / 2))

def load(name): return Model(os.path.join(COPIES, name))
FROZEN = dict(spr0='spr_type_s0_n3000', spr1='spr_type_s1_n3000', ctl0='control_type_s0_n3000', ctl1='control_type_s1_n3000')

# ---------------------------------------------------------------- addendum A1: exact receptive field
def evaluate_rf(model, fold, k, max_windows=None, want_h=False, **kw):
    """Exact K-token receptive field with positional indices preserved (addendum A1). For every scored target
    (window positions 32..63, the same targets and order as evaluate), the model reads ONLY the K tokens before
    the target, placed at their original positions q-K+1..q, so no layer can reach an earlier token."""
    st = windows(fold)
    if max_windows: st = st[:max_windows]
    acc = {kk: [] for kk in ('joint', 'syn', 'sem', 'sem_given_syn')}; pas = []; hs = []
    q = np.arange(32, 64); off = np.arange(-k + 1, 1)
    for i in range(0, len(st), 64):
        f = st[i][0]; s0 = np.array([b for _, b in st[i:i + 64]])
        rows = (s0[:, None, None] + q[None, :, None] + off[None, None, :]).reshape(-1, k)      # inputs
        tgt = (s0[:, None] + q[None, :] + 1).reshape(-1)
        ii = FOLD_IX[f][rows]; ti = FOLD_IX[f][tgt]
        pid = torch.tensor(np.broadcast_to(q[None, :, None] + off[None, None, :], (len(s0), 32, k)).reshape(-1, k).copy())
        o = model.forward(torch.tensor(X[ii]), torch.tensor(ZT[ii]), pos_ids=pid, **kw)
        b = symbol_bits(o['logits'][:, -1], torch.tensor(ZT[ti]))
        for kk in acc: acc[kk].append(b[kk].numpy())
        pas.append(PASSAGE[ti])
        if want_h: hs.append(o['h'][:, -1].numpy())
    out = {kk: np.concatenate(v) for kk, v in acc.items()} | dict(passage=np.concatenate(pas))
    if want_h: out['h'] = np.concatenate(hs)
    return out
