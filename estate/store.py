"""Plastic Ex Machina estate store (Version 0.1).

An estate is a directory with one database per layer:
  literal.sqlite      conservation (append-only): sources, passages (checksum and literal thread), literal units
                      (word forms, gap strings, irregular-case forms) each conserved as its canonical iterator
                      certificate, and each passage's literal thread: (gap, unit, case) addresses that rebuild
                      the literal exactly; the readable text is a view rebuilt from them (and written in every
                      export). Conversations, feedback and the event log are kept here too.
  associative.sqlite  mutable organisation: schema, symbols, lexemes, per-passage symbol threads in both
                      representations (occurrence and type majority) aligned to the literal word occurrences,
                      type-majority tags, composition counts (S, L, R, L3, R3) as one posting list per context, recruitment, queue.
  neural/             consolidated competence: sequence-model checkpoints (safetensors + JSON), unchanged in operation.
Integer identifiers are addresses only. The literal layer never changes a row once written.
"""
import sqlite3, os, json, hashlib, time, re, collections, difflib
import iterator as I

LITERAL_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS source(id TEXT PRIMARY KEY, family TEXT, domain TEXT, author TEXT, title TEXT, date TEXT,
  licence TEXT, url TEXT, role TEXT, extra TEXT);
CREATE TABLE IF NOT EXISTS passage(id TEXT PRIMARY KEY, source TEXT, item TEXT, split TEXT, role TEXT, protected INTEGER DEFAULT 0,
  ingested TEXT, literal_sha256 TEXT NOT NULL, thread BLOB NOT NULL, n_occ INTEGER, provenance TEXT, replay INTEGER DEFAULT 0,
  corrects TEXT);
CREATE TABLE IF NOT EXISTS unit(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, form TEXT NOT NULL, certificate BLOB NOT NULL,
  first_passage INTEGER, UNIQUE(kind, form));
