"""Live-ingestion structural engineering checks (scratch estates; synthetic or dry-run text only; no endpoint).
S1 the duplicate exception is confined to designated experimental estates; S2 the operational pathway after the guard
is unchanged; S3 prospective integrity of live type symbols. Usage: python3 gates_live.py WORK OUT_JSON"""
import os, sys, json, subprocess, sqlite3
HERE = os.path.dirname(os.path.abspath(__file__)); EST = os.path.join(HERE, '..', '..', 'estate'); sys.path.insert(0, EST)
WORK, OUTJ = sys.argv[1:3]; os.makedirs(WORK, exist_ok=False)
NL = '/home/claude/stageA/nltk_data'; GEN2 = '/home/claude/estates/education-gen2'
import nltk; nltk.data.path.insert(0, NL)
import generation as GEN, store
from ingest import Machine
R = {}
def done(k, ok, **kw): R[k] = dict(ok=bool(ok), **kw); print(k, 'PASS' if ok else 'FAIL', json.dumps(kw, default=str)[:240], flush=True)
model, _ = GEN.load_operational(GEN2)
E = store.Estate(GEN2); pid0 = E.lit.execute("SELECT id FROM passage WHERE split='validation' ORDER BY rowid LIMIT 1").fetchone()[0]; edu_text = E.literal(pid0)
Machine.create_personal(f'{WORK}/ordinary', GEN2); Machine.create_experimental(f'{WORK}/experimental', GEN2, 'live-ingestion-2026-12-30')
mo = Machine(GEN2, f'{WORK}/ordinary', NL, model=model); mx = Machine(GEN2, f'{WORK}/experimental', NL, model=model)
try: mo.ingest(edu_text, allow_education_duplicate=True); refused_ordinary = False
except PermissionError: refused_ordinary = True
d_default = mx.ingest(edu_text)
r_exc = mx.ingest(edu_text, allow_education_duplicate=True)
d_personal = mx.ingest(edu_text, allow_education_duplicate=True)
ev = [json.loads(d) for (d,) in mx.per.lit.execute("SELECT details FROM event WHERE kind='ingest'")]
done('S1a ordinary estate cannot use the exception', refused_ordinary)
done('S1b experimental estate refuses education duplicates by default', d_default.get('status') == 'duplicate', result=d_default)
done('S1c the exception ingests and is logged in the event', r_exc.get('status') == 'ingested' and ev and ev[-1].get('education_duplicate_exception', {}).get('education_duplicate_of') == pid0, logged=ev[-1].get('education_duplicate_exception') if ev else None)
done('S1d personal duplicate guard retained under the exception', d_personal.get('status') == 'duplicate', result=d_personal)
env = dict(os.environ, PEM_EDUCATION=GEN2, PEM_PERSONAL=f'{WORK}/experimental', PEM_NLTK=NL)
open(f'{WORK}/cli.txt', 'w').write('A gull circled the jetty twice and settled on a post.')
cli = subprocess.run([sys.executable, os.path.join(EST, 'pem.py'), 'ingest', f'{WORK}/experimental', f'{WORK}/cli.txt'], env=env, capture_output=True, text=True, timeout=600)
srv = subprocess.run([sys.executable, os.path.join(HERE, '..', '..', 'app', 'server.py'), '--education', GEN2, '--personal', f'{WORK}/experimental', '--nltk', NL, '--port', '8097'], capture_output=True, text=True, timeout=600)
done('S1e command line refuses an experimental estate', cli.returncode != 0 and 'experimental estate' in (cli.stderr + cli.stdout), tail=(cli.stderr or cli.stdout)[-160:])
done('S1f server refuses an experimental estate', srv.returncode != 0 and 'experimental estate' in (srv.stderr + srv.stdout), tail=(srv.stderr or srv.stdout)[-160:])
# S2 the same non-duplicate text through an ordinary and an experimental estate: identical threads, counts and surprise
txt = 'The barge drifted under the willows at noon.\n\nA heron watched it pass, then lifted slowly over the reeds and was gone.'
Machine.create_personal(f'{WORK}/s2-ordinary', GEN2); Machine.create_experimental(f'{WORK}/s2-experimental', GEN2, 'live-ingestion-2026-12-30')   # equal prior state
mo = Machine(GEN2, f'{WORK}/s2-ordinary', NL, model=model); mx = Machine(GEN2, f'{WORK}/s2-experimental', NL, model=model)
a = mo.ingest(txt, title='s2'); b = mx.ingest(txt, title='s2')
def thread(m, pid):
    lexf = dict(m.per.asc.execute('SELECT id, form FROM lexeme')); symf = {i: (s, y) for i, s, y in m.per.asc.execute('SELECT id, sem, syn FROM symbol')}
    r = m.per.asc.execute('SELECT lex, occ_symbols, type_symbols, align, n_tokens, aligned_share FROM thread WHERE passage=?', (pid,)).fetchone()
    return [lexf[i] for i in store.unpack_ints(r[0])], [symf[i] for i in store.unpack_ints(r[1])], [symf[i] for i in store.unpack_ints(r[2])], list(store.unpack_ints(r[3])), r[4], r[5]
same = thread(mo, a['passage']) == thread(mx, b['passage'])
strip = lambda r: {k: v for k, v in r.items() if k not in ('passage', 'seconds', 'provenance')}
done('S2 operational pathway unchanged after the guard', same and strip(a) == strip(b) and a['surprise']['per_token'] == b['surprise']['per_token'], threads_identical=same, reports_identical=strip(a) == strip(b))
# S3 prospective integrity: a live type symbol is a function of its word alone (prefixes give identical symbols)
paras = mx.tokens(txt); flat, so, st, _ = mx.classify(paras); okp = True
for n in range(1, len(paras[0]) + 1):
    f2, _, s2, _ = mx.classify([paras[0][:n]]); okp &= s2[:n] == st[:n]
done('S3 live type symbols do not depend on later tokens', okp and all(mx.type_symbol(w) == z for w, z in zip(flat, st)), tokens=len(flat))
R['all_pass'] = all(v['ok'] for v in R.values() if isinstance(v, dict)); json.dump(R, open(OUTJ, 'w'), indent=1, default=str); print('ALL PASS' if R['all_pass'] else 'FAILURES')
