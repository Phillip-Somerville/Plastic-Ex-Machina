"""Stages G0-G4 of the VSSM tensor-geometry investigation (pre-registered). Interrogation of isolated copies only.

Usage: python3 stages.py STAGE OUT_DIR [--check]
  STAGE in g0 g1 g2 g3 g4. --check runs engineering checks on validation data only and prints no score.
Primary model state: the symbol-plus-residual models (seeds 0 and 1) with the word residual zeroed (the symbolic
pathway); the residual-intact state is secondary. The controls (literal input) are reported descriptively.
"""
import json, math, os, sys, time
import numpy as np, torch
import gcommon as G

OUT = sys.argv[2]; CHECK = '--check' in sys.argv; os.makedirs(OUT, exist_ok=True)
SEEDS = ('spr0', 'spr1'); RNG = np.random.default_rng(20261230)
SUB = 1500                       # test windows used for random-control comparisons (fixed prefix of the test windows)
def save(name, obj): json.dump(obj, open(os.path.join(OUT, name), 'w'), indent=1, default=float)
def mean_ci(r, key): return G.cluster_ci(r[key], r['passage'])
def counts0(): return np.bincount(G.ZT[G.FOLD == 0], minlength=G.K)
N0 = counts0()

# ============================================================ G0 residual reliance
def g0():
    out = {}
    for s in SEEDS:
        m = G.load(G.FROZEN[s]); fold = 1 if CHECK else 2; mw = 20 if CHECK else None
        a = G.evaluate(m, fold, mw, residual=True); b = G.evaluate(m, fold, mw, residual=False)
        if CHECK: out[s] = dict(tokens=len(a['joint']), shapes_ok=a['joint'].shape == b['joint'].shape); continue
        d = b['joint'] - a['joint']
        out[s] = dict(intact=mean_ci(a, 'joint'), zeroed=mean_ci(b, 'joint'), cost=G.cluster_ci(d, a['passage']),
                      cost_syn=G.cluster_ci(b['syn'] - a['syn'], a['passage']), cost_sem=G.cluster_ci(b['sem'] - a['sem'], a['passage']),
                      tokens=int(len(d)), passes_operational_criterion=bool(d.mean() <= 0.25))
    save('g0.json', out); return out

# ============================================================ G1 geometric organisation
LAMBDA, NFOLD, NPERM, NINIT, KSUB = 0.1, 10, 1000, 20, 8
def eligible(floor): return np.flatnonzero(N0 >= floor)
def ridge_fit(Y, sem, syn):
    """Y ~ mu + A[sem] + B[syn] with ridge LAMBDA on A, B. Returns mu, A (n_sem x D), B (n_syn x D) over the given ids."""
    us, si = np.unique(sem, return_inverse=True); uy, yi = np.unique(syn, return_inverse=True)
    Xd = np.zeros((len(Y), len(us) + len(uy))); Xd[np.arange(len(Y)), si] = 1; Xd[np.arange(len(Y)), len(us) + yi] = 1
    mu = Y.mean(0); W = np.linalg.solve(Xd.T @ Xd + LAMBDA * np.eye(Xd.shape[1]), Xd.T @ (Y - mu))
    return mu, dict(zip(us, W[:len(us)])), dict(zip(uy, W[len(us):]))
def folds_for(ids, sem, syn, rng):
    """Assign hold-out folds so that every held-out symbol's semantic and syntactic classes stay represented in the
    fitting set; symbols that cannot be held out under that rule are always fitted (reported)."""
    order = rng.permutation(len(ids)); fold = np.full(len(ids), -1)
    for f in range(NFOLD):
        held_sem, held_syn = {}, {}
        tot_sem = {c: (sem == c).sum() for c in np.unique(sem)}; tot_syn = {c: (syn == c).sum() for c in np.unique(syn)}
        for j in order[f::NFOLD]:
            if fold[j] != -1: continue
            if held_sem.get(sem[j], 0) + 1 < tot_sem[sem[j]] and held_syn.get(syn[j], 0) + 1 < tot_syn[syn[j]]:
                fold[j] = f; held_sem[sem[j]] = held_sem.get(sem[j], 0) + 1; held_syn[syn[j]] = held_syn.get(syn[j], 0) + 1
    return fold
