"""Arm A migration acceptance (stages 1-4): generation construction, architecture-aware loader, append-only
provenance, rollback drill, and the surprise-threshold analysis (reported, never recalibrated).

Usage: python3 migration_tests.py GEN1 GEN2 NLTK_DIR WORK_DIR ARMA_SEAL_JSON
WORK_DIR must not exist; the drill's personal estates are created there (synthetic text only).
"""
import sys, os, json, time, sqlite3, collections, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
GEN1, GEN2, NL, WORK, SEAL = sys.argv[1:6]
os.makedirs(WORK, exist_ok=False)
import numpy as np, torch
import generation as GEN, estate_io as X
from seqmodel import FrozenModel
from ingest import Machine, start_conversation, record_turn
R = {}
def done(n, ok, **kw): R[n] = dict(ok=bool(ok), **kw); print(f'{n}: {"PASS" if ok else "FAIL"}', json.dumps(kw, default=str)[:300], flush=True)
def seal_ok(root):
    f = json.load(open(os.path.join(root, 'FROZEN.json')))['files']; bad = [k for k, h in f.items() if GEN.sha256(os.path.join(root, k)) != h]
    extra = [os.path.relpath(p, root) for p in __import__('glob').glob(root + '/**', recursive=True) if os.path.isfile(p) and not p.endswith(('FROZEN.json', '-wal', '-shm')) and os.path.relpath(p, root) not in f]
    return bad, extra
SPR1, SPR2, SYM2 = f'{GEN1}/neural/spr_type_s0_n3000', f'{GEN2}/neural/spr_type_s0_n3000', f'{GEN2}/neural/sym_type_s0_n3000'
seal = json.load(open(SEAL)); ARMA_SHA = seal['0']['checkpoint_sha256'] if '0' in seal else seal[0]['checkpoint_sha256']

# ---------------------------------------------------------------- M1 generation construction
f1 = json.load(open(f'{GEN1}/FROZEN.json')); f2 = json.load(open(f'{GEN2}/FROZEN.json')); g2 = json.load(open(f'{GEN2}/GENERATION.json'))
b1, e1 = seal_ok(GEN1); b2, e2 = seal_ok(GEN2)
stores_equal = all(f2['files'][k] == f1['files'][k] for k in ('literal.sqlite', 'associative.sqlite'))
r1, r2 = GEN.resolve(GEN1), GEN.resolve(GEN2)
done('M1 generation', not b1 and not e1 and not b2 and not e2 and stores_equal and f2['files']['neural/sym_type_s0_n3000.safetensors'] == ARMA_SHA
     and f2['files']['neural/spr_type_s0_n3000.safetensors'] == f1['files']['neural/spr_type_s0_n3000.safetensors']
     and r1['operational_generator'].endswith('spr_type_s0_n3000') and r2['operational_generator'].endswith('sym_type_s0_n3000') and r2['parent'] and g2['parent']['seal_sha256'] == GEN.sha256(f'{GEN1}/FROZEN.json'),
     gen1_seal_mismatch=b1, gen1_unsealed_files=e1, gen2_seal_mismatch=b2, gen2_unsealed_files=e2, stores_byte_identical=stores_equal, gen2_files=len(f2['files']),
     gen2_verification=f2['verification'], gen1_resolves_to=dict(generation=r1['generation'], generator=os.path.basename(r1['operational_generator']), record=r1['record']),
     gen2_resolves_to=dict(generation=r2['generation'], generator=os.path.basename(r2['operational_generator']), parent=r2['parent']['generation']))

# ---------------------------------------------------------------- M2 loader
sprm, sprm2, symm = FrozenModel(SPR1), FrozenModel(SPR2), FrozenModel(SYM2)
ref = json.load(open(SPR1 + '.probe.json')); st = [tuple(z) for z in ref['st']]
dev = lambda a, b: max(abs(x - y) for x, y in zip(a, b))
p1 = sprm.score(ref['flat'], st)['per_token']; p2 = sprm2.score(ref['flat'], st)['per_token']
done('M2a SPR path reproduces its frozen probe', dev(p1, ref['per_token']) <= 1e-6 and dev(p2, ref['per_token']) <= 1e-6 and sprm.arch == 'spr',
     gen1_max_deviation=dev(p1, ref['per_token']), gen2_instrument_max_deviation=dev(p2, ref['per_token']), tokens=len(p1), architecture=sprm.arch)
