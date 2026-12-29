import json, glob, statistics as st, collections, re
R = collections.defaultdict(dict)
for f in glob.glob('out4/[0-9]_*.json'):
    sp, name = re.match(r'out4/(\d)_(.+)\.json', f).groups(); R[name][int(sp)] = json.load(open(f))
LIT = R['LIT']
def best(d, cfg, cad, r=None):
    """validation-selected order; returns test bits and costs"""
    cands = []
    for k, v in d.items():
        m = re.match(r'(\w\w) o(\d)( cad)?$', k)
        if not m or m.group(1) != cfg or bool(m.group(3)) != cad: continue
        if r is None: val, test, sym = v['val'], v['test'], None; rb = 0; ren = 0
        else:
            rr = int(m.group(2)) - 1 if r == 'full' else r
            val = v['val'] + d['res'][str(rr)]['val']; test = v['test'] + d['res'][str(rr)]['test']
            sym = v['test']; rb = d['res'][str(rr)]['bytes']; ren = d['res'][str(rr)]['n_entries']
        cands.append((val, dict(o=int(m.group(2)), test=test, sym=sym, entries=v['n_entries'] + ren,
                                bytes=v['bytes'] + rb, us=v['us_per_tok'])))
    return min(cands, key=lambda c: c[0])[1] if cands else None
def agg(name, cfg, cad=False, r=None):
    xs = [best(R[name][sp] if cfg != 'LL' else LIT[sp], cfg, cad, r) for sp in sorted(R[name if cfg != 'LL' else 'LIT'])]
    xs = [x for x in xs if x]
    if not xs: return None
    f = lambda k: st.mean(x[k] for x in xs)
    sd = st.stdev([x['test'] for x in xs]) if len(xs) > 1 else 0
    return dict(test=f('test'), sd=sd, sym=f('sym') if xs[0]['sym'] is not None else None, o=f('o'),
                entries=f('entries'), bytes=f('bytes'), us=f('us'), n=len(xs))
rows = []
def show(label, a):
    if not a: return
    rows.append((label, a))
    print('%-34s %6.3f ±%.3f %7s  ord %.1f  entries %9.0f  packed %6.1f MB  score %5.1f µs  n=%d' % (
        label, a['test'], a['sd'], '' if a['sym'] is None else 'sym %.3f' % a['sym'], a['o'], a['entries'], a['bytes'] / 1e6, a['us'], a['n']))
for cad in (False, True):
    print('\n==== cadence', 'ON' if cad else 'OFF')
    show('LL literal->literal', agg('LIT', 'LL', cad))
    for name in ('S', 'SY', 'SYP', 'SY.brown', 'SYP.brown'):
        if name not in R: continue
        print('--', name, 'K=%d' % R[name][min(R[name])]['K'])
        show(f'{name} SL symbolic->literal', agg(name, 'SL', cad))
        show(f'{name} ML mixed->literal', agg(name, 'ML', cad))
        for r in (0, 1, 2, 'full'):
            show(f'{name} LS literal->tuple, res r={r}', agg(name, 'LS', cad, r))
        for r in (0, 1, 2):
            show(f'{name} SS symbolic->tuple, res r={r}', agg(name, 'SS', cad, r))
        for r in (0, 1):
            show(f'{name} MS mixed->tuple, res r={r}', agg(name, 'MS', cad, r))
print('\n==== paired differences against LL on the same split (test bits; negative = better than literal)')
def per(name, cfg, cad=False, r=None):
    return {sp: best(R[name][sp] if cfg != 'LL' else LIT[sp], cfg, cad, r) for sp in R[name if cfg != 'LL' else 'LIT']}
def pd(a, b):
    ks = sorted(set(a) & set(b)); d = [a[k]['test'] - b[k]['test'] for k in ks if a[k] and b[k]]
    return '%+.3f±%.3f(n=%d)' % (st.mean(d), st.stdev(d) if len(d) > 1 else 0, len(d)) if d else 'n/a'
LLs = per('LIT', 'LL'); LLc = per('LIT', 'LL', True)
for name in ('S', 'SY', 'SYP', 'SY.brown', 'SYP.brown'):
    if name not in R: continue
    SL = per(name, 'SL'); LS = {r: per(name, 'LS', r=r) for r in (0, 1, 2, 'full')}; SS = {r: per(name, 'SS', r=r) for r in (0, 1, 2)}
    symd = pd({k: dict(test=v['sym']) for k, v in SS[0].items()}, {k: dict(test=v['sym']) for k, v in LS[0].items()})
    print(f'{name:10s} SL-LL {pd(SL, LLs)} | tuple bits SS-LS {symd} | LS-LL r0 {pd(LS[0], LLs)} r1 {pd(LS[1], LLs)} r2 {pd(LS[2], LLs)} full {pd(LS["full"], LLs)} | SS-LL r2 {pd(SS[2], LLs)}')
    if name in ('SY', 'SYP'):
        ML = per(name, 'ML'); MS = per(name, 'MS', r=1)
        print(f'{"":10s} ML-LL {pd(ML, LLs)} | MS(r1)-LL {pd(MS, LLs)}')
print('\n==== cadence effect (on minus off, same config, paired)')
print('LL', pd(LLc, LLs))
for name in ('S', 'SY', 'SYP'):
    if name not in R: continue
    for cfg, r in (('SL', None), ('LS', 2), ('SS', 2), ('ML', None)):
        a = per(name, cfg, True, r); b = per(name, cfg, False, r)
        if any(a.values()): print(name, cfg, pd(a, b))
json.dump(rows, open('out4/summary4.json', 'w'))
