"""I5 correction acceptance tests C1-C8 (module level), on isolated scratch estates only.

T (treatment) and K (control) start from the same restore of checkpoint 2 and receive the same experiential steps;
T also receives conserved passages that are not evidence: two machine turns, an undeclared dialogue passage and an
undeclared route. Identifiers are made deterministic per step so the two estates can be compared passage by passage;
lexeme and symbol identifiers differ between estates, so every comparison is by forms and symbol strings.
Usage: python3 eligibility_tests.py WORK OUT_JSON"""
import os, sys, json, hashlib, sqlite3, collections, uuid, gc, re
HERE = os.path.dirname(os.path.abspath(__file__)); EST = os.path.join(HERE, '..'); sys.path.insert(0, EST)
WORK, OUTJ = sys.argv[1:3]; os.makedirs(WORK, exist_ok=False)
NL = '/home/claude/stageA/nltk_data'; GEN2 = '/home/claude/estates/education-gen2'
CK1 = '/home/claude/estates/exports/personal-2026-12-30-jabberwocky.pex'; CK2 = '/home/claude/estates/exports/personal-2026-12-31-humpty-dumpty.pex'
LEGACY = '/home/claude/stage5/gates/S'          # a Version 0.1-built scratch estate holding a conserved machine turn
import nltk; nltk.data.path.insert(0, NL)
NS = uuid.UUID('6f1b0c1e-0000-4000-8000-000000000015'); STEP = ['init', 0]
def _u4(): STEP[1] += 1; return uuid.uuid5(NS, '%s:%d' % tuple(STEP))
uuid.uuid4 = _u4
def step(name): STEP[:] = [name, 0]
import eligibility as EL, store, estate_io as IO, teach as TE, reinterpret as RI, recruit as RC, explore as X, generation as GEN
import anticipate_substrate as AS, anticipate as V01, substrate as S
from ingest import Machine, start_conversation, record_turn, designate
from query import Query
R = {}
def done(k, ok, **kw): R[k] = dict(ok=bool(ok), **kw); print(k, 'PASS' if ok else 'FAIL', json.dumps(kw, default=str)[:300], flush=True)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def files_sha(root): return {f: sha(os.path.join(root, f)) for f in sorted(os.listdir(root)) if f.endswith('.sqlite')}
VOL = {'at', 'ingested', 'seconds', 'started', 'turn', 'operator_turn', 'conversation', 'provenance', 'anticipation_id', 'estate_identity', 'evidence_revision', 'cursor', 'state'}
def norm(x):
    if isinstance(x, dict): return {k: norm(v) for k, v in x.items() if k not in VOL}
    if isinstance(x, (list, tuple)): return [norm(v) for v in x]
    if isinstance(x, float): return round(x, 12)
    return x
J = lambda x: json.dumps(norm(x), sort_keys=True, default=str)
model, _ = GEN.load_operational(GEN2)

def postings_by_string(E, table='posting'):
    if table != 'posting' and not EL.has_derived(E.asc): return {}
    srev = {i: '%s/%s' % z for z, i in E._sym.items()}; srev[-1] = '<edge>'; srev[4094] = '<edge>'; lrev = {i: f for f, i in E._lex.items()}
    nsym = {0: 1, 1: 2, 2: 2, 3: 3, 4: 3}; out = {}
    for kind, b, blob in E.asc.execute(f'SELECT kind, ctx, entries FROM {table}'):
        for sub, d in store.decode_bucket(blob).items():
            ctx = (b << 12) | sub if kind in store.BUCKETED else b; zs = []
            for _ in range(nsym[kind % 10]): zs.insert(0, srev[(ctx & 0xFFF) - 1]); ctx >>= 12
            out['%d %s' % (kind, ' '.join(zs))] = {lrev[w]: n for w, n in sorted(d.items())}
    return out

TEXT = dict(
    e1='In the evening the toves and the rath walked slowly down to the wabe.',
    m1='The zorblatt quindles near the toves. The zorblatt quindles near the rath. The zorblatt quindles; zorblatt, quindle, zorblatt.',
    o1='The rath is a sort of green pig, I think.',
    u1='Flarn flarn flarn, said the zorblatt to the toves.',
    u2='A flarn and a gribble met the rath at the wabe.',
    e2='A zorblatt was seen by the toves in the wabe at brillig.',
    m2='The zorblatt and the flarn gyre and gimble in the evening.')
