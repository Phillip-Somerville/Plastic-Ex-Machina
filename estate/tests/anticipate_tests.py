"""Stage 5 anticipation: engineering acceptance gates A1-A7, A9, A10 (A8 and A11 run separately).
Scratch estates and a scratch designation only; synthetic text; no predictive scoring; the operational designation
is never changed. Usage: python3 anticipate_tests.py WORK OUT_JSON"""
import os, sys, json, copy, time, hashlib, glob, collections, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); EST = os.path.join(HERE, '..'); sys.path.insert(0, EST)
WORK, OUTJ = sys.argv[1:3]; os.makedirs(WORK, exist_ok=False)
NL = '/home/claude/stageA/nltk_data'; GEN1 = '/home/claude/estates/education-gen1'; GEN2 = '/home/claude/estates/education-gen2'; OPD = '/home/claude/estates/OPERATIONAL.json'
import nltk; nltk.data.path.insert(0, NL)
import numpy as np
import importlib, generation as GEN, explore as EX, estate_io as IO
AN = importlib.import_module(os.environ.get('PEM_AN_MODULE', 'anticipate'))   # 'anticipate_substrate' for the adoption run
IMPL = 'substrate' if AN.__name__ == 'anticipate_substrate' else None
from ingest import Machine, start_conversation, record_turn, designate as conserve_turn
R = {}
def done(k, ok, **kw): R[k] = dict(ok=bool(ok), **kw); print(k, 'PASS' if ok else 'FAIL', json.dumps(kw, default=str)[:260], flush=True)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def tree(root): return {os.path.relpath(f, root): sha(f) for f in sorted(glob.glob(root + '/**', recursive=True)) if os.path.isfile(f)}
op0 = sha(OPD); model, _ = GEN.load_operational(GEN2)
B = lambda r: json.dumps({k: v for k, v in r.items() if k != 'state'}, sort_keys=True)   # the anticipation itself; 'state' is descriptive

# ---------------------------------------------------------------- A1 code identity with the sealed resolver and lift
sys.path.insert(0, os.path.join(EST, '..', 'experiments', 'live')); import live_common as LC
X_, G = LC.X_, LC.G
src = open(os.path.join(EST, '..', 'experiments', 'extractive', 'extract.py')).read().split('\n'); Lr = lambda a, b: '\n'.join(src[a - 1:b])
core = '\n'.join([Lr(39, 39), Lr(42, 57), Lr(59, 63), Lr(64, 73), Lr(74, 120), Lr(122, 177)])
for a, b in [("VOCAB_TRAIN = json.load(open(os.path.join(G.COPIES, 'maps.json')))['vocab']\n", ""), ("ALPHA = sorted({c for w in VOCAB_TRAIN[11:] for c in w})", "ALPHA = sorted({c for w in _maps()['vocab'][11:] for c in w})"),
             ("lx, st, ps = LEX[i], SYM[i], PAR[i]", "i, lx, st, ps = i                      # (tag, lexeme forms, type symbols, paragraph starts)"), ('np.zeros(G.K)', 'np.zeros(K)'), ('G.SYMS', 'SYMS')]: core = core.replace(a, b)
