"""Release verification: run from an installed release, with nothing but the release itself.

    python3 plastic-ex-machina/scripts/verify_release.py [--no-ui]

Each run writes into its own new folder, verify-work/<UTC date and time>/, so earlier verification records are
never overwritten; run it as often as you like.

Checks, against the expected values in RELEASE.json (written when the release was built):
  V1 environment   the estates directory resolves to this release; no outside estate path is used
  V2 seals         both education generations match their FROZEN.json; the designation record and the two
                   experiential checkpoints match their recorded checksums
  V3 conservation  every iterator certificate round-trips and every posting equals a recount, in both generations;
                   both checkpoints restore and verify; nothing sealed changes during the run
  V4 eligibility   a conserved machine turn and an undeclared passage stay conserved and interrogable but change no
                   experiential count, lookup, recall or anticipation, against a control estate
  V5 operation     the server runs on the operational designation (education-gen2, Arm A, substrate anticipation on):
                   status, anticipation, recall, ask, teach, ingestion, conservation of a turn, export; the command line
  V6 interface     the 25 interface checks (needs Playwright with Chrome; skipped with --no-ui)
Results: verify-work/<run>/results.json (the folder is printed first). Exit 0 if all pass.
"""
import os, sys, json, hashlib, subprocess, time, signal, socket, urllib.request, collections, platform
CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); REL = os.path.dirname(CODE)
EST = os.path.join(REL, 'ESTATES'); NL = os.path.join(REL, 'NLTK_DATA')
WORK = os.path.join(REL, 'verify-work', time.strftime('%Y%m%d-%H%M%S', time.gmtime()))
while os.path.exists(WORK): WORK += '-1'              # never reuse an earlier run's folder
os.environ['PEM_ESTATES'] = EST; os.environ.pop('PEM_DESIGNATION', None); os.environ.pop('PEM_ANTICIPATE_MAPS', None)
sys.path.insert(0, os.path.join(CODE, 'estate'))
os.makedirs(WORK, exist_ok=False); print('verification record:', WORK, flush=True)
EXP = json.load(open(os.path.join(REL, 'RELEASE.json')))
R = collections.OrderedDict()
def done(k, ok, **kw): R[k] = dict(ok=bool(ok), **kw); print(('PASS ' if ok else 'FAIL ') + k, json.dumps(kw, default=str)[:240], flush=True)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def sealed_files():
    out = {}
    for g in ('education-gen1', 'education-gen2'):
        root = os.path.join(EST, g)
        for dp, _, fs in os.walk(root):
            for f in fs:
                if not f.endswith(('-wal', '-shm')): out[os.path.relpath(os.path.join(dp, f), EST)] = sha(os.path.join(dp, f))
    return out
T0 = time.time(); before = sealed_files()
import nltk; nltk.data.path.insert(0, NL)
import paths, generation as GEN, estate_io as IO, store, eligibility as EL, substrate as S, anticipate_substrate as AS
from ingest import Machine, start_conversation, record_turn, designate
from query import Query
# ---------------------------------------------------------------- V1
done('V1 environment', paths.estates() == EST and paths.designation() == os.path.join(EST, 'OPERATIONAL.json') and paths.anticipate_maps().startswith(EST)
     and os.path.realpath(GEN.designated()[0]).startswith(os.path.realpath(EST)),
     estates=paths.estates(), python=platform.python_version(), system=platform.platform(), release=EXP['release'], code_commit=EXP['code_commit'])
# ---------------------------------------------------------------- V2
seals = {}
for g in ('education-gen1', 'education-gen2'):
    root = os.path.join(EST, g); f = json.load(open(os.path.join(root, 'FROZEN.json')))['files']
    seals[g] = dict(mismatch=[k for k, h in f.items() if sha(os.path.join(root, k)) != h], seal_sha256=sha(os.path.join(root, 'FROZEN.json')))
seal_ok = all(not v['mismatch'] and v['seal_sha256'] == EXP['seals'][g] for g, v in seals.items())
des = json.load(open(os.path.join(EST, 'OPERATIONAL.json')))['designations']; cur = des[-1]
ck = {n: sha(os.path.join(EST, 'exports', n)) for n in EXP['checkpoints']}
done('V2 seals, designation and checkpoints', seal_ok and sha(os.path.join(EST, 'OPERATIONAL.json')) == EXP['designation_sha256'] and cur.get('anticipation') == 'substrate'
     and cur.get('reciprocal') == 'on' and cur['education'] == 'education-gen2' and ck == EXP['checkpoints'] and EL.RULES_SHA256 == EXP['eligibility_rules_sha256'] and S.CORE_SHA256 == EXP['core_sha256'],
     seals={g: v['seal_sha256'][:16] for g, v in seals.items()}, designation_entries=len(des), current=dict(education=cur['education'], anticipation=cur.get('anticipation'), reciprocal=cur.get('reciprocal')),
     eligibility_policy=EL.POLICY, core_sha256=S.CORE_SHA256[:16])