WORDS = ['zorblatt', 'quindles', 'quindle', 'flarn', 'gribble', 'toves', 'rath', 'wabe', 'the', 'evening', 'brillig']
CTX = ['A zorblatt was seen by the', 'The zorblatt', 'and the', 'In the evening the toves and the', 'A rath is a sort of green', 'Flarn flarn']
EXPLORE = ['the ?', '? toves', 'the ? the']

def run(name, with_ineligible):
    out = {}; P = f'{WORK}/{name}'; IO.restore(CK2, P); m = Machine(GEN2, P, NL, model=model); E = m.per; ids = {}
    step('e1'); ids['e1'] = m.ingest(TEXT['e1'], title='e1')['passage']
    if with_ineligible:
        step('m1'); cid = start_conversation(m); t = record_turn(m, cid, 'machine', 'recall', TEXT['m1']); ids['m1'] = designate(m, t, 'conserve')
        out['m1_turn'] = t
    step('o1'); cid = start_conversation(m); t = record_turn(m, cid, 'operator', 'recall', TEXT['o1']); ids['o1'] = designate(m, t, 'conserve')
    if with_ineligible:
        step('u1'); r = m.ingest(TEXT['u1'], title='u1', source='dialogue:robot'); ids['u1'] = r['passage']; out['u1_report'] = r
        step('u2'); r = m.ingest(TEXT['u2'], title='u2', kind='note'); ids['u2'] = r['passage']; out['u2_report'] = r
        out['u_hook'] = TE.after_ingest(m, ids['u1'])
    step('teach'); TE.teach(m, 'toves', definition='Toves are something like badgers.', symbol='noun.animal/NNS')
    H = E.lit.execute('SELECT MAX(id) FROM event').fetchone()[0] + 1; out['H'] = H
    step('e2'); r = m.ingest(TEXT['e2'], title='e2'); ids['e2'] = r['passage']; out['e2_report'] = {k: v for k, v in r.items() if k not in ('passage', 'seconds', 'provenance', 'literal_units_new')}; out['e2_new_units'] = r['literal_units_new']
    out['e2_hook'] = TE.after_ingest(m, ids['e2'])
    step('reinterp'); out['reinterpret'] = RI.reinterpret(m)
    # ---- every reader
    Q = Query(m)
    out['statuses'] = {k: E.evidence()[v] for k, v in ids.items()}
    out['posting'] = postings_by_string(E); out['posting_derived'] = postings_by_string(E, EL.DERIVED_TABLE)
    out['type_tags'] = sorted((f, t, s) for f, t, s in E.asc.execute('SELECT l.form, t.tag, t.source FROM type_tag t JOIN lexeme l ON l.id = t.lexeme'))
    symrev = {i: '%s/%s' % z for z, i in E._sym.items()}; el = E.eligible()
    out['threads'] = {p: [symrev[z] for z in store.unpack_ints(st)] for p, st in E.asc.execute('SELECT passage, type_symbols FROM thread') if p in el}
    out['lookup'] = {w: {k: v for k, v in Q.lookup(w).items()} for w in WORDS}
    for w in out['lookup']:
        for est in ('education', 'personal'): out['lookup'][w][est] = {k: v for k, v in out['lookup'][w][est].items() if k != 'unit'}
    out['lookup_units'] = {w: Q.lookup(w)['personal']['unit'] is not None for w in WORDS}
    out['passages_with'] = {w: Q.passages_with(w) for w in WORDS}
    out['repair'] = Q.repair('the ___ walked slowly down'); out['members'] = Q.members('noun.animal', 'NNS')
    cap = Q.capacity()['personal']; out['capacity'] = dict(word_occurrences=cap['word_occurrences'], queue=cap['queue']); out['capacity_label'] = cap.get('word_occurrences_not_evidence')
    out['questions'] = sorted(f for (f,) in E.lit.execute('SELECT form FROM question'))
    rc = RC.Recruiter(m); out['recruit_digest'] = rc.digest(); out['recruit_words'] = sorted(rc.word_ix)
    out['recruit_profile'] = {w: sorted((str(k), round(float(v), 9)) for k, v in rc.profile(w).items()) for w in ('toves', 'rath', 'zorblatt')}
    ex = X.Explorer(GEN2, P); out['explore'] = {c: ex.explore(c, estates=('personal',), certify=False).to_dict() for c in EXPLORE}
    asof = ex.cursor(passage=ids['e2'], position=0); out['explore_hist'] = {c: ex.explore(c, as_of=asof, estates=('personal',), certify=False).to_dict() for c in EXPLORE}
    out['anticipate'] = {c: AS.anticipate(m, c, require_active=False) for c in CTX}
    out['anticipate_hist'] = {c: AS.anticipate(m, c, cursor=H, require_active=False) for c in CTX}
    out['v01_anticipate'] = {c: V01.anticipate(m, c, require_active=False) for c in CTX}
    out['anticipate_prov'] = {c: v['provenance'] for c, v in out['anticipate'].items()}
    if with_ineligible:
        # ---- cache construction: a later machine turn changes nothing experiential
        step('m2'); cid = start_conversation(m); t = record_turn(m, cid, 'machine', 'recall', TEXT['m2']); ids['m2'] = designate(m, t, 'conserve')
        out['anticipate_after_m2'] = {c: AS.anticipate(m, c, require_active=False) for c in CTX}
        out['posting_after_m2'] = postings_by_string(E)
        # ---- C1 explicit interrogation of the conserved machine turn
        out['c1'] = dict(literal_exact=E.literal(ids['m1']) == TEXT['m1'], sha=E.lit.execute('SELECT literal_sha256 FROM passage WHERE id=?', (ids['m1'],)).fetchone()[0] == hashlib.sha256(TEXT['m1'].encode()).hexdigest(),
                         passage_label=Q.passage(ids['m1']).get('evidence'), eligible_passage_label=Q.passage(ids['e1']).get('evidence'),
                         lookup_explicit=Q.lookup('zorblatt', include_machine_derived=True)['not_evidence'],
                         passages_with_explicit=Q.passages_with('zorblatt', include_machine_derived=True),
                         designation=E.lit.execute('SELECT kind, passage FROM designation WHERE turn=?', (out['m1_turn'],)).fetchone(),
                         source=E.lit.execute('SELECT source FROM passage WHERE id=?', (ids['m1'],)).fetchone()[0])
        out['verify'] = IO.verify(P)
        out['literal_rows'] = hashlib.sha256(repr(E.lit.execute('SELECT id, source, role, literal_sha256, thread, provenance FROM passage ORDER BY id').fetchall()).encode()).hexdigest()
    out['ids'] = ids; out['root'] = P
    del m, Q, rc, ex; gc.collect(); AS._ACQ.clear(); AS._HIST.clear(); S.CACHE.personal.clear(); S.CACHE.historical.clear()
    return out

