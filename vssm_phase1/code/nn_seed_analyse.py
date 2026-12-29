"""Two-seed consolidation of the Phase I sweep. The literal reference in every configuration
and seed is the stronger of the untied and tied models, chosen on VALIDATION (separately for
neural-only and for the 6-gram-mixed comparison); test bits are then reported."""
import json, glob, statistics as st, collections
E = collections.defaultdict(dict)
for f in glob.glob('nn2/eval_*.json'):
    r = json.load(open(f)); a = r['args']
    m = a['head'] + ('' if a['head'].startswith('lit') else '/' + a['scheme'])
    E[(a['split'], a['d'], a['steps'], a['seed'])][m] = r
NAMES = {'lit_untied': 'Literal, untied', 'lit_tied': 'Literal, tied', 'best_lit': 'Best literal (val-chosen)',
         'asym/SY': 'Linguistic, static dict', 'asym/SY.brown': 'Brown, static dict',
         'hier/SY': 'Linguistic, class softmax', 'hier/SY.brown': 'Brown, class softmax',
         'hyb/SY': 'Linguistic, hybrid', 'hyb/SY.brown': 'Brown, hybrid'}
FULL = ['lit_untied', 'lit_tied', 'asym/SY', 'asym/SY.brown', 'hier/SY', 'hier/SY.brown']
def score(R, m, kn, part='test'):
    """test (or val) bits; hyb/* = hybrid variant of the class-softmax model; best_lit = val-chosen literal"""
    k = (part + '_kn6') if kn else part
    if m == 'best_lit':
        vk = 'val_kn6' if kn else 'val'
        b = min(('lit_untied', 'lit_tied'), key=lambda x: R[x]['neural'][vk]); return R[b]['neural'][k]
    if m.startswith('hyb/'): return R['hier/' + m[4:]]['hybrid'][k]
    return R[m]['neural'][k]
def chosen(R, kn):
    vk = 'val_kn6' if kn else 'val'; return min(('lit_untied', 'lit_tied'), key=lambda x: R[x]['neural'][vk])
cfgs = sorted({k[:3] for k in E})
complete = [c for c in cfgs if all(all(m in E.get(c + (s,), {}) for m in FULL) for s in (0, 1))]
print('configurations with both seeds complete:', complete, '\n')
rows = ['best_lit', 'lit_untied', 'lit_tied', 'asym/SY', 'asym/SY.brown', 'hier/SY', 'hier/SY.brown', 'hyb/SY', 'hyb/SY.brown']
for c in complete:
    Rs = [E[c + (s,)] for s in (0, 1)]
    print('===== split %d, width %d, %d steps — test bits, mean of 2 seeds (|seed difference|)' % c)
    print('   literal reference chosen on validation: neural %s | with 6-gram %s' % (
        '/'.join(chosen(R, 0)[4:] for R in Rs), '/'.join(chosen(R, 1)[4:] for R in Rs)))
    for m in rows:
        a = [score(R, m, 0) for R in Rs]; b = [score(R, m, 1) for R in Rs]
        print('   %-28s neural %.3f (%.3f)   +6-gram %.3f (%.3f)' % (NAMES[m], st.mean(a), abs(a[0] - a[1]), st.mean(b), abs(b[0] - b[1])))
COMP = [('Linguistic class softmax − best literal', 'hier/SY', 'best_lit'),
        ('Linguistic hybrid − best literal', 'hyb/SY', 'best_lit'),
        ('Linguistic static dict − best literal', 'asym/SY', 'best_lit'),
        ('Linguistic − Brown, class softmax', 'hier/SY', 'hier/SY.brown'),
        ('Linguistic − Brown, hybrid', 'hyb/SY', 'hyb/SY.brown'),
        ('Linguistic − Brown, static dict', 'asym/SY', 'asym/SY.brown'),
        ('Hybrid − class softmax (linguistic)', 'hyb/SY', 'hier/SY')]
print('\n===== paired differences (test bits; negative = first better).')
print('      "per run": all configuration x seed pairs.  "configs": seed-averaged difference per configuration, and how many configurations share its sign.')
for kn in (0, 1):
    print('-- ' + ('both mixed with the same order-6 count model' if kn else 'neural only'))
    for lab, a, b in COMP:
        runs = [score(E[c + (s,)], a, kn) - score(E[c + (s,)], b, kn) for c in complete for s in (0, 1)]
        per = [st.mean(score(E[c + (s,)], a, kn) - score(E[c + (s,)], b, kn) for s in (0, 1)) for c in complete]
        if not runs: continue
        sgn = sum(1 for x in per if (x < 0) == (st.mean(per) < 0))
        print('   %-42s per run %+.3f ± %.3f (n=%d) | configs %+.3f ± %.3f, same sign in %d/%d' % (
            lab, st.mean(runs), st.stdev(runs) if len(runs) > 1 else 0, len(runs), st.mean(per), st.stdev(per) if len(per) > 1 else 0, sgn, len(per)))
def reach(r, thr, key):
    prev = None
    for p in r['curve']:
        if p['bits'] <= thr:
            if prev is None: return p[key]
            fr = (prev['bits'] - thr) / (prev['bits'] - p['bits']); return prev[key] + fr * (p[key] - prev[key])
        prev = p
print('\n===== gradient expenditure: to reach the best validation-sample level of the stronger literal model in the same run pair')
print('      (ratio = literal cost / model cost; mean over seeds; "—" = level not reached)')
for c in complete:
    out = {}
    for m in ('hier/SY', 'hier/SY.brown', 'asym/SY'):
        rs = []
        for s in (0, 1):
            R = E[c + (s,)]; L = min((R['lit_untied'], R['lit_tied']), key=lambda r: min(p['bits'] for p in r['curve']))
            thr = min(p['bits'] for p in L['curve']); x = [reach(R[m], thr, k) for k in ('step', 'flops', 'train_s')]
            y = [reach(L, thr, k) for k in ('step', 'flops', 'train_s')]
            rs.append(None if x[0] is None else [yy / xx for xx, yy in zip(x, y)])
        out[m] = '—' if any(v is None for v in rs) else 'steps %.2fx  analytic FLOP %.1fx  wall %.1fx' % tuple(st.mean(v[i] for v in rs) for i in range(3))
    print('   split %d, width %d, %d steps:' % c)
    for m, v in out.items(): print('      %-28s %s' % (NAMES[m], v))
print('\n===== measured vs analytic training expenditure (mean of 2 seeds)')
for c in complete:
    print('   split %d, width %d, %d steps' % c)
    for m in FULL:
        rs = [E[c + (s,)][m] for s in (0, 1)]
        n = c[2]; tok = n * 32 * 64
        an = st.mean(3 * r['fwd_flops_tok'] * tok + r['opt_flops_step'] * n for r in rs) / 1e12
        w = st.mean(r['train_s'] for r in rs); tb = {k: st.mean(r['time_breakdown'][k] for r in rs) for k in ('fwd', 'bwd', 'opt', 'data')}
        print('      %-28s analytic %6.1f TFLOP | wall %5.0f s (fwd %4.0f, bwd %4.0f, opt %3.0f = %.1f%%) | %5.1f GFLOP/s | seed wall spread %3.0f s' % (
            NAMES[m], an, w, tb['fwd'], tb['bwd'], tb['opt'], 100 * tb['opt'] / w, an * 1e3 / w, abs(rs[0]['train_s'] - rs[1]['train_s'])))
