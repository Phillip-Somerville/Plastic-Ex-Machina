"""I5 route checks (C2, C1, C7 through the server): the treatment and control estates from eligibility_tests.py, each
served alone in turn; responses compared after removing times and conversation identifiers.
Usage: python3 eligibility_routes.py T_ROOT K_ROOT OUT_JSON"""
import os, sys, json, subprocess, time, urllib.request, signal
T, K, OUTJ = sys.argv[1:4]; DESIGNATION = sys.argv[4] if len(sys.argv) > 4 else None
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); NL = '/home/claude/stageA/nltk_data'
DROP = {'at', 'asked', 'ingested', 'seconds', 'turn', 'operator_turn', 'conversation', 'started'}
UNIT_DROP = True   # a conserved unit's certificate is literal conservation (C2b), not evidence: compared separately
def norm(x):
    if isinstance(x, dict): return {k: norm(v) for k, v in x.items() if k not in DROP and not (UNIT_DROP and k == 'unit')}
    if isinstance(x, list): return [norm(v) for v in x]
    return x
GETS = ['/api/associate?word=toves', '/api/associate?word=rath', '/api/associate?word=zorblatt', '/api/unit?form=toves', '/api/symbols', '/api/questions']
POSTS = [('/api/converse', dict(mode='recall', text='zorblatt toves')), ('/api/converse', dict(mode='recall', text='flarn gribble')),
         ('/api/converse', dict(mode='recall', text='evening wabe')), ('/api/converse', dict(mode='ask', text='zorblatt?')),
         ('/api/converse', dict(mode='ask', text='flarn?')), ('/api/converse', dict(mode='ask', text='toves?')),
         ('/api/converse', dict(mode='repair', text='the ___ walked slowly down')), ('/api/anticipate', dict(context='A zorblatt was seen by the'))]
def serve(root, port):
    p = subprocess.Popen([sys.executable, os.path.join(ROOT, 'app', 'server.py'), '--education', 'operational', '--personal', root, '--nltk', NL, '--port', str(port)],
                         stdout=open(root + '.server.log', 'w'), stderr=subprocess.STDOUT, env=dict(os.environ, **({'PEM_DESIGNATION': DESIGNATION} if DESIGNATION else {})))
    for _ in range(240):
        if p.poll() is not None: raise RuntimeError('server exited: see ' + root + '.server.log')
        try: urllib.request.urlopen(f'http://localhost:{port}/api/status'); return p
        except Exception: time.sleep(1)
    raise RuntimeError('server did not start')
def get(port, path): return json.loads(urllib.request.urlopen(f'http://localhost:{port}{path}').read())
def post(port, path, d): return json.loads(urllib.request.urlopen(urllib.request.Request(f'http://localhost:{port}{path}', data=json.dumps(d).encode(), headers={'Content-Type': 'application/json'})).read())
def collect(root, port):
    p = serve(root, port); out = {}
    try:
        for g in GETS: out[g] = get(port, g)
        for path, d in POSTS: out[path + ' ' + json.dumps(d)] = post(port, path, d)
        out['explicit recall'] = post(port, '/api/converse', dict(mode='recall', text='zorblatt quindles flarn', include_machine_derived=True))
        out['passages'] = get(port, '/api/passages?estate=personal')
        out['capacity'] = get(port, '/api/capacity')
        ps = [x['passage'] for x in out['passages']['passages']]
        out['passage views'] = {pid: get(port, f'/api/passage/{pid}') for pid in ps}
    finally:
        p.send_signal(signal.SIGTERM); p.wait(30)
    return out