# ------------------------------------------------------------------ predicate unit tests (fail-closed)
cases = [(('education-train', 'Some Book', None), EL.EXPERIENTIAL), (('personal', 'operator', '{"kind": "passage", "family": "personal"}'), EL.EXPERIENTIAL),
         (('personal', 'Lewis Carroll', '{"kind": "passage", "family": "personal"}'), EL.EXPERIENTIAL),
         (('personal', 'operator', '{"kind": "definition", "defines": "x", "authorised_by": "operator", "family": "personal"}'), EL.EXPERIENTIAL),
         (('personal', 'dialogue:operator', '{"kind": "passage", "family": "personal"}'), EL.EXPERIENTIAL),
         (('personal', 'dialogue:machine', '{"kind": "passage", "family": "personal"}'), EL.MACHINE),
         (('personal', 'dialogue:robot', '{"kind": "passage", "family": "personal"}'), EL.UNDECLARED),
         (('personal', 'external:gpt', '{"kind": "passage", "family": "personal"}'), EL.UNDECLARED),
         (('personal', 'operator', '{"kind": "note", "family": "personal"}'), EL.UNDECLARED),
         (('personal', 'operator', '{"kind": "definition", "defines": "x"}'), EL.UNDECLARED),
         (('personal', 'operator', 'not json'), EL.UNDECLARED), (('personal', 'operator', '[1, 2]'), EL.UNDECLARED),
         (('personal', 'operator', None), EL.UNDECLARED), (('mystery', 'operator', '{"kind": "passage", "family": "personal"}'), EL.UNDECLARED),
         (('education-train', 'dialogue:machine', None), EL.EXPERIENTIAL)]
