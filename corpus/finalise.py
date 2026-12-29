"""Stage A, steps 4 and 6: deduplicate, flag the replay reserve, and report the corpus.

Exact duplicates (same SHA-256) and near duplicates (Jaccard similarity of word 8-gram shingles >= 0.5
against an earlier passage) are removed. A stratified 10% of training passages is flagged as the replay
reserve for Version 0.2. Writes corpus.jsonl and corpus_report.json.

Usage: python3 finalise.py PASSAGES_JSONL REGISTER_JSON OUT_DIR
"""
import json, sys, collections, random, hashlib, re

P, R, OUT = sys.argv[1:4]
rs = [json.loads(l) for f in P.split(',') for l in open(f, encoding='utf-8')]
CLEAN = re.compile(r'\[Pg ?\d+\]|"\s*>|\bpg\d+\b|\{\{[^}]*\}\}')
for r in rs:
    t = re.sub(r'[ \t]+', ' ', CLEAN.sub('', r['text'])).strip()
    if t != r['text']: r['text'] = t; r['words'] = len(t.split()); r['sha256'] = hashlib.sha256(t.encode()).hexdigest()
reg = {r['id']: r for r in json.load(open(R))['register']}
seen, keep, dropped = set(), [], collections.Counter()
index = collections.defaultdict(set); sh = []
def shingles(t):
    w = re.findall(r"[a-z0-9']+", t.lower()); return {' '.join(w[i:i + 8]) for i in range(max(0, len(w) - 7))}
for r in rs:
    if r['sha256'] in seen: dropped['exact'] += 1; continue
    s = shingles(r['text']); cand = collections.Counter()
    for g in list(s)[:400]:
        for j in index[g]: cand[j] += 1
    dup = False
    for j, _ in cand.most_common(5):
        if len(s & sh[j]) / max(1, len(s | sh[j])) >= 0.5: dup = True; break
    if dup: dropped['near'] += 1; continue
    seen.add(r['sha256']); k = len(keep); keep.append(r); sh.append(s)
    for g in s: index[g].add(k)
rng = random.Random(20261229)
for dom in sorted({r['domain'] for r in keep}):
    tr = [r for r in keep if r['domain'] == dom and r['split'] == 'train']
    for r in rng.sample(tr, max(1, round(0.1 * len(tr)))): r['replay'] = True
for r in keep: r.setdefault('replay', False)
with open(f'{OUT}/corpus.jsonl', 'w', encoding='utf-8') as f:
    for r in keep: f.write(json.dumps(r, ensure_ascii=False) + '\n')
tab = collections.defaultdict(collections.Counter); fam = collections.Counter(); lic = collections.Counter(); au = collections.Counter()
for r in keep:
    tab[r['domain']][r['split']] += r['words']; fam[r['family']] += r['words']; lic[r['licence']] += r['words']
    if r['family'] == 'gutenberg': au[r['author'].split(',')[0]] += r['words']
tot = sum(r['words'] for r in keep); train = sum(r['words'] for r in keep if r['split'] == 'train')
rep = dict(passages=len(keep), words=tot, train_words=train, dropped=dict(dropped),
           replay_words=sum(r['words'] for r in keep if r['replay']),
           by_domain={d: dict(c, total=sum(c.values()), share_of_train=round(c['train'] / train, 4)) for d, c in sorted(tab.items())},
           by_family=dict(fam), by_licence=dict(lic), max_author=au.most_common(5),
           missing_sources=sorted(set(reg) - {r['source'] for r in keep}),
           checksum=hashlib.sha256(''.join(r['sha256'] for r in keep).encode()).hexdigest())
json.dump(rep, open(f'{OUT}/corpus_report.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps(rep, indent=1, ensure_ascii=False))
