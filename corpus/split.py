"""Stage A, step 2: fix the held-out split before any model sees text.

Whole works go to validation or test, about 10% of each domain's planned words apiece, stratified by
domain; all works of one author share a partition. Sources made of many independently written articles
(Wikinews samples, the Wikibooks Cookbook sample, the two OpenStax mathematics books) are split per
article or module at extraction time, by a stable hash, 80/10/10.

Usage: python3 split.py REGISTER_JSON   (writes the split into the register and prints a checksum)
"""
import json, sys, random, hashlib, collections

R = sys.argv[1]
d = json.load(open(R)); reg = d['register']
PER_ITEM = {'wn:Interviews', 'wn:Published', 'wb:Cookbook', 'os:osbooks-prealgebra-bundle', 'os:osbooks-introductory-statistics-bundle'}
def author_key(r):
    if r['family'] == 'gutenberg': return 'au:' + r['author'].split(',')[0].strip().lower()
    return 'src:' + r['id']
groups = collections.defaultdict(list)
for r in reg:
    if r['id'] in PER_ITEM: r['split'] = 'per-item'; continue
    groups[author_key(r)].append(r)
rng = random.Random(20261229)
bydom = collections.defaultdict(list)
for k, rs in sorted(groups.items()):
    dom = collections.Counter(r['domain'] for r in rs).most_common(1)[0][0]
    bydom[dom].append((k, rs))
for dom, gs in sorted(bydom.items()):
    total = sum(r['words'] for r in reg if r['domain'] == dom)
    rng.shuffle(gs)
    got = {'test': 0, 'validation': 0}
    for k, rs in gs:
        w = sum(r['words'] for r in rs)
        part = 'train'
        for p in ('test', 'validation'):
            if got[p] + w <= 0.11 * total and got[p] < 0.09 * total:
                part = p; got[p] += w; break
        for r in rs: r['split'] = part
d['split_rule'] = __doc__.strip().split('\n\n')[1]
d['split_seed'] = 20261229
json.dump(d, open(R, 'w'), indent=1, ensure_ascii=False)
tab = collections.defaultdict(collections.Counter)
for r in reg: tab[r['domain']][r['split']] += r['words']
for dom, c in sorted(tab.items()):
    t = sum(c.values()); print(f'{dom:12s} ' + '  '.join(f'{p} {c[p]/t:5.1%}' for p in ('train', 'validation', 'test', 'per-item')))
held = [(r['split'], r['domain'], r['id'], r['title'][:50]) for r in reg if r['split'] in ('validation', 'test')]
for h in sorted(held): print(*h, sep=' | ')
print('split sha256', hashlib.sha256(json.dumps([(r['id'], r['split']) for r in reg]).encode()).hexdigest())
