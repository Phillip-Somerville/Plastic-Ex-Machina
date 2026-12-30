"""Stage A, step 3: fetch, extract and normalise the education corpus.

Reads register.json (with its fixed split) and writes passages.jsonl: one coherent passage per line with
source, domain, split, licence, URL, revision or commit, word count and SHA-256. Raw downloads are cached.

Usage: python3 fetch.py REGISTER_JSON RAW_DIR OUT_JSONL
"""
import json, sys, os, re, time, random, hashlib, unicodedata, uuid, glob, urllib.request
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wm

REG, RAW, OUT = sys.argv[1:4]
reg = json.load(open(REG))['register']
NS = uuid.UUID('6f0c8f3e-5a1b-4c2d-9e7f-1a2b3c4d5e6f')
PASSAGE_WORDS = 1500

def normalise(t):
    t = unicodedata.normalize('NFC', t)
    t = t.replace('\r\n', '\n').replace('\r', '\n')
    t = re.sub(r'[\u2018\u2019\u201b\u2032]', "'", t); t = re.sub(r'[\u201c\u201d\u201f\u2033]', '"', t)
    t = t.replace('\u2014', ' -- ').replace('\u2013', '-').replace('\u2026', '...').replace('\u00a0', ' ')
    t = re.sub(r'https?://\S+|www\.\S+', ' <URL> ', t)
    t = re.sub(r'\[(Illustration|Footnote|Sidenote)[^\]]*\]', ' ', t, flags=re.I)
    t = re.sub(r'\[\d+\]', '', t)
    t = re.sub(r'\(\s*[;,]\s*', '(', t); t = re.sub(r'\(\s*\)', '', t)
    return t

def paragraphs(t):
    t = re.sub(r'(\w)-\n(\w)', r'\1\2', t)  # rejoin hyphenated line breaks
    out = []
    for p in re.split(r'\n\s*\n', t):
        p = ' '.join(p.split())
        if len(p.split()) >= 5 and not re.fullmatch(r'[\W\d_]+', p): out.append(p)
    return out

def chunk(paras, target):
    """Group consecutive paragraphs into passages of about PASSAGE_WORDS, up to target words in total."""
    out, cur, n, tot = [], [], 0, 0
    for p in paras:
        w = len(p.split())
        if tot + w > target and tot > 0.6 * target: break
        cur.append(p); n += w; tot += w
        if n >= PASSAGE_WORDS: out.append('\n\n'.join(cur)); cur, n = [], 0
    if cur and (n >= 150 or not out): out.append('\n\n'.join(cur))
    elif cur: out[-1] += '\n\n' + '\n\n'.join(cur)
    return out

def get(url, path):
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={'User-Agent': wm.UA})
        with urllib.request.urlopen(req, timeout=120) as r: data = r.read()
        open(path, 'wb').write(data); time.sleep(2)
    return open(path, encoding='utf-8', errors='replace').read()

def hsplit(key):  # stable 80/10/10 per item
    h = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % 10
    return 'test' if h == 0 else ('validation' if h == 1 else 'train')

out = open(OUT, 'w', encoding='utf-8'); stats = {}
def emit(src, texts, split, item=None, extra=None):
    for i, t in enumerate(texts):
        t = t.strip(); w = len(t.split())
        if w < 60: continue
        key = f"{src['id']}|{item or ''}|{i}"
        rec = dict(id=str(uuid.uuid5(NS, key)), source=src['id'], item=item, domain=src['domain'], family=src['family'],
                   split=split, licence=src['licence'], url=src['url'], author=src['author'], title=src['title'],
                   words=w, sha256=hashlib.sha256(t.encode()).hexdigest(), text=t)
        if extra: rec.update(extra)
        out.write(json.dumps(rec, ensure_ascii=False) + '\n')
        stats[src['id']] = stats.get(src['id'], 0) + w
    out.flush()

def gutenberg(src):
    n = src['id'][2:]
    t = get(src['url'], f'{RAW}/gutenberg/pg{n}.txt')
    a = re.search(r'\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n', t); b = re.search(r'\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG', t)
    body = t[a.end() if a else 0: b.start() if b else len(t)]
    paras = [p for p in paragraphs(normalise(body)) if not re.match(r'(?i)^(contents|index|transcriber|produced by|footnotes?)\b', p)]
    if not paras: return
    # two coherent extracts, starting 20% and 60% of the way through, each at a paragraph boundary
    half = src['words'] // 2; texts = []
    for frac in (0.2, 0.6):
        s = int(len(paras) * frac)
        while s < len(paras) - 1 and paras[s][:1].islower(): s += 1
        texts += chunk(paras[s:], half)
    emit(src, texts, src['split'], extra=dict(gutenberg_id=int(n)))

def wiki_titles(site, titles, cap, src_of, split_of):
    got = wm.fetch_many(site, titles)
    for t in titles:
        r = got.get(t)
        if not r: print('  missing', site, t, flush=True); continue
        src = src_of(t)
        paras = paragraphs(normalise(r['text']))
        emit(src, chunk(paras, cap), split_of(t), item=r['title'], extra=dict(revid=r['revid'], rev_timestamp=r['timestamp'], url=r['url']))

def cnxml_text(path):
    try: root = ET.parse(path).getroot()
    except ET.ParseError: return '', ''
    def local(e): return e.tag.split('}')[-1]
    title = ''
    for e in root.iter():
        if local(e) == 'title': title = ''.join(e.itertext()).strip(); break
    paras = []
    def walk(e):
        tag = local(e)
        if tag in ('math', 'equation'): return ' <FORMULA> '
        if tag in ('media', 'figure', 'table', 'exercise', 'glossary', 'metadata', 'code'): return ''
        s = e.text or ''
        for c in e: s += walk(c) + (c.tail or '')
        if tag in ('para', 'item', 'title') and len(s.split()) >= 5: paras.append(' '.join(s.split())); return ''
        return s
    walk(root)
    return title, '\n\n'.join(paras)