CREATE TABLE IF NOT EXISTS conversation(id TEXT PRIMARY KEY, generation TEXT, started TEXT, ended TEXT);
CREATE TABLE IF NOT EXISTS turn(id TEXT PRIMARY KEY, conversation TEXT, ordinal INTEGER, speaker TEXT, mode TEXT, text TEXT, basis TEXT,
  abstained INTEGER, versions TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS feedback(id TEXT PRIMARY KEY, turn TEXT, accurate INTEGER, relevant INTEGER, appropriate INTEGER, comment TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS designation(id TEXT PRIMARY KEY, turn TEXT, kind TEXT, passage TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS event(id INTEGER PRIMARY KEY, at TEXT, kind TEXT, details TEXT);
"""
ASSOC_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS schema(version TEXT PRIMARY KEY, rules TEXT, checksum TEXT);
CREATE TABLE IF NOT EXISTS symbol(id INTEGER PRIMARY KEY, sem TEXT, syn TEXT, UNIQUE(sem, syn));
CREATE TABLE IF NOT EXISTS symbol_map(old_version TEXT, old_symbol INTEGER, new_version TEXT, new_symbol INTEGER, weight REAL);
CREATE TABLE IF NOT EXISTS lexeme(id INTEGER PRIMARY KEY, form TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS type_tag(lexeme INTEGER PRIMARY KEY, tag TEXT, symbol INTEGER, source TEXT);
CREATE TABLE IF NOT EXISTS thread(passage TEXT PRIMARY KEY, schema TEXT, lex BLOB, occ_symbols BLOB, type_symbols BLOB, align BLOB, n_tokens INTEGER, aligned_share REAL);
CREATE TABLE IF NOT EXISTS posting(kind INTEGER, ctx INTEGER, entries BLOB, total INTEGER, PRIMARY KEY(kind, ctx)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS recruitment(object TEXT PRIMARY KEY, n INTEGER, last TEXT);
CREATE TABLE IF NOT EXISTS queue(passage TEXT, reason TEXT, score REAL, at TEXT);
CREATE TABLE IF NOT EXISTS benchmark(name TEXT, generation TEXT, at TEXT, spec_sha256 TEXT, result TEXT);
"""
KIND = {'S': 0, 'L': 1, 'R': 2, 'L3': 3, 'R3': 4}
WORD = re.compile(r"[^\W_]+(?:['\u2019][^\W_]+)*")
def now(): return time.strftime('%Y-%m-%dT%H:%M:%S%z')

# ---------- varint blobs
def pack_ints(xs):
    out = bytearray()
    for x in xs:
        x = int(x); assert x >= 0
        while True:
            b = x & 0x7f; x >>= 7
            out.append(b | (0x80 if x else 0))
            if not x: break
    return bytes(out)
def unpack_ints(b):
    out = []; x = 0; s = 0
    for c in b:
        x |= (c & 0x7f) << s; s += 7
        if not c & 0x80: out.append(x); x = 0; s = 0
    return out

# ---------- case codes (2 bits): lower, Title, UPPER; anything else is its own unit (code 3)
def case_code(raw):
    low = raw.lower()
    for code, f in ((0, lambda l: l), (1, lambda l: l[:1].upper() + l[1:]), (2, lambda l: l.upper())):
        if raw == f(low): return code, low
    return 3, raw
def restore(code, form): return form if code in (0, 3) else (form[:1].upper() + form[1:] if code == 1 else form.upper())

def encode_posting(d):
    out = []; prev = 0
    for w in sorted(d): out += [w - prev, d[w]]; prev = w
    return pack_ints(out)
def decode_posting(b):
    xs = unpack_ints(b); out = {}; w = 0
    for i in range(0, len(xs), 2): w += xs[i]; out[w] = xs[i + 1]
    return out

BUCKETED = {3, 4, 13, 14}
def bucket(kind, ctx): return (ctx >> 12, ctx & 0xFFF) if kind in BUCKETED else (ctx, 0)
def encode_bucket(subs):
    out = [len(subs)]
    for sub in sorted(subs):
        d = subs[sub]; out += [sub, len(d)]; prev = 0
        for w in sorted(d): out += [w - prev, d[w]]; prev = w
    return pack_ints(out)
def decode_bucket(b):
    xs = unpack_ints(b); out = {}; i = 1
    for _ in range(xs[0]):
        sub, n = xs[i], xs[i + 1]; i += 2; d = {}; w = 0
        for _ in range(n): w += xs[i]; d[w] = xs[i + 1]; i += 2
        out[sub] = d
    return out

def ctx_key(kind, zs):  # symbols < 2^12; up to three symbols packed into one integer
    k = 0
    for z in zs: k = (k << 12) | (z + 1)
    return k

class Estate:
    def __init__(self, root, create=False):
        self.root = root
        if create: os.makedirs(os.path.join(root, 'neural'), exist_ok=True)
        self.lit = sqlite3.connect(os.path.join(root, 'literal.sqlite')); self.asc = sqlite3.connect(os.path.join(root, 'associative.sqlite'))
        if create: self.lit.executescript(LITERAL_SCHEMA); self.asc.executescript(ASSOC_SCHEMA)
        self.frozen = bool((self.meta('literal', 'estate') or {}).get('frozen'))
        if not self.frozen:   # a frozen estate is opened without changing a byte of it
            for c in (self.lit, self.asc): c.execute('PRAGMA journal_mode=WAL'); c.execute('PRAGMA synchronous=NORMAL')
        self._units = {(k, f): i for i, k, f in self.lit.execute('SELECT id, kind, form FROM unit')}
        self._lex = {f: i for i, f in self.asc.execute('SELECT id, form FROM lexeme')}
        self._sym = {(s, y): i for i, s, y in self.asc.execute('SELECT id, sem, syn FROM symbol')}

    def meta(self, db, key, value=None):
        c = self.lit if db == 'literal' else self.asc
        if value is None:
            r = c.execute('SELECT value FROM meta WHERE key=?', (key,)).fetchone(); return json.loads(r[0]) if r else None
        c.execute('INSERT OR REPLACE INTO meta VALUES(?,?)', (key, json.dumps(value)))
    def log(self, kind, **details):
        if getattr(self, 'frozen', False): raise RuntimeError('this estate is frozen; nothing may be written to it')
        self.lit.execute('INSERT INTO event(at, kind, details) VALUES(?,?,?)', (now(), kind, json.dumps(details, ensure_ascii=False)))

    # ---------- literal layer
    def unit(self, kind, form, passage):
        key = (kind, form)
        if key in self._units: return self._units[key], False
        pk, _ = I.encode_unit(form)
        if not I.verify_unit(form, pk): raise RuntimeError(f'certificate round trip failed for {kind} {form!r}')
        cur = self.lit.execute('INSERT INTO unit(kind, form, certificate, first_passage) VALUES(?,?,?,?)', (kind, form, pk, passage))
        self._units[key] = cur.lastrowid; return cur.lastrowid, True
    def literal_thread(self, pid, text):
        """Address thread of a literal: gap, unit, case per word occurrence, then the closing gap (gap 0 = empty)."""
        out = []; at = 0; new = 0; occ = []
        for m in WORD.finditer(text):
            g = text[at:m.start()]; gi = self.unit('gap', g, pid)[0] if g else 0
            code, form = case_code(m.group(0))
            if restore(code, form) != m.group(0): code, form = 3, m.group(0)
            ui, n = self.unit('word', form, pid); new += n
            out += [gi, ui, code]; occ.append((m.start(), m.end())); at = m.end()
        g = text[at:]; out.append(self.unit('gap', g, pid)[0] if g else 0)
        return pack_ints(out), len(occ), new, occ
    def rebuild(self, thread, forms=None):
        xs = unpack_ints(thread); forms = forms or dict(self.lit.execute('SELECT id, form FROM unit'))
        g = lambda i: forms[i] if i else ''
        s = [g(xs[i]) + restore(xs[i + 2], forms[xs[i + 1]]) for i in range(0, len(xs) - 1, 3)]
        return ''.join(s) + g(xs[-1])
    def add_passage(self, rec, source):
        if self.lit.execute('SELECT 1 FROM passage WHERE id=?', (rec['id'],)).fetchone(): return None
        if self.lit.execute('SELECT 1 FROM passage WHERE literal_sha256=?', (rec['literal_sha256'],)).fetchone(): return 'duplicate'
        self.lit.execute('INSERT OR IGNORE INTO source VALUES(?,?,?,?,?,?,?,?,?,?)', (source['id'], source.get('family'), source.get('domain'),
            source.get('author'), source.get('title'), source.get('date'), source.get('licence'), source.get('url'), source.get('role'),
            json.dumps({k: v for k, v in source.items() if k not in ('id', 'family', 'domain', 'author', 'title', 'date', 'licence', 'url', 'role')}, ensure_ascii=False)))
        rowid = (self.lit.execute('SELECT COALESCE(MAX(rowid), 0) + 1 FROM passage').fetchone()[0])
        thread, n, new, occ = self.literal_thread(rowid, rec['literal'])
        assert self.rebuild(thread) == rec['literal'], rec['id']
        prov = {k: rec[k] for k in rec if k not in ('literal', 'derived', 'id', 'source', 'item', 'split')}
        self.lit.execute('INSERT INTO passage(id, source, item, split, role, protected, ingested, literal_sha256, thread, n_occ, provenance, replay, corrects) '
                         'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                         (rec['id'], rec['source'], rec.get('item'), rec.get('split'), rec.get('role', source.get('role')), int(rec.get('protected', 0)), now(),
                          hashlib.sha256(rec['literal'].encode()).hexdigest(), thread, n, json.dumps(prov, ensure_ascii=False),
                          int(rec.get('replay', False)), rec.get('corrects')))
        return dict(new_units=new, occurrences=n, occ_spans=occ)

    # ---------- associative layer
    def literal(self, pid):
        """The readable literal of a passage, rebuilt from its thread and units, checked against its checksum."""
        th, h = self.lit.execute('SELECT thread, literal_sha256 FROM passage WHERE id=?', (pid,)).fetchone()
        t = self.rebuild(th, self._forms())
        if hashlib.sha256(t.encode()).hexdigest() != h: raise RuntimeError('literal checksum mismatch for ' + pid)
        return t
    def _forms(self):
        if getattr(self, '_fcache', None) is None or len(self._fcache) != len(self._units): self._fcache = dict(self.lit.execute('SELECT id, form FROM unit'))
        return self._fcache
    # ---------- postings: rows keyed (kind, bucket); a bucket holds sorted (context suffix, lexeme, count) triples.
    # Two-symbol and single-symbol contexts are their own bucket; three-symbol contexts share a bucket with the
    # other contexts that have the same first two symbols.
    # posting holds experiential evidence only; posting_derived (eligibility.DERIVED_TABLE) holds the counts of conserved
    # passages that are not evidence (machine-derived or undeclared), interrogable only on explicit request.
    def get_posting(self, kind, ctx, table='posting'):
        b, sub = bucket(kind, ctx)
        if table != 'posting':
            import eligibility as EL
            if table != EL.DERIVED_TABLE: raise ValueError(table)
            if not EL.has_derived(self.asc): return {}
        r = self.asc.execute(f'SELECT entries FROM {table} WHERE kind=? AND ctx=?', (kind, b)).fetchone()
        return decode_bucket(r[0]).get(sub, {}) if r else {}
    def add_counts(self, cnt, table='posting'):
        """Merge {(kind, ctx): Counter(lexeme -> n)} into the postings (read, merge, rewrite each bucket)."""
        if table != 'posting':
            import eligibility as EL
            if table != EL.DERIVED_TABLE: raise ValueError(table)
            EL.ensure_derived(self.asc)
        by = collections.defaultdict(dict)
        for (kind, ctx), c in cnt.items():
            b, sub = bucket(kind, ctx); by[(kind, b)][sub] = c
        for (kind, b), subs in by.items():
            r = self.asc.execute(f'SELECT entries FROM {table} WHERE kind=? AND ctx=?', (kind, b)).fetchone()
            cur = decode_bucket(r[0]) if r else {}
            for sub, c in subs.items():
                d = cur.setdefault(sub, {})
                for w, n in c.items(): d[w] = d.get(w, 0) + n
            self.asc.execute(f'INSERT OR REPLACE INTO {table} VALUES(?,?,?,?)', (kind, b, encode_bucket(cur), sum(sum(d.values()) for d in cur.values())))
    def evidence(self):
        """{passage id: (status, route)} under the current eligibility policy (cached by passage count)."""
        import eligibility as EL
        n = self.lit.execute('SELECT COUNT(*) FROM passage').fetchone()[0]
        if getattr(self, '_ev', None) is None or self._ev[0] != n: self._ev = (n, EL.statuses(self.lit))
        return self._ev[1]
    def eligible(self):
        import eligibility as EL
        return {p for p, (s, _) in self.evidence().items() if s == EL.EXPERIENTIAL}
    def lexeme(self, form):
        if form not in self._lex: self._lex[form] = self.asc.execute('INSERT INTO lexeme(form) VALUES(?)', (form,)).lastrowid
        return self._lex[form]
    def symbol(self, z):
        if z not in self._sym: self._sym[z] = self.asc.execute('INSERT INTO symbol(sem, syn) VALUES(?,?)', z).lastrowid
        return self._sym[z]

def align(literal, occ_spans, tokens):
    """Map each derived token to the literal word occurrence it comes from: returns a list, one entry per derived
    token, of (literal occurrence index + 1), or 0 for punctuation, placeholders and anything unmatched.
    Alignment is by sequence matching of lower-cased surface forms, with clitics rejoined to their host."""
    lit = [literal[a:b].lower().replace('\u2019', "'") for a, b in occ_spans]
    surf, owners = [], []          # surface word -> derived token indices it carries
    for ti, t in enumerate(tokens):
        if t in ("n't", "'m", "'re", "'ve", "'ll", "'d", "'s") and surf and owners[-1]:
            host = {'can': 'ca', 'will': 'wo', 'shall': 'sha'}.get(surf[-1], surf[-1]) if t == "n't" else surf[-1]
            surf[-1] = host + t; owners[-1].append(ti)
        elif re.match(r'[^\W\d_]', t): surf.append(t.lower()); owners.append([ti])
        elif t[:1].isdigit():
            parts = re.split(r'[.,]', t)
            for k, p in enumerate(parts): surf.append(p); owners.append([ti] if k == 0 else [])
        else: surf.append('\x00' + t); owners.append([])
    out = [0] * len(tokens)
    sm = difflib.SequenceMatcher(None, lit, surf, autojunk=False)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            for ti in owners[blk.b + k]: out[ti] = blk.a + k + 1
    return out