bad = [(c, EL.route(*c)[0], want) for c, want in cases if EL.route(*c)[0] != want]
try: EL.statuses(sqlite3.connect(':memory:'), policy='made-up'); unknown_policy_refused = False
except ValueError: unknown_policy_refused = True
done('C0 fail-closed predicate (unit cases)', not bad and unknown_policy_refused, cases=len(cases), failures=bad, unknown_policy_refused=unknown_policy_refused,
     policy=EL.POLICY, rules_sha256=EL.RULES_SHA256,
     note='education-train with a dialogue source stays education build: the education estate is sealed and has no dialogue passages (survey of 418 estates)')

# ------------------------------------------------------------------ C5 (first part): sealed and checkpoint estates untouched by the policy
gen2_0 = files_sha(GEN2)
ck = {}
for nm, b in (('ck1', CK1), ('ck2', CK2)):
    p = f'{WORK}/{nm}-check'; IO.restore(b, p); f0 = files_sha(p); r = IO.apply_eligibility(p); E = store.Estate(p)
    ck[nm] = dict(changed=r['changed'], derived_table_created=EL.has_derived(E.asc), files_unchanged=files_sha(p) == f0, statuses=r['passages'], verify=IO.verify(p)['ok'])
done('C5a checkpoints: no change under the policy', all(not v['changed'] and not v['derived_table_created'] and v['files_unchanged'] and v['verify'] for v in ck.values()), **ck)

T = run('T', True); K = run('K', False)

# ------------------------------------------------------------------ C1
c = T['c1']
done('C1 conservation of machine-derived material', c['literal_exact'] and c['sha'] and c['passage_label'] and c['passage_label']['status'] == EL.MACHINE
     and c['eligible_passage_label'] is None and c['lookup_explicit']['occurrences'] > 0 and any(h['passage'] == T['ids']['m1'] for h in c['passages_with_explicit']['not_evidence'])
     and all(h['passage'] != T['ids']['m1'] for h in c['passages_with_explicit']['evidence']) and c['designation'] == ('conserve', T['ids']['m1']) and c['source'] == 'dialogue:machine'
     and T['verify']['ok'] and T['verify'].get('derived_postings_equal') is True,
     literal_exact=c['literal_exact'], certificate_and_checksum=T['verify']['ok'], label=c['passage_label'], explicit_lookup_zorblatt=c['lookup_explicit']['occurrences'],
     explicit_passages=len(c['passages_with_explicit']['not_evidence']), designation=c['designation'], derived_postings_equal=T['verify'].get('derived_postings_equal'))
# export and restore of T, then the same explicit interrogation
p = f'{WORK}/T-restored'; IO.export(T['root'], f'{WORK}/T.pex'); IO.restore(f'{WORK}/T.pex', p); Er = store.Estate(p)
rest = dict(literal=Er.literal(T['ids']['m1']) == TEXT['m1'], status=Er.evidence()[T['ids']['m1']][0], verify=IO.verify(p)['ok'],
            derived_equal=postings_by_string(Er, EL.DERIVED_TABLE) == postings_by_string(store.Estate(T['root']), EL.DERIVED_TABLE))
done('C1b survives export and restore', all([rest['literal'], rest['status'] == EL.MACHINE, rest['verify'], rest['derived_equal']]), **rest)

