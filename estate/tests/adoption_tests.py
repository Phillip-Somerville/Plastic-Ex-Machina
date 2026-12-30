"""Operational substrate adoption: acceptance in isolation (no change to the operational designation).
G1 equivalence with Version 0.1 except the approved exceptions; G2 the historical-cursor correction after teaching;
G3 historical reproducibility before and after teaching, after eviction, and after export and restore;
G4 deterministic tie order. Usage: python3 adoption_tests.py WORK OUT_JSON"""
import os, sys, json, hashlib, sqlite3, shutil, collections
HERE = os.path.dirname(os.path.abspath(__file__)); EST = os.path.join(HERE, '..'); sys.path.insert(0, EST)
WORK, OUTJ = sys.argv[1:3]; os.makedirs(WORK, exist_ok=False)
NL = '/home/claude/stageA/nltk_data'; GEN2 = '/home/claude/estates/education-gen2'; OPD = '/home/claude/estates/OPERATIONAL.json'
CK2 = '/home/claude/estates/exports/personal-2026-12-31-humpty-dumpty.pex'
import nltk; nltk.data.path.insert(0, NL)
import anticipate as V01, anticipate_substrate as AS, generation as GEN, estate_io as IO, teach as TE
from ingest import Machine
R = {}
def done(k, ok, **kw): R[k] = dict(ok=bool(ok), **kw); print(k, 'PASS' if ok else 'FAIL', json.dumps(kw, default=str)[:260], flush=True)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
B = lambda r: json.dumps({k: v for k, v in r.items() if k != 'state'}, sort_keys=True)
op0 = sha(OPD); model, _ = GEN.load_operational(GEN2)
def classify_difference(a, b):
    """identical | tie-order only | other. Tie-order only: same symbols and values, and within each symbol the literals
    differ only by the order (or the truncation boundary) of literals with exactly equal conditional probability."""
    if B(a) == B(b): return 'identical'
    if {k: v for k, v in a['provenance'].items()} != {k: v for k, v in b['provenance'].items()}: return 'other'
    for x, y in zip(a['symbols'], b['symbols']):
        if {k: v for k, v in x.items() if k != 'literals'} != {k: v for k, v in y.items() if k != 'literals'}: return 'other'
        if len(x['literals']) != len(y['literals']): return 'other'
        cut = min([l['conditional'] for l in x['literals']] + [1.0]) if x['literals'] else 1.0
        gx = collections.defaultdict(list); gy = collections.defaultdict(list)
        for l in x['literals']: gx[l['conditional']].append(json.dumps(l, sort_keys=True))
        for l in y['literals']: gy[l['conditional']].append(json.dumps(l, sort_keys=True))
        if set(gx) != set(gy): return 'other'
        for c in gx:
            if c == cut: continue                                  # boundary group: membership may differ among equals
            if sorted(gx[c]) != sorted(gy[c]): return 'other'
        if [l['conditional'] for l in x['literals']] != [l['conditional'] for l in y['literals']]: return 'other'
    return 'tie-order only'
# ---------------------------------------------------------------- G1 equivalence on the experiential checkpoint (no teaching)
P = WORK + '/ck2'; IO.restore(CK2, P); m = Machine(GEN2, P, NL, model=model)
CTX = ["’Twas brillig, and the slithy", 'All mimsy were the', 'And the mome raths', 'Beware the', 'He took his vorpal', 'Come to my arms, my beamish', 'O frabjous',
       'The knight drew his vorpal', 'In the dark wood the frumious', 'The children feared the', 'The toves are something like', 'A rath is a sort of green',
       'A borogove is a thin shabby-looking', "Brillig means four o'clock in the", 'To gyre is to go round and', 'Mimsy is flimsy and', 'In the meadow the badgers and the',
       'The farmer fed the green', 'The wheels began to', 'We will meet again at', 'The dancer was lithe and', 'She looked at him and', 'It was a long and']
first = V01.personal_passages(P)[0][1][0]; kinds = collections.Counter(); bad = []
for c in CTX:
    for cur in (None, first):
        k = classify_difference(AS.anticipate(m, c, cursor=cur, require_active=False), V01.anticipate(m, c, cursor=cur, require_active=False)); kinds[k] += 1
        if k == 'other': bad.append((c, cur))
done('G1 equivalence with Version 0.1 (no teaching)', not bad, comparisons=sum(kinds.values()), outcomes=dict(kinds), failures=bad,
     note='identical includes anticipation ids, evidence revisions and every value; tie-order only is the approved exception 2')
