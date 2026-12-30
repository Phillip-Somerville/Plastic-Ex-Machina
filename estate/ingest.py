"""Stage B: the personal estate and manual ingestion (charter section 5). No ingestion changes a neural weight.

A personal estate is its own directory (same layered format as the education estate). It names the education
generation and schema it grew on, carries its own certified units for every literal it holds (so it exports,
encrypts and restores on its own), and keeps its own composition counts. Symbols and lexemes are matched to the
education estate by their strings, so a personal estate can be restored onto any compatible education estate.

Ingestion of one passage:
 1 conserve the exact literal and its provenance        5 add its counts (both representations) to the personal postings
 2 certify and address its literal units (verified)      6 measure predictive surprise (frozen model), uncertain
 3 flag a duplicate passage, report novel units            classifications and novel configurations
 4 classify it with the frozen schema v1                  7 queue it for consolidation when warranted
"""
import os, sys, json, uuid, hashlib, collections, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store, classifier as C, derive as DV, generation as GEN, eligibility as EL
from store import Estate, pack_ints, unpack_ints, ctx_key, KIND

class Machine:
    """The education estate (read-only in operation) plus one personal estate, with the frozen schema v1 classifier."""
    def __init__(self, education_root, personal_root, nltk_dir, model=None):
        import nltk; nltk.data.path.insert(0, nltk_dir)
        self.edu = Estate(education_root); self.per = Estate(personal_root)
        rules = json.loads(self.edu.asc.execute("SELECT rules FROM schema WHERE version='v1'").fetchone()[0])
        self.schema_checksum = self.edu.asc.execute("SELECT checksum FROM schema WHERE version='v1'").fetchone()[0]
        self.clf = C.Classifier(nltk_dir, archaic=False, v1=True)
        self.clf.name = set(rules['names']); self.clf.name_kind = rules['name_kinds']
        self.edu_lex = self.edu._lex; self.edu_sym = self.edu._sym
        self.ttag = {f: t for f, t in self.edu.asc.execute('SELECT l.form, t.tag FROM type_tag t JOIN lexeme l ON l.id = t.lexeme')}
        self.model = model; self.generation = GEN.resolve(education_root); self.experimental = self.per.meta('literal', 'experimental')
        if model is not None and getattr(model, 'generation', None) is None: model.generation = self.generation['generation']
        est = self.per.meta('literal', 'estate')
        if est and est.get('schema_checksum') not in (None, self.schema_checksum): raise RuntimeError('personal estate grew on a different schema')

    @staticmethod
    def create_personal(personal_root, education_root, owner=None):
        P = Estate(personal_root, create=True); Ed = Estate(education_root)
        edu = Ed.meta('literal', 'estate'); ck = Ed.asc.execute("SELECT checksum FROM schema WHERE version='v1'").fetchone()[0]
        rules, = Ed.asc.execute("SELECT rules FROM schema WHERE version='v1'").fetchone()
        P.asc.execute('INSERT INTO schema VALUES(?,?,?)', ('v1', rules, ck))
        P.meta('literal', 'estate', dict(kind='personal', generation='personal-1', owner=owner, created=store.now(), education_generation=edu.get('generation'),
                                         schema_checksum=ck, iterator=edu.get('iterator')))
        P.lexeme('</p>'); P.symbol(('punct', '</p>')); P.log('create', education_generation=edu.get('generation'), education_generation_record=GEN.resolve(education_root)['generation']); P.lit.commit(); P.asc.commit()
        return P

    @staticmethod
    def create_experimental(personal_root, education_root, registration):
        """An experimental personal estate for a pre-registered validation. Only such an estate admits the logged
        validation exception to the education duplicate guard; the operational server and command line refuse it."""
        P = Machine.create_personal(personal_root, education_root, owner='experimental:' + registration)
        P.meta('literal', 'experimental', dict(registration=registration, education_duplicate_exception=True, created=store.now()))
        P.log('experimental_designation', registration=registration); P.lit.commit(); P.asc.commit(); return P

    # ---------- provenance (append-only): the education generation and generator this estate is computed against
    def provenance(self):
        return dict(education_generation=self.generation['generation'], generation_record=self.generation['record'],
                    generator=self.model.identity() if self.model is not None else None)
    def _bind(self):
        """Append a 'bind' event when the generation or generator differs from the last binding. Never rewrites
        earlier events, creation metadata or scores; committed with the write that triggered it."""
        cur = self.provenance(); row = self.per.lit.execute("SELECT details FROM event WHERE kind='bind' ORDER BY id DESC LIMIT 1").fetchone()
        prev = json.loads(row[0]) if row else None
        if prev is None or {k: prev.get(k) for k in cur} != cur: self.per.log('bind', **cur, previous={k: prev.get(k) for k in cur} if prev else None)

    # ---------- prospective interface: words in, type symbols derived from each word alone (no tagger look-ahead)
    def type_symbol(self, w):
        if w in C.P: return ('punct', w)
        if w in C.PH: return C.PH[w]
        if w == '</p>': return ('punct', '</p>')
        f = self.clf.fold(w); tt = self.ttag.get(f) or self.clf.suffix_tag(f)
        return self.clf.symbol(f, tt)
    def prospective_surprise(self, flat_words):
        """Prospective symbol bits per token. Accepts words only; symbols are type-majority, functions of each word
        alone, so no score can depend on a later token. Occurrence symbols never enter this path."""
        if not self.model: return None
        words = [str(w) for w in flat_words]
        return self.model.score(words, [self.type_symbol(w) for w in words])
    def derived(self, literal): return DV.derive(literal, 'personal')    # personal rule: every paragraph with a word (maintenance 2026-12-29; was the corpus plain-text rule)
    def tokens(self, literal): return [t for t in (self.clf.tokenize(p) for p in self.derived(literal).split('\n\n')) if t]

    def instructed(self):
        """{form: (sem, syn)} from personal instruction (teach.py); used retrospectively by classification only."""
        try:
            return {f: (s, y) for f, s, y in self.per.asc.execute("SELECT l.form, s.sem, s.syn FROM type_tag t JOIN lexeme l ON l.id = t.lexeme JOIN symbol s ON s.id = t.symbol WHERE t.source LIKE 'instruction:%'")}
        except Exception: return {}
    def classify(self, paras):
        """Occurrence and type-majority symbols for tokenised paragraphs; returns flat token list and both symbol lists.
        A word with a personal instructed entry takes its taught symbol (type) and its taught semantic class (occurrence)."""
        flat, so, st, uncertain = [], [], [], collections.Counter(); taught = self.instructed()
        for ts in paras:
            tags = self.clf.tag(ts)
            for w, t in zip(ts, tags):
                if w in C.P: z = ('punct', w); so.append(z); st.append(z)
                elif w in C.PH: so.append(C.PH[w]); st.append(C.PH[w])
                else:
                    f = self.clf.fold(w); tt = self.ttag.get(f)
                    if tt is None: uncertain['unseen in education'] += 1; tt = self.clf.suffix_tag(f)
                    zo, zt = self.clf.symbol(f, t), self.clf.symbol(f, tt)
                    if f in taught: zt = taught[f]; zo = (taught[f][0], zo[1]); uncertain['instructed'] += 1
                    if zo[0] == 'unknown': uncertain['no WordNet class'] += 1
                    if zo != zt: uncertain['occurrence differs from type'] += 1
                    so.append(zo); st.append(zt)
                flat.append(w)
            flat.append('</p>'); so.append(('punct', '</p>')); st.append(('punct', '</p>'))
        return flat, so, st, uncertain

    def _eligible_units(self):
        """Word units held by experiential personal passages, or None when every personal passage is experiential."""
        P = self.per; ev = P.evidence(); el = {p for p, (st, _) in ev.items() if st == EL.EXPERIENTIAL}
        if len(el) == len(ev): return None
        key = (len(ev), len(el))
        if getattr(self, '_eu', (None,))[0] != key:
            ids = set()
            for pid, th in P.lit.execute('SELECT id, thread FROM passage'):
                if pid in el: xs = unpack_ints(th); ids.update(xs[i] for i in range(1, len(xs) - 1, 3))
            self._eu = (key, ids)
        return self._eu[1]
    def counts_of(self, flat, zs_ids, lex_ids, punct, offset):
        cnt = collections.defaultdict(collections.Counter); start = 0
        for i in range(len(flat) + 1):
            if i == len(flat) or flat[i] == '</p>':
                L, Z = lex_ids[start:i], zs_ids[start:i]
                zz = lambda k: Z[k] if 0 <= k < len(Z) else (-1 if k < 0 else 4094)
                for j, w in enumerate(L):
                    if Z[j] in punct: continue
                    for kind, ks in (('S', (0,)), ('L', (-1, 0)), ('R', (0, 1)), ('L3', (-2, -1, 0)), ('R3', (0, 1, 2))):
                        cnt[(KIND[kind] + offset, ctx_key(kind, [zz(j + x) for x in ks]))][w] += 1
                start = i + 1
        return cnt

    def ingest(self, text, title=None, source=None, protected=False, kind='passage', corrects=None, at=None, extra=None, allow_education_duplicate=False):
        t0 = time.time(); P = self.per
        literal = text
        sha = hashlib.sha256(literal.encode()).hexdigest()
        if allow_education_duplicate and not (self.experimental or {}).get('education_duplicate_exception'):
            raise PermissionError('the education duplicate exception is available only to designated experimental estates')
        dup = P.lit.execute('SELECT id FROM passage WHERE literal_sha256=?', (sha,)).fetchone()          # personal guard: always
        if dup: return dict(status='duplicate', duplicate_of=dup[0])
        edup = self.edu.lit.execute('SELECT id FROM passage WHERE literal_sha256=?', (sha,)).fetchone()
        exception = None
        if edup:
            if not allow_education_duplicate: return dict(status='duplicate', duplicate_of=edup[0])
            exception = dict(registration=self.experimental['registration'], education_duplicate_of=edup[0])   # logged in the ingest event
        self._bind(); pid = str(uuid.uuid4()); sid = source or 'operator'
        src = dict(id=sid, family='personal', domain=None, author='operator', title=title, date=None, licence='private', url=None, role='personal')
        # 1-2: conserve and certify (each new unit verified by exact round trip inside Estate.unit)
        eu = self._eligible_units()          # a unit counts as known only if experiential evidence holds it (I5)
        known = lambda k, f: (k, f) in self.edu._units or ((k, f) in P._units and (eu is None or P._units[(k, f)] in eu))
        info_new = sum(1 for m in store.WORD.finditer(literal) if not known('word', store.case_code(m.group(0))[1]))
        rec = dict(id=pid, source=sid, item=title, split=None, role='personal', protected=protected, literal=literal, literal_sha256=sha,
                   kind=kind, corrects=corrects, family='personal', title=title, **(extra or {}))
        info = P.add_passage(rec, src)
        status, route = P.evidence()[pid]; table = 'posting' if status == EL.EXPERIENTIAL else EL.DERIVED_TABLE
        # 4: classify (frozen schema v1)
        paras = self.tokens(literal); flat, so, st, uncertain = self.classify(paras)
        lex = [P.lexeme(self.clf.fold(w)) if w not in ('</p>',) else P.lexeme('</p>') for w in flat]
        zo = [P.symbol(z) for z in so]; zt = [P.symbol(z) for z in st]
        al = store.align(literal, info['occ_spans'], flat)
        words = [i for i, w in enumerate(flat) if w not in C.P and w not in C.PH and w != '</p>']
        share = sum(1 for i in words if al[i]) / max(1, len(words))
        P.asc.execute('INSERT INTO thread VALUES(?,?,?,?,?,?,?,?)', (pid, 'v1', pack_ints(lex), pack_ints(zo), pack_ints(zt), pack_ints(al), len(flat), share))
        # 6a: novel configurations, measured against everything counted before this passage
        novel_cfg = self.novel_configurations(flat, st)
        # 5: counts (both representations)
        punct = {P._sym[z] for z in P._sym if z[0] == 'punct' or z[1] == 'PH'}
        P.add_counts(self.counts_of(flat, zt, lex, punct, 0), table); P.add_counts(self.counts_of(flat, zo, lex, punct, 10), table)
        # 6b: predictive surprise from the frozen sequence model
        surprise = self.prospective_surprise(flat)
        # 7: queue
        reasons = []
        if info_new: reasons.append(('words new to both estates', info_new))
        if uncertain['unseen in education']: reasons.append(('words unseen in education', uncertain['unseen in education']))
        if novel_cfg['share'] > 0.25: reasons.append(('novel configurations', round(novel_cfg['share'], 3)))
        if surprise and surprise['symbol_bits'] > 6.0: reasons.append(('predictive surprise', round(surprise['symbol_bits'], 3)))
        if status != EL.EXPERIENTIAL: reasons = []       # conserved, not evidence: nothing is queued for learning from it
        for r, s in reasons: P.asc.execute('INSERT INTO queue VALUES(?,?,?,?)', (pid, r, s, store.now()))
        report = dict(status='ingested', passage=pid, words=len(words), literal_units_new=info['new_units'], words_new_to_both_estates=info_new,
                      tokens=len(flat), aligned_share=round(share, 4), uncertain=dict(uncertain), novel_configurations=novel_cfg, surprise=surprise,
                      queued=reasons, seconds=round(time.time() - t0, 3), weights_changed=False, provenance=self.provenance())
        if exception: report['education_duplicate_exception'] = exception
        if status != EL.EXPERIENTIAL: report['evidence'] = dict(status=status, route=route, policy=EL.POLICY, counted_in=table)
        P.log('ingest', **{k: v for k, v in report.items() if k not in ('novel_configurations',)}); P.lit.commit(); P.asc.commit()
        return report

    def novel_configurations(self, flat, st):
        """Share of word positions whose left three-symbol context (type majority) has never been counted in either
        estate (called before the passage's own counts are added); composition can still resolve them from their parts."""
        n = novel = 0; seg = []
        for i, w in enumerate(flat):
            if w == '</p>': seg = []; continue
            seg.append(i)
            if w in C.P or w in C.PH: continue
            n += 1; k = len(seg) - 1
            ctx = [st[seg[k - 2]] if k >= 2 else None, st[seg[k - 1]] if k >= 1 else None, st[i]]
            seen = False
            for E in (self.edu, self.per):
                if any(z is not None and z not in E._sym for z in ctx): continue
                ids = [E._sym[z] if z is not None else -1 for z in ctx]
                c = E.get_posting(KIND['L3'], ctx_key('L3', ids))
                if c: seen = True; break
            novel += not seen
        return dict(positions=n, share=novel / max(1, n))