def openstax(src):
    repo = src['id'][3:]; mods = sorted(glob.glob(f'{RAW}/openstax/{repo}/modules/*/index.cnxml'))
    rng = random.Random(repo); rng.shuffle(mods); got = 0
    per_item = src['split'] == 'per-item'
    for m in mods:
        if got >= src['words']: break
        title, txt = cnxml_text(m)
        paras = paragraphs(normalise(txt))
        if sum(len(p.split()) for p in paras) < 300: continue
        mid = m.split('/')[-2]
        texts = chunk(paras, min(4000, src['words'] - got))
        emit(src, texts, hsplit(src['id'] + mid) if per_item else src['split'], item=f'{mid} {title}', extra=dict(commit=src['commit']))
        got += sum(len(t.split()) for t in texts)

def brown(src):
    import nltk; nltk.data.path.insert(0, os.environ.get('NLTK_DATA', 'nd'))
    from nltk.corpus import brown as B
    cat = src['id'].split(':')[1]; fids = sorted(B.fileids(categories=cat)); random.Random(cat).shuffle(fids)
    def detok(ws):
        s = ' '.join(ws)
        s = re.sub(r' ([.,;:?!)\]\'])', r'\1', s).replace('( ', '(').replace("`` ", '"').replace(" ''", '"').replace('``', '"').replace("''", '"')
        return s
    got = 0
    for f in fids:
        if got >= src['words']: break
        paras = [detok([w for s in p for w in s]) for p in B.paras(f)]
        texts = chunk(paragraphs(normalise('\n\n'.join(paras))), src['words'] - got)
        emit(src, texts, src['split'], item=f); got += sum(len(t.split()) for t in texts)

def wikibooks_book(src):
    pfx = src['title'] + '/'
    titles = [t for t in wm.prefix('en.wikibooks.org', pfx, 500)
              if not re.search(r'(?i)/(authors?|archives?|print version|contents|about|introduction to this book|license|contributors?|glossary|index|references)\b', t)]
    got = wm.fetch_many('en.wikibooks.org', titles); total = 0
    for t in titles:
        r = got.get(t)
        if not r or total >= src['words']: continue
        texts = chunk(paragraphs(normalise(r['text'])), src['words'] - total)
        emit(src, texts, src['split'], item=r['title'], extra=dict(revid=r['revid'], rev_timestamp=r['timestamp'], url=r['url']))
        total += sum(len(x.split()) for x in texts)

def sampled_pages(src, site, titles):
    rng = random.Random(src['id']); rng.shuffle(titles); total = 0
    for i in range(0, len(titles), 50):
        if total >= src['words']: break
        got = wm.fetch_many(site, titles[i:i + 50])
        for t in titles[i:i + 50]:
            r = got.get(t)
            if not r or total >= src['words']: continue
            paras = paragraphs(normalise(r['text']))
            if sum(len(p.split()) for p in paras) < 120: continue
            texts = chunk(paras, min(3000, src['words'] - total))
            emit(src, texts, hsplit(src['id'] + r['title']), item=r['title'], extra=dict(revid=r['revid'], rev_timestamp=r['timestamp'], url=r['url']))
            total += sum(len(x.split()) for x in texts)

os.makedirs(f'{RAW}/gutenberg', exist_ok=True)
t0 = time.time()
for src in reg:
    if src['family'] == 'gutenberg':
        try: gutenberg(src)
        except Exception as e: print('  FAILED', src['id'], e, flush=True)
    elif src['family'] == 'openstax': openstax(src)
    elif src['family'] == 'brown': brown(src)
print('gutenberg, openstax, brown done', round(time.time() - t0), flush=True)
for dom in sorted({r['domain'] for r in reg if r['family'] == 'wikipedia'}):
    srcs = {r['title']: r for r in reg if r['family'] == 'wikipedia' and r['domain'] == dom}
    wiki_titles('en.wikipedia.org', list(srcs), list(srcs.values())[0]['words'], lambda t: srcs[t], lambda t: srcs[t]['split'])
    print('wikipedia', dom, 'done', round(time.time() - t0), flush=True)
for src in reg:
    if src['family'] == 'wikibooks' and src['id'] != 'wb:Cookbook':
        wikibooks_book(src); print(src['id'], 'done', stats.get(src['id'], 0), flush=True)
cb = next(r for r in reg if r['id'] == 'wb:Cookbook')
cook = [t for t in wm.category('en.wikibooks.org', 'Category:Recipes', 1500, ns=102)]
if len(cook) < 100: cook = wm.prefix('en.wikibooks.org', '', 500, ns=102)
sampled_pages(cb, 'en.wikibooks.org', cook); print('cookbook done', stats.get('wb:Cookbook', 0), flush=True)
for src in reg:
    if src['family'] == 'wikinews':
        cat = 'Category:Interviews' if src['id'] == 'wn:Interviews' else 'Category:Published'
        titles = wm.category('en.wikinews.org', cat, 600 if src['id'] == 'wn:Interviews' else 1500)
        sampled_pages(src, 'en.wikinews.org', titles); print(src['id'], 'done', stats.get(src['id'], 0), flush=True)
json.dump(stats, open(OUT + '.stats.json', 'w'), indent=1)
print('ALL', sum(stats.values()), 'words', round(time.time() - t0), 's', flush=True)
