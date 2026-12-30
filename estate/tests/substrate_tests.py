"""Development stages 2-4 engineering acceptance: substrate separation, the faculty contract, exact reconstruction,
bounded caches, and the alternative-faculty demonstration. Scratch estates and copies only; no predictive scoring;
the operational machine and designation are untouched. Usage: python3 substrate_tests.py WORK OUT_JSON"""
import os, sys, json, shutil, sqlite3, subprocess, hashlib, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__)); EST = os.path.join(HERE, '..'); sys.path.insert(0, EST)
WORK, OUTJ = sys.argv[1:3]; os.makedirs(WORK, exist_ok=False)
NL = '/home/claude/stageA/nltk_data'; GEN2 = '/home/claude/estates/education-gen2'; OPD = '/home/claude/estates/OPERATIONAL.json'
CK2 = '/home/claude/estates/exports/personal-2026-12-31-humpty-dumpty.pex'
R = {}
def done(k, ok, **kw): R[k] = dict(ok=bool(ok), **kw); print(k, 'PASS' if ok else 'FAIL', json.dumps(kw, default=str)[:240], flush=True)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def tree(root): return {os.path.relpath(f, root): sha(f) for f in sorted(glob.glob(root + '/**', recursive=True)) if os.path.isfile(f)}
op0 = sha(OPD)

# ---------------------------------------------------------------- stage 2a: substrate with no faculty loaded
probe = subprocess.run([sys.executable, '-c', f'''
import sys, json; sys.path.insert(0, {EST!r})
import nltk; nltk.data.path.insert(0, {NL!r})
import substrate as S, estate_io as X
X.restore({CK2!r}, {WORK + "/ck2"!r})
from ingest import Machine
m = Machine({GEN2!r}, {WORK + "/ck2"!r}, {NL!r}, model=None)
sub = S.Substrate({GEN2!r}, {WORK + "/ck2"!r}, m); ctx = sub.context("’Twas brillig, and the slithy")
d = sub.distribution(ctx); a = sub.availability("toves")
import numpy as np
print(json.dumps(dict(torch_loaded="torch" in sys.modules, seqmodel_loaded="seqmodel" in sys.modules, evidence_sum=d["evidence_sum"],
  unseen_in_range=all(0 <= s["unseen_literal_conditional"] <= 1 for s in d["symbols"]), top=d["symbols"][0]["symbol"], top_literal=d["symbols"][0]["literals"][0]["literal"],
  normalised_literal_kept_beside_exact=all("normalised" in l and "literal" in l for s in d["symbols"] for l in s["literals"]), availability=a["occurrences"], core=S.CORE_SHA256)))
'''], capture_output=True, text=True, timeout=1800)
p = json.loads(probe.stdout.strip().split('\n')[-1])
import anticipate as AN
done('S1 substrate interrogable with no numerical faculty', not p['torch_loaded'] and not p['seqmodel_loaded'] and abs(p['evidence_sum'] - 1) < 1e-9 and p['unseen_in_range']
     and p['top_literal'] == 'toves' and p['availability']['personal'] == 3 and p['core'] == AN.CORE_SHA256, **p)

# ---------------------------------------------------------------- stage 2b: equivalence of Arm A through the contract
import nltk; nltk.data.path.insert(0, NL)
import numpy as np
import substrate as S, faculty as FA, generation as GEN, estate_io as IO, teach as TE
from ingest import Machine
model, _ = GEN.load_operational(GEN2); CKC = WORK + '/ck2-copy'; IO.restore(CK2, CKC)
m = Machine(GEN2, CKC, NL, model=model); sub = S.Substrate(GEN2, CKC, m)
ARMA = FA.FrozenFaculty(GEN2 + '/neural/sym_type_s0_n3000'); SPR = FA.FrozenFaculty(GEN2 + '/neural/spr_type_s0_n3000'); CNT = FA.CountFaculty(GEN2)
key = lambda syms: [(s['symbol'], s['generator'], s['lifted'], s['evidence'], s['unseen_literal_conditional'],
                     sorted((l['literal'], l['conditional'], l['overall'], json.dumps(l['attested'])) for l in s['literals'])) for s in syms]
CTX = ["’Twas brillig, and the slithy", 'A rath is a sort of green', 'The farmer fed the green', 'Brillig means four o\'clock in the', 'The children feared the', 'He took his vorpal']
eq = []
for c in CTX:
    r = sub.combine(ARMA, sub.context(c), top_literals=10 ** 6); a = AN.anticipate(m, c, top_literals=10 ** 6, require_active=False); eq.append(key(r['symbols']) == key(a['symbols']))