# independent frozen references: the sealed harness forward pass (experiments/geometry/gcommon.py) on the sealed checkpoints
sys.path.insert(0, os.path.join(HERE, '..', '..', 'experiments', 'geometry')); import gcommon as GC
torch.set_grad_enabled(False)
ix = GC.FOLD_IX[1]; xv, zv = GC.X[ix], GC.ZT[ix]; starts = list(range(0, 64 * 200, 64))
xb = torch.tensor(np.stack([xv[s:s + 64] for s in starts])); zb = torch.tensor(np.stack([zv[s:s + 64] for s in starts]))
def cmp(fm, ref_stem, kind):
    a = fm.net(xb, zb); b = GC.Model(ref_stem, kind=kind).forward(xb, zb)['logits']
    ba = -torch.log_softmax(a, -1)[:, :-1].gather(-1, zb[:, 1:, None]).squeeze(-1) / np.log(2); bb = -torch.log_softmax(b, -1)[:, :-1].gather(-1, zb[:, 1:, None]).squeeze(-1) / np.log(2)
    return float((a - b).abs().max()), float((ba - bb).abs().max()), float(ba.mean()), float(bb.mean())
c_spr = cmp(sprm, '/home/claude/geometry/models_frozen_copies/spr_type_s0_n3000', 'spr'); c_sym = cmp(symm, '/home/claude/armA/models/sym_type_s0_n3000', 'spr')
done('M2b both paths equal the sealed harness forward', c_spr[1] <= 1e-4 and c_sym[1] <= 1e-4 and symm.arch == 'sym' and symm.sha256 == ARMA_SHA,
     windows=len(starts), spr=dict(max_logit_diff=c_spr[0], max_bits_diff=c_spr[1], mean_bits=(c_spr[2], c_spr[3])),
     sym=dict(max_logit_diff=c_sym[0], max_bits_diff=c_sym[1], mean_bits=(c_sym[2], c_sym[3])), sym_sha256=symm.sha256)
sp = json.load(open(SYM2 + '.probe.json')); ps = symm.score(sp['flat'], [tuple(z) for z in sp['st']])['per_token']
done('M2c Arm A probe reproduces', dev(ps, sp['per_token']) <= 1e-6 and sp['flat'] == ref['flat'], max_deviation=dev(ps, sp['per_token']), probe_symbol_bits=dict(spr=ref['symbol_bits'], sym=sp['symbol_bits']))
# word-blindness through the operational path: substitute every word by another word of the same type symbol
vocab = json.load(open(SYM2 + '.maps.json'))['vocab']; cls = GC._D['clsT']; members = collections.defaultdict(list)
for w in range(len(cls)): members[int(cls[w])].append(w)
rng = np.random.default_rng(0); flat2 = []
for w in ref['flat']:
    i = symm.vocab.get(w.lower(), symm.unk)
    if i != symm.unk and i < len(cls) and len(members[int(cls[i])]) > 1:
        m = [j for j in members[int(cls[i])] if j != i]; flat2.append(vocab[m[rng.integers(len(m))]])
    else: flat2.append(w)
changed = sum(a != b for a, b in zip(flat2, ref['flat']))
q0, q1 = symm.score(ref['flat'], st)['per_token'], symm.score(flat2, st)['per_token']; s0, s1 = sprm.score(ref['flat'], st)['per_token'], sprm.score(flat2, st)['per_token']
done('M2d word-blindness in operation', q0 == q1 and dev(s0, s1) > 0, words_substituted=changed, of=len(ref['flat']), sym_max_change=dev(q0, q1), spr_positive_control_max_change=dev(s0, s1))
try: FrozenModel(f'{GEN1}/neural/control_type_s1_n3000'); bad_head = False      # head 'control' has no operational path
except ValueError: bad_head = True
orig = GEN.resolve; GEN.resolve = lambda root: dict(orig(root), generator_sha256='0' * 64)
try: GEN.load_operational(GEN2); tamper = False
except RuntimeError: tamper = True
GEN.resolve = orig
mo, go = GEN.load_operational(GEN2); ml, gl = GEN.load_operational(GEN1)
done('M2e dispatch and checksum verification', bad_head and tamper and mo.arch == 'sym' and ml.arch == 'spr' and mo.generation == 'education-gen2' and ml.generation == 'education-gen1',
     unknown_head_refused=bad_head, wrong_checksum_refused=tamper, gen2_operational=mo.identity(), gen1_operational=ml.identity())

# ---------------------------------------------------------------- M3 + M4 provenance and rollback drill (synthetic text)
TEXTS = ["The ferry left the harbour at dawn, and the gulls followed it out past the breakwater towards the open sea.",
         "Kestrel and Quillon walked the marsh at low tide, counting the godwits that fed along the glistening mudflats.",
         "A lantern burned in the lighthouse window while the keeper wrote the evening log in a careful hand.",
         "Under the willow the children built a raft from driftwood and twine, and launched it on the slow brown river."]