mine = AN._SRC[AN._SRC.index('# ======== CORE'):AN._SRC.index('# ======== END CORE')]; mine = mine[mine.index('\n') + 1:].rstrip('\n')
text_identical = mine == core.rstrip('\n')
consts = dict(alphabet=AN.ALPHA == X_.ALPHA, symbols=AN.SYMS == list(G.SYMS), LQ=AN.LQ == X_.LQ, NCP=AN.NCP == X_.NCP, D=AN.D_ABS == X_.D_ABS, lam=AN.LAMBDA == X_.LAMBDA)
base, seal = AN.education_base(GEN2)
rel = [(i, X_.LEX[i], X_.SYM[i], X_.PAR[i]) for i in range(len(X_.SPLIT)) if X_.SPLIT[i] == 'test']
tsrc = {X_.SOURCE[i] for i, *_ in rel}; un = [(i, X_.LEX[i], X_.SYM[i], X_.PAR[i]) for i in range(len(X_.SPLIT)) if X_.SPLIT[i] == 'validation' and X_.SOURCE[i] not in tsrc]
z = np.array([LC.canon(s) for p in rel for s in p[2]]); tg = LC.targets_for(len(z)); lp = LC.generator_logp(G.Model(LC.ARMA, kind='spr'), z, tg)
offs = np.cumsum([0] + [len(p[1]) for p in rel]); conds = {k: np.zeros(len(tg)) for k in ('C1', 'C2', 'C2s', 'C3')}; symc3 = np.zeros(len(tg))
ra = AN.Index(); ua = AN.Index(); up = 0; cur = None; Vt = AN.View(base)
for r, (j, s0, t) in enumerate(tg):
    k = int(np.searchsorted(offs, j, 'right') - 1); o = j - offs[k]; tag, lx, st, ps = rel[k]
    if k != cur:
        while len(ra.passages) < k: ra.add_passage(rel[len(ra.passages)])
        while up < len(un) and ua.tokens + len(un[up][1]) <= ra.tokens: ua.add_passage(un[up]); up += 1
        Vr = AN.View(base, ra); Vu = AN.View(base, ua); cur = k
    w = lx[o]; keys = AN.contexts(lx, st, ps, o); lpz = lp[r].astype(np.float64)
    conds['C1'][r] = AN.total_bits(Vt, keys, w, lpz); conds['C2'][r] = AN.total_bits(Vr, keys, w, lpz); conds['C2s'][r] = AN.total_bits(Vu, keys, w, lpz)
    pe = AN.sym_lift(Vr, keys); lmix = (1 - AN.LAMBDA) * lpz + AN.LAMBDA * np.log(pe); lmix -= np.log(np.exp(lmix - lmix.max()).sum()) + lmix.max()
    conds['C3'][r] = AN.total_bits(Vr, keys, w, lmix); symc3[r] = -lmix[AN.SYM_IX[tuple(st[o])]] / AN.LN2
s = np.load('/home/claude/armA/results/bits_armA_s0.npz'); dd = {k: float(np.abs(conds[k] - s[k]).max()) for k in conds}; dd['sym_C3'] = float(np.abs(symc3 - s['sym_C3']).max())
done('A1 code identity with the sealed resolver and lift', text_identical and all(consts.values()) and all(v == 0 for v in dd.values()) and len(base.passages) == 956,
     core_text_identical_after_listed_substitutions=text_identical, constants=consts, max_abs_difference_vs_sealed=dd, training_passages=len(base.passages), core_sha256=AN.CORE_SHA256)

# ---------------------------------------------------------------- scratch estates and synthetic experience
P = [
 "Quillmarsh lay beyond the dunes, and the brennick grew along its edges where the water ran shallow and clear over tavrolin\n\nZorvanth\n\nThe keeper walked the brennick path at dusk and watched the herons settle over mellowfane",
 "In the morning the keeper rowed across to the island and found the brennick in flower along the northern shore.",
 "The keeper's daughter counted the herons from the jetty, and the old boat rocked against its rope in the wind.",
 "By evening the tide had turned, and the keeper lit the lamp in the window above the quiet harbour.",
]
S = f'{WORK}/S'; Machine.create_personal(S, GEN2); m = Machine(GEN2, S, NL, model=model)
r1 = m.ingest(P[0], title='p1')
# ---------------------------------------------------------------- A2 boundary-complete availability through the explorer
ex = EX.Explorer(GEN2, S); th = AN.personal_passages(S)[0][-1][2]; cnt = collections.Counter(w for w in th if w.isalpha())
cases = {'quillmarsh': 'paragraph-initial (passage-initial)', 'brennick': 'mid-paragraph', 'tavrolin': 'paragraph-final', 'zorvanth': 'single-token paragraph', 'mellowfane': 'passage-final'}
rows = []
for w in sorted(cnt):
    n_q = len(ex.explore('?' + w, estates=('personal',), variable_depth=False, top=10 ** 9, certify=False).levels[0]['windows'])
    n_old = len(ex.explore(w + ' ?', estates=('personal',), variable_depth=False, top=10 ** 9, certify=False).levels[0]['windows'])
    rows.append(dict(form=w, occurrences=cnt[w], constrained_slot=n_q, previous_probe=n_old, case=cases.get(w)))