def oos_r2(Y, sem, syn, rng):
    fold = folds_for(np.arange(len(Y)), sem, syn, rng); num = den = 0.0
    for f in range(NFOLD):
        te = fold == f; tr = ~te
        if not te.any(): continue
        mu, A, B = ridge_fit(Y[tr], sem[tr], syn[tr])
        pred = mu + np.array([A[a] for a in sem[te]]) + np.array([B[b] for b in syn[te]])
        num += ((Y[te] - pred) ** 2).sum(); den += ((Y[te] - mu) ** 2).sum()
    return 1 - num / den, int((fold >= 0).sum())
def strata_permute(lab, ids, rng):
    """Permute class labels within log-frequency deciles: breaks membership, keeps class sizes and the frequency
    profile of each class's members (approximately, within strata)."""
    q = np.quantile(np.log(N0[ids]), np.linspace(0, 1, 11)); st = np.clip(np.searchsorted(q, np.log(N0[ids]), 'right') - 1, 0, 9)
    out = lab.copy()
    for k in range(10):
        j = np.flatnonzero(st == k); out[j] = lab[j[rng.permutation(len(j))]]
    return out
def table_tests(Y, ids, label, nperm=NPERM):
    sem, syn = G.SEM[ids], G.SYN[ids]; rng = np.random.default_rng(7)
    r2, n_held = oos_r2(Y[ids], sem, syn, rng)
    nulls = [oos_r2(Y[ids], strata_permute(sem, ids, np.random.default_rng(1000 + i)), strata_permute(syn, ids, np.random.default_rng(5000 + i)), np.random.default_rng(7))
             for i in range(nperm)]
    null = [a for a, _ in nulls]; cover = [b for _, b in nulls]
    init = [oos_r2(np.random.default_rng(9000 + i).normal(0, .02, Y.shape)[ids], sem, syn, np.random.default_rng(7))[0] for i in range(NINIT)]
    return dict(table=label, symbols=len(ids), held_out=n_held, r2_oos=float(r2), null_p95=float(np.quantile(null, .95)),
                null_mean=float(np.mean(null)), init_max=float(np.max(init)), init_mean=float(np.mean(init)),
                excess_over_null95=float(r2 - np.quantile(null, .95)),
                null_held_out=dict(mean=float(np.mean(cover)), min=int(np.min(cover)), max=int(np.max(cover))))
def subspaces(Y, ids, k=KSUB):
    mu, A, B = ridge_fit(Y[ids], G.SEM[ids], G.SYN[ids])
    Am = np.array(list(A.values())); Bm = np.array(list(B.values()))
    Us = np.linalg.svd(Am - Am.mean(0), full_matrices=False)[2][:k].T; Uy = np.linalg.svd(Bm - Bm.mean(0), full_matrices=False)[2][:k].T
    return Us, Uy, (mu, A, B)
def angles(U1, U2): return np.linalg.svd(U1.T @ U2, compute_uv=False).tolist()
def control_centroids(m):
    """Literal-input control: frequency-weighted class centroid of its word embeddings per type symbol (training)."""
    E = m.w['E.weight'].numpy(); x, z = G.X[G.FOLD == 0], G.ZT[G.FOLD == 0]; keep = x != G.UNK
    C = np.zeros((G.K, E.shape[1])); np.add.at(C, z[keep], E[x[keep]]); n = np.bincount(z[keep], minlength=G.K)
    return C / np.maximum(n, 1)[:, None]