e0 = S.personal_history(CKC)[0][1]['event']
r = sub.combine(ARMA, sub.context(CTX[1]), cursor=e0, top_literals=10 ** 6); a = AN.anticipate(m, CTX[1], cursor=e0, top_literals=10 ** 6, require_active=False)
done('S2 Arm A through the contract equals operational anticipation', all(eq) and key(r['symbols']) == key(a['symbols']),
     contexts=len(CTX), identical=sum(eq), historical_cursor_identical=key(r['symbols']) == key(a['symbols']),
     note='compared as sets of literals with every value; the substrate breaks probability ties by literal, the operational code by set order')

# ---------------------------------------------------------------- stage 2c: contract enforcement
class Stub(FA.Faculty):
    def __init__(self, **over): self.over = over; self.out = over.pop('out', None)
    def declaration(self): return dict(dict(contract=FA.CONTRACT, name='stub', model_sha256='0' * 64, architecture='stub', derivation='v1', inventory_sha256=S.INVENTORY_SHA256,
                                             reads_literals=False, uses_substrate_evidence=False, trained=False), **self.over)
    def predict(self, req): return self.out(req)
ctx = sub.context(CTX[0]); rej = {}
for name, f in (('inventory', Stub(inventory_sha256='f' * 64)), ('derivation', Stub(derivation='v2')), ('contract', Stub(contract='pem-faculty/0'))):
    try: sub.combine(f, ctx); rej[name] = False
    except FA.IncompatibleFaculty: rej[name] = True
inv = {}
for name, fn in (('length', lambda q: dict(logp=np.zeros(5))), ('non-finite', lambda q: dict(logp=np.full(S.K, np.nan))), ('unnormalised', lambda q: dict(logp=np.zeros(S.K)))):
    try: sub.combine(Stub(out=fn), ctx); inv[name] = False
    except FA.InvalidDistribution: inv[name] = True
seen = {}
def spy(q): seen.update(q); return dict(logp=np.full(S.K, -np.log(S.K)))
sub.combine(Stub(out=spy), ctx); spr_req = FA.request(sub.declaration(), ctx, sub.view()[3], reads_literals=True)
abst = sub.combine(Stub(out=lambda q: dict(abstained='outside scope')), ctx)
norm = {f.declaration()['name']: abs(float(np.log(np.exp(np.asarray(f.predict(FA.request(sub.declaration(), ctx, sub.view()[3], f.declaration()['reads_literals']))['logp'])).sum()))) for f in (ARMA, SPR, CNT)}
done('S3 contract: rejection, validation, abstention, request contents', all(rej.values()) and all(inv.values()) and abst['kind'] == 'abstained' and 'forms' not in seen and 'forms' in spr_req
     and all(k in seen for k in ('contract', 'derivation', 'inventory_sha256', 'symbols', 'cursor', 'evidence_revision')) and max(norm.values()) < 1e-6,
     incompatible_rejected=rej, invalid_rejected=inv, abstention=abst['kind'], word_blind_request_has_no_forms='forms' not in seen, literal_reading_request_has_forms='forms' in spr_req,
     request_fields=sorted(seen), faculty_logsumexp=norm)

# ---------------------------------------------------------------- stage 4: alternative faculties (interoperability, not performance)
demo = {}
for f in (SPR, CNT):
    r = sub.combine(f, ctx); d = f.declaration(); s0 = r['symbols'][0]
    demo[d['name']] = dict(kind=r['kind'], lift=r['provenance']['lift'], top_symbol=s0['symbol'], top_literal=s0['literals'][0]['literal'] if s0['literals'] else None,
                           lifted_equals_faculty=all(abs(s['lifted'] - s['generator']) < 1e-12 for s in r['symbols']), declares=dict(reads_literals=d['reads_literals'], uses_substrate_evidence=d['uses_substrate_evidence']),
                           provenance=sorted(r['provenance']))
done('S4 alternative faculties through the contract', demo['spr_type_s0_n3000']['kind'] == 'prospective' and demo['count-N4']['kind'] == 'prospective'
     and demo['count-N4']['lifted_equals_faculty'] and 'not applied' in demo['count-N4']['lift'] and not demo['spr_type_s0_n3000']['lifted_equals_faculty'],
     **demo, note='demonstrates interoperability only; no predictive-performance claim')

