"""Plastic Ex Machina: the local interface. It exposes the machine as it works rather than as a chat window.
Every machine output names its kind: faithful (a conserved literal or record), retrospective (uses known context),
prospective (type symbols only, from the frozen model) or abstained.

Usage: python3 server.py --education EDU --personal PERSONAL --nltk NLTK [--port 8080]
The personal estate is created if it does not exist. Nothing here changes a model weight.
"""
import os, sys, json, argparse, hashlib, collections, time, threading, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'estate')); sys.path.insert(0, os.path.join(ROOT, 'benchmarks', 'stagec'))
ap = argparse.ArgumentParser(); ap.add_argument('--education', required=True); ap.add_argument('--personal', required=True); ap.add_argument('--nltk', required=True)
ap.add_argument('--port', type=int, default=8080); ap.add_argument('--host', default='127.0.0.1'); A = ap.parse_args()
import nltk; nltk.data.path.insert(0, A.nltk)
import numpy as np, scipy.sparse as sp
from flask import Flask, jsonify, request, send_from_directory
from ingest import Machine, start_conversation, record_turn, record_feedback, designate
from query import Query
from seqmodel import FrozenModel
import teach as T, store, iterator as I, estate_io as IO, classifier as C, reinterpret as RI, generation as GEN, eligibility as EL
from store import unpack_ints

if A.education == 'operational': A.education, DESIGNATION = GEN.designated()   # the append-only operational designation
else: DESIGNATION = None
if not os.path.exists(os.path.join(A.personal, 'literal.sqlite')): Machine.create_personal(A.personal, A.education, owner='operator')
OPERATIONAL, _GEN = GEN.load_operational(A.education)          # the generation's designated generator, checksum-verified
M = Machine(A.education, A.personal, A.nltk, model=OPERATIONAL)
if M.experimental: sys.exit('refused: this is a designated experimental estate (validation only), not an operational personal estate')
Q = Query(M); T.ensure(M)
LOCK = threading.Lock(); app = Flask(__name__, static_folder=os.path.join(HERE, 'static'))
CONV = {'id': None}
def conv():
    if not CONV['id']: CONV['id'] = start_conversation(M)
    return CONV['id']
def zs(z): return '%s/%s' % z
def ok(**k): return jsonify(k)

# ------------------------------------------------------------------ recall index (all passages, both estates)
IDX = {'n': -1}; IDX_D = {'n': -1}
def recall_index(population='evidence'):
    """BM25 over conserved literal threads. population 'evidence': experiential passages only (I5); 'not_evidence':
    a separate population of conserved passages that are not evidence, used only on explicit request (decision D2)."""
    X = IDX if population == 'evidence' else IDX_D
    n = sum(E.lit.execute('SELECT COUNT(*) FROM passage').fetchone()[0] for E in Q.E)
    if X['n'] == n: return X
    import lib as Lb
    docs, keys = [], []
    for k, E in enumerate(Q.E):
        rev = Q.lexrev(k); el = E.eligible()
        for pid, lx in E.asc.execute('SELECT passage, lex FROM thread'):
            if (pid in el) != (population == 'evidence'): continue
            docs.append([rev[l] for l in unpack_ints(lx) if rev[l] not in C.P and rev[l] != '</p>']); keys.append((k, pid))
    X.update(n=n, bm=Lb.BM25(docs) if docs else None, keys=keys, docs=docs); return X

def provenance(k, pid):
    E = Q.E[k]; r = E.lit.execute('SELECT p.source, p.item, p.role, p.literal_sha256, p.provenance, s.title, s.author, s.licence, s.url, p.ingested FROM passage p '
                                  'LEFT JOIN source s ON s.id = p.source WHERE p.id=?', (pid,)).fetchone()
    return dict(estate=('education', 'personal')[k], passage=pid, source=r[0], item=r[1], role=r[2], literal_sha256=r[3], provenance=json.loads(r[4] or '{}'),
                title=r[1] or r[5], author=r[6], licence=r[7], url=r[8], ingested=r[9])

