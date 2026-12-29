"""Summarise the stage A sequence-model runs: test bits (mean and range over seeds), parameters, compute, time,
and the compute each model needs to reach the control's final validation level on the shared measures.
Usage: python3 seq_analyse.py RUNS_DIR OUT_JSON"""
import sys, json, glob, os, statistics as st
RUNS, OUT = sys.argv[1:3]
runs = [json.load(open(f)) for f in sorted(glob.glob(f'{RUNS}/*_n3000.json'))]
by = {}
for r in runs:
    a = r['args']; key = a['head'] + ('_' + a['scheme'] if a['head'] == 'spr' else '_type'); by.setdefault(key, []).append(r)
def agg(rs, f):
    v = [f(r) for r in rs]; return dict(mean=round(st.mean(v), 4), min=round(min(v), 4), max=round(max(v), 4), n=len(v))
out = {}
for k, rs in by.items():
    out[k] = dict(seeds=len(rs), params=rs[0]['n_params'], fwd_flops_per_token=rs[0]['fwd_flops_tok'],
                  test_symbol_bits=agg(rs, lambda r: r['final']['test']['symbol_bits']), test_word_bits_invocab=agg(rs, lambda r: r['final']['test']['word_bits_invocab']),
                  test_word_bits_after_novel=agg(rs, lambda r: r['final']['test']['word_bits_after_novel']),
                  val_symbol_bits=agg(rs, lambda r: r['final']['val']['symbol_bits']), val_word_bits_invocab=agg(rs, lambda r: r['final']['val']['word_bits_invocab']),
                  train_seconds=agg(rs, lambda r: r['train_s']), train_flops=agg(rs, lambda r: r['curve'][-1]['flops']))
ctrl = by.get('control_type', [])
if ctrl:
    for measure in ('symbol_bits', 'word_bits_invocab'):
        target = st.mean(r['curve'][-1][measure] for r in ctrl)
        for k, rs in by.items():
            hits = []
            for r in rs:
                h = next((c for c in r['curve'] if c[measure] <= target), None); hits.append(h)
            out[k][f'reach_control_final_val_{measure}'] = dict(target=round(target, 4),
                reached=sum(h is not None for h in hits), of=len(hits),
                flops=[h['flops'] if h else None for h in hits], seconds=[h['train_s'] if h else None for h in hits], steps=[h['step'] if h else None for h in hits])
json.dump(out, open(OUT, 'w'), indent=1); print(json.dumps(out, indent=1))
