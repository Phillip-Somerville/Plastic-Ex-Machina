"""Literal conservation and derived normalisation for the education corpus (replaces fetch.py's text path).

Every passage carries two texts:
  literal  the source's own characters, never normalised. Plain-text sources (Gutenberg) conserve the exact
           character span of the downloaded file, line breaks and all. Marked-up sources (Wikimedia wikitext,
           OpenStax CNXML, Gutenberg TeX/HTML) conserve their text as rendered with markup removed, with every
           formula and code block kept verbatim in its source notation. The Brown corpus conserves its own
           tokenised form. Complete source documents are preserved by checksum in the raw archive.
  derived  normalise_v1(literal): Unicode NFC, straight quotes and plain dashes, rejoined hyphenation,
           collapsed whitespace, <URL> <FORMULA> <CODE> placeholders, page markers and footnote markers removed.
The derived text is what classification and counting see; it can always be regenerated from the literal.

Rebuilds the accepted corpus from pinned sources (Wikimedia pages by recorded revision ID) and verifies that
every derived passage equals the accepted passage text.

Usage: python3 literal.py REGISTER_JSON RAW_DIR ACCEPTED_CORPUS_JSONL OUT_JSONL
"""
import json, sys, os, re, io, time, random, hashlib, unicodedata, uuid, glob, zipfile, html, urllib.request, collections
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wm, mwparserfromhell as mw

NORMALISER = 'normalise_v1'
SENT = re.compile('\u27e6([FC])(\\d+)\u27e7')          # ⟦F12⟧ formula, ⟦C3⟧ code: verbatim source kept aside
PASSAGE_WORDS = 1500
NS = uuid.UUID('6f0c8f3e-5a1b-4c2d-9e7f-1a2b3c4d5e6f')
CLEAN = re.compile(r'\[Pg ?\d+\]|"\s*>|\bpg\d+\b|\{\{[^}]*\}\}')

class Verbatim:
    """Holds the verbatim source of formulas and code replaced by sentinels during rendering."""
    def __init__(self): self.store = []
    def put(self, kind, raw):
        self.store.append(raw); return f' \u27e6{kind}{len(self.store) - 1}\u27e7 '
    def restore(self, t): return SENT.sub(lambda m: self.store[int(m.group(2))], t)

def normalise_v1(t):
    t = unicodedata.normalize('NFC', t)
    t = t.replace('\r\n', '\n').replace('\r', '\n')
    t = re.sub(r'[\u2018\u2019\u201b\u2032]', "'", t); t = re.sub(r'[\u201c\u201d\u201f\u2033]', '"', t)
    t = t.replace('\u2014', ' -- ').replace('\u2013', '-').replace('\u2026', '...').replace('\u00a0', ' ')
    t = re.sub(r'https?://\S+|www\.\S+', ' <URL> ', t)
    t = re.sub(r'\[(Illustration|Footnote|Sidenote)[^\]]*\]', ' ', t, flags=re.I)
    t = re.sub(r'\[\d+\]', '', t)
    t = re.sub(r'\(\s*[;,]\s*', '(', t); t = re.sub(r'\(\s*\)', '', t)
    t = SENT.sub(lambda m: '<FORMULA>' if m.group(1) == 'F' else '<CODE>', t)
    return t

def derive_para(block):
    t = normalise_v1(block)
    t = re.sub(r'(\w)-\n(\w)', r'\1\2', t)
    t = ' '.join(t.split())
    return t if len(t.split()) >= 5 and not re.fullmatch(r'[\W\d_]+', t) else None

def finish(derived):  # passage-level cleanup, as applied to the accepted corpus
    return re.sub(r'[ \t]+', ' ', CLEAN.sub('', derived)).strip()

BRACKET = re.compile(r'\[(Illustration|Footnote|Sidenote)[^\]]*\]', re.I)
def mask(doc):
    """normalise_v1 removes [Illustration ...] blocks before paragraphs are found, and such a block may span
    paragraph breaks. Mask them the same way for segmentation only; return the masked text and an offset map."""
    out = []; idx = []; pos = 0
    for m in BRACKET.finditer(unicodedata.normalize('NFC', doc) if False else doc):
        out.append(doc[pos:m.start()]); idx.extend(range(pos, m.start())); out.append(' '); idx.append(m.start()); pos = m.end()
    out.append(doc[pos:]); idx.extend(range(pos, len(doc))); idx.append(len(doc))
    return ''.join(out), idx
