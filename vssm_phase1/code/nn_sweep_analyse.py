import json, glob, statistics as st, collections, re
E = {}
for f in glob.glob('nn2/eval_*.json'):
    r = json.load(open(f)); a = r['args']
    key = (a['split'], a['d'], a['steps'])
    m = a['head'] + ('' if a['head'].startswith('lit') else '/' + a['scheme'])
    E.setdefault(key, {})[m] = r
NAMES = {'lit_untied': 'Literal, untied', 'lit_tied': 'Literal, tied', 'asym/SY': 'Linguistic, static dict',
         'asym/SY.brown': 'Brown, static dict', 'hier/SY': 'Linguistic, class softmax', 'hier/SY.brown': 'Brown, class softmax'}
ORDER = list(NAMES)
def bits(r, v, kn):
    if v == 'hybrid' and 'hybrid' not in r: return None
    return r[v]['test_kn6' if kn else 'test']
def cost(r):
    n = r['args']['steps']; tok = n * r['args']['B'] * r['args']['T']
    fwdbwd = 3 * r['fwd_flops_tok'] * tok; opt = r['opt_flops_step'] * n
    tb = r['time_breakdown']
    return dict(pf_fb=fwdbwd / 1e12, pf_opt=opt / 1e12, wall=r['train_s'], fwd=tb['fwd'], bwd=tb['bwd'], opt=tb['opt'], data=tb['data'],
                gflops_s=(fwdbwd + opt) / r['train_s'] / 1e9)
for key in sorted(E):
    sp, d, n = key; R = E[key]
    print(f'\n===== split {sp}, width {d}, {n} steps')
    print('%-26s %8s %7s %7s %7s %7s | %6s %6s %6s %5s %6s %6s | %5s' % ('model', 'params', 'neural', 'hybrid', '+kn6', 'hyb+kn6', 'TF f+b', 'TF opt', 'wall s', 'fwd', 'bwd', 'opt', 'GF/s'))
    for m in ORDER:
        if m not in R: continue
        r = R[m]; c = cost(r); f = lambda x: '%7.3f' % x if x is not None else '%7s' % '—'
        print('%-26s %8d %s %s %s %s | %6.1f %6.2f %6.0f %5.0f %6.0f %6.0f | %5.1f' % (NAMES[m], r['n_params'], f(bits(r, 'neural', 0)), f(bits(r, 'hybrid', 0)),
              f(bits(r, 'neural', 1)), f(bits(r, 'hybrid', 1)), c['pf_fb'], c['pf_opt'], c['wall'], c['fwd'], c['bwd'], c['opt'], c['gflops_s']))
    any_r = next(iter(R.values()))
    print('   one-off memory builds: order-6 count model %.0f s (%.0f MB packed); dictionaries: %s' % (
        any_r['build_s_kn6'], any_r['kn6_bytes'] / 1e6, ', '.join('%s %.0f s / %.1f MB' % (NAMES[m], R[m]['build_s_dict'], R[m]['dict_bytes'] / 1e6) for m in ('asym/SY', 'asym/SY.brown') if m in R)))
    for m in ('hier/SY', 'hier/SY.brown'):
        if m in R: print('   %s hybrid weight on neural in-class = %.3f; mixing weight on model vs kn6 = %.3f' % (NAMES[m], R[m]['hybrid']['lam'], R[m]['hybrid']['mu']))
# paired comparisons across splits at the base configuration
base = [k for k in E if k[1] == 128 and k[2] == 2000]
def paired(m1, v1, m2, v2, kn, keys):
    ds = [bits(E[k][m1], v1, kn) - bits(E[k][m2], v2, kn) for k in keys if m1 in E[k] and m2 in E[k] and bits(E[k][m1], v1, kn) is not None and bits(E[k][m2], v2, kn) is not None]
    return '%+.3f ± %.3f (n=%d)' % (st.mean(ds), st.stdev(ds) if len(ds) > 1 else 0, len(ds)) if ds else 'n/a'
for label, keys in (('splits 0-2, width 128, 2000 steps', base), ('all configurations', list(E))):
    print(f'\n===== paired differences, {label} (test bits; negative = first is better)')
    for kn in (0, 1):
        tag = ' with kn6 mixed into both' if kn else ''
        print(f'-- {"symmetric count control" if kn else "neural only"}')
        print('  linguistic - Brown, static dict      ', paired('asym/SY', 'neural', 'asym/SY.brown', 'neural', kn, keys))
        print('  linguistic - Brown, class softmax    ', paired('hier/SY', 'neural', 'hier/SY.brown', 'neural', kn, keys))
        print('  linguistic - Brown, hybrid           ', paired('hier/SY', 'hybrid', 'hier/SY.brown', 'hybrid', kn, keys))
        print('  linguistic static dict - lit tied    ', paired('asym/SY', 'neural', 'lit_tied', 'neural', kn, keys))
        print('  linguistic class softmax - lit untied', paired('hier/SY', 'neural', 'lit_untied', 'neural', kn, keys))
        print('  linguistic hybrid - lit untied       ', paired('hier/SY', 'hybrid', 'lit_untied', 'neural', kn, keys))
        print('  linguistic hybrid - class softmax    ', paired('hier/SY', 'hybrid', 'hier/SY', 'neural', kn, keys))
# gradient expenditure to reach a level on the validation-sample curve (neural-only bits)
def reach(r, thr, key):
    prev = None
    for p in r['curve']:
        if p['bits'] <= thr:
            if prev is None: return p[key]
            fr = (prev['bits'] - thr) / (prev['bits'] - p['bits']); return prev[key] + fr * (p[key] - prev[key])
        prev = p
for key in sorted(E):
    R = E[key]
    if 'lit_untied' not in R: continue
    ref = min(p['bits'] for p in R['lit_untied']['curve'])
    print(f'\n===== cost to reach the untied literal model\'s best validation level {ref:.3f} (+0.10, +0.00): split {key[0]}, width {key[1]}, {key[2]} steps')
    for m in ORDER:
        if m not in R: continue
        row = []
        for dl in (0.10, 0.0):
            s = reach(R[m], ref + dl, 'step')
            row.append('not reached' if s is None else 'step %5.0f  TFLOP %6.1f  wall %5.0f s' % (s, reach(R[m], ref + dl, 'flops') / 1e12, reach(R[m], ref + dl, 'train_s')))
        print('  %-26s %-44s | %s' % (NAMES[m], row[0], row[1]))
json.dump({str(k): {m: {x: r[x] for x in ('neural', 'n_params', 'train_s', 'time_breakdown', 'fwd_flops_tok', 'opt_flops_step') if x in r} | ({'hybrid': r['hybrid']} if 'hybrid' in r else {}) for m, r in v.items()} for k, v in E.items()}, open('nn2/sweep_summary.json', 'w'))