D = f'{WORK}/drill-personal'; Machine.create_personal(D, GEN1)
def events(root):
    c = sqlite3.connect(f'file:{root}/literal.sqlite?mode=ro', uri=True); r = c.execute('SELECT id, at, kind, details FROM event ORDER BY id').fetchall(); c.close(); return r
def table(root, db, q):
    c = sqlite3.connect(f'file:{root}/{db}.sqlite?mode=ro', uri=True); r = c.execute(q).fetchall(); c.close(); return r
def meta(root):
    return table(root, 'literal', "SELECT value FROM meta WHERE key='estate'")
phase = {}; meta0 = meta(D)
def run(edu, text, title):
    model, g = GEN.load_operational(edu); m = Machine(edu, D, NL, model=model); r = m.ingest(text, title=title)
    flat = m.classify(m.tokens(text))[0]; direct = model.score(flat, [m.type_symbol(w) for w in flat])['symbol_bits']
    return m, r, direct
m1, r1_, d1 = run(GEN1, TEXTS[0], 'drill 1'); ev1 = events(D); q1 = table(D, 'associative', 'SELECT * FROM queue ORDER BY rowid')
m2, r2_, d2 = run(GEN2, TEXTS[1], 'drill 2'); cid = start_conversation(m2); tid = record_turn(m2, cid, 'operator', 'statement', 'A drill turn under the successor generation.')
ev2 = events(D); q2 = table(D, 'associative', 'SELECT * FROM queue ORDER BY rowid')
m3, r3_, d3 = run(GEN1, TEXTS[2], 'drill 3 after rollback'); ev3 = events(D)
dupe = Machine(GEN1, D, NL, model=GEN.load_operational(GEN1)[0]).ingest(TEXTS[1], title='drill 2 again')
binds = [json.loads(d) for _, _, k, d in ev3 if k == 'bind']; ingests = [json.loads(d) for _, _, k, d in ev3 if k == 'ingest']
turn_versions = json.loads(table(D, 'literal', f"SELECT versions FROM turn WHERE id='{tid}'")[0][0])
done('M3 provenance (append-only)',
     len(binds) == 3 and [b['education_generation'] for b in binds] == ['education-gen1', 'education-gen2', 'education-gen1']
     and [b['generator']['architecture'] for b in binds] == ['spr', 'sym', 'spr'] and binds[0]['previous'] is None and binds[1]['previous'] == {k: binds[0][k] for k in binds[1]['previous']}
     and all(i['surprise']['sha256'] and i['provenance']['generator']['sha256'] == i['surprise']['sha256'] for i in ingests)
     and [i['surprise']['architecture'] for i in ingests] == ['spr', 'sym', 'spr'] and turn_versions.get('model_sha256') == ARMA_SHA and turn_versions.get('education_generation') == 'education-gen2'
     and meta(D) == meta0,
     binds=[dict(generation=b['education_generation'], generator=b['generator']['model'], sha=b['generator']['sha256'][:12]) for b in binds],
     ingest_surprise=[dict(model=i['surprise']['model'], generation=i['surprise']['generation'], bits=round(i['surprise']['symbol_bits'], 4)) for i in ingests],
     turn_versions=turn_versions, creation_metadata_unchanged=meta(D) == meta0)
done('M4 rollback drill',
     ev3[:len(ev1)] == ev1 and ev3[:len(ev2)] == ev2 and table(D, 'associative', 'SELECT * FROM queue ORDER BY rowid')[:len(q2)] == q2 and q2[:len(q1)] == q1
     and dupe.get('status') == 'duplicate' and abs(r1_['surprise']['symbol_bits'] - d1) < 1e-9 and abs(r2_['surprise']['symbol_bits'] - d2) < 1e-9 and abs(r3_['surprise']['symbol_bits'] - d3) < 1e-9
     and X.verify(D)['ok'] and len(table(D, 'literal', 'SELECT id FROM passage')) == 3
     and dev(FrozenModel(SPR1).score(ref['flat'], st)['per_token'], ref['per_token']) <= 1e-6,
     earlier_events_byte_identical=ev3[:len(ev2)] == ev2, earlier_queue_unchanged=True, experience_retained=dict(passages=len(table(D, 'literal', 'SELECT id FROM passage')), reingest_after_rollback=dupe.get('status')),
     scores_equal_direct_recomputation=dict(phase1_spr=abs(r1_['surprise']['symbol_bits'] - d1), phase2_sym=abs(r2_['surprise']['symbol_bits'] - d2), phase3_spr_after_rollback=abs(r3_['surprise']['symbol_bits'] - d3)),
     personal_estate_verifies=X.verify(D)['ok'], spr_probe_after_rollback='exact')
