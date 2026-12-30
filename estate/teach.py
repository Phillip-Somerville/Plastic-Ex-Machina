"""Instructed vocabulary acquisition (Stage C+ Track T, registration + Addendum A). Operation, not training: no weight
changes, and conserved literals, units, certificates and literal threads are never touched.

  ask        an unfamiliar literal (new to both estates, not yet asked) gets exactly one question, with the address
             of every occurrence (passage, literal occurrence index); later occurrences are added to it.
  teach      a definition (conserved as a literal passage of kind 'definition', with its source and authorisation)
             and/or a supplied symbol. Definitions are address-linked to every literal occurrence of the word, now
             and later. The dictionary entry gains a component (basis supplied | definition genus | definition),
             with provenance; nothing in the entry is ever deleted.
  correct    teach(..., corrects=<instruction id>): the earlier instruction is kept, marked superseded.
  assimilate the word's personal type symbol becomes the entry's current symbol; every personal thread holding it is
             re-derived (previous thread kept in thread_history); personal type postings recounted. A supplied
             symbol adds one instructional count, stored apart from experiential counts.
  interrogate definitions(form) and expand(passage) give the linked definitions beside the unchanged literal.
"""
import os, sys, re, json, hashlib, uuid, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store, classifier as C, reinterpret as RI
from store import pack_ints, unpack_ints

LIT_TABLES = """
CREATE TABLE IF NOT EXISTS question(id TEXT PRIMARY KEY, form TEXT UNIQUE, asked TEXT, text TEXT, status TEXT, answered_by TEXT);
CREATE TABLE IF NOT EXISTS question_address(question TEXT, passage TEXT, occurrence INTEGER, added TEXT, UNIQUE(question, passage, occurrence));
CREATE TABLE IF NOT EXISTS instruction(id TEXT PRIMARY KEY, form TEXT, kind TEXT, definition_passage TEXT, symbol TEXT, source TEXT,
    authorised_by TEXT, corrects TEXT, at TEXT, superseded_by TEXT, apply_genus INTEGER);
CREATE TABLE IF NOT EXISTS definition_link(form TEXT, instruction TEXT, definition_passage TEXT, passage TEXT, occurrence INTEGER, linked TEXT,
    UNIQUE(instruction, passage, occurrence));
"""
ASC_TABLES = """
CREATE TABLE IF NOT EXISTS entry_component(id TEXT PRIMARY KEY, form TEXT, sem TEXT, syn TEXT, weight REAL, basis TEXT, instruction TEXT,
    at TEXT, superseded_at TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS instruction_count(form TEXT, symbol TEXT, n INTEGER, instruction TEXT, at TEXT, superseded_at TEXT);
""" + RI.HISTORY + ';'

def ensure(m):
    m.per.lit.executescript(LIT_TABLES); m.per.asc.executescript(ASC_TABLES)

def plural(w): return w + ('es' if re.search(r'(s|x|z|ch|sh)$', w) else 's')
def family(form):
    """The forms one dictionary entry governs: the word, its regular plural, and their possessives."""
    return {form, plural(form), form + "'s", plural(form) + "'"}

def _occurrences(E, forms):
    """(passage, literal occurrence index, unit form) for every word occurrence whose unit form is in forms."""
    uid = {i: f for (i, f) in E.lit.execute("SELECT id, form FROM unit WHERE kind='word'") if f.lower() in forms}
    out = []
    if not uid: return out
    for pid, th in E.lit.execute('SELECT id, thread FROM passage'):
        xs = unpack_ints(th)
        for k, i in enumerate(range(1, len(xs) - 1, 3)):
            if xs[i] in uid: out.append((pid, k, uid[xs[i]].lower()))
    return out

