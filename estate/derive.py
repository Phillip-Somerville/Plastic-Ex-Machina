"""normalise_v1 as a function of the conserved literal alone: derive(literal, family, source_format).

Verbatim formulas and code inside a literal are recognised in their source notation (wikitext tags, MathML,
TeX, HTML) and become <FORMULA> / <CODE>; then each paragraph is normalised exactly as at corpus assembly.
Gutenberg plain-text literals are exact file spans; their paragraphs are selected by the assembly rule.
The education estate stores no derived text: classification and counts are recomputed from literal + schema.
"""
import re, unicodedata
PASSAGE_MARK = None
CLEAN = re.compile(r'\[Pg ?\d+\]|"\s*>|\bpg\d+\b|\{\{[^}]*\}\}')
BRACKET = re.compile(r'\[(Illustration|Footnote|Sidenote)[^\]]*\]', re.I)

def normalise_v1(t):
    t = unicodedata.normalize('NFC', t)
    t = t.replace('\r\n', '\n').replace('\r', '\n')
    t = re.sub(r'[\u2018\u2019\u201b\u2032]', "'", t); t = re.sub(r'[\u201c\u201d\u201f\u2033]', '"', t)
    t = t.replace('\u2014', ' -- ').replace('\u2013', '-').replace('\u2026', '...').replace('\u00a0', ' ')
    t = re.sub(r'https?://\S+|www\.\S+', ' <URL> ', t)
    t = re.sub(r'\[(Illustration|Footnote|Sidenote)[^\]]*\]', ' ', t, flags=re.I)
    t = re.sub(r'\[\d+\]', '', t)
    t = re.sub(r'\(\s*[;,]\s*', '(', t); t = re.sub(r'\(\s*\)', '', t)
    t = t.replace('\u27e6F\u27e7', '<FORMULA>').replace('\u27e6C\u27e7', '<CODE>')
    return t

def derive_para(block):
    t = normalise_v1(block); t = re.sub(r'(\w)-\n(\w)', r'\1\2', t); t = ' '.join(t.split())
    return t if len(t.split()) >= 5 and not re.fullmatch(r'[\W\d_]+', t) else None

def finish(d): return re.sub(r'[ \t]+', ' ', CLEAN.sub('', d)).strip()

F, Cd = ' \u27e6F\u27e7 ', ' \u27e6C\u27e7 '
VERBATIM = {
    'wiki': [(re.compile(r'(?s)<(math|chem)\b[^>]*>.*?</\1\s*>|<(math|chem)\b[^>]*/>'), F),
             (re.compile(r'(?s)<(syntaxhighlight|source|code|pre)\b[^>]*>.*?</\1\s*>|<(syntaxhighlight|source|code|pre)\b[^>]*/>'), Cd)],
    'cnxml': [(re.compile(r'(?s)<((?:\w+:)?)equation\b.*?</\1equation>|<((?:\w+:)?)math\b.*?</\2math>|<(?:\w+:)?(?:equation|math)\b[^>]*/>'), F)],
    'tex': [(re.compile(r'(?s)\\begin\{(equation|align|eqnarray|gather|multline|displaymath|array|tabular|figure|table|picture)\*?\}.*?\\end\{\1\*?\}'), F),
            (re.compile(r'(?s)\$\$.*?\$\$|\\\[.*?\\\]'), F), (re.compile(r'(?s)(?<!\\)\$.*?(?<!\\)\$'), F)],
    'html': [(re.compile(r'(?is)<script[^>]*math/tex[^>]*>.*?</script>'), F), (re.compile(r'(?is)\\\(.*?\\\)|\\\[.*?\\\]'), F),
             (re.compile(r'(?is)<(math|span class="math[^"]*"|img)[^>]*>.*?(</math>|</span>|)'), F)],
}
GUT_SKIP = re.compile(r'(?i)^(contents|index|transcriber|produced by|footnotes?)\b')

def _paragraphs(doc):
    md = BRACKET.sub(' ', doc) if False else doc
    return re.split(r'\n\s*\n', doc)

def derive_personal(literal):
    """Personal (operator) text: every paragraph that holds a word is kept, however short. The five-word minimum
    is a corpus-assembly rule for selecting prose from books; applied to personal ingestion it silently dropped short
    definitions from classification and counting (Stage C+ Track T, engineering check TE). Maintenance 2026-12-29."""
    out = []
    for block in re.split(r'\n\s*\n', literal):
        t = normalise_v1(block); t = re.sub(r'(\w)-\n(\w)', r'\1\2', t); t = ' '.join(t.split())
        if t and not re.fullmatch(r'[\W\d_]+', t): out.append(t)
    return finish('\n\n'.join(out))

def derive(literal, family, source_format=None):
    if family == 'personal': return derive_personal(literal)
    if family == 'gutenberg' and not source_format:
        # mask bracket blocks for segmentation exactly as at assembly, then take every kept paragraph of the span
        md = BRACKET.sub(' ', literal); out = []
        for block in re.split(r'\n\s*\n', md):
            d = derive_para(block)
            if d is not None and not GUT_SKIP.match(d): out.append(d)
        return finish('\n\n'.join(out))
    if family == 'brown':
        out = []
        for p in literal.split('\n\n'):
            s = p
            s = re.sub(r' ([.,;:?!)\]\'])', r'\1', s).replace('( ', '(').replace("`` ", '"').replace(" ''", '"').replace('``', '"').replace("''", '"')
            d = derive_para(s)
            if d: out.append(d)
        return finish('\n\n'.join(out))
    kind = {'wikipedia': 'wiki', 'wikibooks': 'wiki', 'wikinews': 'wiki', 'openstax': 'cnxml'}.get(family)
    if family == 'gutenberg': kind = 'html' if source_format == 'html' else 'tex'
    t = literal
    for rx, rep in VERBATIM[kind]: t = rx.sub(rep, t)
    out = [d for d in (derive_para(p) for p in re.split(r'\n\s*\n', t)) if d]
    return finish('\n\n'.join(out))