# ------------------------------------------------------------------ C2 / C3: exclusion, reader by reader, including indirect paths
readers = collections.OrderedDict([
    ('experiential postings (type and occurrence, all kinds)', 'posting'), ('type assignments after reinterpretation', 'type_tags'),
    ('reinterpretation report', 'reinterpret'), ('thread type symbols (experiential passages)', 'threads'),
    ('lookup counted occurrences and symbols', 'lookup'), ('passages containing a word', 'passages_with'), ('retrospective repair', 'repair'),
    ('symbol members', 'members'), ('capacity: experiential word occurrences and queue', 'capacity'), ('unfamiliar-word questions', 'questions'),
    ('ingestion report of a later experiential passage (vocabulary novelty, queue, surprise, novel configurations)', 'e2_report'),
    ('post-ingestion hook of that passage', 'e2_hook'),
    ('recruitment digest', 'recruit_digest'), ('recruitment vocabulary (candidate inventory)', 'recruit_words'), ('recruitment profiles', 'recruit_profile'),
    ('exploration now', 'explore'), ('exploration at a historical cursor', 'explore_hist'),
    ('anticipation now (distributions, literals, unseen mass)', 'anticipate'), ('anticipation at a historical cursor', 'anticipate_hist')])
c2 = {lab: J(T[k]) == J(K[k]) for lab, k in readers.items()}
diff = {lab: (J(T[k])[:200], J(K[k])[:200]) for lab, k in readers.items() if not c2[lab]}
done('C2 exclusion: every reader identical to the control estate', all(c2.values()), readers=c2, differences=diff,
     not_evidence_counts_present=bool(T['posting_derived']), control_has_none=not K['posting_derived'],
     note='lookup unit presence differs by design: literal conservation keeps machine-only units in the alphabet (C1); counts are zero')
R['C2b note'] = dict(ok=True, e2_literal_units_new=dict(T=T['e2_new_units'], K=K['e2_new_units']), note='literal conservation: the unit already exists in T (conserved from the machine turn); novelty against evidence is in the compared report')
only_T = [w for w, v in T['lookup_units'].items() if v and not K['lookup_units'][w]]
done('C2b literal conservation difference only', sorted(only_T) == ['flarn', 'gribble', 'quindle', 'quindles'] and all(T['lookup'][w]['personal']['counted_occurrences'] == 0 for w in only_T)
     and not any(v and not T['lookup_units'][w] for w, v in K['lookup_units'].items()) and T['capacity_label'] and K['capacity_label'] is None,
     units_present_in_T_only=only_T, counted_occurrences_of_those_words={w: T['lookup'][w]['personal']['counted_occurrences'] for w in only_T},
     capacity_label=dict(T=T['capacity_label'], K=K['capacity_label']),
     note='machine-only literals stay conserved as units (zero counted occurrences); capacity carries a labelled not-evidence figure only in T')
done('C2c cache construction: a later machine turn changes no experiential output', J(T['anticipate']) == J(T['anticipate_after_m2']) and T['posting'] == T['posting_after_m2'],
     revision_unchanged=all(T['anticipate'][c_]['provenance']['evidence']['evidence_revision'] == T['anticipate_after_m2'][c_]['provenance']['evidence']['evidence_revision'] for c_ in CTX))
done('C2d undeclared provenance: no questions, no queue, not evidence', T['u_hook']['asked'] == [] and not T['u1_report'].get('queued') and not T['u2_report'].get('queued')
     and T['u1_report'].get('evidence', {}).get('status') == EL.UNDECLARED and T['u2_report'].get('evidence', {}).get('status') == EL.UNDECLARED,
     u1=T['u1_report'].get('evidence'), u2=T['u2_report'].get('evidence'), u1_asked=T['u_hook']['asked'])
v01_same = {c_: J(T['v01_anticipate'][c_]) == J(K['v01_anticipate'][c_]) for c_ in CTX}
R['V01 reference (informative)'] = dict(ok=True, identical_to_control=v01_same,
     note='Version 0.1 anticipation excludes only dialogue:machine (negative list); it is the unchanged historical reference, not the operational policy')