done('A2 boundary-complete availability (?w) through the explorer', all(r['occurrences'] == r['constrained_slot'] for r in rows) and all(w in cnt for w in cases),
     literals=len(rows), cases=[r for r in rows if r['case']], previous_probe_misses=sum(r['occurrences'] != r['previous_probe'] for r in rows))

# ---------------------------------------------------------------- A3 immediate evidential update to extraction
ctxs = ['The keeper walked the', 'Along the northern', 'The herons settle over']
a0 = AN.anticipate(m, ctxs[0], require_active=False); ident = a0['provenance']['evidence']['estate_identity']
before = copy.deepcopy(dict(c=AN._ACQ[ident]['index'].c, symof=AN._ACQ[ident]['index'].symof, tokens=AN._ACQ[ident]['index'].tokens))
def probe_keys(text):
    paras = m.tokens(text); flat, _, st, _ = m.classify(paras); flat, st = flat[:-1], st[:-1]; lx = [w if w == AN.BOUND else m.clf.fold(w) for w in flat]
    ps = AN.par_starts(lx + [None]); return AN.contexts(lx + [None], [tuple(z) for z in st] + [None], ps, len(lx))
PK = {c: probe_keys(c) for c in ctxs}
pe0 = {c: AN.sym_lift(AN.View(base, AN._ACQ[ident]['index']), PK[c]) for c in ctxs}
r2 = m.ingest(P[1], title='p2'); idx2, ev2, cache2 = AN.acquisition(S)
p2 = AN.personal_passages(S)[0][-1]; solo = AN.Index(); solo.add_passage((p2[1], p2[2], p2[3], AN.par_starts(p2[2])))
delta = {k: (collections.Counter(idx2.c.get(k, {})) - collections.Counter(before['c'].get(k, {}))) for k in set(idx2.c) | set(before['c'])}
delta = {k: v for k, v in delta.items() if v}; lost = any(collections.Counter(before['c'].get(k, {})) - collections.Counter(idx2.c.get(k, {})) for k in before['c'])
exact = delta == {k: collections.Counter(v) for k, v in solo.c.items()} and not lost
fresh = AN.Index()
for e, pid, lx, st in AN.personal_passages(S)[0]: fresh.add_passage((pid, lx, st, AN.par_starts(lx)))
done('A3 immediate evidential update to extraction', exact and cache2['index'] == 'incremental' and idx2.c == fresh.c and idx2.symof == fresh.symof and idx2.tokens == before['tokens'] + len(p2[2]),
     delta_equals_passage_contributions=exact, earlier_counts_unchanged=not lost, incremental_equals_rebuild=idx2.c == fresh.c, index=cache2['index'])
# ---------------------------------------------------------------- A4 immediate update to the symbolic lift
pe1 = {c: AN.sym_lift(AN.View(base, idx2), PK[c]) for c in ctxs}; pef = {c: AN.sym_lift(AN.View(base, fresh), PK[c]) for c in ctxs}
old = AN.Index(); [old.add_passage((pid, lx, st, AN.par_starts(lx))) for e, pid, lx, st in AN.personal_passages(S)[0][:1]]
peo = {c: AN.sym_lift(AN.View(base, old), PK[c]) for c in ctxs}
done('A4 immediate update to the symbolic lift', all(np.array_equal(pe1[c], pef[c]) and np.array_equal(pe0[c], peo[c]) for c in ctxs),
     equals_rebuild_after=all(np.array_equal(pe1[c], pef[c]) for c in ctxs), equals_rebuild_before=all(np.array_equal(pe0[c], peo[c]) for c in ctxs),
     contexts_changed_by_ingest=sum(not np.array_equal(pe0[c], pe1[c]) for c in ctxs))
# ---------------------------------------------------------------- A5 historical cursor integrity
e2 = AN.personal_passages(S)[0][-1][0]; h1 = AN.anticipate(m, ctxs[1], cursor=e2, require_active=False)
m.ingest(P[2], title='p3'); m.ingest(P[3], title='p4'); h2 = AN.anticipate(m, ctxs[1], cursor=e2, require_active=False)
adm = [pid for e, pid, *_ in AN.personal_passages(S)[0] if e < e2]
done('A5 historical cursor integrity', B(h1) == B(h2) and h1['provenance']['evidence']['passages'] == len(adm) == 1,
     identical_after_later_ingests=B(h1) == B(h2), admitted=len(adm), cursor=e2, anticipation_id=h1['provenance']['anticipation_id'][:16])
