import sys, torch, numpy as np, json, math, torch.nn.functional as Fn
src = open('nn_train2.py').read().split('model = M()')[0]
g = {}; sys.argv = ['x', '--head', 'hier', '--scheme', 'SY']; exec(compile(src, 'x', 'exec'), g)
m = g['M'](); m.load_state_dict(torch.load('nn/hier_SY_cad0_s0.pt')); m.eval()
D = g['D']; cls = g['cls']; V = 12845
x0 = D['x2']; idx = np.arange(64)[None] + np.arange(0, 64 * 8, 64)[:, None]
bx = torch.tensor(x0[idx], dtype=torch.long); by = torch.tensor(np.where(D['tgt2'][idx + 1] == 1, x0[idx + 1], 0), dtype=torch.long)
with torch.no_grad():
    h = m.body(bx, torch.zeros_like(bx)); new = m.inclass(h, by)
    wl = h @ m.E.weight[:V].T + m.bias; member = cls.view(1, 1, V) == cls[by].unsqueeze(-1)
    old = Fn.cross_entropy(wl.masked_fill(~member, float('-inf')).flatten(0, 1), by.flatten(), reduction='none').view(by.shape)
print('max |efficient - masked| nats:', float((new - old).abs().max()))
