"""G5: reciprocal interrogation and counterfactual displacement (pre-registered; observational correspondence only).

No displacement is ever applied to the generator: every quantity is computed on transient copies of logits and hidden
states. Evidence comes from the exploratory faculty (explore.py, read-only) over an explicit education partition;
cursors are test-split positions, so the evidence partitions are disjoint from the cursor passages, the education
estate is frozen, and no occurrence symbol is used.

Usage: python3 g5.py OUT_DIR [--check]
"""
import json, math, os, sys, time
import numpy as np, torch
import gcommon as G
import explore as XP

OUT = sys.argv[1]; CHECK = '--check' in sys.argv; os.makedirs(OUT, exist_ok=True)
NCUR, MAXD, MINSUP, ALPHA, RSTAR_CAPTURE, FID_MIN = (60 if CHECK else 2000), 4, 10, 1.0, 0.80, 0.50
SEEDS = ('spr0', 'spr1'); BOUND_Z = G.SYMS.index(('punct', '</p>'))
SYM_IX = {'%s/%s' % z: i for i, z in enumerate(G.SYMS)}

def cursors(fold):
    """Positions j in the fold stream: >= 64 tokens of stream history; the target and its 4 predecessors in one
    paragraph of one passage (no paragraph boundary among them). Seeded sample, split into halves A and B."""
    ix = G.FOLD_IX[fold]; z = G.ZT[ix]; pas = G.PASSAGE[ix]; n = len(ix); ok = []
    for j in range(64, n):
        if pas[j - MAXD] != pas[j] or (z[j - MAXD:j + 1] == BOUND_Z).any(): continue
        ok.append(j)
    rng = np.random.default_rng(31); pick = np.sort(rng.choice(ok, NCUR, replace=False)); A, B = pick[0::2], pick[1::2]
    return ix, A, B

def model_states(m, ix, js, residual=False):
    """Logits, final hidden h (entering the output projection) and layer attention at the last input position,
    predicting the token at j from the 64 preceding fold tokens."""
    out = dict(logits=[], h=[], attn=[])
    for i in range(0, len(js), 64):
        jj = js[i:i + 64]; ii = ix[jj[:, None] - 64 + np.arange(64)[None]]
        x = torch.tensor(G.X[ii]); z = torch.tensor(G.ZT[ii]); o = m.forward(x, z, residual=residual, want=('attn',))
        out['logits'].append(o['logits'][:, -1].double()); out['h'].append(o['h'][:, -1].double())
        out['attn'].append(torch.stack([a[:, :, -1, :] for a in o['attn']], 1).double())      # B, layer, head, key
    return {k: torch.cat(v) for k, v in out.items()}

def evidence(explorer, view, ix, js, bg):
    """Smoothed evidence distribution over the K symbols from the deepest supported level (support >= MINSUP) of the
    configuration 'T:z-4 T:z-3 T:z-2 T:z-1 ?', plus that depth."""
    P, depth = [], []
    for j in js:
        prev = G.ZT[ix[j - MAXD:j]]; cfg = ' '.join('T:%s/%s' % G.SYMS[k] for k in prev) + ' ?'
        r = explorer.explore(cfg, view=view, certify=False, top=1)
        lv = next((i for i, L in enumerate(r.levels) if len(L['windows']) >= MINSUP), len(r.levels) - 1)
        L = r.levels[lv]; w = L['windows'][:, L['open_cols'][0]]
        cnt = np.zeros(G.K)
        for t, c in zip(*np.unique(view.typ[w], return_counts=True)):
            k = SYM_IX.get(view.symbols[int(t)])
            if k is not None: cnt[k] += c
        P.append((cnt + ALPHA * bg) / (cnt.sum() + ALPHA)); depth.append(L['depth'])
    return torch.tensor(np.array(P)), np.array(depth)

def background(view):
    c = np.zeros(G.K)
    for t, n in zip(*np.unique(view.typ[(view.para >= 0)], return_counts=True)):
        k = SYM_IX.get(view.symbols[int(t)])
        if k is not None: c[k] += n
    c += 0.5; return c / c.sum()