def snippet(text, words, width=320):
    low = text.lower(); pos = min([low.find(w) for w in words if low.find(w) >= 0] or [0])
    a = max(0, pos - width // 3); return ('…' if a else '') + text[a:a + width] + ('…' if a + width < len(text) else '')

def _recall_in(ix, ws):
    out = []
    if ix['bm'] is None: return out
    s = ix['bm'].scores([ws])[0]; top = np.argsort(-s)[:5]
    for j in top:
        if s[j] <= 0: break
        k, pid = ix['keys'][j]; lit = Q.E[k].literal(pid); doc = collections.Counter(ix['docs'][j]); match = {w: doc[w] for w in set(ws) if doc[w]}
        out.append(dict(kind='faithful', score=round(float(s[j]), 3), provenance=provenance(k, pid), excerpt=snippet(lit, list(match)), matched=match,
                        checksum_verified=hashlib.sha256(lit.encode()).hexdigest() == provenance(k, pid)['literal_sha256']))
    return out
def recall(text, include_machine_derived=False):
    ws = [M.clf.fold(w) for w in M.clf.tokenize(text) if w not in C.P and w not in C.PH]   # a short query is not a passage: no paragraph rule
    if not ws: return dict(kind='abstained', reason='no words to recall by')
    out = _recall_in(recall_index(), ws)
    res = dict(kind='faithful' if out else 'abstained', results=out, method='BM25 over conserved literal threads (lexemes), both estates',
               reason=None if out else 'no conserved passage shares a word with the request')
    if include_machine_derived:
        other = _recall_in(recall_index('not_evidence'), ws)
        for o in other: st, route = Q.E[1 if o['provenance']['estate'] == 'personal' else 0].evidence()[o['provenance']['passage']]; o['evidence'] = dict(status=st, route=route, policy=EL.POLICY)
        res['not_evidence'] = dict(label='conserved, not experiential evidence; a separate population, scored apart', results=other)
    return res

# ------------------------------------------------------------------ association (VSSM, literal, LSA), built lazily
ASSOC = {}
def assoc_tables():
    n = M.per.lit.execute('SELECT COUNT(*) FROM passage').fetchone()[0]
    if ASSOC.get('n') == n: return ASSOC
    import lib as Lb
    rows = collections.defaultdict(collections.Counter)    # VSSM: word -> (L1:z / R1:z) counts, both estates
    for E in Q.E:
        ec = Lb.EstateCounts(E, E.root)
        for (kind, zsq), d in ec.c.items():
            if kind == 1: f = 'L:' + zsq[0]
            elif kind == 2: f = 'R:' + zsq[1]
            else: continue
            for w, c in d.items(): rows[w][f] += c
    lit = collections.defaultdict(collections.Counter)      # literal: word -> neighbouring words, education training + personal
    for k, E in enumerate(Q.E):
        rev = Q.lexrev(k); q = "SELECT t.lex FROM thread t JOIN passage p ON 0" if False else None
        el = E.eligible()
        ids = [p for (p,) in (E.lit.execute("SELECT id FROM passage WHERE split='train'") if k == 0 else E.lit.execute('SELECT id FROM passage')) if p in el]
        for pid in ids:
            L = [rev[l] for l in unpack_ints(E.asc.execute('SELECT lex FROM thread WHERE passage=?', (pid,)).fetchone()[0])]
            for i, w in enumerate(L):
                if w in C.P or w == '</p>': continue
                if i and L[i - 1] != '</p>': lit[w]['l:' + L[i - 1]] += 1
                if i + 1 < len(L) and L[i + 1] != '</p>': lit[w]['r:' + L[i + 1]] += 1
    def matrix(rows, minocc=3):
        words = sorted(w for w, c in rows.items() if sum(c.values()) >= minocc and w.replace("'", '').isalpha()); fx = {}; r, c, v = [], [], []
        for i, w in enumerate(words):
            for f, n in rows[w].items(): r.append(i); c.append(fx.setdefault(f, len(fx))); v.append(n)
        X = sp.csr_matrix((v, (r, c)), shape=(len(words), len(fx)), dtype=float); N = X.sum(); rs = np.asarray(X.sum(1)).ravel(); cs = np.asarray(X.sum(0)).ravel()
        rid = np.repeat(np.arange(X.shape[0]), np.diff(X.indptr)); d = np.log(X.data * N / (rs[rid] * cs[X.indices])); d[d < 0] = 0; X.data = d; X.eliminate_zeros()
        nr = np.sqrt(np.asarray(X.multiply(X).sum(1)).ravel()); nr[nr == 0] = 1; X = sp.diags(1 / nr) @ X
        return dict(words=words, ix={w: i for i, w in enumerate(words)}, X=X.tocsr(), contexts={v_: k_ for k_, v_ in fx.items()})
    ASSOC.update(n=n, vssm=matrix(rows), literal=matrix(lit))
    return ASSOC

def neighbours(word, top=12):
    A_ = assoc_tables(); f = word.lower(); out = {}
    for name in ('vssm', 'literal'):
        t = A_[name]
        if f not in t['ix']: out[name] = dict(kind='abstained', reason='too few counted contexts (fewer than 3 occurrences)'); continue
        v = t['X'][t['ix'][f]]; s = np.asarray((t['X'] @ v.T).todense()).ravel(); s[t['ix'][f]] = -1; best = np.argsort(-s)[:top]
        row = v.tocoo(); ctx = sorted(zip(row.data, row.col), reverse=True)[:8]
        out[name] = dict(kind='retrospective', neighbours=[dict(word=t['words'][i], cosine=round(float(s[i]), 3)) for i in best],
                         strongest_contexts=[dict(context=t['contexts'][c], ppmi=round(float(d), 3)) for d, c in ctx])
    out['vssm']['method'] = 'PPMI over left and right type-symbol contexts, both estates, cosine'
    out['literal']['method'] = 'PPMI over left and right neighbouring words (education training and personal), cosine'
    return out

# ------------------------------------------------------------------ passage views
def interlinear(pid):
    v = Q.passage(pid)
    if not v: return None
    x = T.expand(M, pid) if v['estate'] == 'personal' else dict(expansions=[])
    exp = {e['occurrence']: e['definitions'] for e in x['expansions']}
    for i, t in enumerate(v['thread']): t['definitions'] = exp.get(i, [])
    k = 0 if v['estate'] == 'education' else 1; v['provenance'] = provenance(k, pid)
    v['checksum_verified'] = hashlib.sha256(v['literal'].encode()).hexdigest() == v['provenance']['literal_sha256']
    v['kinds'] = dict(literal='faithful', type_symbol='faithful (a function of the word alone)', occurrence_symbol='retrospective (tagger looks ahead)')
    return v

def history(pid):
    E = M.per; T.ensure(M); sr = {i: zs(z) for z, i in E._sym.items()}; lr = {i: f for f, i in E._lex.items()}
    r = E.asc.execute('SELECT lex, type_symbols FROM thread WHERE passage=?', (pid,)).fetchone()
    if not r: return None
    L = unpack_ints(r[0]); cur = [sr[z] for z in unpack_ints(r[1])]
    versions = [dict(at=at, reason=reason, symbols=[sr[z] for z in unpack_ints(st)]) for st, at, reason in
                E.asc.execute('SELECT type_symbols, superseded_at, reason FROM thread_history WHERE passage=? ORDER BY rowid', (pid,))]
    lit = E.literal(pid); sha, th = E.lit.execute('SELECT literal_sha256, thread FROM passage WHERE id=?', (pid,)).fetchone()
    changed = [i for i in range(len(L)) if any(v['symbols'][i] != cur[i] for v in versions)]
    return dict(kind='faithful', passage=pid, tokens=[lr[l] for l in L], current=cur, versions=versions, changed_positions=changed, literal=lit,
                literal_proof=dict(sha256=sha, rebuilt_from_units_matches=hashlib.sha256(lit.encode()).hexdigest() == sha, literal_thread_sha256=hashlib.sha256(bytes(th)).hexdigest(),
                                   note='Reinterpretation re-derives symbol threads only; the literal, its units, certificates and literal thread are never written.'))

# ------------------------------------------------------------------ routes
@app.get('/')
def index(): return send_from_directory(app.static_folder, 'index.html')

@app.get('/api/status')
def status():
    with LOCK:
        cap = Q.capacity()
        w = {f: hashlib.sha256(open(os.path.join(A.education, 'neural', f), 'rb').read()).hexdigest()[:16] for f in sorted(os.listdir(os.path.join(A.education, 'neural'))) if f.endswith('.safetensors')}
        meta = M.per.meta('literal', 'estate'); edu = M.edu.meta('literal', 'estate')
        gname = M.generation['generation'] if M.generation['record'] == 'GENERATION.json' else edu.get('generation')   # legacy gen1 shows its frozen name
        return ok(education=dict(generation=gname, internal_generation=edu.get('generation'), generation_record=M.generation['record'], frozen=edu.get('frozen'),
                                 passages=cap['education']['passages'], bytes=cap['education']['bytes']), generator=M.model.identity(), designation=DESIGNATION,
                  personal=dict(meta, passages=cap['personal']['passages'], bytes=cap['personal']['bytes'], budget=cap['personal']['budget'], queue=cap['personal']['queue']),
                  weights=w, model=M.model.name, schema=M.schema_checksum[:16], questions_open=len(T.questions(M)))

@app.post('/api/feed')
def feed():
    d = request.get_json(); text = d.get('text', '')
    if not text.strip(): return ok(kind='abstained', reason='nothing to ingest: the text is empty')
    with LOCK:
        r = M.ingest(text, title=d.get('title') or None, source=d.get('source') or None)
        if r['status'] != 'ingested': return ok(kind='faithful', report=r, note='this literal is already conserved; nothing new was stored')
        pid = r['passage']; hook = T.after_ingest(M, pid)
        rowid = M.per.lit.execute('SELECT rowid FROM passage WHERE id=?', (pid,)).fetchone()[0]
        units = [dict(kind=k, form=f, certificate=bytes(c).hex(), bytes=len(c), round_trip=I.verify_unit(f, bytes(c)) if k == 'word' else None)
                 for k, f, c in M.per.lit.execute('SELECT kind, form, certificate FROM unit WHERE first_passage=?', (rowid,))]
        v = interlinear(pid); sur = (r.get('surprise') or {}).get('per_token', [])
        flat = [w for ts in M.tokens(text) for w in ts + ['</p>']]
        prospective = [dict(token=w, bits=round(sur[j - 1], 2) if 0 < j <= len(sur) else None) for j, w in enumerate(flat) if w not in C.P and w not in C.PH and w != '</p>']
        return ok(kind='faithful', report={k: v_ for k, v_ in r.items() if k != 'surprise'}, passage=v, units=units, questions=hook['asked'],
                  taught_applied=hook['assimilated'], prospective=dict(kind='prospective', model=M.model.name, per_token=prospective,
                                                                    mean_bits=round(r['surprise']['symbol_bits'], 3) if r.get('surprise') else None,
                                                                    note='Recorded at ingestion from type symbols only; never rewritten.'))

@app.post('/api/converse')
def converse():
    d = request.get_json(); mode = d.get('mode'); text = d.get('text', '').strip(); cid = conv()
    with LOCK:
        op = record_turn(M, cid, 'operator', mode, text)
        if mode == 'recall': out = recall(text, include_machine_derived=bool(d.get('include_machine_derived')))
        elif mode == 'ask':
            w = text.split()[0].strip('?.,"\u201c\u201d').lower() if text else ''
            look = Q.lookup(w); ent = T.entry(M, w); found = look['education']['counted_occurrences'] + look['personal']['counted_occurrences']
            out = dict(kind='faithful' if (found or ent['definitions']) else 'abstained', lookup=look, entry=ent, passages=Q.passages_with(w, 6),
                       reason=None if (found or ent['definitions']) else f'\u201c{w}\u201d is in neither estate and has not been taught. Teach it to give it a meaning.')
        elif mode == 'repair':
            if '___' not in text: out = dict(kind='abstained', reason='mark the missing word with ___')
            else:
                r = Q.repair(text); out = dict(kind='abstained' if 'abstain' in r else 'retrospective', **r)
        elif mode in ('teach', 'correct'):
            form = (d.get('word') or '').strip().lower(); definition = (d.get('definition') or '').strip(); symbol = (d.get('symbol') or '').strip() or None
            if not form: out = dict(kind='abstained', reason='name the word to teach')
            elif not definition and not symbol: out = dict(kind='abstained', reason='give a definition, a class, or both')
            else:
                corrects = None
                if mode == 'correct':
                    cur = [x for x in T.definitions(M, form) if x['status'] == 'current']
                    if not cur: out = dict(kind='abstained', reason=f'\u201c{form}\u201d has no instruction to correct; teach it first'); corrects = False
                    else: corrects = cur[0]['instruction']
                if corrects is not False:
                    text_def = f'{form}: {definition}' if definition and not definition.lower().startswith(form + ':') else (definition or None)
                    rep = T.teach(M, form, definition=text_def, symbol=symbol, source=d.get('source') or 'operator', authorised_by=d.get('authorised_by') or 'operator',
                                  corrects=corrects, apply_genus=bool(d.get('apply_genus')))
                    out = dict(kind='faithful', report=rep, entry=T.entry(M, form))
        else: out = dict(kind='abstained', reason='unknown mode')
        mt = record_turn(M, cid, 'machine', mode, json.dumps(out, ensure_ascii=False)[:20000], basis=dict(kind=out.get('kind')), abstained=out.get('kind') == 'abstained')
        out.update(turn=mt, operator_turn=op, conversation=cid); return ok(**out)

@app.post('/api/feedback')
def feedback():
    d = request.get_json()
    with LOCK:
        fid = record_feedback(M, d['turn'], d.get('accurate'), d.get('relevant'), d.get('appropriate'), d.get('comment'))
        if d.get('designate'): designate(M, d['turn'], d['designate'])
        return ok(kind='faithful', feedback=fid)

@app.get('/api/questions')
def questions():
    with LOCK: return ok(kind='faithful', questions=T.questions(M), answered=T.questions(M, status='answered'))

@app.get('/api/symbols')
def symbols():
    with LOCK:
        out = [dict(symbol=zs(z), sem=z[0], syn=z[1]) for z in sorted(M.edu._sym) if z[0] != 'punct' and z[1] != 'PH' and (z[0].split('.')[0] in ('noun', 'verb', 'adj', 'adv') or z[0].startswith('name.'))]
        return ok(symbols=out)

@app.get('/api/associate')
def associate():
    w = request.args.get('word', '').strip().lower()
    with LOCK:
        ent = T.entry(M, w)
        return ok(kind='retrospective', word=w, neighbours=neighbours(w), entry=ent, lookup=Q.lookup(w),
                  acquired=dict(instructed=bool(ent['components']), basis=[c['basis'] for c in ent['components']],
                                inferred=M.per.asc.execute("SELECT 1 FROM type_tag t JOIN lexeme l ON l.id=t.lexeme WHERE l.form=? AND t.source='personal reinterpretation'", (w,)).fetchone() is not None))

@app.post('/api/reinterpret')
def run_reinterpret():
    with LOCK: return ok(kind='retrospective', result=RI.reinterpret(M), note='Inferred tags never override instructed entries.')

@app.get('/api/history/<pid>')
def get_history(pid):
    with LOCK:
        h = history(pid); return ok(**h) if h else ok(kind='abstained', reason='history is kept for personal passages only')

@app.get('/api/passages')
def passages():
    est = request.args.get('estate', 'personal'); qx = request.args.get('q', '').lower(); k = 0 if est == 'education' else 1; E = Q.E[k]
    with LOCK:
        rows = E.lit.execute('SELECT p.id, p.source, COALESCE(p.item, s.title), p.n_occ, p.role, p.provenance FROM passage p LEFT JOIN source s ON s.id=p.source ORDER BY p.rowid DESC').fetchall()
        out = [dict(passage=r[0], source=r[1], title=r[2] or json.loads(r[5] or '{}').get('title'), words=r[3], role=r[4], kind=json.loads(r[5] or '{}').get('kind', 'passage')) for r in rows]
        ev = E.evidence()
        for o in out:
            st, route = ev[o['passage']]
            if st != EL.EXPERIENTIAL: o['evidence'] = dict(status=st, route=route, policy=EL.POLICY)
        if qx: out = [o for o in out if qx in (o['title'] or '').lower() or qx in (o['source'] or '').lower()]
        return ok(kind='faithful', estate=est, total=len(out), passages=out[:200])

@app.get('/api/passage/<pid>')
def passage(pid):
    with LOCK:
        v = interlinear(pid); return ok(kind='faithful', **v) if v else ok(kind='abstained', reason='no such passage')

@app.get('/api/unit')
def unit():
    f = request.args.get('form', '')
    with LOCK:
        out = []
        for k, E in enumerate(Q.E):
            r = E.lit.execute("SELECT id, form, certificate FROM unit WHERE kind='word' AND form=?", (f.lower(),)).fetchone()
            if r: out.append(dict(estate=('education', 'personal')[k], unit=r[0], form=r[1], certificate=bytes(r[2]).hex(), bytes=len(r[2]), round_trip=I.verify_unit(r[1], bytes(r[2])),
                                  decoded=I.decode_unit(bytes(r[2])) if hasattr(I, 'decode_unit') else None))
        return ok(kind='faithful' if out else 'abstained', units=out, reason=None if out else 'no unit with that form')

@app.get('/api/capacity')
def capacity():
    with LOCK: return ok(kind='faithful', **Q.capacity())

@app.post('/api/export')
def export():
    d = request.get_json(); out = os.path.join(os.path.dirname(A.personal), 'exports'); os.makedirs(out, exist_ok=True)
    with LOCK:
        M.per.lit.commit(); M.per.asc.commit()
        path = os.path.join(out, time.strftime('personal-%Y%m%d-%H%M%S') + ('.pex' if d.get('passphrase') else '.zip'))
        r = IO.export(A.personal, path, passphrase=d.get('passphrase') or None)
        return ok(kind='faithful', path=path, result=r, fingerprint=IO.fingerprint(A.personal))

@app.get('/api/verify')
def verify():
    with LOCK:
        M.per.lit.commit(); M.per.asc.commit(); return ok(kind='faithful', personal=IO.verify(A.personal, deep=False), fingerprint=IO.fingerprint(A.personal))

@app.get('/api/turns')
def turns():
    with LOCK:
        rows = M.per.lit.execute('SELECT id, conversation, ordinal, speaker, mode, text, abstained, at FROM turn ORDER BY at DESC LIMIT 100').fetchall()
        return ok(kind='faithful', turns=[dict(id=r[0], conversation=r[1], ordinal=r[2], speaker=r[3], mode=r[4], text=r[5][:400], abstained=bool(r[6]), at=r[7]) for r in rows])

# ------------------------------------------------------------------ stage 5 anticipation (read-only; abstains unless the designation activates it)
import anticipate as AN0
def AN_impl():
    """Anticipation implementation named by the current designation entry: 'substrate' selects the adopted path
    (estate/anticipate_substrate.py); absent means Version 0.1 (estate/anticipate.py), unchanged."""
    on, entry = AN0.active()
    if entry and entry.get('anticipation') == 'substrate':
        import anticipate_substrate as A; return A
    return AN0
@app.get('/api/anticipate/status')
def anticipate_status():
    AN = AN_impl(); on, entry = AN.active(); return ok(active=on, designation=entry, configuration_sha256=AN.CONFIG_HASH, label=AN.LABEL)
@app.post('/api/anticipate')
def anticipate_route():
    d = request.get_json() or {}
    with LOCK:
        return ok(**AN_impl().anticipate(M, d.get('context', ''), top_symbols=int(d.get('top_symbols', 5)), top_literals=int(d.get('top_literals', 8)), cursor=d.get('cursor')))

@app.post('/api/external')
def external():
    """External comparison: a response from another system, pasted by the operator. Stored as external:<model>,
    never ingested, never counted, never used in any measure."""
    d = request.get_json(); model = re.sub(r'[^\w.\-]', '', d.get('model', 'unnamed')) or 'unnamed'
    with LOCK:
        cid = conv(); a = record_turn(M, cid, 'operator', 'external-prompt', d.get('prompt', ''))
        b = record_turn(M, cid, 'external:' + model, 'external', d.get('response', ''), basis=dict(ingested=False, counted=False))
        return ok(kind='faithful', recorded=[a, b], speaker='external:' + model, ingested=False)

if __name__ == '__main__':
    app.run(host=A.host, port=A.port, threaded=False, debug=False)