t = collect(T, 8311); k = collect(K, 8312); R = {}
same = {key: json.dumps(norm(t[key]), sort_keys=True) == json.dumps(norm(k[key]), sort_keys=True) for key in list(dict.fromkeys(GETS + [p + ' ' + json.dumps(d) for p, d in POSTS]))}
for key in same:
    if not same[key] and key.startswith('/api/anticipate'):
        a, b = norm(t[key]), norm(k[key])
        for x in (a, b): x.pop('state', None); x.get('provenance', {}).pop('anticipation_id', None); x.get('provenance', {}).get('evidence', {}).pop('estate_identity', None); x.get('provenance', {}).get('evidence', {}).pop('cursor', None); x.get('provenance', {}).get('evidence', {}).pop('evidence_revision', None); x.get('provenance', {}).get('evidence', {}).pop('machine_derived_excluded', None)
        same[key] = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
R['C2 routes identical to the control estate'] = dict(ok=all(same.values()), routes=same,
    note='anticipation compared without estate identity, cursor, evidence revision and the exclusion count, which describe the estate (event ids differ)')
er = t['explicit recall']; nev = er.get('not_evidence', {}).get('results', [])
R['C1 explicit recall: separate population, labelled (D2)'] = dict(ok=bool(nev) and all(r.get('evidence', {}).get('status') in ('machine-derived', 'undeclared') for r in nev)
    and all('evidence' not in r for r in er['results']) and all(r['provenance']['source'] not in ('dialogue:machine', 'dialogue:robot') for r in er['results']),
    evidence_results=[r['provenance']['title'] for r in er['results']], not_evidence_results=[(r['provenance']['source'], r['evidence']['status'], r['evidence']['route']) for r in nev],
    default_recall_has_no_not_evidence_key=all('not_evidence' not in t[p + ' ' + json.dumps(d)] for p, d in POSTS if d.get('mode') == 'recall'))
lab_t = {x['passage']: x.get('evidence') for x in t['passages']['passages']}; lab_k = {x['passage']: x.get('evidence') for x in k['passages']['passages']}
R['C1 listing: conserved passages listed, labelled only when not evidence'] = dict(ok=all(lab_t[p] is None for p in lab_k) and all(v is None for v in lab_k.values())
    and sorted(v['status'] for p, v in lab_t.items() if v) == ['machine-derived', 'machine-derived', 'undeclared', 'undeclared'],
    labelled=[v for v in lab_t.values() if v], control_labels=[v for v in lab_k.values() if v])
pv = {p: (v.get('evidence'), v.get('provenance', {}).get('source')) for p, v in t['passage views'].items()}
R['C7 passage views: provenance unchanged, label separate'] = dict(ok={p for p, (e, _) in pv.items() if e} == {p for p, v in lab_t.items() if v}
    and all(json.dumps(norm(t['passage views'][p]), sort_keys=True) == json.dumps(norm(k['passage views'][p]), sort_keys=True) for p in k['passage views']),
    labelled_views={p: e for p, (e, s) in pv.items() if e}, shared_views_identical=all(json.dumps(norm(t['passage views'][p]), sort_keys=True) == json.dumps(norm(k['passage views'][p]), sort_keys=True) for p in k['passage views']))
ct, ck = t['capacity']['personal'], k['capacity']['personal']
R['C2 capacity: experiential word occurrences equal; not-evidence labelled'] = dict(ok=ct['word_occurrences'] == ck['word_occurrences'] and ct.get('word_occurrences_not_evidence', 0) > 0 and 'word_occurrences_not_evidence' not in ck,
    T=dict(word_occurrences=ct['word_occurrences'], not_evidence=ct.get('word_occurrences_not_evidence')), K=dict(word_occurrences=ck['word_occurrences']))
R['all_pass'] = all(v['ok'] for v in R.values())
for k_, v in R.items(): print(k_, v if not isinstance(v, dict) else ('PASS' if v['ok'] else 'FAIL'), json.dumps(v, default=str)[:260] if isinstance(v, dict) else '')
R['designation'] = DESIGNATION or 'operational'
json.dump(dict(results=R, raw_T=t, raw_K=k), open(OUTJ, 'w'), indent=1, default=str)
