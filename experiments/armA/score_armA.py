"""Arm A scoring harness (pre-registered; no training; read-only).

Imports the sealed extractive harness (experiments/extractive/extract.py, unchanged) and runs its per-target loop
with the generator as a parameter, so a frozen SPR checkpoint or an Arm A checkpoint feeds the identical conserved
extraction, acquisition, unrelated control and lift (lambda = 0.5). Adds the symbol-only conserved 4-gram (N4) and the
registered stratifications. Nothing is written to any estate, thread, iterator path or checkpoint.

Usage:
  python3 score_armA.py OUT_DIR --gate        engineering gates only (no Arm A test score is computed)
  python3 score_armA.py OUT_DIR               the registered scoring run (requires the trained Arm A models)
"""
import json, math, os, sys, time, collections
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); EXT = os.path.join(HERE, '..', 'extractive')
OUT = sys.argv[1]; GATE = '--gate' in sys.argv; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, EXT); _argv = sys.argv; sys.argv = ['extract.py', os.path.join(OUT, '_extract_scratch')]
import extract as X_                                           # sealed module; only its definitions are used
sys.argv = _argv
G = X_.G; LN2 = X_.LN2; T = X_.T
ARMA_DIR = os.environ.get('ARMA_MODELS', '/home/claude/armA/models')
SEALED = os.environ.get('SEALED_BITS', '/home/claude/extract/results')
QUAR = '/home/claude/armA/quarantine/smoke/sym_type_s0_n3'
D4 = 0.75                                                      # N4 discount, fixed by registration

# ------------------------------------------------------------ symbol-only conserved 4-gram (training counts)
class N4:
    """P(z | z-1, z-2, z-3): interpolated absolute discounting D = 0.75 over orders 1..3 of type-symbol history,
    base = add-0.5 unigram over all K symbols. Training-fold counts; contexts from the fold-local stream."""
    def __init__(self):
        z = G.ZT[G.FOLD_IX[0]]; K = G.K
        self.uni = (np.bincount(z, minlength=K) + 0.5) / (len(z) + 0.5 * K)
        self.c = [collections.defaultdict(collections.Counter) for _ in range(3)]
        for j in range(len(z)):
            for n in range(1, 4):
                if j - n < 0: break
                self.c[n - 1][tuple(z[j - n:j])][int(z[j])] += 1
    def dist(self, hist):
        p = self.uni.copy()
        for n in range(1, 4):
            if len(hist) < n: break
            c = self.c[n - 1].get(tuple(hist[-n:]))
            if not c: continue
            N = sum(c.values()); q = np.zeros(G.K)
            for k, v in c.items(): q[k] = max(v - D4, 0) / N
            p = q + D4 * len(c) / N * p
        return p
def n4_bits(model, fold, targets):
    z = G.ZT[G.FOLD_IX[fold]]; out = np.zeros(len(targets)); sums = np.zeros(len(targets))
    for r, (j, s0, t) in enumerate(targets):
        p = model.dist(z[max(0, j - 3):j]); out[r] = -math.log2(p[z[j]]); sums[r] = p.sum()
    return out, sums

# ------------------------------------------------------------ lexical determination of symbols (frozen estate)
def determined_classes():
    """A class is lexically determined if it has one training lexeme, or one lexeme makes up >= 90% of its
    training tokens."""
    ix = G.FOLD_IX[0]; z = G.ZT[ix]; x = G.X[ix]; cnt = collections.Counter(zip(z.tolist(), x.tolist()))
    tot = np.bincount(z, minlength=G.K); mx = np.zeros(G.K); mem = np.zeros(G.K)
    for (k, w), n in cnt.items(): mx[k] = max(mx[k], n); mem[k] += 1
    return (mem == 1) | (mx >= 0.9 * np.maximum(tot, 1))

# ------------------------------------------------------------ one generator through the sealed loop
class Ctx:
    """Everything the sealed loop builds once per fold (identical to extract.main)."""
    def __init__(self, fold):
        self.fold = fold; ix = G.FOLD_IX[fold]; self.targets = X_.stagea_targets(fold)
        REL, UNREL = ('test', 'validation') if fold == 2 else ('validation', 'test')
        self.gidx = np.array([ix[j] for j, _, _ in self.targets]); loc = [X_.locate(int(g)) for g in self.gidx]
        self.test_order = [i for i, s in enumerate(X_.SPLIT) if s == REL]; test_sources = {X_.SOURCE[i] for i in self.test_order}
        self.unrel_order = [i for i, s in enumerate(X_.SPLIT) if s == UNREL and X_.SOURCE[i] not in test_sources]
        self.train = X_.Index()
        for i, s in enumerate(X_.SPLIT):
            if s == 'train': self.train.add_passage(i)
        self.nov = G._D['novel'][self.gidx]; self.invocab = self.nov == 0
        self.words = [X_.LEX[i][o] for i, o in loc]; self.zt = np.array([X_.SYM_IX[X_.SYM[i][o]] for i, o in loc])
        self.keys_all = [X_.contexts(X_.LEX[i], X_.SYM[i], X_.PAR[i], o) for i, o in loc]
        self.passage_of = np.array([i for i, _ in loc])
        assert (self.zt == G.ZT[self.gidx]).all()