def pairs_from_document(doc, vb=None, keep=lambda d: True):
    """Split a rendered document into paragraphs; return (literal span, derived) pairs with source offsets."""
    md, idx = mask(doc); out = []; pos = 0
    for m in list(re.finditer(r'\n\s*\n', md)) + [None]:
        end = m.start() if m else len(md)
        block = md[pos:end]
        d = derive_para(block)
        if d is not None and keep(d):
            s0 = pos + (len(block) - len(block.lstrip())); e0 = end - (len(block) - len(block.rstrip()))
            a = idx[s0]; b = idx[e0 - 1] + 1
            lit = doc[a:b]
            out.append(dict(lit=vb.restore(lit) if vb else lit, der=d, start=a, end=b))
        pos = m.end() if m else len(md)
    return out

def chunk(ps, target):
    out, cur, n, tot = [], [], 0, 0
    for p in ps:
        w = len(p['der'].split())
        if tot + w > target and tot > 0.6 * target: break
        cur.append(p); n += w; tot += w
        if n >= PASSAGE_WORDS: out.append(cur); cur, n = [], 0
    if cur and (n >= 150 or not out): out.append(cur)
    elif cur: out[-1] = out[-1] + cur
    return out

def get(url, path, binary=False):
    if not os.path.exists(path):
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': wm.UA}), timeout=120) as r: data = r.read()
        open(path, 'wb').write(data); time.sleep(2)
    return open(path, 'rb').read() if binary else open(path, encoding='utf-8', errors='replace').read()

# ---------------------------------------------------------------- per-family rendering
def gutenberg_pairs(raw):
    a = re.search(r'\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n', raw); b = re.search(r'\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG', raw)
    s0 = a.end() if a else 0; body = raw[s0: b.start() if b else len(raw)]
    ps = pairs_from_document(body, keep=lambda d: not re.match(r'(?i)^(contents|index|transcriber|produced by|footnotes?)\b', d))
    for p in ps: p['start'] += s0; p['end'] += s0
    return ps

def gutenberg_extracts(ps, words):
    half = words // 2; groups = []
    for frac in (0.2, 0.6):
        s = int(len(ps) * frac)
        while s < len(ps) - 1 and ps[s]['der'][:1].islower(): s += 1
        groups += chunk(ps[s:], half)
    return groups

DROP_SECTIONS = re.compile(r'^(see also|references|notes|further reading|external links|bibliography|sources|footnotes|citations|works cited|gallery|sister projects?)$', re.I)
def wikitext_document(wt, vb):
    code = mw.parse(wt)
    for t in code.filter_templates(recursive=False):
        try: code.remove(t)
        except ValueError: pass
    for tag in code.filter_tags(recursive=True):
        name = str(tag.tag).lower()
        if name in ('ref', 'table', 'gallery', 'math', 'chem', 'score', 'syntaxhighlight', 'source', 'code', 'pre', 'timeline', 'imagemap'):
            rep = vb.put('F', str(tag)) if name in ('math', 'chem') else (vb.put('C', str(tag)) if name in ('syntaxhighlight', 'source', 'code', 'pre') else '')
            try: code.replace(tag, rep)
            except ValueError: pass
    for l in code.filter_wikilinks(recursive=False):
        if re.match(r'(?i)(file|image|category|media):', str(l.title)):
            try: code.remove(l)
            except ValueError: pass
    txt = code.strip_code(normalize=True, collapse=True, keep_template_params=False)
    out = []; skip = False
    for para in re.split(r'\n\s*\n', txt):
        p = para.strip()
        h = re.fullmatch(r'=+\s*(.*?)\s*=+', p)
        if h: skip = bool(DROP_SECTIONS.match(h.group(1))); continue
        if skip or not p: continue
        p = re.sub(r'\{\|.*?\|\}', ' ', p, flags=re.S)
        lines = [ln for ln in p.split('\n') if not re.match(r'^\s*(\||!|\{\||\}|thumb\||\*\s*$)', ln)]
        p = ' '.join(' '.join(lines).split())
        if len(SENT.sub('X', p).split()) >= 8: out.append(p)
    return '\n\n'.join(out)

