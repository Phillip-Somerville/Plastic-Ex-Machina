"""Derivation v2 (work package A; parallel, isolated; docs/V2_DERIVATION_DESIGN.md).

Tokenises the conserved literal itself, so every token carries its exact span; resolves quotation, apostrophes,
elisions and possession; keeps the exact form and a normalised lexical identity side by side; classifies with the
v1 classifier (pinned); and writes only derived_v2.sqlite beside the v1 stores, which are never opened for writing.

Normalised identity is a retrieval key, never a claim of semantic equivalence. Uncertain resolutions keep their
uncertainty in the token's note (certainty: certain | probable | ambiguous | unmatched).
Arm A never reads v2.
"""
import os, re, json, sqlite3, hashlib, time, collections, unicodedata
DERIVATION = 'v2'
ELISIONS_FRONT = {'twas', 'tis', 'twere', 'twould', 'twill', 'em', 'gainst', 'neath', 'tween', 'til', 'cause'}
CLITIC_HOSTS = set("it he she that there what who here where how this let i you we they".split())
SKIP = re.compile(r'\[(?:Illustration|Footnote|Sidenote)[^\]]*\]|\[Pg ?\d+\]|\[\d+\]', re.I)
TOK = re.compile(r"(?P<url>https?://\S+|www\.\S+)|(?P<num>\d+(?:[.,]\d+)*)|(?P<word>[^\W\d_]+(?:['\u2019][^\W\d_]+)*)|(?P<q>['\u2018\u2019\"\u201c\u201d])|(?P<p>[,;:.?!])")
RULES = __doc__ + repr(sorted(ELISIONS_FRONT)) + TOK.pattern + SKIP.pattern
RULES_SHA256 = hashlib.sha256(RULES.encode()).hexdigest()
APOS = "'\u2019"

def paragraphs(literal):
    """Blocks separated by blank lines, as (start, end) spans of the literal, keeping those with a letter."""
    out, pos = [], 0
    for m in re.finditer(r'\n[ \t]*\n', literal):
        out.append((pos, m.start())); pos = m.end()
    out.append((pos, len(literal)))
    return [(a, b) for a, b in out if re.search(r'[^\W\d_]', literal[a:b])]

def _split_clitics(t):
    """v1 clitic rule on a word with an internal apostrophe; spans are kept on the exact characters."""
    w = t['exact']; lw = w.lower().replace('\u2019', "'")
    n = re.fullmatch(r"(.+?)(n't)", lw)
    if n:
        k = len(n.group(1)); host = {'ca': 'can', 'wo': 'will', 'sha': 'shall', 'ai': 'am'}.get(n.group(1), n.group(1))
        f0 = w[:k] if host == n.group(1) else host
        return [dict(t, end=t['start'] + k, exact=w[:k], form=f0, norm=f0.lower(), note=('certain', 'clitic host')), dict(t, start=t['start'] + k, exact=w[k:], form=w[k:].replace('\u2019', "'"), norm="n't", note=('certain', 'clitic'))]
    c = re.fullmatch(r"(.+?)('m|'re|'ve|'ll|'d|'s)", lw)
    if c and (c.group(2) != "'s" or c.group(1) in CLITIC_HOSTS):
        k = len(c.group(1))
        return [dict(t, end=t['start'] + k, exact=w[:k], form=w[:k], norm=c.group(1), note=('certain', 'clitic host')), dict(t, start=t['start'] + k, exact=w[k:], form=w[k:].replace('\u2019', "'"), norm=c.group(2), note=('certain', 'clitic'))]
    f = w.replace('\u2019', "'")
    if c: return [dict(t, form=f, norm=lw, note=('probable', 'singular possessive'))]
    return [dict(t, form=f, norm=lw, note=('certain', 'internal apostrophe'))]