def kl(p, logq): return (p * (torch.log(p) - logq)).sum(-1)

def displacement(m, st, pE):
    C = m.w['cout.weight'].double(); N = C.shape[0]; J = torch.eye(N, dtype=torch.float64) - 1.0 / N
    JC = J @ C; pinv = torch.linalg.pinv(JC)
    lpM = torch.log_softmax(st['logits'], -1); q = (torch.log(pE) - lpM) @ J.T
    dh = q @ pinv.T; r = q - dh @ JC.T
    lpP = torch.log_softmax(st['logits'] + dh @ C.T, -1)
    k0 = kl(pE, lpM); k1 = kl(pE, lpP)
    return dict(dh=dh, q=q, r=r, explained=1 - (r ** 2).sum(-1) / (q ** 2).sum(-1), fidelity=1 - k1 / k0, kl_model=k0, kl_displaced=k1), C

def captured(st, pE, dh, C, basis):
    lpM = torch.log_softmax(st['logits'], -1); k0 = kl(pE, lpM)
    full = k0 - kl(pE, torch.log_softmax(st['logits'] + dh @ C.T, -1)); out = []
    for r in range(1, basis.shape[1] + 1):
        Br = basis[:, :r]; d = (dh @ Br) @ Br.T
        out.append(float((k0 - kl(pE, torch.log_softmax(st['logits'] + d @ C.T, -1))).sum() / full.sum()))
    return out

def spearman_ci(x, y, groups, alpha, B=2000, seed=0):
    from scipy.stats import spearmanr
    rho = spearmanr(x, y).statistic; u, inv = np.unique(groups, return_inverse=True); rng = np.random.default_rng(seed); bs = []
    members = [np.flatnonzero(inv == k) for k in range(len(u))]
    for _ in range(B):
        sel = np.concatenate([members[k] for k in rng.integers(0, len(u), len(u))]); bs.append(spearmanr(x[sel], y[sel]).statistic)
    return float(rho), float(np.nanquantile(bs, alpha / 2)), float(np.nanquantile(bs, 1 - alpha / 2))

