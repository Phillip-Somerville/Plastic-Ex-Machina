import sys, torch, numpy as np
src = open('nn_train2.py').read().split('model = M()')[0]
for sch in ('SY', 'SY.brown'):
    g = {}; sys.argv = ['x', '--head', 'hier', '--scheme', sch]; exec(compile(src, 'x', 'exec'), g)
    m = g['M'](); m.load_state_dict(torch.load(f'nn2/hier_{sch}_cad0_s0_sp0_d128_n2000.pt')); m.eval(); D = g['D']
    x0 = D['x2']; idx = np.arange(64)[None] + np.arange(0, 64 * 32, 64)[:, None]
    bx = torch.tensor(x0[idx], dtype=torch.long); by = torch.tensor(np.where(D['tgt2'][idx + 1] == 1, x0[idx + 1], 0), dtype=torch.long)
    with torch.no_grad():
        h = m.body(bx, torch.zeros_like(bx)); a = m.inclass(h, by); b = m.inclass_loop(h, by)
    print(sch, 'max |bucketed - loop| =', float((a - b).abs().max()))
