"""Registered preparation of the fresh material into literal passages (deterministic; no scoring).
For each candidate in order: the text between the Project Gutenberg START and END markers, with '\r' removed, is split
into blocks at blank lines (a line holding only whitespace). Front matter is skipped up to the first block of at least
40 words (word = [A-Za-z]+). From there consecutive blocks, each with trailing whitespace stripped, are joined by one
blank line into a passage until it holds at least 1,000 words; passages are taken until the work has given 25,000
words. A work giving fewer than 25,000 words is skipped. The passage literal is ingested exactly as prepared.
Usage: python3 prepare_fresh.py CANDIDATES_JSON RAW_DIR OUT_JSON"""
import json, re, sys, hashlib, os
cand, raw, out = sys.argv[1:4]; W = re.compile(r'[A-Za-z]+')
def body(t):
    s = re.search(r'\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n', t); e = re.search(r'\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG', t)
    return t[s.end():e.start()] if s and e else None
works = []; plan = [('relevant', 6), ('unrelated', 6), ('dryrun', 2)]
for x in json.load(open(cand))['candidates']:
    p = os.path.join(raw, f"pg{x['id']}.txt")
    if not os.path.exists(p) or os.path.getsize(p) < 1000: continue
    b = body(open(p, encoding='utf-8', errors='replace').read().replace('\r', ''))
    if b is None: continue
    blocks = [bl.rstrip() for bl in re.split(r'\n[ \t]*\n', b)]; blocks = [bl for bl in blocks if bl.strip()]
    k = next((j for j, bl in enumerate(blocks) if len(W.findall(bl)) >= 40), None)
    if k is None: continue
    passages, cur, total = [], [], 0
    for bl in blocks[k:]:
        cur.append(bl.strip('\n'))
        if sum(len(W.findall(c)) for c in cur) >= 1000:
            lit = '\n\n'.join(cur); passages.append(lit); total += len(W.findall(lit)); cur = []
            if total >= 25000: break
    if total < 25000: continue
    role = next((r for r, n in plan if sum(1 for w in works if w['role'] == r) < n), None)
    if role is None: break
    works.append(dict(role=role, id=x['id'], author=x['author'], title=x['title'], words=total, passages=passages,
                      sha256=[hashlib.sha256(q.encode()).hexdigest() for q in passages]))
json.dump(works, open(out, 'w')); man = [{k: w[k] for k in ('role', 'id', 'author', 'title', 'words')} | dict(n_passages=len(w['passages'])) for w in works]
print(json.dumps(man, indent=1)); print('material sha256', hashlib.sha256(open(out, 'rb').read()).hexdigest())