def main():
    t0 = time.time(); ix, A, B = cursors(1 if CHECK else 2); out = dict(cursors_A=int(len(A)), cursors_B=int(len(B)), min_support=MINSUP, max_depth=MAXD, alpha=ALPHA)
    parts = dict(calibration=('train',), substantive=('test',) if CHECK else ('validation',))   # check: validation cursors, test evidence
    ev = {}
    for name, splits in parts.items():
        ex = XP.Explorer(G.EDU, education_splits=splits); v = ex.view('retrospective', estates=('education',)); bg = background(v)
        pA, dA = evidence(ex, v, ix, A, bg); pB, dB = evidence(ex, v, ix, B, bg); ev[name] = dict(A=(pA, dA), B=(pB, dB))
        out[f'{name}_depths_B'] = {str(k): int(n) for k, n in zip(*np.unique(dB, return_counts=True))}
    if CHECK:
        out['evidence_rows_sum_to_one'] = bool(all(torch.allclose(ev[n][h][0].sum(-1), torch.ones(1, dtype=torch.float64)) for n in ev for h in 'AB'))
        out['evidence_strictly_positive'] = bool(all((ev[n][h][0] > 0).all() for n in ev for h in 'AB'))
    for s in SEEDS:
        m = G.load(G.FROZEN[s]); res = {}
        stA, stB = model_states(m, ix, A), model_states(m, ix, B)
        if CHECK:
            C = m.w['cout.weight'].double(); dd, _ = displacement(m, stB, ev['substantive']['B'][0])
            out[s] = dict(residual_orthogonal_to_range=float((dd['r'] @ (torch.eye(G.K, dtype=torch.float64) - 1.0 / G.K) @ C).abs().max()),
                          logits_reproduce=bool(torch.allclose(torch.log_softmax(stB['logits'], -1).exp().sum(-1), torch.ones(1, dtype=torch.float64))))
            continue
        for name in parts:
            (pA, dA), (pB, dB) = ev[name]['A'], ev[name]['B']
            dispA, C = displacement(m, stA, pA); dispB, _ = displacement(m, stB, pB)
            basis = torch.linalg.svd(dispA['dh'], full_matrices=False)[2].T          # from independent cursors A
            cap = captured(stB, pB, dispB['dh'], C, basis); rstar = next((i + 1 for i, c in enumerate(cap) if c >= RSTAR_CAPTURE), None)
            basisB = torch.linalg.svd(dispB['dh'], full_matrices=False)[2].T
            ang = torch.linalg.svdvals(basis[:, :16].T @ basisB[:, :16]).tolist()
            sv = torch.linalg.svdvals(dispB['dh']) ** 2
            res[name] = dict(representable_norm=float(dispB['dh'].norm(dim=-1).mean()), residual_norm=float(dispB['r'].norm(dim=-1).mean()),
                             fraction_explained=float(dispB['explained'].mean()), fidelity_mean=float(dispB['fidelity'].mean()), fidelity_median=float(dispB['fidelity'].median()),
                             kl_model=float(dispB['kl_model'].mean()), kl_displaced=float(dispB['kl_displaced'].mean()),
                             effective_rank=float(sv.sum() ** 2 / (sv ** 2).sum()), captured_by_rank=cap[:32], r_star=rstar,
                             basis_stability_A_vs_B_top16_cosines=ang)
            res[name]['basis_dh'] = None
            if name == 'substantive':
                # attention-to-depth: attention mass on keys more than 2 positions back (fixed window), against supported depth
                att = stB['attn'][:, :, :, :-3].sum(-1).numpy()                       # B, layer, head (keys at distance > 2)
                grp = G.PASSAGE[ix[B]]; res['attention_depth'] = {}
                for l in range(att.shape[1]):
                    for h in range(att.shape[2]):
                        res['attention_depth'][f'{l}.{h}'] = spearman_ci(dB.astype(float), att[:, l, h], grp, 0.05 / 8, B=1000)
        # stability across partitions
        bc = torch.linalg.svd(displacement(m, stB, ev['calibration']['B'][0])[0]['dh'], full_matrices=False)[2].T[:, :16]
        bsb = torch.linalg.svd(displacement(m, stB, ev['substantive']['B'][0])[0]['dh'], full_matrices=False)[2].T[:, :16]
        res['basis_stability_calibration_vs_substantive_top16_cosines'] = torch.linalg.svdvals(bc.T @ bsb).tolist()
        # secondary: residual intact
        stBi = model_states(m, ix, B, residual=True); di, _ = displacement(m, stBi, ev['substantive']['B'][0])
        res['intact_secondary'] = dict(fraction_explained=float(di['explained'].mean()), fidelity_mean=float(di['fidelity'].mean()), kl_model=float(di['kl_model'].mean()))
        out[s] = res
    if not CHECK:
        out['P5a'] = {s: dict(r_star=out[s]['substantive']['r_star'], fidelity=out[s]['substantive']['fidelity_mean'],
                              met=out[s]['substantive']['r_star'] is not None and out[s]['substantive']['r_star'] <= 16 and out[s]['substantive']['fidelity_mean'] >= FID_MIN) for s in SEEDS}
        out['P5a']['met'] = all(out['P5a'][s]['met'] for s in SEEDS)
        out['P5b'] = {s: dict(heads=[h for h, (rho, lo, hi) in out[s]['attention_depth'].items() if rho > 0 and lo > 0]) for s in SEEDS}
        for s in SEEDS: out['P5b'][s]['met'] = bool(out['P5b'][s]['heads'])
        out['P5b']['met'] = all(out['P5b'][s]['met'] for s in SEEDS)
        for s in SEEDS: out[s]['substantive']['attention_depth'] = out[s].pop('attention_depth', out[s]['substantive'].get('attention_depth'))
    out['seconds'] = round(time.time() - t0, 1)
    json.dump(out, open(os.path.join(OUT, 'g5.json'), 'w'), indent=1, default=float)
    print(json.dumps(out if CHECK else {k: v for k, v in out.items() if k.startswith('P')}, indent=1, default=float)[:2500])

if __name__ == '__main__': main()