print('V01 reference (informative)', v01_same)
SRC = {f: open(os.path.join(EST, f)).read() for f in ('query.py', 'recruit.py', 'explore.py', 'substrate.py', 'ingest.py', 'reinterpret.py', 'teach.py', 'estate_io.py', 'store.py')}
SRC['server.py'] = open(os.path.join(EST, '..', 'app', 'server.py')).read()
uses = {f: bool(re.search(r'eligib|EL\.', s)) for f, s in SRC.items()}
neg = {f: 'dialogue:machine' in s for f, s in SRC.items() if f != 'ingest.py'}
done('C3 consistency: every reader goes through the one policy', all(uses.values()) and not any(v for f, v in neg.items() if f != 'substrate.py') and 'MACHINE_SOURCES' not in SRC['substrate.py'].split('# ======== END CORE ========')[1].split('def personal_history')[1],
     modules_using_policy=uses, negative_list_outside_policy={f: v for f, v in neg.items() if v},
     note='substrate.py keeps the MACHINE_SOURCES constant for import compatibility; personal_history uses the policy')

# ------------------------------------------------------------------ C4 eligibility retained
st = T['statuses']
done('C4 experience, operator turns and definitions keep eligibility', st['e1'][0] == st['e2'][0] == st['o1'][0] == EL.EXPERIENTIAL and st['m1'][0] == EL.MACHINE
     and st['u1'][0] == st['u2'][0] == EL.UNDECLARED, statuses=st)
Kd = IO.apply_eligibility(K['root']); Ek = store.Estate(K['root'])
ref_equal = IO.recount(Ek, ('personal',), 'evidence', EL.REFERENCE_POLICY) == IO.recount(Ek, ('personal',), 'evidence')
done('C4b control estate: policy counting equals Version 0.1 counting', not Kd['changed'] and ref_equal and not EL.has_derived(Ek.asc), changed=Kd['changed'], reference_equals_policy=ref_equal)

# ------------------------------------------------------------------ C6 reconstruction and reversal
Et = store.Estate(T['root']); d0 = dict(posting=IO.partition_digest(Et.asc, 'posting'), derived=IO.partition_digest(Et.asc, EL.DERIVED_TABLE))
pd = f'{WORK}/T-dumps'; IO.rebuild_from_dumps(f'{WORK}/T.pex', pd); Ed = store.Estate(pd)
dumps = dict(posting=postings_by_string(Ed) == postings_by_string(Et), derived=postings_by_string(Ed, EL.DERIVED_TABLE) == postings_by_string(Et, EL.DERIVED_TABLE), verify=IO.verify(pd)['ok'])
done('C6a rebuild from plain dumps reproduces both partitions', all(dumps.values()), **dumps)
pr = f'{WORK}/T-reversal'; IO.restore(f'{WORK}/T.pex', pr); Er = store.Estate(pr)
lit0 = Er.lit.execute('SELECT id, source, role, literal_sha256, thread, provenance FROM passage ORDER BY id').fetchall(); units0 = Er.lit.execute('SELECT * FROM unit ORDER BY id').fetchall()
thr0 = Er.asc.execute('SELECT * FROM thread ORDER BY passage').fetchall(); th0 = Er.asc.execute('SELECT * FROM thread_history ORDER BY rowid').fetchall(); ev0 = Er.lit.execute('SELECT * FROM event ORDER BY id').fetchall()
try: IO.apply_eligibility(pr, EL.REFERENCE_POLICY); refused = False
except PermissionError: refused = True
r1 = IO.apply_eligibility(pr, EL.REFERENCE_POLICY, isolated=True); Er = store.Estate(pr)
v01_counts = IO.recount(Er, ('personal',), 'evidence', EL.REFERENCE_POLICY)
cur = {(k, b): store.decode_bucket(x) for k, b, x in Er.asc.execute('SELECT kind, ctx, entries FROM posting')}
r2 = IO.apply_eligibility(pr); Er = store.Estate(pr)
d2 = dict(posting=IO.partition_digest(Er.asc, 'posting'), derived=IO.partition_digest(Er.asc, EL.DERIVED_TABLE))
ev2 = Er.lit.execute('SELECT * FROM event ORDER BY id').fetchall()
rev = dict(reference_refused_without_isolation=refused, reference_counts_every_passage=cur == v01_counts and r1['after']['posting_derived'] == hashlib.sha256().hexdigest(),
           restored_policy_digests_equal=d2 == d0, literal_unchanged=Er.lit.execute('SELECT id, source, role, literal_sha256, thread, provenance FROM passage ORDER BY id').fetchall() == lit0 and Er.lit.execute('SELECT * FROM unit ORDER BY id').fetchall() == units0,
           threads_and_history_unchanged=Er.asc.execute('SELECT * FROM thread ORDER BY passage').fetchall() == thr0 and Er.asc.execute('SELECT * FROM thread_history ORDER BY rowid').fetchall() == th0,
           earlier_events_unchanged=ev2[:len(ev0)] == ev0, appended=[(e[2], json.loads(e[3])['policy'], json.loads(e[3])['label']) for e in ev2[len(ev0):]],
           event_has_digests=all('before' in json.loads(e[3]) and 'after' in json.loads(e[3]) for e in ev2[len(ev0):]))