def tokenize(literal):
    """[[token]] per paragraph. token: start, end, exact, norm, role (word | number | url | punct | quote-open |
    quote-close), quote (single | double | None), note (certainty, reason)."""
    paras = []
    for a, b in paragraphs(literal):
        text = literal[a:b]; masked = SKIP.sub(lambda m: ' ' * len(m.group(0)), text)
        raw = []
        for m in TOK.finditer(masked):
            kind = m.lastgroup; s, e = a + m.start(), a + m.end(); x = literal[s:e]
            raw.append(dict(start=s, end=e, exact=x, kind=kind))
        out = []; open_s = []; open_d = []; i = 0
        while i < len(raw):
            t = raw[i]; prev = out[-1] if out else None; nxt = raw[i + 1] if i + 1 < len(raw) else None
            adj_prev = prev is not None and prev['end'] == t['start'] and prev['role'] == 'word'
            adj_prev_any = prev is not None and prev['end'] == t['start']           # attached to a preceding word or mark
            adj_next = nxt is not None and nxt['start'] == t['end'] and nxt['kind'] == 'word'
            if t['kind'] == 'word':
                tok = dict(start=t['start'], end=t['end'], exact=t['exact'], role='word', quote=None)
                out += _split_clitics(tok) if any(c in t['exact'] for c in APOS) else [dict(tok, form=t['exact'], norm=t['exact'].lower(), note=('certain', ''))]
            elif t['kind'] in ('num', 'p'):
                out.append(dict(start=t['start'], end=t['end'], exact=t['exact'], form=t['exact'], norm=t['exact'], role='number' if t['kind'] == 'num' else 'punct', quote=None, note=('certain', '')))
            elif t['kind'] == 'url':
                out.append(dict(start=t['start'], end=t['end'], exact=t['exact'], form='<URL>', norm='<URL>', role='url', quote=None, note=('certain', '')))
            else:
                q = t['exact']; straight = q in ("'", '"')
                if q in '\u2018\u2019\'' and adj_next and not adj_prev and nxt['exact'].lower().replace('\u2019', "'") in ELISIONS_FRONT:
                    out.append(dict(start=t['start'], end=nxt['end'], exact=literal[t['start']:nxt['end']], form=nxt['exact'], norm=nxt['exact'].lower(), role='word', quote=None,
                                    note=('probable' if not straight else 'ambiguous', 'front elision')))
                    i += 2; continue
                if q == '\u201c' or (q == '"' and not open_d):
                    out.append(dict(start=t['start'], end=t['end'], exact=q, form=q, norm='"', role='quote-open', quote='double', note=('ambiguous' if straight else 'certain', 'double open')))
                    open_d.append(len(out) - 1)
                elif q in ('\u201d', '"'):
                    note = ('certain' if open_d and not straight else 'ambiguous' if open_d else 'unmatched', 'double close')
                    if open_d: open_d.pop()
                    out.append(dict(start=t['start'], end=t['end'], exact=q, form=q, norm='"', role='quote-close', quote='double', note=note))
                elif q == '\u2018' or not adj_prev_any:
                    out.append(dict(start=t['start'], end=t['end'], exact=q, form=q, norm="'", role='quote-open', quote='single',
                                    note=('certain' if q == '\u2018' else 'ambiguous', 'single open')))
                    open_s.append(len(out) - 1)
                elif not adj_prev:                                 # attached to a mark, e.g. ended.’
                    if open_s:
                        out.append(dict(start=t['start'], end=t['end'], exact=q, form=q, norm="'", role='quote-close', quote='single', note=('ambiguous' if straight else 'certain', 'single close')))
                        open_s.pop()
                    else: out.append(dict(start=t['start'], end=t['end'], exact=q, form=q, norm="'", role='quote-close', quote='single', note=('unmatched', 'single close')))
                else:                                              # word-final ’ or '
                    pw = prev['norm']
                    if open_s:
                        amb = pw.endswith('s') or straight
                        out.append(dict(start=t['start'], end=t['end'], exact=q, form=q, norm="'", role='quote-close', quote='single',
                                        note=('ambiguous' if amb else 'certain', 'single close' + (' (or plural possessive)' if pw.endswith('s') else ''))))
                        open_s.pop()
                    elif pw.endswith('s'):
                        out[-1] = dict(prev, end=t['end'], exact=literal[prev['start']:t['end']], form=prev['form'] + "'", norm=pw + "'", note=('probable', 'plural possessive'))
                    elif pw.endswith('in'):
                        out[-1] = dict(prev, end=t['end'], exact=literal[prev['start']:t['end']], form=prev['form'] + "'", norm=pw + "'", note=('ambiguous', 'end elision'))
                    else:
                        out.append(dict(start=t['start'], end=t['end'], exact=q, form=q, norm="'", role='quote-close', quote='single', note=('unmatched', 'single close')))
            i += 1
        for k in open_s + open_d: out[k]['note'] = ('unmatched', out[k]['note'][1] + ', never closed')
        if any(t['role'] in ('word', 'number', 'url') for t in out): paras.append(out)
    return paras