# ---------------------------------------------------------------- A6 cache invalidation and identity
S2 = f'{WORK}/S2'; Machine.create_personal(S2, GEN2); m2 = Machine(GEN2, S2, NL, model=model); m2.ingest("The orchard wall leaned towards the lane, and the plums ripened early that year.", title='q1')
x1 = AN.anticipate(m, ctxs[0], require_active=False); y1 = AN.anticipate(m2, ctxs[0], require_active=False); x2 = AN.anticipate(m, ctxs[0], require_active=False)
cross = x1['provenance']['evidence']['estate_identity'] != y1['provenance']['evidence']['estate_identity'] and json.dumps(x1['symbols']) == json.dumps(x2['symbols']) and json.dumps(x1['symbols']) != json.dumps(y1['symbols'])
bundle = f'{WORK}/S2.pex'; IO.export(S2, bundle); m2.ingest("Later the gardener mended the gate and swept the leaves from the path.", title='q2'); y2 = AN.anticipate(m2, ctxs[0], require_active=False)
os.rename(S2, f'{WORK}/S2-moved-aside'); IO.restore(bundle, S2); m2r = Machine(GEN2, S2, NL, model=model); y3 = AN.anticipate(m2r, ctxs[0], require_active=False)
restored_ok = y3['provenance']['evidence']['passages'] == 1 and y3['state']['index'] == 'rebuilt' and json.dumps(y3['symbols']) == json.dumps(y1['symbols'])
seal_key = AN.education_base(GEN1)[1] != AN.education_base(GEN2)[1]
done('A6 cache invalidation and estate identity', cross and restored_ok and seal_key,
     no_cross_estate_contamination=cross, restored_older_revision_at_same_path_rebuilt=restored_ok, restored_passages=y3['provenance']['evidence']['passages'],
     seal_keyed_base=seal_key, revision_after_new_ingest_differs=y1['provenance']['evidence']['evidence_revision'] != y2['provenance']['evidence']['evidence_revision'])
AN.education_base(GEN2)
# ---------------------------------------------------------------- A7 exact conservation by the faculty itself
t0 = {r: tree(r) for r in (S, S2)}; g0 = (sha(f'{GEN1}/FROZEN.json'), sha(f'{GEN2}/FROZEN.json'))
for c in ctxs: AN.anticipate(m, c, require_active=False); AN.anticipate(m2r, c, require_active=False); AN.anticipate(m, c, cursor=e2, require_active=False)
done('A7 anticipation writes nothing', all(tree(r) == t0[r] for r in (S, S2)) and g0 == (sha(f'{GEN1}/FROZEN.json'), sha(f'{GEN2}/FROZEN.json')) and sha(OPD) == op0,
     estates_unchanged=all(tree(r) == t0[r] for r in (S, S2)), seals_unchanged=True, designation_unchanged=sha(OPD) == op0)
# ---------------------------------------------------------------- A9 provenance; machine-derived output is never evidence
n_ev = lambda root: len(AN.personal_passages(root)[0])
cid = start_conversation(m); before_p = n_ev(S); tid = record_turn(m, cid, 'machine', 'generated', 'The keeper rowed home across the dark water.'); conserved = conserve_turn(m, tid, 'conserve')
an = AN.anticipate(m, ctxs[0], top_literals=300, require_active=False); pv = an['provenance']   # wide, so smoothed candidates are included
need = ('label', 'generation', 'generation_seal_sha256', 'generator', 'generator_sha256', 'configuration_sha256', 'context_tokens', 'evidence', 'anticipation_id')
lits = [l for s_ in an['symbols'] for l in s_['literals']]
attrib = all((l['attested'] and l['support'].startswith('attested')) or (not l['attested'] and l['support'].startswith('no conserved')) for l in lits)
true_counts = all(a['education_training'] == base.c.get(tuple([a['level']] + a['context']), {}).get(l['literal'], 0) for l in lits for a in l['attested'])
done('A9 provenance; machine output excluded; support never invented', all(k in pv for k in need) and n_ev(S) == before_p and pv['evidence']['machine_derived_excluded'] == 1 and attrib and true_counts
     and 'equivalence to admission not established' in pv['label'] and sum(not l['attested'] for l in lits) > 0,
     machine_turn_conserved_as_passage=bool(conserved), fields=all(k in pv for k in need), machine_turn_excluded=pv['evidence']['machine_derived_excluded'], literals_checked=len(lits), smoothed_marked=sum(not l['attested'] for l in lits), attested_counts_true=true_counts)