# ---------------------------------------------------------------- G2 / G3 teaching, eviction, export and restore
T = WORK + '/taught'; Machine.create_personal(T, GEN2); mt = Machine(GEN2, T, NL, model=model)
mt.ingest('The brennick grew along the edge of the marsh, pale and small.', title='t1')
mt.ingest('Each morning the brennick opened towards the light.', title='t2')
last = sqlite3.connect(f'file:{T}/literal.sqlite?mode=ro', uri=True).execute('SELECT MAX(id) FROM event').fetchone()[0]; CUR = last + 1
CT = 'Beside the water the brennick'
pre = AS.anticipate(mt, CT, cursor=CUR, require_active=False); pre_v01 = V01.anticipate(mt, CT, cursor=CUR, require_active=False)
TE.teach(mt, 'brennick', definition='A brennick is a small pale marsh flower.', symbol='noun.plant/NN')
mt.ingest('In spring the brennick flowered again beside the water.', title='t3')
post = AS.anticipate(mt, CT, cursor=CUR, require_active=False); post_v01 = V01.anticipate(mt, CT, cursor=CUR, require_active=False)
AS._ACQ.clear(); AS._HIST.clear(); import substrate as S; S.CACHE.personal.clear(); S.CACHE.historical.clear(); S.CACHE.base.clear()
evicted = AS.anticipate(mt, CT, cursor=CUR, require_active=False)
bundle = WORK + '/taught.pex'; IO.export(T, bundle); os.rename(T, WORK + '/taught-moved-aside'); IO.restore(bundle, T)
mr = Machine(GEN2, T, NL, model=model); restored = AS.anticipate(mr, CT, cursor=CUR, require_active=False)
other = WORK + '/taught-restored-elsewhere'; IO.restore(bundle, other); me = Machine(GEN2, other, NL, model=model); elsewhere = AS.anticipate(me, CT, cursor=CUR, require_active=False)
sym_of = lambda r: next((s['symbol'] for s in r['symbols'] if any(l['literal'] == 'brennick' for l in s['literals'])), None)
v01_cached = V01.acquisition(mr.per.root, CUR)[0].symof.get('brennick'); V01._HIST.clear()
idx_pre = AS.acquisition(mr.per.root, CUR)[0].symof.get('brennick'); idx_now = AS.acquisition(mr.per.root)[0].symof.get('brennick'); v01_hist = V01.acquisition(mr.per.root, CUR)[0].symof.get('brennick')
done('G2 historical cursor after teaching (approved exception 1)', idx_pre == ('unknown', 'NN') and idx_now == ('noun.plant', 'NN') and v01_hist == ('noun.plant', 'NN')
     and B(pre) == B(pre_v01),
     adopted_at_cursor_before_teaching=idx_pre, adopted_now=idx_now, version_0_1_at_the_same_cursor=v01_hist,
     identical_to_v01_before_any_teaching=B(pre) == B(pre_v01), differs_from_v01_after_teaching=B(post) != B(post_v01),
     finding_v01_historical_cache=dict(cached_result=v01_cached, uncached_result=v01_hist, note='Version 0.1 keys its historical cache without symbols, so the same query gives the pre-teaching or post-teaching symbols depending on what is cached'))
done('G3 historical reproducibility through teaching, eviction, export and restore', B(pre) == B(post) == B(evicted) == B(restored),
     before_teaching_equals_after=B(pre) == B(post), after_eviction=B(post) == B(evicted), after_export_and_restore_in_place=B(post) == B(restored),
     restored_elsewhere=dict(same_symbols_and_values=json.dumps(elsewhere['symbols']) == json.dumps(pre['symbols']),
                             estate_identity_differs=elsewhere['provenance']['evidence']['estate_identity'] != pre['provenance']['evidence']['estate_identity'],
                             note='a restored copy at another path is a different estate identity by design; its values are identical'),
     anticipation_id=pre['provenance']['anticipation_id'][:16])
now_a = AS.anticipate(mr, CT, require_active=False); now_v = V01.anticipate(mr, CT, require_active=False)
done('G2b current cursor after teaching: same evidence, symbol-bound revision', json.dumps(now_a['symbols']) == json.dumps(now_v['symbols']) or classify_difference(dict(now_a, provenance=now_v['provenance']), now_v) == 'tie-order only',
     values_equal=json.dumps(now_a['symbols']) == json.dumps(now_v['symbols']), revision_differs=now_a['provenance']['evidence']['evidence_revision'] != now_v['provenance']['evidence']['evidence_revision'],
     note='after a reassignment the adopted evidence revision binds the symbols, so the anticipation id records which symbols were used')
# ---------------------------------------------------------------- G4 deterministic tie order across hash seeds
import subprocess
code = f'''import sys, json; sys.path.insert(0, {EST!r}); import nltk; nltk.data.path.insert(0, {NL!r})
import generation as GEN, anticipate_substrate as AS; from ingest import Machine
model, _ = GEN.load_operational({GEN2!r}); m = Machine({GEN2!r}, {P!r}, {NL!r}, model=model)
print(json.dumps([[[l["literal"] for l in s["literals"]] for s in AS.anticipate(m, c, top_literals=40, require_active=False)["symbols"]] for c in {CTX[:8]!r}]))'''
outs = {seed: subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED=str(seed)), timeout=1800).stdout.strip().split('\n')[-1] for seed in (1, 2, 3)}
done('G4 deterministic tie order (approved exception 2)', len(set(outs.values())) == 1 and outs[1].startswith('['), hash_seeds=list(outs), identical=len(set(outs.values())) == 1, contexts=8, top_literals=40)
done('G5 nothing written; designation unchanged', sha(OPD) == op0, operational_designation_unchanged=sha(OPD) == op0)
R['all_pass'] = all(v['ok'] for v in R.values() if isinstance(v, dict) and 'ok' in v)
json.dump(R, open(OUTJ, 'w'), indent=1, default=str); print('ALL PASS' if R['all_pass'] else 'FAILURES')