# ------------------------------------------------------------------ ask
def unfamiliar(m, pid):
    """Word forms in a personal passage that are new to both estates (no education lexeme) and carry no instruction."""
    ensure(m); E = m.per; th, = E.lit.execute('SELECT thread FROM passage WHERE id=?', (pid,)).fetchone(); xs = unpack_ints(th)
    forms = dict(E.lit.execute("SELECT id, form FROM unit WHERE kind='word'"))
    taught = {f for (f,) in E.lit.execute('SELECT form FROM instruction')}
    out = collections.OrderedDict()
    for k, i in enumerate(range(1, len(xs) - 1, 3)):
        f = forms[xs[i]].lower()
        if not f.isalpha() or f in m.edu._lex: continue
        head = next((t for t in taught if f in family(t)), None)
        if head: continue
        out.setdefault(f, []).append(k)
    return out

def ask(m, pid):
    """Record questions for the unfamiliar literals of one ingested passage. Returns the questions touched."""
    ensure(m); now = store.now(); asked = []
    for f, occ in unfamiliar(m, pid).items():
        q = m.per.lit.execute('SELECT id FROM question WHERE form=?', (f,)).fetchone()
        if q: qid = q[0]
        else:
            qid = str(uuid.uuid4()); m.per.lit.execute('INSERT INTO question VALUES(?,?,?,?,?,?)', (qid, f, now, f'What does \u201c{f}\u201d mean?', 'open', None))
        for k in occ: m.per.lit.execute('INSERT OR IGNORE INTO question_address VALUES(?,?,?,?)', (qid, pid, k, now))
        asked.append(dict(question=qid, form=f, occurrences=occ, new=q is None))
    m.per.lit.commit(); return asked

def questions(m, status='open'):
    ensure(m)
    rows = m.per.lit.execute('SELECT id, form, asked, text, status, answered_by FROM question' + (' WHERE status=?' if status else ''), (status,) if status else ())
    return [dict(id=r[0], form=r[1], asked=r[2], text=r[3], status=r[4], answered_by=r[5],
                 addresses=[dict(passage=p, occurrence=k) for p, k in m.per.lit.execute('SELECT passage, occurrence FROM question_address WHERE question=?', (r[0],))]) for r in rows]

# ------------------------------------------------------------------ teach, correct, assimilate
def genus(m, definition, form):
    """First noun of the definition's head phrase (before any ';' or ','), tagged by the frozen classifier, and the
    symbol it implies: (its education semantic class, NN). None if no familiar noun."""
    body = definition.split(':', 1)[1] if ':' in definition else definition
    head = re.split(r'[;,(]', body, 1)[0]; ts = m.clf.tokenize(head); tags = m.clf.tag(ts) if ts else []
    for w, t in zip(ts, tags):
        f = m.clf.fold(w)
        if t.startswith('NN') and f not in family(form) and f in m.ttag:
            z = m.type_symbol(w)
            if z[0].startswith('noun.'): return dict(genus=f, symbol='%s/NN' % z[0])
    return None

