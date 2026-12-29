"""Contemporary contextual resolution benchmark (schema v1, education corpus).

Same estimator, mechanisms and validation tuning as benchmarks/kjv/kjv_resolution.py. Counts from the
training passages only; parameters chosen on validation; scored on the held-out test works. Contexts never
cross paragraph boundaries. Scored tokens: words and numerals (punctuation and placeholders are context only);
test words unseen in training stay in the denominator. Two classifications from one tagging pass:
occurrence (each token's own tag) and type (majority training tag, the Phase I convention).
Intervals: paired cluster bootstrap over passages, 2,000 resamples.

Usage: python3 resolution.py NLTK_DIR CORPUS_JSONL OUT_JSON
"""
import sys, os, json, math, time, collections
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'estate'))
NL, CORPUS, OUT = sys.argv[1:4]
import nltk; nltk.data.path.insert(0, NL)
from classifier import Classifier, P, PH, V1_CHANGES

t0 = time.time()
rs = [json.loads(l) for l in open(CORPUS, encoding='utf-8')]
field = 'derived' if 'derived' in rs[0] else 'text'
clf = Classifier(NL, archaic=False, v1=True)
paras = []  # (passage index, split, tokens)
for pi, r in enumerate(rs):
    for p in r[field].split('\n\n'):
        ts = clf.tokenize(p)
        if ts: paras.append((pi, r['split'], ts))
clf.fit_names([ts for _, s, ts in paras if s == 'train'])
tags = [clf.tag(ts) for _, _, ts in paras]
t_tag = time.time() - t0
maj = collections.defaultdict(collections.Counter)
for (pi, s, ts), tg in zip(paras, tags):
    if s != 'train': continue
    for w, t in zip(ts, tg):
        if w not in P and w not in PH: maj[clf.fold(w)][t] += 1
type_tag = {w: c.most_common(1)[0][0] for w, c in maj.items()}
def symbols(mode, ts, tg):
    out = []
    for w, t in zip(ts, tg):
        if w in P: out.append(('punct', w)); continue
        if w in PH: out.append(PH[w]); continue
        f = clf.fold(w)
        tt = t if mode == 'occurrence' else type_tag.get(f) or clf.suffix_tag(f)
        out.append(clf.symbol(f, tt))
    return out
BOS, EOS = ('<s>', '<s>'), ('</s>', '</s>')
KINDS = ('S', 'L', 'R', 'C3', 'L3', 'R3', 'C5')
def keys(zv, i):
    z = lambda j: zv[j] if 0 <= j < len(zv) else (BOS if j < 0 else EOS)
    return {'S': (z(i),), 'L': (z(i - 1), z(i)), 'R': (z(i), z(i + 1)), 'C3': (z(i - 1), z(i), z(i + 1)),
            'L3': (z(i - 2), z(i - 1), z(i)), 'R3': (z(i), z(i + 1), z(i + 2)), 'C5': (z(i - 2), z(i - 1), z(i), z(i + 1), z(i + 2))}

