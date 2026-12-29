"""Stage A, step 3 (supplement): Gutenberg books distributed only as TeX source or HTML.

Converts TeX (or HTML) to plain paragraphs, replacing mathematics with <FORMULA>, then extracts passages
exactly as fetch.py does. Appends to OUT_JSONL.

Usage: python3 fetch_tex.py REGISTER_JSON RAW_DIR OUT_JSONL ID [ID ...]
"""
import sys, os, re, io, zipfile, html, urllib.request, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
REG, RAW, OUT = sys.argv[1:4]; IDS = sys.argv[4:]
sys.argv = [sys.argv[0], REG, RAW, '/dev/null']
import importlib.util
spec = importlib.util.spec_from_file_location('fetchmod', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fetch.py'))
src_code = open(spec.origin).read().split("os.makedirs(f'{RAW}/gutenberg', exist_ok=True)")[0]  # definitions only
ns = {'__file__': spec.origin}; exec(src_code, ns)
ns['out'] = open(OUT, 'a', encoding='utf-8')
UA = ns['wm'].UA

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=120) as r: return r.read()

def tex_to_text(t):
    t = re.sub(r'(?<!\\)%.*', '', t)
    m = re.search(r'\\begin\{document\}(.*)\\end\{document\}', t, re.S); t = m.group(1) if m else t
    t = re.sub(r'\\begin\{(PGtext|PGlicen[cs]e)\}.*?\\end\{\1\}', ' ', t, flags=re.S)
    t = re.split(r'End of (the )?Project Gutenberg', t)[0]
    t = re.sub(r'\\begin\{(equation|align|eqnarray|gather|multline|displaymath|array|tabular|figure|table|picture)\*?\}.*?\\end\{\1\*?\}', ' <FORMULA> ', t, flags=re.S)
    t = re.sub(r'\$\$.*?\$\$|\\\[.*?\\\]', ' <FORMULA> ', t, flags=re.S)
    t = re.sub(r'(?<!\\)\$.*?(?<!\\)\$', ' <FORMULA> ', t, flags=re.S)
    t = re.sub(r'\\(emph|textit|textbf|textsc|textrm|mbox|hbox|Title|Chapter|Section|section|chapter|subsection|Heading|SubHeading|textup|Emph|smallcaps|Itemsep)\*?\{([^{}]*)\}', r'\n\n\2\n\n' if False else r'\2', t)
    t = re.sub(r'\\(footnote|label|ref|index|pageref|Pagelabel|Pageref|Input|includegraphics|hyperref|pdfbookmark|phantomsection|Pagenum|DPnote)\*?(\[[^\]]*\])?\{[^{}]*\}', '', t)
    t = re.sub(r'\\(par|bigskip|medskip|smallskip|newpage|clearpage|cleardoublepage|noindent|item)\b', '\n\n', t)
    t = re.sub(r'\\[a-zA-Z]+\*?(\[[^\]]*\])?', ' ', t)
    t = t.replace('``', '"').replace("''", '"').replace('~', ' ').replace('---', ' -- ').replace('--', '-')
    t = re.sub(r'[{}\\]', '', t)
    return t

def html_to_text(h):
    h = re.sub(r'(?is)<script[^>]*math/tex[^>]*>.*?</script>', ' <FORMULA> ', h)
    h = re.sub(r'(?is)<(script|style|head)[^>]*>.*?</\1>', ' ', h)
    h = re.sub(r'(?is)\\\(.*?\\\)|\\\[.*?\\\]', ' <FORMULA> ', h)
    h = re.sub(r'(?is)<(math|span class="math[^"]*"|img)[^>]*>.*?(</math>|</span>|)', ' <FORMULA> ', h)
    h = re.sub(r'(?i)</?(p|div|h\d|br|li|blockquote|tr)[^>]*>', '\n\n', h)
    h = re.sub(r'<[^>]+>', ' ', h)
    return html.unescape(h)

reg = {r['id']: r for r in json.load(open(REG))['register']}
for sid in IDS:
    src = reg[sid]; n = sid[2:]; path = f'{RAW}/gutenberg/pg{n}.src.txt'
    if not os.path.exists(path):
        try:
            z = zipfile.ZipFile(io.BytesIO(fetch(f'https://www.gutenberg.org/files/{n}/{n}-t.zip')))
            texs = [x for x in z.namelist() if x.endswith('.tex')]
            raw = max((z.read(x).decode('utf-8', 'replace') for x in texs), key=len); text = tex_to_text(raw)
        except Exception:
            try: raw = fetch(f'https://www.gutenberg.org/files/{n}/{n}-h/{n}-h.htm').decode('utf-8', 'replace')
            except Exception: raw = fetch(f'https://www.gutenberg.org/files/{n}/{n}-t/{n}-t.tex').decode('utf-8', 'replace'); raw = tex_to_text(raw)
            text = html_to_text(raw) if '<html' in raw.lower()[:2000] else raw
        open(path, 'w').write(text)
    text = open(path).read()
    paras = [p for p in ns['paragraphs'](ns['normalise'](text)) if p.count('<FORMULA>') * 6 < len(p.split())]
    half = src['words'] // 2; texts = []
    for frac in (0.2, 0.6):
        s = int(len(paras) * frac)
        texts += ns['chunk'](paras[s:], half)
    ns['emit'](src, texts, src['split'], extra=dict(gutenberg_id=int(n), source_format='tex/html'))
    print(sid, sum(len(t.split()) for t in texts), 'words', flush=True)
