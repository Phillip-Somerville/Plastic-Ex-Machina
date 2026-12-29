import json, glob, numpy as np
R = {}
for f in glob.glob('nn/*_s0.json'):
    R[f.split('/')[-1][:-5]] = json.load(open(f))
G = json.load(open('nn/gen.json')) if glob.glob('nn/gen.json') else {}
lab = {'lit_untied_LIT_cad0_s0': 'Literal, untied', 'lit_tied_LIT_cad0_s0': 'Literal, tied',
       'lit_comp_LIT_cad0_s0': 'Literal, compressed emb', 'asym_SY_cad0_s0': 'Asym, linguistic SY',
       'asym_SYP_cad0_s0': 'Asym, linguistic SYP', 'asym_SY.brown_cad0_s0': 'Asym, Brown (static res.)',
       'hier_SY_cad0_s0': 'Class softmax, linguistic SY', 'hier_SY.brown_cad0_s0': 'Class softmax, Brown',
       'asym_SY_cad1_s0': 'Asym, linguistic SY + cadence', 'lit_tied_LIT_cad1_s0': 'Literal, tied + cadence'}
print('%-32s %9s %10s %10s %8s %8s %8s %9s %9s' % ('model', 'params', 'fwdMF/tok', 'implMF/tok', 'val', 'test', 'nn-test', 'train s', 'trainPF'))
for k in lab:
    if k not in R: continue
    r = R[k]; c = r['curve'][-1]
    print('%-32s %9d %10.2f %10.2f %8.3f %8.3f %8.3f %9.0f %9.1f' % (lab[k], r['n_params'], r['fwd_flops_tok'] / 1e6, r['fwd_flops_tok_impl'] / 1e6,
          r['final']['val']['bits'], r['final']['test']['bits'], r['final']['test']['nn_bits'], r['train_s'], c['flops'] / 1e15))
ref = min((R[k] for k in R if k.startswith('lit_') and 'cad0' in k), key=lambda r: min(p['bits'] for p in r['curve']), default=None)
def reach(r, thr, key):
    cv = r['curve']; prev = None
    for p in cv:
        if p['bits'] <= thr:
            if prev is None: return p[key]
            f = (prev['bits'] - thr) / (prev['bits'] - p['bits']); return prev[key] + f * (p[key] - prev[key])
        prev = p
    return None
if ref:
    base = min(p['bits'] for p in ref['curve'])
    print('\nCost to first reach a held-out level (validation sample, %d tokens); reference = best literal value %.3f' % (ref['curve'][-1]['n'], base))
    for dlt in (0.3, 0.15, 0.05, 0.0):
        thr = base + dlt; print('-- level %.3f (best literal + %.2f)' % (thr, dlt))
        for k in lab:
            if k not in R: continue
            s = reach(R[k], thr, 'step')
            if s is None: print('   %-32s not reached (best %.3f)' % (lab[k], min(p['bits'] for p in R[k]['curve']))); continue
            print('   %-32s steps %6.0f   train TFLOP %8.1f   wall s %6.0f' % (lab[k], s, reach(R[k], thr, 'flops') / 1e12, reach(R[k], thr, 'train_s')))
if G:
    print('\nGeneration per token (batch 1, context recomputed) and storage')
    for k in lab:
        if k not in G: continue
        g = G[k]; st = g['param_bytes'] + g.get('res_packed', 0) + g.get('dict_bytes', 0)
        print('   %-32s body %6.0f µs  output %6.0f µs  resolve %6.0f µs  total %6.0f µs | params %5.1f MB + resolver %4.1f MB (xz %3.1f) = %5.1f MB' % (
            lab[k], g['body_us'], g['output_us'], g['resolve_us'], g['total_us'], g['param_bytes'] / 1e6, g.get('res_packed', 0) / 1e6, g.get('res_xz', 0) / 1e6, st / 1e6))
json.dump({lab[k]: R[k] for k in lab if k in R}, open('nn/summary_nn.json', 'w'))