def teach(m, form, definition=None, symbol=None, source='operator', authorised_by='operator', corrects=None, apply_genus=False, at=None):
    """Instruct the machine about FORM. symbol: 'sem/syn'. Returns a report of every step."""
    ensure(m); P = m.per; now = at or store.now(); iid = str(uuid.uuid4()); form = form.lower(); rep = dict(instruction=iid, form=form)
    dpid = None
    if definition is not None:
        r = m.ingest(definition, title=f'definition of {form}', source=source, kind='definition',
                     extra=dict(defines=form, authorised_by=authorised_by, instruction=iid, corrects_instruction=corrects))
        dpid = r.get('passage') or r.get('duplicate_of'); rep['definition'] = dict(passage=dpid, status=r['status'])
    g = genus(m, definition, form) if definition else None; rep['genus'] = g
    kind = 'correction' if corrects else 'instruction'
    P.lit.execute('INSERT INTO instruction VALUES(?,?,?,?,?,?,?,?,?,?,?)', (iid, form, kind, dpid, symbol, source, authorised_by, corrects, now, None, int(apply_genus)))
    if corrects:
        P.lit.execute('UPDATE instruction SET superseded_by=? WHERE id=?', (iid, corrects))
        P.asc.execute('UPDATE entry_component SET weight=0, superseded_at=? WHERE instruction=? AND superseded_at IS NULL', (now, corrects))
        P.asc.execute('UPDATE instruction_count SET superseded_at=? WHERE instruction=? AND superseded_at IS NULL', (now, corrects))
    # entry components (nothing deleted)
    if symbol:
        sem, syn = symbol.split('/'); P.asc.execute('INSERT INTO entry_component VALUES(?,?,?,?,?,?,?,?,?,?)', (str(uuid.uuid4()), form, sem, syn, 1.0, 'supplied', iid, now, None, kind))
    elif g and apply_genus:
        sem, syn = g['symbol'].split('/'); P.asc.execute('INSERT INTO entry_component VALUES(?,?,?,?,?,?,?,?,?,?)', (str(uuid.uuid4()), form, sem, syn, 1.0, 'definition genus', iid, now, None, 'genus ' + g['genus']))
    elif definition:
        P.asc.execute('INSERT INTO entry_component VALUES(?,?,?,?,?,?,?,?,?,?)', (str(uuid.uuid4()), form, None, None, 0.0, 'definition', iid, now, None,
                                                                                 'genus computed, not applied: ' + json.dumps(g)))
    if symbol: P.asc.execute('INSERT INTO instruction_count VALUES(?,?,?,?,?,?)', (form, symbol, 1, iid, now, None))
    P.lit.execute("UPDATE question SET status='answered', answered_by=? WHERE form IN (%s)" % ','.join('?' * len(family(form))), (iid, *family(form)))
    P.lit.commit(); P.asc.commit()
    rep['linked'] = link(m, form); rep['assimilated'] = assimilate(m, form)
    P.log('teach', instruction=iid, form=form, instruction_kind=kind, definition_passage=dpid, symbol=symbol, source=source, authorised_by=authorised_by,
          corrects=corrects, genus=g, apply_genus=apply_genus, linked=rep['linked'], assimilated=rep['assimilated'], weights_changed=False)
    P.lit.commit(); P.asc.commit(); return rep

def link(m, form):
    """Address-link every current and superseded definition of FORM to every literal occurrence of its forms
    (idempotent; called after teaching and after each later ingestion). Returns the number of new links."""
    ensure(m); P = m.per; fam = family(form); n = 0; now = store.now()
    defs = list(P.lit.execute('SELECT id, definition_passage FROM instruction WHERE form=? AND definition_passage IS NOT NULL', (form,)))
    if not defs: return 0
    dset = {d for _, d in defs}
    for pid, k, f in _occurrences(P, fam):
        if pid in dset: continue                       # the definition's own headword is not an occurrence of use
        for iid, dp in defs:
            cur = P.lit.execute('INSERT OR IGNORE INTO definition_link VALUES(?,?,?,?,?,?)', (form, iid, dp, pid, k, now)); n += cur.rowcount
    P.lit.commit(); return n

def current_symbol(m, form):
    r = m.per.asc.execute('SELECT sem, syn, basis FROM entry_component WHERE form=? AND weight>0 AND superseded_at IS NULL ORDER BY at DESC, rowid DESC LIMIT 1', (form,)).fetchone()
    return (r[0], r[1], r[2]) if r else None

def assimilate(m, form):
    """Apply the entry's current symbol to the word's forms in every personal thread (history kept), recount."""
    cs = current_symbol(m, form)
    if not cs: return dict(applied=None, threads_rederived=0)
    sem, syn, basis = cs; P = m.per
    target = {form: (sem, syn), plural(form): (sem, 'NNS'), form + "'s": (sem, 'NN.gen'), plural(form) + "'": (sem, 'NN.gen')}
    ids = {}
    for f, z in target.items():
        if f in P._lex:
            sid = P.symbol(z); ids[P._lex[f]] = sid
            P.asc.execute('INSERT OR REPLACE INTO type_tag VALUES(?,?,?,?)', (P._lex[f], z[1], sid, 'instruction:' + basis))
    n = 0; at = store.now()
    for pid, lx, st in list(P.asc.execute('SELECT passage, lex, type_symbols FROM thread')):
        L = unpack_ints(lx); Z = unpack_ints(st); Z2 = [ids.get(l, z) for l, z in zip(L, Z)]
        if Z2 == Z: continue
        P.asc.execute('INSERT INTO thread_history VALUES(?,?,?,?,?)', (pid, 'v1', st, at, f'instruction ({basis}): {form} -> {sem}/{syn}'))
        P.asc.execute('UPDATE thread SET type_symbols=? WHERE passage=?', (pack_ints(Z2), pid)); n += 1
    if n: RI.recount_type(m)
    P.lit.commit(); P.asc.commit()
    return dict(applied='%s/%s' % (sem, syn), basis=basis, threads_rederived=n)