# ---------------------------------------------------------------- conversation records (dialogue itself is stage C)
def _id(): return str(uuid.uuid4())
def start_conversation(m, generation=None):
    cid = _id(); m.per.lit.execute('INSERT INTO conversation VALUES(?,?,?,?)', (cid, generation or 'personal-1', store.now(), None)); m.per.lit.commit(); return cid
def record_turn(m, conversation, speaker, mode, text, basis=None, abstained=False):
    """speaker: 'operator', 'machine' or 'external:<model>'. External turns are recorded but never ingested or counted."""
    n = m.per.lit.execute('SELECT COUNT(*) FROM turn WHERE conversation=?', (conversation,)).fetchone()[0]
    m._bind(); tid = _id(); versions = dict(schema=m.schema_checksum, model=getattr(m.model, 'name', None), model_sha256=getattr(m.model, 'sha256', None),
                                       education_generation=m.generation['generation'])
    m.per.lit.execute('INSERT INTO turn VALUES(?,?,?,?,?,?,?,?,?,?)', (tid, conversation, n, speaker, mode, text, json.dumps(basis, ensure_ascii=False), int(abstained),
                                                                       json.dumps(versions), store.now()))
    m.per.lit.commit(); return tid
def record_feedback(m, turn, accurate=None, relevant=None, appropriate=None, comment=None):
    fid = _id(); m.per.lit.execute('INSERT INTO feedback VALUES(?,?,?,?,?,?,?)', (fid, turn, accurate, relevant, appropriate, comment, store.now())); m.per.lit.commit(); return fid
def designate(m, turn, kind='conserve'):
    """Designate a turn for conservation (it becomes a personal passage, with machine provenance if the machine said it)
    or for later learning (recorded only in Version 0.1)."""
    sp, text = m.per.lit.execute('SELECT speaker, text FROM turn WHERE id=?', (turn,)).fetchone()
    if sp.startswith('external:'): raise ValueError('external-model turns are never conserved as experience')
    pid = None
    if kind == 'conserve':
        r = m.ingest(text, title=f'conversation turn {turn}', source='dialogue:' + ('machine' if sp == 'machine' else 'operator'))
        pid = r.get('passage') or r.get('duplicate_of')
    m.per.lit.execute('INSERT INTO designation VALUES(?,?,?,?,?)', (_id(), turn, kind, pid, store.now())); m.per.lit.commit(); return pid