def probes(m, residual):
    from sklearn.linear_model import LogisticRegression
    def states(fold, nwin):
        st = G.windows(fold)[:nwin]; H = [[], [], []]; ycur, ynext, xs = [], [], []
        for i in range(0, len(st), 64):
            x, z, y, _ = G.batch(st[i:i + 64]); o = m.forward(x, z, residual=residual, want=('states',))
            for l in range(3): H[l].append(o['states'][l][:, 32:].reshape(-1, G.D).numpy())
            ycur.append(z[:, 32:].reshape(-1).numpy()); ynext.append(y[:, 32:].reshape(-1).numpy()); xs.append(x[:, 32:].reshape(-1).numpy())
        return [np.concatenate(h) for h in H], np.concatenate(ycur), np.concatenate(ynext), np.concatenate(xs)
    Htr, ctr, ntr, xtr = states(1, 20000 // 32 + 1); Hte, cte, nte, xte = states(2, 10000 // 32 + 1)
    Htr = [h[:20000] for h in Htr]; ctr, ntr, xtr = ctr[:20000], ntr[:20000], xtr[:20000]; Hte = [h[:10000] for h in Hte]; cte, nte, xte = cte[:10000], nte[:10000], xte[:10000]
    rng = np.random.default_rng(3); out = {}
    for task, (ytr, yte) in dict(sem_cur=(G.SEM_ID[ctr], G.SEM_ID[cte]), syn_cur=(G.SYN_ID[ctr], G.SYN_ID[cte]), sem_next=(G.SEM_ID[ntr], G.SEM_ID[nte]), syn_next=(G.SYN_ID[ntr], G.SYN_ID[nte])).items():
        # control task (Hewitt & Liang): each word type gets a fixed random label drawn from the task's label marginal
        lab = rng.choice(ytr, size=G.V + 1); ctr_y, cte_y = lab[xtr], lab[xte]
        for l in range(3):
            mu, sd = Htr[l].mean(0), Htr[l].std(0) + 1e-6
            f = lambda h: (h - mu) / sd
            acc = LogisticRegression(max_iter=300).fit(f(Htr[l]), ytr).score(f(Hte[l]), yte)
            cacc = LogisticRegression(max_iter=300).fit(f(Htr[l]), ctr_y).score(f(Hte[l]), cte_y)
            out[f'{task}_layer{l}'] = dict(accuracy=float(acc), control_accuracy=float(cacc), selectivity=float(acc - cacc))
    return out
def g1():
    out = dict(lambda_=LAMBDA, folds=NFOLD, permutations=NPERM, init_draws=NINIT, subspace_dim=KSUB)
    nperm = 5 if CHECK else NPERM
    tabs = {}
    for s in SEEDS:
        m = G.load(G.FROZEN[s]); tabs[s] = dict(S=m.w['S.weight'].numpy(), C=m.w['cout.weight'].numpy())
    for c in ('ctl0', 'ctl1'):
        m = G.load(G.FROZEN[c]); tabs[c] = dict(centroids=control_centroids(m), C=m.w['cout.weight'].numpy())
    if CHECK:     # engineering check: the same code on random tables of the same shape; no trained table is analysed
        r_ = np.random.default_rng(0); tabs = {k: {t: r_.normal(0, .02, v.shape) for t, v in d.items()} for k, d in tabs.items()}
    res = {}
    for floor in (50, 25, 100):
        ids = eligible(floor); r = {}
        for s in SEEDS:
            r[s + ':S'] = table_tests(tabs[s]['S'], ids, 'input symbol table S', nperm)
            r[s + ':C'] = table_tests(tabs[s]['C'], ids, 'output symbol projection C', nperm)
        for c in ('ctl0', 'ctl1'):
            r[c + ':centroids'] = table_tests(tabs[c]['centroids'], ids, 'control word-embedding class centroids', nperm)
            r[c + ':C'] = table_tests(tabs[c]['C'], ids, 'control output symbol projection C', nperm)
        res[str(floor)] = r
        if CHECK: break
    out['tables'] = res
    ids = eligible(50); sub = {}
    for s in SEEDS:
        Us, Uy, (mu, A, B) = subspaces(tabs[s]['S'], ids); a = angles(Us, Uy)
        sub[s] = dict(principal_cosines=a, shared_dims=int(sum(c > 0.9 for c in a)))
        np.savez(os.path.join(OUT, f'subspaces_{s}.npz'), U_sem=Us, U_syn=Uy)
    # seed reproducibility: orthogonal Procrustes of the stacked class components, against a row-shuffled null
    def comps(s):
        _, A, B = ridge_fit(tabs[s]['S'][ids], G.SEM[ids], G.SYN[ids]); ks = sorted(A); ky = sorted(B)
        return np.array([A[k] for k in ks] + [B[k] for k in ky])
    P, Q = comps('spr0'), comps('spr1')
    def proc(P, Q):
        u, _, vt = np.linalg.svd(P.T @ Q); R = u @ vt; PR = P @ R
        return float(np.mean(np.sum(PR * Q, 1) / (np.linalg.norm(PR, axis=1) * np.linalg.norm(Q, axis=1) + 1e-12)))
    null = [proc(P, Q[np.random.default_rng(i).permutation(len(Q))]) for i in range(5 if CHECK else 200)]
    sub['seed_alignment'] = dict(mean_cosine=proc(P, Q), null_p95=float(np.quantile(null, .95)))
    out['subspaces'] = sub
    if not CHECK:
        out['probes'] = {f'{s}:{"intact" if r else "zeroed"}': probes(G.load(G.FROZEN[s]), r) for s in SEEDS for r in (False, True)}
        out['probes'].update({f'{c}:literal': probes(G.load(G.FROZEN[c]), True) for c in ('ctl0', 'ctl1')})
        r50 = res['50']
        out['P1'] = {s: dict(excess=r50[s + ':S']['excess_over_null95'], beats_init=r50[s + ':S']['r2_oos'] > r50[s + ':S']['init_max'],
                             met=r50[s + ':S']['excess_over_null95'] >= 0.10 and r50[s + ':S']['r2_oos'] > r50[s + ':S']['init_max']) for s in SEEDS}
        out['P1']['met'] = all(out['P1'][s]['met'] for s in SEEDS)
    save('g1.json', out); return out

# ============================================================ G2 causal implication
NRAND, TOL = 40, 0.10
def sym_energy(S, P, z): v = S[z]; return float(((v @ P) ** 2).sum(1).mean())
def tr_energy(P, Sigma): return float(np.trace(P @ Sigma))   # mean ||v P||^2 = tr(P Sigma) for a projection P
def matched_random(Sigma, k, target, energy_of, rng, n=NRAND):
    """Random k-dim subspaces drawn as orth(Sigma^(p/2) G), p set by bisection so the median removed energy matches
    TARGET; then draws are accepted only within +-TOL of TARGET. Returns projection matrices."""
    w, V = np.linalg.eigh(Sigma); w = np.clip(w, 1e-12, None)
    def draw(p):
        Gm = rng.normal(size=(Sigma.shape[0], k)); Q = np.linalg.qr((V * w ** (p / 2)) @ V.T @ Gm)[0]; return Q @ Q.T
    lo, hi = 0.0, 8.0
    for _ in range(30):
        p = (lo + hi) / 2; med = np.median([energy_of(draw(p)) for _ in range(40)])
        lo, hi = (p, hi) if med < target else (lo, p)
    acc = []; tries = 0; ratios = []
    while len(acc) < n and tries < 200 * n:
        P = draw(p); tries += 1
        e = energy_of(P)
        if abs(e - target) <= TOL * target: acc.append(P); ratios.append(e / target)
    matched_random.last = dict(accepted=len(acc), tries=tries, acceptance_rate=len(acc) / max(tries, 1), energy_ratio_min=float(min(ratios)) if ratios else None,
                               energy_ratio_max=float(max(ratios)) if ratios else None, energy_ratio_mean=float(np.mean(ratios)) if ratios else None, spectrum_power=p)
    return acc, p
def eval_sub(m, residual, nwin, **kw):
    r = G.evaluate(m, 1 if CHECK else 2, nwin, residual=residual, **kw); return {k: float(r[k].mean()) for k in ('joint', 'syn', 'sem', 'sem_given_syn')}, r
def g2():
    out = {}; nwin = 10 if CHECK else SUB; nrand = 3 if CHECK else NRAND
    g1dir = os.environ.get('G1_DIR', OUT)
    zval = torch.tensor(G.ZT[G.FOLD == 1][:200000])
    for s in SEEDS:
        m = G.load(G.FROZEN[s]); S = m.w['S.weight'].numpy(); sp = np.load(os.path.join(g1dir, f'subspaces_{s}.npz'))
        zv = zval.numpy(); Sigma = (S[zv].T @ S[zv]) / len(zv)
        res = dict(); base, base_full = eval_sub(m, False, nwin)
        res['baseline'] = base
        for name in ('U_syn', 'U_sem'):
            U = sp[name]; P = U @ U.T; target = tr_energy(P, Sigma)
            eff, _ = eval_sub(m, False, nwin, s_proj=torch.tensor(P, dtype=torch.float32))
            rnd, p = matched_random(Sigma, U.shape[1], target, lambda Q: tr_energy(Q, Sigma), np.random.default_rng(11 if name == 'U_syn' else 12), nrand)
            reff = [eval_sub(m, False, nwin, s_proj=torch.tensor(Q, dtype=torch.float32))[0] for Q in rnd]
            delta = {k: eff[k] - base[k] for k in eff}; rd = {k: [r[k] - base[k] for r in reff] for k in eff}
            res[name] = dict(energy_removed=target, random_accepted=len(rnd), random_spectrum_power=p, energy_matching=dict(matched_random.last), delta=delta,
                             random_median={k: float(np.median(v)) for k, v in rd.items()}, random_p95={k: float(np.quantile(v, .95)) for k, v in rd.items()})
        # shared versus independently identifiable directions
        Us, Uy = sp['U_sem'], sp['U_syn']; cos = angles(Us, Uy)
        Us_ind = np.linalg.qr(Us - Uy @ (Uy.T @ Us))[0][:, :Us.shape[1]]
        eff, _ = eval_sub(m, False, nwin, s_proj=torch.tensor(Us_ind @ Us_ind.T, dtype=torch.float32))
        res['U_sem_orthogonal_to_U_syn'] = dict(principal_cosines=cos, delta={k: eff[k] - base[k] for k in eff})
        # secondary: residual intact, targeted only
        bi, _ = eval_sub(m, True, nwin)
        res['intact'] = {name: {k: v - bi[k] for k, v in eval_sub(m, True, nwin, s_proj=torch.tensor(sp[name] @ sp[name].T, dtype=torch.float32))[0].items()} for name in ('U_syn', 'U_sem')}
        # secondary locus: residual stream after layer 1, subspaces from validation activations (class means), test evaluation
        res['stream_layer1'] = stream_locus(m, nwin)
        out[s] = res
    if not CHECK:
        def dis(r, a, b):    # ablating subspace for 'a' hurts marginal a specifically
            d = r[f'U_{a}']; da, db = d['delta'][a], d['delta'][b]
            return dict(delta_target=da, delta_other=db, ok=da >= 0.05 and da > d['random_p95'][a] and da >= 3 * d['random_median'][a] and db <= da / 3)
        out['P2'] = {s: dict(syn=dis(out[s], 'syn', 'sem'), sem=dis(out[s], 'sem', 'syn')) for s in SEEDS}
        for s in SEEDS: out['P2'][s]['met'] = out['P2'][s]['syn']['ok'] and out['P2'][s]['sem']['ok']
        out['P2']['met'] = all(out['P2'][s]['met'] for s in SEEDS)
    save('g2.json', out); return out
def stream_locus(m, nwin):
    st = G.windows(1)[:(20 if CHECK else 1500)]; Hs, zs = [], []
    for i in range(0, len(st), 64):
        x, z, y, _ = G.batch(st[i:i + 64]); o = m.forward(x, z, residual=False, want=('states',))
        Hs.append(o['states'][1][:, 32:].reshape(-1, G.D).numpy()); zs.append(z[:, 32:].reshape(-1).numpy())
    Hs, zs = np.concatenate(Hs), np.concatenate(zs); out = {}
    Sigma = Hs.T @ Hs / len(Hs); base, _ = eval_sub(m, False, nwin)
    for name, lab in (('U_syn', G.SYN_ID[zs]), ('U_sem', G.SEM_ID[zs])):
        cls, n = np.unique(lab, return_counts=True); keep = cls[n >= 50]
        M = np.array([Hs[lab == c].mean(0) for c in keep]); U = np.linalg.svd(M - M.mean(0), full_matrices=False)[2][:KSUB].T; P = U @ U.T
        en = lambda Q: tr_energy(Q, Sigma); target = en(P)
        eff, _ = eval_sub(m, False, nwin, stream_proj=(1, torch.tensor(P, dtype=torch.float32)))
        rnd, _ = matched_random(Sigma, KSUB, target, en, np.random.default_rng(21), 3 if CHECK else 10)
        reff = [eval_sub(m, False, nwin, stream_proj=(1, torch.tensor(Q, dtype=torch.float32)))[0] for Q in rnd]
        out[name] = dict(delta={k: eff[k] - base[k] for k in eff}, random_median={k: float(np.median([r[k] - base[k] for r in reff])) for k in eff}, random_accepted=len(rnd),
                         energy_matching=dict(matched_random.last))
    return out

# ============================================================ G3 context width
BANDS = (1, 2, 4, 8, 16, 32)
def attn_stats(m, residual, nwin, fold):
    """Per head: mean attention mass on keys more than 8 positions back, mean distance, entropy (positions 32..63)."""
    st = G.windows(fold)[:nwin]; acc = {}
    for i in range(0, len(st), 64):
        x, z, y, _ = G.batch(st[i:i + 64]); o = m.forward(x, z, residual=residual, want=('attn',))
        for l, a in enumerate(o['attn']):
            a = a[:, :, 32:, :]; q = torch.arange(32, 64)[:, None]; kk = torch.arange(64)[None, :]; dist = (q - kk).clamp_min(0).float()
            far = (a * (dist > 8)).sum(-1).mean((0, 2)); md = (a * dist).sum(-1).mean((0, 2)); ent = -(a * torch.log(a.clamp_min(1e-12))).sum(-1).mean((0, 2))
            for h in range(G.H):
                d = acc.setdefault((l, h), dict(far=[], dist=[], ent=[])); d['far'].append(float(far[h])); d['dist'].append(float(md[h])); d['ent'].append(float(ent[h]))
    return {f'{l}.{h}': {k: float(np.mean(v)) for k, v in d.items()} for (l, h), d in acc.items()}
def eff_rank(m, residual, band, nwin):
    fold = 2 if not CHECK else 1
    if band is None:
        st = G.windows(fold)[:nwin]; Hs = []
        for i in range(0, len(st), 64):
            x, z, y, _ = G.batch(st[i:i + 64]); Hs.append(m.forward(x, z, residual=residual)['h'][:, 32:].reshape(-1, G.D).numpy())
        Hs = np.concatenate(Hs)
    else: Hs = G.evaluate_rf(m, fold, band, nwin, want_h=True, residual=residual)['h']
    s = np.linalg.svd(Hs - Hs.mean(0), compute_uv=False) ** 2
    return float(s.sum() ** 2 / (s ** 2).sum())
def g3():
    out = {}; nwin = 10 if CHECK else SUB
    for s in SEEDS:
        m = G.load(G.FROZEN[s]); res = {}
        for residual in (False, True):
            tag = 'zeroed' if not residual else 'intact'; curve = {}
            full = G.evaluate(m, 1 if CHECK else 2, nwin if CHECK else None, residual=residual)
            for k in BANDS: curve[k] = G.evaluate_rf(m, 1 if CHECK else 2, k, nwin if CHECK else None, residual=residual)
            r = dict(bits={str(k): float(curve[k]['joint'].mean()) for k in BANDS} | dict(full=float(full['joint'].mean())))
            r['gain_2_to_full'] = G.cluster_ci(curve[2]['joint'] - full['joint'], full['passage'])
            r['effective_rank'] = {str(k): eff_rank(m, residual, k, 200 if not CHECK else 5) for k in BANDS} | dict(full=eff_rank(m, residual, None, 200 if not CHECK else 5))
            r['attention_calibration'] = attn_stats(m, residual, 500 if not CHECK else 5, 1)
            heads = sorted(r['attention_calibration'], key=lambda h: -r['attention_calibration'][h]['far'])[:2]
            sel = {int(h.split('.')[0]): [] for h in heads}
            for h in heads: sel[int(h.split('.')[0])].append(int(h.split('.')[1]))
            sub2 = G.evaluate_rf(m, 1 if CHECK else 2, 2, nwin, residual=residual); subf = G.evaluate(m, 1 if CHECK else 2, nwin, residual=residual)
            curve_sub = {2: sub2['joint'].mean(), 'full': subf['joint'].mean()}
            gate = G.cluster_ci(sub2['joint'] - subf['joint'], subf['passage'])
            r['baseline_gain_subsample'] = gate; gate_ok = gate[1] > 0          # A3: positive baseline gain required
            def frac(ablate):
                if not gate_ok: return None
                b2 = G.evaluate_rf(m, 1 if CHECK else 2, 2, nwin, residual=residual, ablate=ablate)['joint'].mean()
                bf = G.evaluate(m, 1 if CHECK else 2, nwin, residual=residual, ablate=ablate)['joint'].mean()
                return float(1 - (b2 - bf) / (curve_sub[2] - curve_sub['full']))
            r['selected_heads'] = heads; r['fraction_removed_selected'] = frac(sel)
            allh = [f'{l}.{h}' for l in range(2) for h in range(G.H)]; others = []
            for i, a in enumerate(allh):
                for b in allh[i + 1:]:
                    if {a, b} == set(heads): continue
                    ab = {}
                    for hh in (a, b): ab.setdefault(int(hh.split('.')[0]), []).append(int(hh.split('.')[1]))
                    others.append(frac(ab))
                    if CHECK and len(others) >= 2: break
                if CHECK and len(others) >= 2: break
            others = [o for o in others if o is not None]
            r['fraction_removed_other_pairs'] = dict(median=float(np.median(others)), max=float(np.max(others)), n=len(others)) if others else dict(median=None, max=None, n=0)
            # token-wise correspondence: model gain from 2 to 3 tokens of history vs count gain from symbol bigram to trigram
            if not residual and not CHECK:
                b3 = G.evaluate_rf(m, 2, 3, None, residual=False); kn = KN(); kb, kt = kn.token_bits(2, b3['passage'] * 0, which=('bi', 'tri'))
                from scipy.stats import spearmanr
                r['gain_correspondence_spearman'] = float(spearmanr(curve[2]['joint'] - b3['joint'], kb - kt).statistic)
            res[tag] = r
        out[s] = res
    if not CHECK:
        def p3(z):
            F, med = z['fraction_removed_selected'], z['fraction_removed_other_pairs']['median']
            return dict(fraction=F, other_median=med, baseline_gain=z['baseline_gain_subsample'],
                        met=F is not None and med is not None and F >= 0.5 and F >= 2 * med)
        out['P3'] = {s: p3(out[s]['zeroed']) for s in SEEDS}
        out['P3']['met'] = all(out['P3'][s]['met'] for s in SEEDS)
    save('g3.json', out); return out

# ============================================================ G4 compositional generalisation
class KN:
    """Interpolated Kneser-Ney trigram over type symbols, training fold only, single discount 0.75."""
    def __init__(self, Dk=0.75):
        z = G.ZT[G.FOLD_IX[0]]; self.D = Dk
        self.c3 = {}; self.c2 = {}
        for a, b, c in zip(z[:-2], z[1:-1], z[2:]): self.c3[(a, b, c)] = self.c3.get((a, b, c), 0) + 1
        for a, b in zip(z[:-1], z[1:]): self.c2[(a, b)] = self.c2.get((a, b), 0) + 1
        self.ctx3 = {}; self.typ3 = {}
        for (a, b, c), n in self.c3.items(): self.ctx3[(a, b)] = self.ctx3.get((a, b), 0) + n; self.typ3[(a, b)] = self.typ3.get((a, b), 0) + 1
        self.ctx2 = {}; self.typ2 = {}; cont = {}
        for (a, b), n in self.c2.items(): self.ctx2[a] = self.ctx2.get(a, 0) + n; self.typ2[a] = self.typ2.get(a, 0) + 1; cont[b] = cont.get(b, 0) + 1
        tot = sum(cont.values()); self.pc = np.array([cont.get(i, 0) + 0.5 for i in range(G.K)]); self.pc /= self.pc.sum()
    def p2(self, b, c):
        n = self.ctx2.get(b, 0)
        if not n: return self.pc[c]
        return max(self.c2.get((b, c), 0) - self.D, 0) / n + self.D * self.typ2[b] / n * self.pc[c]
    def p3(self, a, b, c):
        n = self.ctx3.get((a, b), 0)
        if not n: return self.p2(b, c)
        return max(self.c3.get((a, b, c), 0) - self.D, 0) / n + self.D * self.typ3[(a, b)] / n * self.p2(b, c)
    def token_bits(self, fold, _unused=None, which=('tri',)):
        z = G.ZT[G.FOLD_IX[fold]]; st = G.windows(fold); out = {w: [] for w in which}
        for _, s0 in st:
            for t in range(s0 + 33, s0 + 65):
                if 'bi' in which: out['bi'].append(-math.log2(self.p2(z[t - 1], z[t])))
                if 'tri' in which: out['tri'].append(-math.log2(self.p3(z[t - 2], z[t - 1], z[t])))
        return [np.array(out[w]) for w in which]
def g4():
    kn = KN(); fold = 1 if CHECK else 2; z = G.ZT[G.FOLD_IX[fold]]; st = G.windows(fold)
    if CHECK: st = st[:20]
    pos = np.array([t for _, s0 in st for t in range(s0 + 33, s0 + 65)])
    a, b, c = z[pos - 2], z[pos - 1], z[pos]
    c3 = np.array([kn.c3.get(k, 0) for k in zip(a, b, c)]); ca = np.array([kn.c2.get(k, 0) for k in zip(a, b)]); cb = np.array([kn.c2.get(k, 0) for k in zip(b, c)])
    novel = (c3 == 0) & (ca >= 1) & (cb >= 1); seen = c3 >= 1
    bins = np.floor(np.log2(np.maximum(ca, 1))) * 100 + np.floor(np.log2(np.maximum(cb, 1)))
    rng = np.random.default_rng(4); pool = {}
    for j in np.flatnonzero(seen): pool.setdefault(bins[j], []).append(j)
    for k in pool: rng.shuffle(pool[k])
    nov_idx, seen_idx = [], []
    for j in rng.permutation(np.flatnonzero(novel)):
        if pool.get(bins[j]): nov_idx.append(j); seen_idx.append(pool[bins[j]].pop())
    nov_idx, seen_idx = np.array(nov_idx, int), np.array(seen_idx, int)
    knb = np.array([-math.log2(kn.p3(*k)) for k in zip(a, b, c)])
    out = dict(novel_tokens=int(novel.sum()), matched_pairs=int(len(nov_idx)), unmatched_novel=int(novel.sum() - len(nov_idx)))
    for s in SEEDS:
        m = G.load(G.FROZEN[s]); r = G.evaluate_rf(m, fold, 2, 20 if CHECK else None, residual=False)
        mb = r['joint']; pas = r['passage']; adv = knb - mb
        res = dict(novel_advantage=G.cluster_ci(adv[nov_idx], pas[nov_idx]), seen_advantage=G.cluster_ci(adv[seen_idx], pas[seen_idx]),
                   model_bits_novel=float(mb[nov_idx].mean()), kn_bits_novel=float(knb[nov_idx].mean()),
                   model_bits_seen=float(mb[seen_idx].mean()), kn_bits_seen=float(knb[seen_idx].mean()))
        res['advantage_gap_novel_minus_seen'] = G.cluster_ci(np.r_[adv[nov_idx], -adv[seen_idx]] * 2, np.r_[pas[nov_idx], pas[seen_idx]])
        g2 = os.environ.get('G2_JSON')
        if g2 and os.path.exists(g2) and json.load(open(g2)).get('P2', {}).get('met'):
            sp = np.load(os.path.join(os.environ.get('G1_DIR', OUT), f'subspaces_{s}.npz')); res['under_ablation'] = {}
            for name in ('U_syn', 'U_sem'):
                ra = G.evaluate_rf(m, fold, 2, None, residual=False, s_proj=torch.tensor(sp[name] @ sp[name].T, dtype=torch.float32))
                res['under_ablation'][name] = G.cluster_ci((knb - ra['joint'])[nov_idx], pas[nov_idx])
        out[s] = res
        if CHECK: out[s] = dict(lengths_ok=len(mb) == len(knb), pairs=len(nov_idx))
    if not CHECK:
        out['P4'] = {s: dict(novel=out[s]['novel_advantage'], met=out[s]['novel_advantage'][0] >= 0.10 and out[s]['novel_advantage'][1] > 0
                             and out[s]['novel_advantage'][0] >= out[s]['seen_advantage'][0]) for s in SEEDS}
        out['P4']['met'] = all(out['P4'][s]['met'] for s in SEEDS)
    save('g4.json', out); return out

if __name__ == '__main__':
    t0 = time.time(); r = dict(g0=g0, g1=g1, g2=g2, g3=g3, g4=g4)[sys.argv[1]]()
    print(json.dumps(r if CHECK else {k: v for k, v in r.items() if k.startswith('P') or k in ('novel_tokens', 'matched_pairs')}, indent=1, default=float)[:3000])
    print('seconds', round(time.time() - t0, 1))