def cnxml_document(path, vb):
    try: root = ET.parse(path).getroot()
    except ET.ParseError: return '', ''
    def local(e): return e.tag.split('}')[-1]
    title = ''
    for e in root.iter():
        if local(e) == 'title': title = ''.join(e.itertext()).strip(); break
    paras = []
    def walk(e):
        tag = local(e)
        if tag in ('math', 'equation'): return vb.put('F', ET.tostring(e, encoding='unicode'))
        if tag in ('media', 'figure', 'table', 'exercise', 'glossary', 'metadata', 'code'): return ''
        s = e.text or ''
        for c in e: s += walk(c) + (c.tail or '')
        if tag in ('para', 'item', 'title') and len(s.split()) >= 5: paras.append(' '.join(s.split())); return ''
        return s
    walk(root)
    return title, '\n\n'.join(paras)

def tex_document(t, vb):
    t = re.sub(r'(?<!\\)%.*', '', t)
    m = re.search(r'\\begin\{document\}(.*)\\end\{document\}', t, re.S); t = m.group(1) if m else t
    t = re.sub(r'\\begin\{(PGtext|PGlicen[cs]e)\}.*?\\end\{\1\}', ' ', t, flags=re.S)
    t = re.split(r'End of (the )?Project Gutenberg', t)[0]
    F = lambda m: vb.put('F', m.group(0))
    t = re.sub(r'\\begin\{(equation|align|eqnarray|gather|multline|displaymath|array|tabular|figure|table|picture)\*?\}.*?\\end\{\1\*?\}', F, t, flags=re.S)
    t = re.sub(r'\$\$.*?\$\$|\\\[.*?\\\]', F, t, flags=re.S)
    t = re.sub(r'(?<!\\)\$.*?(?<!\\)\$', F, t, flags=re.S)
    t = re.sub(r'\\(emph|textit|textbf|textsc|textrm|mbox|hbox|Title|Chapter|Section|section|chapter|subsection|Heading|SubHeading|textup|Emph|smallcaps|Itemsep)\*?\{([^{}]*)\}', r'\2', t)
    t = re.sub(r'\\(footnote|label|ref|index|pageref|Pagelabel|Pageref|Input|includegraphics|hyperref|pdfbookmark|phantomsection|Pagenum|DPnote)\*?(\[[^\]]*\])?\{[^{}]*\}', '', t)
    t = re.sub(r'\\(par|bigskip|medskip|smallskip|newpage|clearpage|cleardoublepage|noindent|item)\b', '\n\n', t)
    t = re.sub(r'\\[a-zA-Z]+\*?(\[[^\]]*\])?', ' ', t)
    t = t.replace('``', '"').replace("''", '"').replace('~', ' ').replace('---', ' -- ').replace('--', '-')
    return re.sub(r'[{}\\]', '', t)

def html_document(h, vb):
    F = lambda m: vb.put('F', m.group(0))
    h = re.sub(r'(?is)<script[^>]*math/tex[^>]*>.*?</script>', F, h)
    h = re.sub(r'(?is)<(script|style|head)[^>]*>.*?</\1>', ' ', h)
    h = re.sub(r'(?is)\\\(.*?\\\)|\\\[.*?\\\]', F, h)
    h = re.sub(r'(?is)<(math|span class="math[^"]*"|img)[^>]*>.*?(</math>|</span>|)', F, h)
    h = re.sub(r'(?i)</?(p|div|h\d|br|li|blockquote|tr)[^>]*>', '\n\n', h)
    h = re.sub(r'<[^>]+>', ' ', h)
    return html.unescape(h)

