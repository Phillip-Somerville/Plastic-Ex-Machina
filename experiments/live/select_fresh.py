"""Registered selection of fresh material for live-ingestion Part II (deterministic; selection only, no scoring).
Rule: Project Gutenberg English Text items, LoCC PR or PS, subject containing 'Fiction', a single named author;
excluding every PEM source and every author of one (corpus/register.json), and every work and author among the
morphic study's 130 candidates (read once, only to exclude them, preserving that study's independence); one work per
author; ordered by sha256('pem-live-2026-12-30:' + id). Candidates are taken in that order (spares replace fetch or
length failures, in order): the first 6 usable works are RELEVANT, the next 6 UNRELATED, the next 2 DRY-RUN (used only
by the engineering checks).
Usage: python3 select_fresh.py CATALOG_CSV PEM_REGISTER MORPHIC_CANDIDATES OUT_JSON"""
import csv, hashlib, json, re, sys
cat, reg, mor, out = sys.argv[1:5]
pem = json.load(open(reg))['register']
pem_ids = {int(m.group(1)) for x in pem for m in [re.search(r'pg(\d+)', x['id'])] if m}
pem_auth = {x['author'].split(',')[0].strip().lower() for x in pem if x.get('author')}
mc = json.load(open(mor))['candidates']; mor_ids = {x['id'] for x in mc}; mor_auth = {x['author'].split(',')[0].strip().lower() for x in mc}
rows = []
for r in csv.DictReader(open(cat, encoding='utf-8')):
    try: i = int(r['Text#'])
    except Exception: continue
    a = r['Authors'].strip()
    if r['Type'] != 'Text' or r['Language'] != 'en' or i in pem_ids or i in mor_ids: continue
    if not re.match(r'^(PR|PS)', r['LoCC'] or '') or 'Fiction' not in r['Subjects']: continue
    if not a or ';' in a or 'Anonymous' in a or 'Various' in a: continue
    s = a.split(',')[0].strip().lower()
    if s in pem_auth or s in mor_auth: continue
    rows.append((hashlib.sha256(f'pem-live-2026-12-30:{i}'.encode()).hexdigest(), i, a, r['Title']))
rows.sort(); seen = set(); pick = []
for h, i, a, t in rows:
    if a in seen: continue
    seen.add(a); pick.append({'id': i, 'author': a, 'title': t.replace('\n', ' ')})
    if len(pick) == 40: break
json.dump({'rule': __doc__, 'eligible': len(rows), 'candidates': pick}, open(out, 'w'), indent=1); print(len(rows), 'eligible;', len(pick), 'candidates')