def run_generator(ctx, lp):
    """The sealed per-target loop of extract.main for C1, C2, C2s, C3 and the generator-free C4a, C4b."""
    targets, words, keys_all, zt, passage_of = ctx.targets, ctx.words, ctx.keys_all, ctx.zt, ctx.passage_of
    conds = {k: np.zeros(len(targets)) for k in ('C1', 'C2', 'C2s', 'C3', 'C4a', 'C4b')}
    symc = {k: np.zeros(len(targets)) for k in ('C3', 'C4a', 'C4b')}
    rel = X_.Index(); unrel = X_.Index(); up = 0; cur_passage = None; Vt = X_.View(ctx.train); vol_ratio = np.ones(len(targets))
    for r_i in range(len(targets)):
        i = passage_of[r_i]
        if i != cur_passage:
            for q in ctx.test_order:
                if q >= i: break
                if q not in rel.passages: rel.add_passage(q)
            while up < len(ctx.unrel_order) and unrel.tokens + len(X_.LEX[ctx.unrel_order[up]]) <= rel.tokens:
                unrel.add_passage(ctx.unrel_order[up]); up += 1
            Vr = X_.View(ctx.train, rel); Vu = X_.View(ctx.train, unrel); cur_passage = i
            ratio = unrel.tokens / rel.tokens if rel.tokens else 1.0
        w, keys, lpz = words[r_i], keys_all[r_i], lp[r_i].astype(np.float64); vol_ratio[r_i] = ratio
        conds['C1'][r_i] = X_.total_bits(Vt, keys, w, lpz)
        conds['C2'][r_i] = X_.total_bits(Vr, keys, w, lpz)
        conds['C2s'][r_i] = X_.total_bits(Vu, keys, w, lpz)
        pe = X_.sym_lift(Vr, keys); lam = X_.LAMBDA
        lmix = (1 - lam) * lpz + lam * np.log(pe); lmix -= np.log(np.exp(lmix - lmix.max()).sum()) + lmix.max()
        conds['C3'][r_i] = X_.total_bits(Vr, keys, w, lmix); symc['C3'][r_i] = -lmix[zt[r_i]] / LN2
        conds['C4a'][r_i] = -math.log2(max(X_.word_prob_only(Vt, keys, w), 1e-300))
        conds['C4b'][r_i] = -math.log2(max(X_.word_prob_only(Vr, keys, w), 1e-300))
        symc['C4a'][r_i] = -math.log2(max(X_.implied_symbol(Vt, keys, zt[r_i]), 1e-300)); symc['C4b'][r_i] = -math.log2(max(X_.implied_symbol(Vr, keys, zt[r_i]), 1e-300))
    symb = -lp[np.arange(len(targets)), zt].astype(np.float64) / LN2
    return dict(conds=conds, symc=symc, symb=symb, vol_ratio=vol_ratio)

def load_arm(stem): return G.Model(stem, kind='spr')            # no E.weight: the embedding is S[z] alone
def logp(model, ctx): return X_.generator_logp(model, ctx.fold, True, ctx.targets)