# ---------------------------------------------------------------- A10 activation and rollback drill (scratch designation only)
D = f'{WORK}/DESIGNATION.json'; steps = []
def st(name, res): steps.append((name, res['kind'], res.get('provenance', {}).get('anticipation_id', '')[:12]))
GEN.designate(GEN2, 'drill: gen2, stage 5 off', path=D, anticipation=IMPL, reciprocal='off'); st('off', AN.anticipate(m, ctxs[2], designation=D))
GEN.designate(GEN2, 'drill: stage 5 on', path=D, anticipation=IMPL, reciprocal='on'); on1 = AN.anticipate(m, ctxs[2], designation=D, cursor=e2); st('on', on1)
m.ingest("At first light the herons rose over the marsh and flew towards the river.", title='p5'); st('on after ingest', AN.anticipate(m, ctxs[2], designation=D))
GEN.designate(GEN2, 'drill: stage 5 off', path=D, anticipation=IMPL, reciprocal='off'); st('off again', AN.anticipate(m, ctxs[2], designation=D))
GEN.designate(GEN2, 'drill: stage 5 on again', path=D, anticipation=IMPL, reciprocal='on'); on2 = AN.anticipate(m, ctxs[2], designation=D, cursor=e2); st('on again', on2)
GEN.designate(GEN1, 'drill: rollback to gen1 (SPR)', path=D, anticipation=IMPL, reciprocal='on'); rb = AN.active(D)[0]; st('gen1 rollback', AN.anticipate(m, ctxs[2], designation=D))
entries = json.load(open(D))['designations']
env = dict(os.environ, PEM_DESIGNATION=D, PEM_EDUCATION=GEN2, PEM_PERSONAL=S, PEM_NLTK=NL, PEM_MODEL='operational')
GEN.designate(GEN2, 'drill: surfaces on', path=D, anticipation=IMPL, reciprocal='on')
cli_on = subprocess.run([sys.executable, os.path.join(EST, 'pem.py'), 'anticipate', ctxs[0]], env=env, capture_output=True, text=True, timeout=900)
cli_off = subprocess.run([sys.executable, os.path.join(EST, 'pem.py'), 'anticipate', ctxs[0]], env=dict(env, PEM_DESIGNATION=OPD), capture_output=True, text=True, timeout=900)
kind = lambda p: (json.loads(p.stdout[p.stdout.index('{'):]).get('kind') if '{' in p.stdout else p.stderr[-200:])
done('A10 activation, rollback and surfaces (scratch designation)',
     [k for _, k, _ in steps] == ['abstained', 'prospective', 'prospective', 'abstained', 'prospective', 'abstained'] and B(on1) == B(on2) and not rb
     and kind(cli_on) == 'prospective' and kind(cli_off) == ('prospective' if AN.active(OPD)[0] else 'abstained') and sha(OPD) == op0 and len(entries) == 5 and json.load(open(D))['designations'][:5] == entries and len(json.load(open(D))['designations']) == 6,
     steps=steps, same_cursor_output_identical_after_off_on=B(on1) == B(on2), gen1_rollback_disables=not rb,
     cli=dict(scratch_on=kind(cli_on), operational=kind(cli_off), operational_designation_active=AN.active(OPD)[0]), operational_designation_unchanged=sha(OPD) == op0, append_only_entries=dict(before_surfaces=len(entries), after=len(json.load(open(D))['designations']), earlier_unchanged=json.load(open(D))['designations'][:5] == entries))
R['all_pass'] = all(v['ok'] for v in R.values() if isinstance(v, dict) and 'ok' in v)
json.dump(R, open(OUTJ, 'w'), indent=1, default=str); print('ALL PASS' if R['all_pass'] else 'FAILURES')
