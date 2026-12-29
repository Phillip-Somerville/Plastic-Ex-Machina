"""Freeze the inherited education estate (end of stage A): record benchmark results and the inherited and control
models, verify everything exactly, set it frozen, and write FROZEN.json with the SHA-256 of every file.
Usage: python3 freeze_education.py ESTATE RESULTS_JSON..."""
import sys, os, json, hashlib, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store, estate_io as X
ROOT = sys.argv[1]; E = store.Estate(ROOT)
for p in sys.argv[2:]:
    r = json.load(open(p)); blob = json.dumps(r, sort_keys=True, ensure_ascii=False)
    E.asc.execute('INSERT INTO benchmark VALUES(?,?,?,?,?)', (os.path.basename(p), 'education-v1', store.now(), hashlib.sha256(blob.encode()).hexdigest(), blob))
v = X.verify(ROOT)
if not v['ok']: raise SystemExit('verification failed: ' + json.dumps(v)[:500])
est = E.meta('literal', 'estate'); est.update(frozen=True, frozen_at=store.now(), inherited_model='neural/spr_type_s0_n3000', comparative_control='neural/control_type_s1_n3000',
                                             verification=dict(certificates=v['units'], passages=v['passages'], postings_equal_recount=v['postings_equal']))
E.meta('literal', 'estate', est); E.meta('associative', 'estate', est); E.log('freeze', generation='education-v1')
E.lit.commit(); E.asc.commit()
for c in (E.lit, E.asc): c.execute('PRAGMA wal_checkpoint(TRUNCATE)'); c.execute('PRAGMA journal_mode=DELETE'); c.commit()
E.lit.close(); E.asc.close()
files = {os.path.relpath(f, ROOT): hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in sorted(glob.glob(ROOT + '/**', recursive=True)) if os.path.isfile(f) and not f.endswith(('-wal', '-shm', 'FROZEN.json'))}
json.dump(dict(generation='education-v1', frozen_at=est['frozen_at'], files=files, verification=est['verification']), open(ROOT + '/FROZEN.json', 'w'), indent=1)
print(json.dumps(dict(frozen=True, files=len(files), verification=est['verification'])))