# ------------------------------------------------------------ gates (no Arm A test score)
def gates():
    out = {}; t0 = time.time()
    # G4 word-blindness: same-symbol word substitution leaves logits bit-identical; no word-indexed tensor
    q = load_arm(QUAR); out['G4_tensors'] = sorted(q.w); out['G4_no_word_tensor'] = 'E.weight' not in q.w
    ix = G.FOLD_IX[1]; x = G.X[ix]; z = G.ZT[ix]; cls = G._D['clsT']; rng = np.random.default_rng(0)
    members = collections.defaultdict(list)
    for w in range(G.V): members[int(cls[w])].append(w)
    starts = list(range(0, 64 * 200, T)); xb = np.stack([x[s:s + T] for s in starts]); zb = np.stack([z[s:s + T] for s in starts])
    xs = xb.copy()
    for a in range(xs.shape[0]):
        for b in range(xs.shape[1]):
            m = members.get(int(zb[a, b]))
            if m: xs[a, b] = m[rng.integers(len(m))]
    changed = float((xs != xb).mean())
    l0 = q.forward(torch.tensor(xb), torch.tensor(zb))['logits']; l1 = q.forward(torch.tensor(xs), torch.tensor(zb))['logits']
    out['G4_substitution'] = dict(windows=len(starts), share_of_words_changed=changed, max_abs_logit_difference=float((l0 - l1).abs().max()), bit_identical=bool(torch.equal(l0, l1)))
    s = G.load(G.FROZEN['spr0']); ls0 = s.forward(torch.tensor(xb), torch.tensor(zb))['logits']; ls1 = s.forward(torch.tensor(xs), torch.tensor(zb))['logits']
    out['G4_positive_control_spr_changes'] = float((ls0 - ls1).abs().max())
    # G6 N4 normalisation on validation (scores suppressed)
    ctxv = Ctx(1); n4 = N4(); _, sums = n4_bits(n4, 1, ctxv.targets[:5000]); out['G6_N4_max_abs_sum_minus_1'] = float(np.abs(sums - 1).max())
    # G5 harness equality: SPR through this harness reproduces the sealed per-target arrays on the test fold exactly
    ctx = Ctx(2); g5 = {}
    for seed in ('spr0', 'spr1'):
        res = run_generator(ctx, logp(G.load(G.FROZEN[seed]), ctx)); sealed = np.load(os.path.join(SEALED, f'bits_{seed}_intact.npz'))
        d = {k: float(np.abs(res['conds'][k] - sealed[k]).max()) for k in res['conds']}
        d.update({'sym_' + k: float(np.abs(res['symc'][k] - sealed['sym_' + k]).max()) for k in res['symc']})
        d['symbol_bits'] = float(np.abs(res['symb'] - sealed['symbol_bits']).max()); d['vol_ratio'] = float(np.abs(res['vol_ratio'] - sealed['vol_ratio']).max())
        d['passage'] = int((ctx.passage_of != sealed['passage']).sum())
        g5[seed] = dict(max_abs_difference=d, exact=all(v == 0 for v in d.values()))
        print(seed, 'G5', g5[seed]['exact'], flush=True)
    out['G5'] = g5; out['seconds'] = round(time.time() - t0, 1)
    json.dump(out, open(os.path.join(OUT, 'gates_harness.json'), 'w'), indent=1); print(json.dumps({k: v for k, v in out.items() if k != 'G4_tensors'}, indent=1))

