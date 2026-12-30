"""Registered passage lists (deterministic; no scoring). Part I: the 126 education test passages in their registered
(rowid) order, and the 115 sealed unrelated-control passages (validation, sources disjoint from the test sources) in
their registered order, each as its conserved literal. Part II: the fresh material's relevant and unrelated works in
selection order, passages in reading order. Dry run (engineering checks only): the first 6 validation passages whose
source is a test source (so outside both registered pools), and the first 8 passages of each dry-run work.
Usage: python3 make_lists.py MATERIAL_JSON OUT_DIR"""
import os, sys, json, sqlite3, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'estate'))
import store
MAT, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); GEN2 = '/home/claude/estates/education-gen2'
E = store.Estate(GEN2); rows = E.lit.execute('SELECT id, split, source, item FROM passage ORDER BY rowid').fetchall()
test = [r for r in rows if r[1] == 'test']; tsrc = {r[2] for r in test}
unrel = [r for r in rows if r[1] == 'validation' and r[2] not in tsrc]; dry1 = [r for r in rows if r[1] == 'validation' and r[2] in tsrc][:6]
edu = lambda rs: [dict(tag=r[0], title=f'live check: {r[3]}', source='live:' + r[2], text=E.literal(r[0])) for r in rs]
mat = json.load(open(MAT)); work = lambda role: [w for w in mat if w['role'] == role]
fresh = lambda ws, n=None: [dict(tag=f"pg{w['id']}/{j}", title=f"{w['title']} ({j + 1})", source=f"gutenberg:{w['id']}", text=t) for w in ws for j, t in enumerate(w['passages'][:n])]
lists = dict(partI_test=edu(test), partI_unrel=edu(unrel), partII_rel=fresh(work('relevant')), partII_unrel=fresh(work('unrelated')),
             dry_I=edu(dry1), dry_II_rel=fresh(work('dryrun')[:1], 8), dry_II_unrel=fresh(work('dryrun')[1:], 8))
man = {}
for k, v in lists.items():
    p = os.path.join(OUT, k + '.json'); json.dump(v, open(p, 'w')); man[k] = dict(passages=len(v), sha256=hashlib.sha256(open(p, 'rb').read()).hexdigest())
json.dump(man, open(os.path.join(OUT, 'lists_manifest.json'), 'w'), indent=1); print(json.dumps(man, indent=1))
