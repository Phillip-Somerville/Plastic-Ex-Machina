"""Engineering gates for the extractive-resolution experiment (pre-registered). No registered endpoint is computed.
Gate 1 reproduces Stage A's published test figure (8.108) by Stage A's own accounting, separately from the
all-string accounting. Every other gate uses validation data or structure only. Usage: python3 gates.py OUT_JSON"""
import json, math, os, random, sys, collections
import numpy as np
sys.argv = [sys.argv[0], '/tmp/ext_gates_scratch'] + sys.argv[1:]
OUTJ = sys.argv[2]
import extract as X
import gcommon as G
import explore as XP
res = {}

# 1. Stage A reproduction (Stage A accounting: generator symbol bits + stored count-resolver bits, in-vocabulary)
tg = X.stagea_targets(2); ix = G.FOLD_IX[2]; gidx = np.array([ix[j] for j, _, _ in tg]); nov = G._D['novel'][gidx]
m = G.load(G.FROZEN['spr0']); lp = X.generator_logp(m, 2, True, tg).astype(np.float64)
symb = -lp[np.arange(len(tg)), G.ZT[gidx]] / X.LN2
sa = X.StageA(); rec = np.array([sa.stagea_bits(int(g)) for g in gidx])
wb = float((symb + G._D['resT'][gidx])[nov == 0].mean())
res['G1_stagea_reproduction'] = dict(targets=len(tg), word_bits_invocab=wb, published=8.108506664759362, within_0005=abs(wb - 8.108506664759362) <= 0.005,
                                     recomputed_resolver_max_abs_diff=float(np.abs(rec - G._D['resT'][gidx]).max()))

# 2. Alignment of conserved threads with the Stage A stream (test and validation folds, every target)
for f, name in ((2, 'test'), (1, 'validation')):
    t2 = X.stagea_targets(f); gi = np.array([G.FOLD_IX[f][j] for j, _, _ in t2]); loc = [X.locate(int(g)) for g in gi]
    zt = np.array([X.SYM_IX[X.SYM[i][o]] for i, o in loc]); nv = G._D['novel'][gi]
    words = [X.LEX[i][o] for i, o in loc]; vw = [X.VOCAB_TRAIN[x] for x in G.X[gi]]
    res[f'G2_alignment_{name}'] = dict(symbols_equal=bool((zt == G.ZT[gi]).all()),
                                      literals_equal=bool(all(a == b for a, b, n in zip(words, vw, nv) if n == 0)), targets=len(t2))

# 3. No oracle: the query at a position is unchanged when the token at that position is replaced
rng = random.Random(1); val = [i for i, s in enumerate(X.SPLIT) if s == 'validation']; vocab = list({w for i in val for w in X.LEX[i]}); bad = 0; n = 0
for _ in range(2000):
    i = rng.choice(val); o = rng.randrange(len(X.LEX[i])); lx = list(X.LEX[i]); before = X.contexts(lx, X.SYM[i], X.PAR[i], o)
    lx[o] = rng.choice(vocab); after = X.contexts(lx, X.SYM[i], X.PAR[i], o); n += 1; bad += before != after
res['G3_no_oracle'] = dict(positions=n, queries_changed_by_target=bad, ok=bad == 0)

# 4. Normalisation (validation positions, training evidence): every class sums to 1 with its unknown mass; the
#    explorer-only word distribution sums to 1; the lifted symbol distribution is positive and sums to 1
train = X.Index()
for i, s in enumerate(X.SPLIT):
    if s == 'train': train.add_passage(i)
V = X.View(train); base = train.c[(6,)]; members = collections.defaultdict(list)
for w in base: members[X.SYM_IX.get(train.symof[w])].append(w)
worst_class = worst_word = 0.0; min_lift = 1.0; lift_sum_err = 0.0; pos = 0
for _ in range(12):
    i = rng.choice(val); o = rng.randrange(len(X.LEX[i])); keys = X.contexts(X.LEX[i], X.SYM[i], X.PAR[i], o); U = X.unk_mass(V, keys)
    for zi, ws in members.items():
        if zi is None or X.SPECIAL_MASK[zi]: continue
        s_ = sum(X.lit_prob(V, keys, w, G.SYMS[zi]) for w in ws) + U[zi]; worst_class = max(worst_class, abs(s_ - 1))
    a6 = V.agg(keys[5]); um = a6.T / (a6.N + a6.T)
    for k in reversed(keys[:5]):
        a = V.agg(k)
        if a.N: um *= X.D_ABS * a.T / a.N
    s_ = sum(X.word_prob_only(V, keys, w) for w in base) + um; worst_word = max(worst_word, abs(s_ - 1))
    pe = X.sym_lift(V, keys); min_lift = min(min_lift, float(pe.min())); lift_sum_err = max(lift_sum_err, abs(float(pe.sum()) - 1)); pos += 1