# ------------------------------------------------------------ registered scoring
def ok(ci, th): return ci[0] <= th and ci[2] < 0                # magnitude met and interval excludes zero (favourable)
def score(fold=2, limit=None, stem=lambda s: os.path.join(ARMA_DIR, f'sym_type_s{s}_n3000'), out_name='armA_scores.json'):
    t0 = time.time(); ctx = Ctx(fold); cl = lambda v, a=0.05: G.cluster_ci(v, ctx.passage_of, a)
    if limit: ctx.targets = ctx.targets[:limit]; ctx.gidx = ctx.gidx[:limit]; ctx.nov = ctx.nov[:limit]; ctx.invocab = ctx.invocab[:limit]; ctx.words = ctx.words[:limit]; ctx.zt = ctx.zt[:limit]; ctx.keys_all = ctx.keys_all[:limit]; ctx.passage_of = ctx.passage_of[:limit]
    det = determined_classes(); n4 = N4(); n4b, _ = n4_bits(n4, fold, ctx.targets)
    zf = G.ZT[G.FOLD_IX[fold]]; novf = G._D['novel'][G.FOLD_IX[fold]]
    hist_det = np.array([det[zf[s0:s0 + t + 1]].mean() for j, s0, t in ctx.targets])          # visible input history
    after_novel = np.array([novf[max(0, s0 + t - 2):s0 + t + 1].any() for j, s0, t in ctx.targets])
    tgt_det = det[ctx.zt]; bins = np.quantile(hist_det, [0, .2, .4, .6, .8, 1.0])
    hbin = np.clip(np.searchsorted(bins, hist_det, 'right') - 1, 0, 4)
    out = dict(n_targets=len(ctx.targets), share_target_determined=float(tgt_det.mean()), history_bins=bins.tolist(), N4_symbol_bits=float(n4b.mean()))
    masks = dict(all=np.ones(len(ctx.targets), bool), invocab=ctx.invocab, target_determined=tgt_det, target_ambiguous=~tgt_det, after_novel=after_novel)
    for s in (0, 1):
        A = run_generator(ctx, logp(load_arm(stem(s)), ctx))
        R = run_generator(ctx, logp(G.load(G.FROZEN[f'spr{s}']), ctx))
        np.savez_compressed(os.path.join(OUT, f'bits_armA_s{s}.npz'), passage=ctx.passage_of, symbol_bits=A['symb'], vol_ratio=A['vol_ratio'], n4=n4b, hist_det=hist_det,
                            target_det=tgt_det, after_novel=after_novel, invocab=ctx.invocab, **A['conds'], **{'sym_' + k: v for k, v in A['symc'].items()})
        a, r = A['conds'], R['conds']
        e = dict(P1=cl(A['symb'] - n4b), P2=cl(a['C3'] - r['C3']), P3a=cl(a['C2'] - a['C1']), P3b=cl(a['C2'] - a['C2s']), P3c=cl(a['C3'] - a['C2']), P4=cl(a['C3'] - a['C4b']))
        keep = A['vol_ratio'] >= 0.95
        rob = G.cluster_ci((a['C2'] - a['C2s'])[keep], ctx.passage_of[keep])
        met = dict(P1=ok(e['P1'], -0.10), P2=e['P2'][2] <= 0.10, P3a=ok(e['P3a'], -0.02), P3b=ok(e['P3b'], -0.02), P3c=ok(e['P3c'], -0.02), P4=ok(e['P4'], -0.10))
        met['P3b_robustness_supports'] = bool(rob[2] < 0 and rob[0] <= -0.02)
        diffs = {'sym(A)-sym(SPR)': A['symb'] - R['symb'], 'C1(A)-C1(SPR)': a['C1'] - r['C1'], 'C2(A)-C2(SPR)': a['C2'] - r['C2'], 'C3(A)-C3(SPR)': a['C3'] - r['C3'],
                 'E3(A)-E3(SPR)': (a['C3'] - a['C2']) - (r['C3'] - r['C2']), 'symC3(A)-symC3(SPR)': A['symc']['C3'] - R['symc']['C3'],
                 'sym(A)-sym(N4)': A['symb'] - n4b, 'P2': a['C3'] - r['C3'], 'P3a': a['C2'] - a['C1'], 'P3b': a['C2'] - a['C2s'], 'P3c': a['C3'] - a['C2'], 'P4': a['C3'] - a['C4b']}
        strat = {m: {k: (G.cluster_ci(v[mk], ctx.passage_of[mk]) if mk.sum() > 50 else None) for k, v in diffs.items()} | dict(n=int(mk.sum())) for m, mk in masks.items() if m != 'all'}
        hist = [dict(bin=b, n=int((hbin == b).sum()), **{k: float(diffs[k][hbin == b].mean()) for k in ('sym(A)-sym(SPR)', 'C3(A)-C3(SPR)', 'E3(A)-E3(SPR)')}) for b in range(5)]
        comp = lambda X, sym_of: {k: dict(symbol=float(sym_of(k).mean()), literal=float((X['conds'][k] - sym_of(k)).mean()), total=float(X['conds'][k].mean())) for k in X['conds']}
        so = lambda X: (lambda k: X['symc'][k] if k in X['symc'] else X['symb'])
        out[f'seed{s}'] = dict(endpoints=e, met=met, P3b_robustness_volume_matched=dict(targets=int(keep.sum()), interval=rob),
                               components_armA=comp(A, so(A)), components_spr=comp(R, so(R)), secondary=dict(all={k: cl(v) for k, v in diffs.items()}, strata=strat, history_quintiles=hist))
        print('seed', s, 'scored', flush=True)
    out['seconds'] = round(time.time() - t0, 1)
    json.dump(out, open(os.path.join(OUT, out_name), 'w'), indent=1, default=float)
    return out

if __name__ == '__main__':
    if GATE: gates()
    elif '--dry' in sys.argv:   # code path only: validation, 3000 targets, quarantined smoke model; values not printed
        o = score(fold=1, limit=3000, stem=lambda s: QUAR, out_name='dry_structure_only.json')
        def keys(d, p=''): return [p + k for k, v in d.items() for k in ([k] if not isinstance(v, dict) else [])] + [x for k, v in d.items() if isinstance(v, dict) for x in keys(v, p + k + '.')]
        print('dry run ok;', len(keys(o)), 'fields; values suppressed')
    else: score()