def after_ingest(m, pid):
    """Hook for every ingestion: ask about unfamiliar literals, link taught words' new occurrences, and apply their
    current symbol to the new thread."""
    ensure(m); asked = ask(m, pid) if pid in m.per.eligible() else []; taught = sorted({f for (f,) in m.per.lit.execute('SELECT form FROM instruction')})
    out = dict(asked=asked, linked=0, assimilated=[])
    th, = m.per.lit.execute('SELECT thread FROM passage WHERE id=?', (pid,)).fetchone(); xs = unpack_ints(th)
    forms = dict(m.per.lit.execute("SELECT id, form FROM unit WHERE kind='word'")); here = {forms[xs[i]].lower() for i in range(1, len(xs) - 1, 3)}
    for f in [f for f in taught if family(f) & here]:
        out['linked'] += link(m, f)
        if current_symbol(m, f): out['assimilated'].append(assimilate(m, f))
    return out

def instruction_counts(m):
    """{(form, 'sem/syn'): n} of current instructional counts (kept apart from experiential postings)."""
    ensure(m); c = collections.Counter()
    for f, s, n in m.per.asc.execute('SELECT form, symbol, n FROM instruction_count WHERE superseded_at IS NULL'): c[(f, s)] += n
    return c

# ------------------------------------------------------------------ interrogation
def definitions(m, form):
    """Every definition of FORM, current first, each with its literal text (rebuilt and checksum-verified)."""
    ensure(m); P = m.per; out = []
    for iid, kind, dp, sym, src, auth, cor, at, sup in P.lit.execute(
            'SELECT id, kind, definition_passage, symbol, source, authorised_by, corrects, at, superseded_by FROM instruction WHERE form=? ORDER BY at, rowid', (form,)):
        out.append(dict(instruction=iid, kind=kind, symbol=sym, source=src, authorised_by=auth, corrects=cor, at=at, superseded_by=sup,
                        status='superseded' if sup else 'current', definition_passage=dp, text=P.literal(dp) if dp else None))
    return sorted(out, key=lambda d: d['status'] != 'current')

def expand(m, pid):
    """A passage's literal, unchanged, with each linked occurrence expanded by its definitions (current and superseded)."""
    ensure(m); P = m.per; lit = P.literal(pid); occ = [mm.group(0) for mm in store.WORD.finditer(lit)]
    links = collections.defaultdict(set)
    for f, k in P.lit.execute('SELECT DISTINCT form, occurrence FROM definition_link WHERE passage=?', (pid,)): links[k].add(f)
    return dict(passage=pid, literal=lit, literal_sha256=hashlib.sha256(lit.encode()).hexdigest(),
                expansions=[dict(occurrence=k, literal=occ[k], definitions=definitions(m, f)) for k in sorted(links) for f in sorted(links[k])])

def entry(m, form):
    ensure(m)
    comps = [dict(zip(('sem', 'syn', 'weight', 'basis', 'instruction', 'at', 'superseded_at', 'note'), r)) for r in
             m.per.asc.execute('SELECT sem, syn, weight, basis, instruction, at, superseded_at, note FROM entry_component WHERE form=? ORDER BY at, rowid', (form,))]
    return dict(form=form, current=current_symbol(m, form), components=comps, definitions=definitions(m, form),
                instruction_counts={s: n for (f, s), n in instruction_counts(m).items() if f == form})