q = 1 / (X.NA + 2); spell_total = sum(((X.NA + 1) * q) ** k * q for k in range(20000))
res['G4_normalisation'] = dict(positions=pos, worst_class_sum_error=worst_class, worst_word_sum_error=worst_word, lift_min=min_lift, lift_sum_error=lift_sum_err,
                               spelling_total_mass_first_20000_lengths=spell_total, ok=worst_class < 1e-9 and worst_word < 1e-9 and min_lift > 0 and lift_sum_err < 1e-9)

# 5. Cursors: relevant evidence holds exactly the earlier test passages; unrelated volume never exceeds relevant
test_order = [i for i, s in enumerate(X.SPLIT) if s == 'test']; srcs = {X.SOURCE[i] for i in test_order}
unrel = [i for i, s in enumerate(X.SPLIT) if s == 'validation' and X.SOURCE[i] not in srcs]
rel_tok = 0; un_tok = 0; up = 0; ok = True; lag = []
for k, i in enumerate(test_order):
    while up < len(unrel) and un_tok + len(X.LEX[unrel[up]]) <= rel_tok: un_tok += len(X.LEX[unrel[up]]); up += 1
    ok &= un_tok <= rel_tok; lag.append(rel_tok - un_tok); rel_tok += len(X.LEX[i])
res['G5_cursors'] = dict(test_passages=len(test_order), unrelated_pool_passages=len(unrel), unrelated_pool_tokens=int(sum(len(X.LEX[i]) for i in unrel)),
                         relevant_tokens_final=int(rel_tok - len(X.LEX[test_order[-1]])), unrelated_never_exceeds=bool(ok), max_volume_shortfall_tokens=int(max(lag)),
                         pool_exhausted=up >= len(unrel))

# 6. Index equals the exploratory faculty (training evidence; random validation contexts; all five context levels)
ex = XP.Explorer(G.EDU, education_splits=('train',)); v = ex.view('retrospective', estates=('education',))
def lit(w): return w not in ('#', '*', '?') and not w.startswith('~') and not w.startswith('?') and not (len(w) > 2 and w[1] == ':' and w[0] in 'TO')
mism = 0; checked = 0; skipped = 0
for _ in range(150):
    i = rng.choice(val); o = rng.randrange(len(X.LEX[i])); keys = X.contexts(X.LEX[i], X.SYM[i], X.PAR[i], o)
    for k in keys[:5]:
        parts = []
        for x in k[1:]:
            if isinstance(x, tuple): parts.append('T:%s/%s' % x)
            elif x == X.EDGE: parts.append('#')
            else: parts.append(x)
        if any(isinstance(x, str) and x != X.EDGE and not lit(x) for x in k[1:]): skipped += 1; continue
        if '#' in parts and parts[-1] == '#' and len(parts) == 1: pass
        r = ex.explore(' '.join(parts) + ' ?', view=v, variable_depth=False, top=10 ** 9, certify=False)
        got = {b['fillers'][0]: b['count'] for b in r.branches(0)}
        exp = {w: c for w, c in train.c.get(k, {}).items() if w != X.BOUND}
        checked += 1; mism += got != exp
res['G6_explorer_equivalence'] = dict(contexts_checked=checked, mismatches=mism, skipped_grammar=skipped, ok=mism == 0)
res['all_gates_pass'] = all(v.get('ok', v.get('within_0005', True)) for v in res.values() if isinstance(v, dict)) and res['G1_stagea_reproduction']['within_0005'] \
    and res['G1_stagea_reproduction']['recomputed_resolver_max_abs_diff'] < 1e-9 and all(res[k]['symbols_equal'] and res[k]['literals_equal'] for k in res if k.startswith('G2'))
json.dump(res, open(OUTJ, 'w'), indent=1, default=float); print(json.dumps(res, indent=1, default=float))