# ---------------------------------------------------------------- V3
cons = {}
for g in ('education-gen1', 'education-gen2'):
    v = IO.verify(os.path.join(EST, g)); cons[g] = dict(ok=v['ok'], units=v['units'], passages=v['passages'], postings_equal=v['postings_equal'])
for n in EXP['checkpoints']:
    p = os.path.join(WORK, 'restore-' + n.split('.')[0]); IO.restore(os.path.join(EST, 'exports', n), p); v = IO.verify(p); cons[n] = dict(ok=v['ok'], passages=v['passages'], no_change_under_policy=not IO.apply_eligibility(p)['changed'])
done('V3 conservation', all(v['ok'] for v in cons.values()) and all(v.get('no_change_under_policy', True) for v in cons.values()), **cons)
# ---------------------------------------------------------------- V4
gen2 = os.path.join(EST, 'education-gen2'); model, _ = GEN.load_operational(gen2); CK2 = os.path.join(EST, 'exports', 'personal-2026-12-31-humpty-dumpty.pex')
def build(name, extra):
    p = os.path.join(WORK, name); IO.restore(CK2, p); m = Machine(gen2, p, NL, model=model)
    m.ingest('In the evening the toves and the rath walked slowly down to the wabe.', title='e1')
    if extra:
        cid = start_conversation(m); t = record_turn(m, cid, 'machine', 'recall', 'The zorblatt quindles near the toves; the zorblatt quindles near the rath.'); mid = designate(m, t, 'conserve')
        uid = m.ingest('Flarn flarn flarn, said the zorblatt to the toves.', title='u1', source='dialogue:robot')['passage']
    m.ingest('A zorblatt was seen by the toves in the wabe at brillig.', title='e2')
    Q = Query(m); out = dict(lookup={w: (Q.lookup(w)['personal']['counted_occurrences'], Q.lookup(w)['personal']['symbols']) for w in ('toves', 'rath', 'zorblatt', 'quindles', 'flarn', 'the')},
                             passages={w: [(m.per.lit.execute('SELECT literal_sha256 FROM passage WHERE id=?', (h['passage'],)).fetchone()[0], h['occurrences']) for h in Q.passages_with(w)] for w in ('toves', 'zorblatt')},   # by literal checksum: the two estates assign their own passage ids
                             anticipate={c: [(s['symbol'], round(s['generator'], 12), round(s['evidence'], 12), round(s['lifted'], 12), round(s['unseen_literal_conditional'], 12), [(l['literal'], round(l['conditional'], 12)) for l in s['literals']]) for s in AS.anticipate(m, c, require_active=False)['symbols']]
                                         for c in ('A zorblatt was seen by the', 'and the', 'The zorblatt')}, words=Q.capacity()['personal']['word_occurrences'])
    if extra: out['explicit'] = dict(label=Q.passage(mid).get('evidence'), undeclared=Q.passage(uid).get('evidence'), interrogable=Q.lookup('quindles', include_machine_derived=True)['not_evidence']['occurrences'],
                                     literal=m.per.literal(mid).startswith('The zorblatt quindles'), verify=IO.verify(p)['ok'])
    AS._ACQ.clear(); AS._HIST.clear(); S.CACHE.personal.clear(); S.CACHE.historical.clear(); return out
T = build('eligibility-T', True); K = build('eligibility-K', False)
same = {k: json.dumps(T[k], sort_keys=True) == json.dumps(K[k], sort_keys=True) for k in ('lookup', 'passages', 'anticipate', 'words')}
ex = T['explicit']
done('V4 eligibility', all(same.values()) and ex['label'] and ex['label']['status'] == EL.MACHINE and ex['undeclared'] and ex['undeclared']['status'] == EL.UNDECLARED and ex['interrogable'] > 0 and ex['literal'] and ex['verify'],
     identical_to_control=same, machine_turn=ex['label'], undeclared=ex['undeclared'], interrogable_occurrences=ex['interrogable'])
# ---------------------------------------------------------------- V5
def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
def serve(personal, port, log):
    p = subprocess.Popen([sys.executable, os.path.join(CODE, 'app', 'server.py'), '--education', 'operational', '--personal', personal, '--nltk', NL, '--port', str(port)], stdout=open(log, 'w'), stderr=subprocess.STDOUT, env=os.environ.copy())
    for _ in range(300):
        if p.poll() is not None: raise RuntimeError('server exited; see ' + log)
        try: urllib.request.urlopen(f'http://127.0.0.1:{port}/api/status'); return p
        except Exception: time.sleep(1)
    raise RuntimeError('server did not start')
