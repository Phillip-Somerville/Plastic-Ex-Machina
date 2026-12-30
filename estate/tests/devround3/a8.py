"""A8 rerun: every route on the pre-change code (fd149d3 worktree) against the corrected code, operational designation,
separate scratch restores of checkpoint 2. GET routes must be byte-identical; anticipation equal apart from the estate identity."""
import json, sys, subprocess, time, urllib.request, signal, os
sys.path.insert(0, '/home/claude/plastic-ex-machina/estate'); import estate_io as X
W = sys.argv[1]; os.makedirs(W)
for n in ('old', 'new'): X.restore('/home/claude/estates/exports/personal-2026-12-31-humpty-dumpty.pex', f'{W}/{n}')
def serve(code, root, port):
    p = subprocess.Popen([sys.executable, f'{code}/app/server.py', '--education', 'operational', '--personal', root, '--nltk', '/home/claude/stageA/nltk_data', '--port', str(port)], stdout=open(root + '.log', 'w'), stderr=subprocess.STDOUT)
    for _ in range(240):
        if p.poll() is not None: raise RuntimeError(root)
        try: urllib.request.urlopen(f'http://localhost:{port}/api/status'); return p
        except Exception: time.sleep(1)
po = serve('/home/claude/devB/code-fd149d3', f'{W}/old', 8321); pn = serve('/home/claude/plastic-ex-machina', f'{W}/new', 8322)
get = lambda port, path: urllib.request.urlopen(f'http://localhost:{port}{path}').read()
post = lambda port, path, d: urllib.request.urlopen(urllib.request.Request(f'http://localhost:{port}{path}', data=json.dumps(d).encode(), headers={'Content-Type': 'application/json'})).read()
try:
    p0 = json.loads(get(8321, '/api/passages?estate=personal'))['passages'][0]['passage']
    routes = ['/', '/api/status', '/api/questions', '/api/symbols', '/api/associate?word=toves', '/api/associate?word=rath', '/api/passages?estate=personal', '/api/passages?estate=education&q=heron',
              f'/api/passage/{p0}', f'/api/history/{p0}', '/api/unit?form=toves', '/api/capacity', '/api/verify', '/api/turns', '/api/anticipate/status']
    res = {r: get(8321, r) == get(8322, r) for r in routes}
    conv = {}
    for d in (dict(mode='recall', text='toves wabe'), dict(mode='ask', text='rath?'), dict(mode='repair', text='the slithy ___ did gyre')):
        a, b = json.loads(post(8321, '/api/converse', d)), json.loads(post(8322, '/api/converse', d))
        strip = lambda r: json.dumps({k: v for k, v in r.items() if k not in ('turn', 'operator_turn', 'conversation')}, sort_keys=True)
        conv[d['mode']] = strip(a) == strip(b)
    ant = {}
    for c in ("’Twas brillig, and the slithy", 'A rath is a sort of green', 'The farmer fed the green', 'Beware the'):
        a, b = json.loads(post(8321, '/api/anticipate', dict(context=c))), json.loads(post(8322, '/api/anticipate', dict(context=c)))
        for x in (a, b): x['provenance'].pop('anticipation_id'); x['provenance']['evidence'].pop('estate_identity')
        same = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
        ties = same or all({k: v for k, v in s.items() if k != 'literals'} == {k: v for k, v in t.items() if k != 'literals'} and [l['conditional'] for l in s['literals']] == [l['conditional'] for l in t['literals']] for s, t in zip(a['symbols'], b['symbols']))
        ant[c] = 'identical' if same else ('tie-order only (Version 0.1 set order, both processes)' if ties else 'other')
finally:
    for p in (po, pn): p.send_signal(signal.SIGTERM); p.wait(30)
out = dict(get_routes=res, all_get_identical=all(res.values()), converse_identical=conv, anticipate=ant,
           ok=all(res.values()) and all(conv.values()) and all(v != 'other' for v in ant.values()))
print(json.dumps(out, indent=1)); json.dump(out, open(sys.argv[2], 'w'), indent=1)