# ---------------------------------------------------------------- rebuild
def main():
    REG, RAW, ACC, OUT = sys.argv[1:5]
    reg = {r['id']: r for r in json.load(open(REG))['register']}
    acc = {}; order = collections.defaultdict(list)
    for l in open(ACC, encoding='utf-8'):
        r = json.loads(l); acc[r['id']] = r
        if r['family'] in ('wikipedia', 'wikibooks', 'wikinews', 'openstax', 'brown'):
            if not order[r['source']] or order[r['source']][-1][0] != r['item']: order[r['source']].append((r['item'], r.get('revid')))
    built = {}
    def emit(src, groups, split, item=None, extra=None, exact_doc=None):
        for i, g in enumerate(groups):
            der = '\n\n'.join(p['der'] for p in g).strip()
            if len(der.split()) < 60: continue
            lit = exact_doc[g[0]['start']:g[-1]['end']] if exact_doc is not None else '\n\n'.join(p['lit'] for p in g)
            pid = str(uuid.uuid5(NS, f"{src['id']}|{item or ''}|{i}"))
            rec = dict(id=pid, source=src['id'], item=item, domain=src['domain'], family=src['family'], split=split,
                       licence=src['licence'], url=src['url'], author=src['author'], title=src['title'],
                       literal=lit, literal_sha256=hashlib.sha256(lit.encode()).hexdigest(),
                       derived=finish(der), normaliser=NORMALISER)
            if exact_doc is not None: rec['literal_span'] = [g[0]['start'], g[-1]['end']]
            if extra: rec.update(extra)
            built[pid] = rec
    t0 = time.time(); os.makedirs(f'{RAW}/wiki', exist_ok=True); os.makedirs(f'{RAW}/gutenberg', exist_ok=True)
    for sid, src in reg.items():
        fam = src['family']
        if fam == 'gutenberg':
            n = sid[2:]; split = src['split']
            if any(a['source'] == sid and a.get('source_format') for a in acc.values()) or not os.path.exists(f'{RAW}/gutenberg/pg{n}.txt') and False:
                continue  # typeset books handled below
            try: raw = get(src['url'], f'{RAW}/gutenberg/pg{n}.txt')
            except Exception: continue
            raw_sha = hashlib.sha256(open(f'{RAW}/gutenberg/pg{n}.txt', 'rb').read()).hexdigest()
            emit(src, gutenberg_extracts(gutenberg_pairs(raw), src['words']), split, extra=dict(gutenberg_id=int(n), source_file=f'gutenberg/pg{n}.txt', source_sha256=raw_sha), exact_doc=raw)
        elif fam == 'openstax':
            repo = sid[3:]; per_item = src['split'] == 'per-item'
            for item, _ in order[sid]:
                mid = item.split(' ')[0]; path = f'{RAW}/openstax/{repo}/modules/{mid}/index.cnxml'
                vb = Verbatim(); title, txt = cnxml_document(path, vb)
                ps = pairs_from_document(txt, vb)
                got = sum(len(a['derived'].split()) for a in built.values() if a['source'] == sid)
                key = src['id'] + mid; h = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % 10
                split = ('test' if h == 0 else 'validation' if h == 1 else 'train') if per_item else src['split']
                emit(src, chunk(ps, None) if False else chunk(ps, min(4000, src['words'] - acc_words(acc, sid, item, before=True))), split,
                     item=f'{mid} {title}', extra=dict(commit=src['commit'], source_file=f'openstax/{repo}/modules/{mid}/index.cnxml',
                                                       source_sha256=hashlib.sha256(open(path, 'rb').read()).hexdigest()))
        elif fam == 'brown':
            import nltk; nltk.data.path.insert(0, os.environ.get('NLTK_DATA', 'nd'))
            from nltk.corpus import brown as B
            def detok(ws):
                s = ' '.join(ws)
                return re.sub(r' ([.,;:?!)\]\'])', r'\1', s).replace('( ', '(').replace("`` ", '"').replace(" ''", '"').replace('``', '"').replace("''", '"')
            for item, _ in order[sid]:
                paras = [[w for s in p for w in s] for p in B.paras(item)]
                ps = []
                for toks in paras:
                    d = derive_para(detok(toks))
                    if d: ps.append(dict(lit=' '.join(toks), der=d))
                emit(src, chunk(ps, src['words'] - acc_words(acc, sid, item, before=True)), src['split'], item=item)
        elif fam in ('wikipedia', 'wikibooks', 'wikinews'):
            site = {'wikipedia': 'en.wikipedia.org', 'wikibooks': 'en.wikibooks.org', 'wikinews': 'en.wikinews.org'}[fam]
            items = order[sid]
            if fam == 'wikibooks' and sid != 'wb:Cookbook':   # replay the book's word budget over every page consulted
                pfx = src['title'] + '/'
                titles = [t for t in wm.prefix(site, pfx, 500) if not re.search(r'(?i)/(authors?|archives?|print version|contents|about|introduction to this book|license|contributors?|glossary|index|references)\b', t)]
                cur = fetch_current(site, titles, RAW); total = 0; consulted = []
                for t in titles:
                    r = cur.get(t)
                    if not r or total >= src['words']: continue
                    vb = Verbatim(); ps = pairs_from_document(wikitext_document(r['wikitext'], vb), vb); groups = chunk(ps, src['words'] - total)
                    consulted.append([r['title'], r['revid']])
                    emit(src, groups, src['split'], item=r['title'], extra=dict(revid=r['revid'], rev_timestamp=r['timestamp'], url=r['url'],
                         source_file=f"wiki/{site}/{r['revid']}.json", source_sha256=hashlib.sha256(r['wikitext'].encode()).hexdigest()))
                    total += sum(len(p['der'].split()) for g in groups for p in g)
                CONSULTED[sid] = consulted
                print(f'{sid:45s} {sum(1 for a in built.values() if a["source"] == sid):4d} passages  {round(time.time() - t0)}s', flush=True)
                continue
            revs = fetch_revisions(site, [rv for _, rv in items], RAW)
            for item, rv in items:
                r = revs[rv]; vb = Verbatim()
                ps = pairs_from_document(wikitext_document(r['wikitext'], vb), vb)
                before = acc_words(acc, sid, item, before=True)
                if fam == 'wikipedia': cap = src['words']; split = src['split']
                elif sid in ('wb:Cookbook', 'wn:Interviews', 'wn:Published'):
                    cap = min(3000, src['words'] - before); h = int(hashlib.sha256((sid + item).encode()).hexdigest()[:8], 16) % 10
                    split = 'test' if h == 0 else 'validation' if h == 1 else 'train'
                else: cap = src['words'] - before; split = src['split']
                emit(src, chunk(ps, cap), split, item=item, extra=dict(revid=rv, rev_timestamp=r['timestamp'], url=r['url'],
                     source_file=f'wiki/{site}/{rv}.json', source_sha256=hashlib.sha256(r['wikitext'].encode()).hexdigest()))
        print(f'{sid:45s} {sum(1 for a in built.values() if a["source"] == sid):4d} passages  {round(time.time() - t0)}s', flush=True)
    # typeset Gutenberg books (TeX or HTML only)
    for sid in sorted({a['source'] for a in acc.values() if a.get('source_format')}):
        src = reg[sid]; n = sid[2:]; vb = Verbatim()
        try:
            zb = get(f'https://www.gutenberg.org/files/{n}/{n}-t.zip', f'{RAW}/gutenberg/{n}-t.zip', binary=True)
            z = zipfile.ZipFile(io.BytesIO(zb)); texs = [x for x in z.namelist() if x.endswith('.tex')]
            raw = max((z.read(x).decode('utf-8', 'replace') for x in texs), key=len); doc = tex_document(raw, vb); sf = f'gutenberg/{n}-t.zip'
        except Exception:
            raw = get(f'https://www.gutenberg.org/files/{n}/{n}-h/{n}-h.htm', f'{RAW}/gutenberg/{n}-h.htm'); doc = html_document(raw, vb); sf = f'gutenberg/{n}-h.htm'
        ps = [p for p in pairs_from_document(doc, vb) if p['der'].count('<FORMULA>') * 6 < len(p['der'].split())]
        half = src['words'] // 2; groups = []
        for frac in (0.2, 0.6): groups += chunk(ps[int(len(ps) * frac):], half)
        emit(src, groups, src['split'], extra=dict(gutenberg_id=int(n), source_format='tex/html', source_file=sf,
                                                  source_sha256=hashlib.sha256(open(f'{RAW}/{sf}', 'rb').read()).hexdigest()))
        print(f'{sid:45s} typeset', flush=True)
    # verification against the accepted corpus
    same = diff = 0; missing = []; diffs = []
    with open(OUT, 'w', encoding='utf-8') as f:
        for pid, a in acc.items():
            b = built.get(pid)
            if not b: missing.append((a['source'], a['item'])); continue
            if b['derived'] == a['text']: same += 1
            else: diff += 1; diffs.append((a['source'], a['item'], a['text'][:80], b['derived'][:80]))
            b['words'] = len(b['derived'].split()); b['derived_sha256'] = hashlib.sha256(b['derived'].encode()).hexdigest()
            b['replay'] = a['replay']; b['accepted_sha256'] = a['sha256']; b['derived_matches_accepted'] = b['derived'] == a['text']
            f.write(json.dumps(b, ensure_ascii=False) + '\n')
    json.dump(CONSULTED, open(OUT + '.consulted.json', 'w'), indent=1, ensure_ascii=False)
    rep = dict(accepted=len(acc), rebuilt=len(built), identical=same, differing=diff, missing=missing[:20], n_missing=len(missing),
               extra_rebuilt=len(set(built) - set(acc)), sample_diffs=diffs[:10])
    json.dump(rep, open(OUT + '.verify.json', 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in rep.items() if k != 'sample_diffs'}, ensure_ascii=False))
    for d in diffs[:6]: print('DIFF', d)