def classify(machine, paras):
    """v1 classifier (pinned) on the content tokens of each paragraph; quote tokens get punctuation symbols."""
    content = [[t['form'] for t in p if not t['role'].startswith('quote')] for p in paras]
    flat, so, st, _ = machine.classify([c for c in content if c])
    out = []; pos = 0
    for p in paras:
        row = []
        for t in p:
            if t['role'].startswith('quote'): z = ('punct', t['role']); row.append(dict(t, occ=z, type=z))
            else:
                f, zo, zt = flat[pos], so[pos], st[pos]; pos += 1
                assert f == t['form'], (f, t['form'])
                row.append(dict(t, occ=tuple(zo), type=tuple(zt)))
        assert flat[pos] == '</p>'; pos += 1; out.append(row)
    return out

SCHEMA = """
CREATE TABLE derivation(version TEXT PRIMARY KEY, rules_sha256 TEXT, classifier TEXT, built_at TEXT, literal_store_sha256 TEXT, notes TEXT);
CREATE TABLE token(passage TEXT, paragraph INTEGER, ordinal INTEGER, start INTEGER, "end" INTEGER, exact TEXT, form TEXT, norm TEXT, role TEXT, quote TEXT,
                   certainty TEXT, reason TEXT, occ_sem TEXT, occ_syn TEXT, type_sem TEXT, type_syn TEXT, PRIMARY KEY(passage, ordinal));
CREATE TABLE posting_v2(kind TEXT, key TEXT, count INTEGER, PRIMARY KEY(kind, key));
"""
def _sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def build(machine, root, out=None, split=None):
    """Write derived_v2.sqlite for the estate at root (read-only on its v1 stores). split: education split to restrict to."""
    out = out or os.path.join(root, 'derived_v2.sqlite')
    if os.path.exists(out): raise SystemExit('derived_v2 exists; a derivation is never overwritten')
    import nltk
    L = sqlite3.connect(f'file:{root}/literal.sqlite?mode=ro', uri=True); O = sqlite3.connect(out); O.executescript(SCHEMA)
    import store
    rd = machine.per if os.path.realpath(root) == os.path.realpath(machine.per.root) else store.Estate(root)
    rows = L.execute('SELECT id, split FROM passage ORDER BY rowid').fetchall(); post = collections.Counter(); n = 0
    for pid, sp in rows:
        if split and sp != split: continue
        lit = rd.literal(pid); paras = classify(machine, tokenize(lit)); k = 0
        for pi, p in enumerate(paras):
            prevw = None
            for t in p:
                O.execute('INSERT INTO token VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (pid, pi, k, t['start'], t['end'], t['exact'], t['form'], t['norm'], t['role'], t['quote'],
                          t['note'][0], t['note'][1], t['occ'][0], t['occ'][1], t['type'][0], t['type'][1])); k += 1
                if not t['role'].startswith('quote'):
                    post[('S', t['norm'])] += 1
                    if prevw is not None: post[('L', prevw + '\t' + t['norm'])] += 1
                    prevw = t['norm']
        n += 1
    O.executemany('INSERT INTO posting_v2 VALUES(?,?,?)', [(a, b, c) for (a, b), c in sorted(post.items())])
    clf = dict(classifier='v1 (estate/classifier.py)', nltk=nltk.__version__, wordnet='nltk_data pinned', education_type_tags=_sha_file(os.path.join(machine.edu.root, 'associative.sqlite')),
               taught_forms=len(machine.instructed()))
    O.execute('INSERT INTO derivation VALUES(?,?,?,?,?,?)', (DERIVATION, RULES_SHA256, json.dumps(clf), time.strftime('%Y-%m-%dT%H:%M:%S%z'),
                                                            _sha_file(os.path.join(root, 'literal.sqlite')), 'quote tokens excluded from ladder contexts by default'))
    O.commit(); O.close(); L.close(); return dict(passages=n, file=out)

def threads(v2_path, include_quotes=False):
    """[(passage, lexemes, type symbols)] from derived_v2, with paragraph boundaries; quote tokens excluded by default."""
    C = sqlite3.connect(f'file:{v2_path}?mode=ro', uri=True); out = collections.OrderedDict()
    for pid, para, role, norm, ts, ty in C.execute('SELECT passage, paragraph, role, norm, type_sem, type_syn FROM token ORDER BY rowid'):
        if role.startswith('quote') and not include_quotes: continue
        lx, st, last = out.setdefault(pid, [[], [], None])
        if last is not None and para != last: lx.append('</p>'); st.append(('punct', '</p>'))
        lx.append(norm); st.append((ts, ty)); out[pid][2] = para
    C.close()
    return [(p, v[0] + ['</p>'], v[1] + [('punct', '</p>')]) for p, v in out.items()]