# ---------------------------------------------------------------- stage 3a: exact reconstruction by replaying conserved history
T = WORK + '/taught'; Machine.create_personal(T, GEN2); mt = Machine(GEN2, T, NL, model=model)
mt.ingest('The brennick grew along the edge of the marsh, pale and small.', title='t1')
TE.teach(mt, 'brennick', definition='A brennick is a small pale marsh flower.', symbol='noun.plant/NN')
mt.ingest('In spring the brennick flowered again beside the water.', title='t2')
mt.ingest('The brennick and the reeds swayed in the evening wind.', title='t3')
from replay_reconstruct import replay, derived
rec = {}
for name, src in (('checkpoint 2 (Jabberwocky and Humpty Dumpty)', CKC), ('scratch estate with teaching', T)):
    dst = f'{WORK}/replay-{len(rec)}'; replay(src, dst); a, b = derived(src), derived(dst)
    rec[name] = {k: a[k] == b[k] for k in a} | dict(passages=len(a['threads']), history_rows=len(a['history']), verify=IO.verify(dst)['ok'])
done('S5 exact reconstruction of procedural weights from conserved history', all(all(v for k, v in x.items() if k not in ('passages', 'history_rows')) for x in rec.values())
     and rec['scratch estate with teaching']['history_rows'] > 0, **rec,
     scope='threads (lexemes, occurrence and type symbols, literal alignment), thread history, postings, type tags, lexeme and symbol tables; from literals, the v1 derivation, the event log and instruction records')

# ---------------------------------------------------------------- stage 3b: historical cursors respect teaching history
ps = S.personal_history(T)[0]; teach_e = next(e for e, k in sqlite3.connect(f'file:{T}/literal.sqlite?mode=ro', uri=True).execute('SELECT id, kind FROM event') if k == 'teach')
subT = S.Substrate(GEN2, T, mt); idx_before = S.personal_evidence(T, cursor=teach_e)[0]; idx_now = S.personal_evidence(T)[0]
op_before = AN.acquisition(T, cursor=teach_e)[0]
done('S6 historical cursors use the symbols available at that time', idx_before.symof.get('brennick') == ('unknown', 'NN') and idx_now.symof.get('brennick') == ('noun.plant', 'NN'),
     substrate_at_cursor_before_teaching=idx_before.symof.get('brennick'), substrate_now=idx_now.symof.get('brennick'),
     operational_anticipation_at_same_cursor=op_before.symof.get('brennick'),
     finding='the operational anticipation (estate/anticipate.py, unchanged) reads current threads even at a historical cursor, so after teaching it shows reassigned symbols for earlier passages')

# ---------------------------------------------------------------- stage 3c: bounded caches; exact rebuild after eviction
tiny = S.EvidenceCache(max_personal=1, max_historical=1, max_tokens=600)
subs = [S.Substrate(GEN2, CKC, m, cache=tiny), S.Substrate(GEN2, T, mt, cache=tiny)]; ref = [S.Substrate(GEN2, CKC, m, cache=S.EvidenceCache(99, 99, 10 ** 9)), S.Substrate(GEN2, T, mt, cache=S.EvidenceCache(99, 99, 10 ** 9))]
ok = True; seq = [(0, None), (1, None), (0, e0), (1, teach_e), (0, None), (1, None), (0, e0)]
for i, c in seq:
    a = subs[i].distribution(subs[i].context('The brennick and the'), cursor=c, top_literals=50); b = ref[i].distribution(ref[i].context('The brennick and the'), cursor=c, top_literals=50)
    ok &= json.dumps(a['symbols']) == json.dumps(b['symbols']) and a['provenance']['evidence'] == b['provenance']['evidence']
st = tiny.state()
done('S7 bounded caches: limits enforced, exact rebuild after eviction', ok and st['held']['personal'] <= 1 and st['held']['historical'] <= 1 and st['tokens_held'] <= 600
     and sum(v for k, v in st['counters'].items() if k.startswith('evicted')) > 0, calls=len(seq), results_identical_to_unbounded=ok, cache_state=st)

# ---------------------------------------------------------------- conservation by the new code itself
t0 = {r: tree(r) for r in (CKC, T)}
for i, c in seq: subs[i].distribution(subs[i].context('A rath is a sort of green'), cursor=c); subs[i].combine(CNT, subs[i].context('A rath is a sort of green'), cursor=c)
done('S8 substrate and faculties write nothing', all(tree(r) == t0[r] for r in t0) and sha(OPD) == op0, estates_unchanged=all(tree(r) == t0[r] for r in t0), operational_designation_unchanged=sha(OPD) == op0)
R['all_pass'] = all(v['ok'] for v in R.values() if isinstance(v, dict) and 'ok' in v)
json.dump(R, open(OUTJ, 'w'), indent=1, default=str); print('ALL PASS' if R['all_pass'] else 'FAILURES')