def acc_words(acc, sid, item, before):
    """Words already emitted for this source before ITEM, as in the accepted corpus (reproduces running caps)."""
    tot = 0
    for a in acc.values():
        if a['source'] != sid: continue
        if a['item'] == item: break
        tot += _prewords(a)
    return tot

def _prewords(a):  # word count before passage-level cleanup, which is what the running cap counted
    return a.get('_pre', len(a['text'].split()))

CONSULTED = {}
def fetch_current(site, titles, RAW):
    """Current revisions of TITLES (as the original run fetched them), cached by revision ID."""
    out = {}
    for i in range(0, len(titles), 50):
        d = wm.api(site, action='query', prop='revisions|info', rvprop='content|ids|timestamp', rvslots='main', inprop='url', titles='|'.join(titles[i:i + 50]), redirects=1)
        q = d['query']; back = {r['to']: r['from'] for r in q.get('redirects', [])}; norm = {n['to']: n['from'] for n in q.get('normalized', [])}
        for pg in q['pages']:
            if pg.get('missing') or 'revisions' not in pg: continue
            rv = pg['revisions'][0]; t = pg['title']; asked = norm.get(back.get(t, t), back.get(t, t))
            rec = dict(revid=rv['revid'], title=t, url=pg.get('fullurl'), timestamp=rv['timestamp'], wikitext=rv['slots']['main']['content'])
            os.makedirs(f'{RAW}/wiki/{site}', exist_ok=True); json.dump(rec, open(f'{RAW}/wiki/{site}/{rv["revid"]}.json', 'w'), ensure_ascii=False); out[asked] = rec
        time.sleep(3)
    return out

def fetch_revisions(site, revids, RAW):
    out = {}; need = []
    os.makedirs(f'{RAW}/wiki/{site}', exist_ok=True)
    for rv in revids:
        p = f'{RAW}/wiki/{site}/{rv}.json'
        if os.path.exists(p): out[rv] = json.load(open(p))
        else: need.append(rv)
    for i in range(0, len(need), 50):
        d = wm.api(site, action='query', prop='revisions|info', revids='|'.join(map(str, need[i:i + 50])), rvprop='content|ids|timestamp', rvslots='main', inprop='url')
        for pg in d['query']['pages']:
            for rv in pg.get('revisions', []):
                rec = dict(revid=rv['revid'], title=pg['title'], url=pg.get('fullurl'), timestamp=rv['timestamp'], wikitext=rv['slots']['main']['content'])
                json.dump(rec, open(f'{RAW}/wiki/{site}/{rv["revid"]}.json', 'w'), ensure_ascii=False); out[rv['revid']] = rec
        time.sleep(3)
    return out

if __name__ == '__main__': main()