def run(mode):
    DB = {k: collections.defaultdict(collections.Counter) for k in KINDS}; items = {'train': [], 'validation': [], 'test': []}
    for (pi, s, ts), tg in zip(paras, tags):
        zv = symbols(mode, ts, tg)
        for i, w in enumerate(ts):
            if w in P or w in PH: continue
            kk = keys(zv, i); f = clf.fold(w)
            if s == 'train':
                for k in KINDS: DB[k][kk[k]][f] += 1
            items[s].append((f, kk, pi, zv[i]))
    TOT = {k: {c: sum(n.values()) for c, n in DB[k].items()} for k in KINDS}
    class Est:
        def __init__(s, D, m): s.D, s.m = D, m
        def base(s, c):
            n = DB['S'].get(c)
            if not n: return None
            T = TOT['S'][c]; return {w: x / T for w, x in n.items()}
        def lift(s, k, c, back):
            n = DB[k].get(c)
            if not n or TOT[k][c] < s.m: return back
            T = TOT[k][c]; lam = s.D * len(n) / T; out = {w: lam * p for w, p in back.items()}
            for w, x in n.items(): out[w] = out.get(w, 0.0) + max(x - s.D, 0) / T
            return out
        def chain(s, kk, order, P):
            for k in order: P = s.lift(k, kk[k], P)
            return P
        def compose(s, kk, lo, ro, a, b, S):
            PL = s.chain(kk, lo, S); PR = s.chain(kk, ro, S)
            P = {w: S[w] * (PL.get(w, 1e-12) / S[w]) ** a * (PR.get(w, 1e-12) / S[w]) ** b for w in S}
            Z = sum(P.values()); return {w: p / Z for w, p in P.items()}
    M = {'singleton': lambda e, kk, S: S, 'left pair': lambda e, kk, S: e.chain(kk, ['L'], S),
         'right pair': lambda e, kk, S: e.chain(kk, ['R'], S), 'centred triple': lambda e, kk, S: e.chain(kk, ['L', 'C3'], S),
         'centred quintuple': lambda e, kk, S: e.chain(kk, ['L', 'C3', 'C5'], S)}
    def ev(e, rows, fn):
        ok = []; lb = []
        for t, kk, _, _ in rows:
            S = e.base(kk['S'])
            if not S: ok.append(0); lb.append(-math.log2(1e-5)); continue
            P_ = fn(e, kk, S); g = max(P_, key=lambda w: (P_[w], w))
            ok.append(int(g == t)); lb.append(-math.log2(max(P_.get(t, 0.0), 1e-5)))
        return ok, lb
    val = items['validation'][::3]  # every third validation word keeps tuning affordable
    res = {}; grid = [(D, m) for D in (0.5, 0.75, 0.9) for m in (1, 2, 3)]
    for name, fn in M.items():
        best = max(grid, key=lambda g: np.mean(ev(Est(*g), val, fn)[0]))
        ok, lb = ev(Est(*best), items['test'], fn); res[name] = dict(ok=ok, bits=float(np.mean(lb)), D=best[0], minsup=best[1])
    for name, lo, ro, ref in (('composed left x right pairs', ['L'], ['R'], 'centred triple'),
                              ('composed left x right triples', ['L', 'L3'], ['R', 'R3'], 'centred quintuple')):
        e = Est(res[ref]['D'], res[ref]['minsup']); ws = (0.5, 0.75, 1.0)
        best = max(((a, b) for a in ws for b in ws), key=lambda w: np.mean(ev(e, val, lambda e, kk, S: e.compose(kk, lo, ro, *w, S))[0]))
        ok, lb = ev(e, items['test'], lambda e, kk, S: e.compose(kk, lo, ro, *best, S)); res[name] = dict(ok=ok, bits=float(np.mean(lb)), weights=best)
    te = items['test']; cl = np.unique([pi for _, _, pi, _ in te], return_inverse=True)[1]; K = cl.max() + 1
    rng = np.random.default_rng(0); Wt = np.stack([np.bincount(rng.integers(0, K, K), minlength=K) for _ in range(2000)]); cnt = np.bincount(cl, minlength=K).astype(float)
    def boot(x):
        x = np.asarray(x, float); s = np.bincount(cl, weights=x, minlength=K); b = (Wt @ s) / (Wt @ cnt)
        return [float(x.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]
    klass = lambda z: 'name' if z[0].startswith('name.') else ('function' if z[0].startswith('fn.') or z[0] == 'num' else 'content')
    cls = [klass(z) for _, _, _, z in te]; dom = [rs[pi]['domain'] for _, _, pi, _ in te]
    out = {}
    for k, v in res.items():
        ok = np.array(v['ok']); out[k] = dict(acc=boot(ok), bits=v['bits'], **{a: b for a, b in v.items() if a not in ('ok', 'bits')},
            by_class={c: float(ok[np.array(cls) == c].mean()) for c in ('function', 'content', 'name')},
            by_domain={d: float(ok[np.array(dom) == d].mean()) for d in sorted(set(dom))})
    cmp = {'composed triples - enumerated quintuple': boot(np.array(res['composed left x right triples']['ok']) - np.array(res['centred quintuple']['ok'])),
           'composed pairs - enumerated triple': boot(np.array(res['composed left x right pairs']['ok']) - np.array(res['centred triple']['ok']))}
    seen_c3 = np.array([kk['C3'] in DB['C3'] for _, kk, _, _ in te]); seen_L = np.array([kk['L'] in DB['L'] for _, kk, _, _ in te]); seen_R = np.array([kk['R'] in DB['R'] for _, kk, _, _ in te])
    novel = ~seen_c3 & seen_L & seen_R
    out['_novel_triple_configurations'] = dict(share=float(novel.mean()),
        enumerated_triple=float(np.array(res['centred triple']['ok'])[novel].mean()), composed_pairs=float(np.array(res['composed left x right pairs']['ok'])[novel].mean()))
    trainw = {f for f in DB['S'].values() for f in f}
    alpha = {z for c in DB['S'] for z in c}
    return dict(methods=out, comparisons=cmp, test_words=len(te), test_passages=int(K),
                unseen_test_words=float(np.mean([t not in trainw for t, _, _, _ in te])), alphabet=len(alpha),
                class_share={c: cls.count(c) / len(cls) for c in ('function', 'content', 'name')},
                unknown_semantic_share=float(np.mean([z[0] == 'unknown' for _, _, _, z in items['train']])),
                storage_entries={k: sum(len(v) for v in DB[k].values()) for k in KINDS})
report = dict(schema='v1', changes=V1_CHANGES, tag_seconds=round(t_tag), names=len(clf.name),
              name_kinds=dict(collections.Counter(clf.name_kind.values())), bootstrap='paired cluster bootstrap over passages, 2000 resamples, seed 0')
for mode in ('occurrence', 'type'):
    report[mode] = run(mode); r = report[mode]
    print(f'== {mode}: alphabet {r["alphabet"]}, test words {r["test_words"]} in {r["test_passages"]} passages, unseen {r["unseen_test_words"]:.3f}', flush=True)
    for k, v in r['methods'].items():
        if k.startswith('_'): print('  ', k, v); continue
        a = v['acc']; print(f'  {k:30s} {a[0]:.4f} [{a[1]:.4f}, {a[2]:.4f}]  bits {v["bits"]:.3f}  fn {v["by_class"]["function"]:.3f} content {v["by_class"]["content"]:.3f} names {v["by_class"]["name"]:.3f}', flush=True)
    for k, v in r['comparisons'].items(): print(f'  {k:45s} {v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}]', flush=True)
report['seconds'] = round(time.time() - t0)
json.dump(report, open(OUT, 'w'), indent=1)
