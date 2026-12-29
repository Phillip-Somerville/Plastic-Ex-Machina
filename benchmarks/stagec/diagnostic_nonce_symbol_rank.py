"""Exploratory diagnostic (not registered, not counted): where the nonce's own type symbol ranks among the
candidate symbols that VSSM repair considers (it keeps the top 5), post condition. Changes no result."""
import sys, json, collections, numpy as np
sys.argv = ['x', '/home/claude/stageA/nltk_data', '/home/claude/estates/education-gen1', '/home/claude/stagec/sets', '/home/claude/stagec/results']
sys.path.insert(0, '/home/claude/plastic-ex-machina/benchmarks/stagec'); sys.path.insert(0, '/home/claude/plastic-ex-machina/estate'); __file__ = '/home/claude/plastic-ex-machina/benchmarks/stagec/run_benchmark.py'
src = open('/home/claude/plastic-ex-machina/benchmarks/stagec/run_benchmark.py').read()
src = src[:src.index("RET = section('retrieval', retrieval)")]
src += "\nLIT_PER = {c: lit_of(personal_paras(PER[c])) for c in PER}\nPER_COUNTS = {c: Lb.EstateCounts(PER[c], 'personal') for c in PER}\n"
exec(compile(src, 'rb', 'exec'))
CM = Lb.Layered([edu_counts, PER_COUNTS['post']])
POS = []
for it in A1:
    for p in it['probe']:
        view = FZ.seqs(MASKED[p['id']]); orig = FZ.seqs(p['text'])
        for (vw, vz), (ow, oz) in zip(view, orig):
            W = [None if w.startswith('masktoken') else w for w in vw]; Z = [None if w is None else z for w, z in zip(W, vz)]
            for i, w in enumerate(vw):
                if w.startswith('masktoken'): POS.append((W, Z, i, ow[i], oz[i]))
def ctx(Z, i):
    g = lambda k, e: Z[k] if 0 <= k < len(Z) else e
    return g(i - 1, '<s>'), g(i + 1, '</s>')
rk = []; sym = collections.Counter(); share = []
for W, Z, i, t, zt in POS:
    l1, r1 = ctx(Z, i); sc = Lb.symbol_scores(CM, l1, r1); sym[zt] += 1
    order = sorted(sc, key=lambda z: -sc[z]); rk.append(order.index(zt) + 1 if zt in order else None)
    S = CM.get(0, [zt]); share.append(S.get(t, 0) / max(1, sum(S.values())))
r = [x for x in rk if x]
out = dict(positions=len(POS), nonce_symbols=dict(sym), symbol_attested=len(r), median_symbol_rank=float(np.median(r)), share_symbol_in_top5=sum(x <= 5 for x in r) / len(POS),
           median_nonce_share_of_its_symbol=float(np.median(share)), unknown_NN_members=len(CM.get(0, ['unknown/NN'])), unknown_NN_count=CM.total(0, ['unknown/NN']))
print(json.dumps(out, indent=1)); json.dump(out, open('/home/claude/stagec/results/diagnostic_nonce_symbol_rank.json', 'w'), indent=1)