done('C6b reversal: reference policy (isolated) and back, exactly', all(v for k, v in rev.items() if k != 'appended') and len(rev['appended']) == 2, **rev)
# legacy: a Version 0.1-built estate holding a conserved machine turn
pl = f'{WORK}/legacy'; os.makedirs(pl)
for db in ('literal', 'associative'):
    src = sqlite3.connect(f'file:{LEGACY}/{db}.sqlite?mode=ro', uri=True); dst = sqlite3.connect(f'{pl}/{db}.sqlite'); src.backup(dst); dst.close(); src.close()
leg_before = files_sha(LEGACY); El0 = store.Estate(pl); p_before = {(k, b): store.decode_bucket(x) for k, b, x in El0.asc.execute('SELECT kind, ctx, entries FROM posting')}
dig_before = IO.partition_digest(El0.asc, 'posting'); st_leg = collections.Counter(s for s, _ in El0.evidence().values()); del El0
r3 = IO.apply_eligibility(pl); El = store.Estate(pl)
p_after = {(k, b): store.decode_bucket(x) for k, b, x in El.asc.execute('SELECT kind, ctx, entries FROM posting')}
p_der = {(k, b): store.decode_bucket(x) for k, b, x in El.asc.execute(f'SELECT kind, ctx, entries FROM {EL.DERIVED_TABLE}')}
summed = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
for part in (p_after, p_der):
    for key, subs in part.items():
        for sub, d in subs.items(): summed[key][sub].update(d)
summed = {k: {s: dict(c) for s, c in v.items()} for k, v in summed.items()}
r4 = IO.apply_eligibility(pl, EL.REFERENCE_POLICY, isolated=True); El = store.Estate(pl)
leg = dict(statuses=dict(st_leg), recounted=r3['changed'], evidence_plus_derived_equals_v01=summed == p_before, verify_after=None,
           reference_reproduces_v01_digest=IO.partition_digest(El.asc, 'posting') == dig_before, source_estate_untouched=files_sha(LEGACY) == leg_before)
r5 = IO.apply_eligibility(pl); leg['verify_after'] = IO.verify(pl)['ok']
done('C6c legacy Version 0.1 estate: logged recount, exact partition, exact reversal', all(v for k, v in leg.items() if k != 'statuses'), **leg)

# ------------------------------------------------------------------ C7 provenance
lt0 = T['literal_rows']; Et = store.Estate(T['root'])
lt1 = hashlib.sha256(repr(Et.lit.execute('SELECT id, source, role, literal_sha256, thread, provenance FROM passage ORDER BY id').fetchall()).encode()).hexdigest()
ap = T['anticipate_prov']['A zorblatt was seen by the']
done('C7 provenance of sources unchanged; derived products cite exclusion', lt0 == lt1 and ap['evidence']['machine_derived_excluded'] >= 1,
     passage_rows_unchanged_by_interrogation_and_recount=lt0 == lt1, anticipation_evidence=ap['evidence'],
     note='recall and labelled server responses are checked through the routes (eligibility_routes.py)')
R['all_pass'] = all(v['ok'] for k, v in R.items() if isinstance(v, dict))
gen2_1 = files_sha(GEN2); R['gen2_files_unchanged'] = gen2_0 == gen2_1; R['all_pass'] = R['all_pass'] and R['gen2_files_unchanged']
json.dump(R, open(OUTJ, 'w'), indent=1, default=str); print('ALL PASS' if R['all_pass'] else 'FAILURES', flush=True)