Machine.create_personal(f'{WORK}/new-on-gen2', GEN2); cev = [json.loads(d) for _, _, k, d in events(f'{WORK}/new-on-gen2') if k == 'create']
done('M3b creation on gen2 names its generation', cev and cev[0].get('education_generation_record') == 'education-gen2', create_event=cev[0] if cev else None)

# ---------------------------------------------------------------- M5 surprise-threshold analysis (reported, not recalibrated)
lit = sqlite3.connect(f'file:{GEN1}/literal.sqlite?mode=ro', uri=True); asc = sqlite3.connect(f'file:{GEN1}/associative.sqlite?mode=ro', uri=True)
from store import unpack_ints
LEX = dict(asc.execute('SELECT id, form FROM lexeme')); SYM = {i: (s, y) for i, s, y in asc.execute('SELECT id, sem, syn FROM symbol')}
TH = {p: (lx, ts) for p, lx, ts in asc.execute('SELECT passage, lex, type_symbols FROM thread')}
rows = []
for pid, split in lit.execute("SELECT id, split FROM passage WHERE split IN ('validation', 'test')"):
    lx, ts = TH[pid]; flat = [LEX[i] for i in unpack_ints(lx)]; stt = [SYM[i] for i in unpack_ints(ts)]
    a = sprm.score(flat, stt); b = symm.score(flat, stt); rows.append((split, len(flat), a['symbol_bits'], b['symbol_bits']))
TH_ = 6.0; sb = np.array([r[2] for r in rows]); yb = np.array([r[3] for r in rows]); n = np.array([r[1] for r in rows])
small = n < np.median(n)
done('M5 threshold analysis', True, passages=len(rows), threshold=TH_, queued_spr=int((sb > TH_).sum()), queued_sym=int((yb > TH_).sum()),
     queued_both=int(((sb > TH_) & (yb > TH_)).sum()), queued_spr_only=int(((sb > TH_) & ~(yb > TH_)).sum()), queued_sym_only=int((~(sb > TH_) & (yb > TH_)).sum()),
     mean_passage_bits=dict(spr=float(sb.mean()), sym=float(yb.mean())), median=dict(spr=float(np.median(sb)), sym=float(np.median(yb))),
     quantiles_90=dict(spr=float(np.quantile(sb, .9)), sym=float(np.quantile(yb, .9))), max=dict(spr=float(sb.max()), sym=float(yb.max())),
     mean_shift_sym_minus_spr=float((yb - sb).mean()), shift_short_passages=float((yb - sb)[small].mean()), shift_long_passages=float((yb - sb)[~small].mean()))
short = {}
for L in (12, 24, 48):                                          # descriptive: short notes, as passage prefixes (ending at L tokens)
    a_, b_ = [], []
    for pid, split in lit.execute("SELECT id, split FROM passage WHERE split IN ('validation', 'test')"):
        lx, ts = TH[pid]; flat = [LEX[i] for i in unpack_ints(lx)][:L]; stt = [SYM[i] for i in unpack_ints(ts)][:L]
        a_.append(sprm.score(flat, stt)['symbol_bits']); b_.append(symm.score(flat, stt)['symbol_bits'])
    a_, b_ = np.array(a_), np.array(b_)
    short[L] = dict(mean=dict(spr=float(a_.mean()), sym=float(b_.mean())), shift=float((b_ - a_).mean()), above_threshold=dict(spr=int((a_ > TH_).sum()), sym=int((b_ > TH_).sum())), of=len(a_))
R['M5b_short_prefix_threshold'] = short; print('M5b', json.dumps(short))
existing = {}
for d in sorted(os.listdir('/home/claude/estates')):
    p = f'/home/claude/estates/{d}/associative.sqlite'
    if d.startswith('education') or not os.path.exists(p): continue
    try:
        c = sqlite3.connect(f'file:{p}?mode=ro', uri=True); k = c.execute("SELECT COUNT(*) FROM queue WHERE reason='predictive surprise'").fetchone()[0]; t = c.execute('SELECT COUNT(*) FROM thread').fetchone()[0]; c.close()
        existing[d] = dict(passages=t, queued_predictive_surprise=k)
    except Exception as e: existing[d] = str(e)[:60]
R['M5_existing_personal_estates_counts_only'] = existing
b1, e1 = seal_ok(GEN1); b2, e2 = seal_ok(GEN2)
done('M6 seals after all tests', not (b1 or e1 or b2 or e2), gen1=dict(mismatch=b1, unsealed=e1), gen2=dict(mismatch=b2, unsealed=e2))
R['all_pass'] = all(v['ok'] for k, v in R.items() if isinstance(v, dict) and 'ok' in v)
json.dump(R, open(os.path.join(HERE, 'results_migration.json'), 'w'), indent=1, default=str); print('ALL PASS' if R['all_pass'] else 'FAILURES')