def get(port, path): return json.loads(urllib.request.urlopen(f'http://127.0.0.1:{port}{path}').read())
def post(port, path, d): return json.loads(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}{path}', data=json.dumps(d).encode(), headers={'Content-Type': 'application/json'})).read())
op = os.path.join(WORK, 'operational', 'personal'); os.makedirs(os.path.dirname(op)); IO.restore(CK2, op); port = free_port(); srv = serve(op, port, os.path.join(WORK, 'server.log'))
try:
    st = get(port, '/api/anticipate/status'); a = post(port, '/api/anticipate', dict(context='A rath is a sort of green')); rc = post(port, '/api/converse', dict(mode='recall', text='toves wabe'))
    ask = post(port, '/api/converse', dict(mode='ask', text='toves?')); tch = post(port, '/api/converse', dict(mode='teach', word='brennick', definition='A brennick is a small pale marsh flower.', symbol='noun.plant/NN'))
    fd = post(port, '/api/feed', dict(text='Each morning the brennick opened towards the light.', title='release check'))
    turn = post(port, '/api/converse', dict(mode='recall', text='brennick'))['turn']; fb = post(port, '/api/feedback', dict(turn=turn, designate='conserve'))
    lst = get(port, '/api/passages?estate=personal')['passages']; exp = post(port, '/api/export', dict()); vf = get(port, '/api/verify')
    ops = dict(active=st.get('active'), designation_anticipation=st.get('designation', {}).get('anticipation'), anticipate=a.get('kind'), implementation=a.get('state', {}).get('implementation'),
               recall=len(rc.get('results', [])), ask=ask.get('kind'), teach=tch.get('kind'), feed=fd.get('kind'), conserved_turn_labelled=any((x.get('evidence') or {}).get('status') == EL.MACHINE for x in lst),
               export=os.path.exists(exp.get('path', '')), verify=vf.get('personal', {}).get('ok'))
finally:
    srv.send_signal(signal.SIGTERM); srv.wait(60)
env = dict(os.environ, PEM_EDUCATION='operational', PEM_NLTK=NL, PEM_PERSONAL=op)
cli = subprocess.run([sys.executable, os.path.join(CODE, 'estate', 'pem.py'), 'anticipate', 'A rath is a sort of green'], capture_output=True, text=True, env=env, cwd=os.path.join(CODE, 'estate'))
try: c = json.loads(cli.stdout); ops['cli'] = (c.get('kind'), c.get('state', {}).get('implementation'))
except Exception: ops['cli'] = ('error', cli.stderr[-300:])
done('V5 operation', ops['active'] and ops['designation_anticipation'] == 'substrate' and ops['anticipate'] == 'prospective' and str(ops['implementation']).startswith('substrate')
     and ops['recall'] > 0 and ops['ask'] == 'faithful' and ops['teach'] == 'faithful' and ops['feed'] == 'faithful' and ops['conserved_turn_labelled'] and ops['export'] and ops['verify']
     and ops['cli'][0] == 'prospective' and str(ops['cli'][1]).startswith('substrate'), **ops)
# ---------------------------------------------------------------- V6
if '--no-ui' in sys.argv: R['V6 interface'] = dict(ok=True, skipped=True); print('SKIP V6 interface')
else:
    up = os.path.join(WORK, 'ui', 'personal'); os.makedirs(os.path.dirname(up)); IO.restore(CK2, up); port = free_port(); srv = serve(up, port, os.path.join(WORK, 'ui-server.log'))
    res_file = os.path.join(CODE, 'app', 'tests', 'results_ui.json'); kept = open(res_file, 'rb').read() if os.path.exists(res_file) else None
    try:
        u = subprocess.run([sys.executable, os.path.join(CODE, 'app', 'tests', 'ui_acceptance.py'), f'http://127.0.0.1:{port}', os.path.join(WORK, 'ui-shots')], capture_output=True, text=True, env=dict(os.environ, ANTICIPATE='on'))
        ui = json.load(open(res_file)); open(os.path.join(WORK, 'results_ui.json'), 'w').write(json.dumps(ui, indent=1))
    finally:
        srv.send_signal(signal.SIGTERM); srv.wait(60)
        if kept is not None: open(res_file, 'wb').write(kept)
    passed = sum(1 for v in ui.values() if v is True); failed = [k for k, v in ui.items() if v is False]
    done('V6 interface', passed == 25 and not failed and not ui.get('page_errors'), passed=passed, failed=failed, page_errors=ui.get('page_errors'))
after = sealed_files()
done('V7 nothing sealed changed during verification', after == before, files=len(after))
R['all_pass'] = all(v['ok'] for v in R.values() if isinstance(v, dict)); R['seconds'] = round(time.time() - T0)
json.dump(R, open(os.path.join(WORK, 'results.json'), 'w'), indent=1, default=str)
print('ALL PASS' if R['all_pass'] else 'FAILURES', f"({R['seconds']} s)"); sys.exit(0 if R['all_pass'] else 1)
