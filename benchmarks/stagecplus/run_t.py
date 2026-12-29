"""Stage C+ Track T: instructed vocabulary acquisition. Run once, as registered (Track T section and Addendum A).
Usage: python3 run_t.py NLTK EDU TEACH_DIR OUT
Implementation decisions fixed before scoring (recorded in the output):
 T-D1 TR: a query whose scores are all equal (nothing retrieved) has precision 0, recorded as abstained.
 T-D2 TR pool text for the dense arm: each training paragraph's lexemes joined by spaces (the thread as conserved).
 T-D3 the query is the current linked definitions' literal text, or the bare nonce if none; the nonce's tokens take
      the entry's current symbol (plural NNS) in the symbolic features; without an entry, its education-function guess.
 T-D4 instructions come from WordNet 3.0 (source 'wordnet-3.0'), authorised by the operator.
 T-D5 Wc in the experienced regime: W, then the acquisition paragraphs, then the correction, so that the correction
      must re-derive threads of experience. Immediate regime: W, then the correction.
 T-D6 U experienced: the acquisition paragraphs, then the Stage C inference rule (reinterpret.py).
 T-D7 TC and TR use estates that never hold a probe paragraph; TI uses separate estates that hold the early probe.
 T-D8 TI syntactic agreement compares with the education syntactic class of the original form (plural: NNS unless tagged).
"""
import sys, os, json, time, re, hashlib, collections, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'stagec')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
NL, EDU, TD, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
import nltk; nltk.data.path.insert(0, NL)
import lib as Lb, classifier as C, teach as Tm, reinterpret as RI, store
from ingest import Machine
from seqmodel import FrozenModel
from store import Estate, unpack_ints
T0 = time.time(); RUN = time.strftime('%H%M%S'); BASE = f'/home/claude/stagecplus/t-{RUN}'
def log(*a): print('[%6.0fs]' % (time.time() - T0), *a, flush=True)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def save(n, o): json.dump(o, open(os.path.join(OUT, n + '.json'), 'w'), indent=1, default=float)
MODELS = [EDU + '/neural/spr_type_s0_n3000.safetensors', EDU + '/neural/control_type_s1_n3000.safetensors', '/home/claude/stagec/minilm/model.safetensors']
W_BEFORE = {os.path.basename(f): sha(f) for f in MODELS}; FROZEN = json.load(open(EDU + '/FROZEN.json'))['files']
ITEMS = [json.loads(l) for l in open(f'{TD}/T_items_audited.jsonl')]
FM = FrozenModel(EDU + '/neural/spr_type_s0_n3000'); m0 = Machine(EDU, '/home/claude/stagec/gates-personal', NL); FZ = Lb.Featurizer(m0); E = m0.edu
def zstr(z): return '%s/%s' % z
SRC = 'wordnet-3.0'
# ---------------------------------------------------------------- education training paragraphs (pool and literal counts)
lexrev = {i: f for f, i in E._lex.items()}; symrev = {i: zstr(z) for z, i in E._sym.items()}; TRAIN = []
for (pid,) in E.lit.execute("SELECT id FROM passage WHERE split='train'"):
    lx, st = E.asc.execute('SELECT lex, type_symbols FROM thread WHERE passage=?', (pid,)).fetchone(); w_, z_ = [], []
    for l, z in zip(unpack_ints(lx), unpack_ints(st)):
        if lexrev[l] == '</p>':
            if w_: TRAIN.append((w_, z_))
            w_, z_ = [], []
        else: w_.append(lexrev[l]); z_.append(symrev[z])
    if w_: TRAIN.append((w_, z_))
lit_edu = Lb.LitCounts()
for ws, zs in TRAIN: lit_edu.add(ws)
edu_counts = Lb.EstateCounts(E, 'education'); log('training paragraphs', len(TRAIN))
# ---------------------------------------------------------------- estates
COND = ['U', 'S', 'D', 'Dg', 'F', 'W', 'Wc']; REG = ['immediate', 'experienced']
def instruct(mm, it, cond, phase):
    f = it['nonce']; r = []
    if cond == 'S': r.append(Tm.teach(mm, f, symbol=it['symbol'], source=SRC))
    elif cond == 'D': r.append(Tm.teach(mm, f, definition=it['definition'], source=SRC))
    elif cond == 'Dg': r.append(Tm.teach(mm, f, definition=it['definition'], source=SRC, apply_genus=True))
    elif cond == 'F': r.append(Tm.teach(mm, f, definition=it['definition'], symbol=it['symbol'], source=SRC))
    elif cond in ('W', 'Wc') and phase == 'first': r.append(Tm.teach(mm, f, definition=it['wrong']['definition'], symbol=it['wrong']['symbol'], source=SRC))
    elif cond == 'Wc' and phase == 'correct':
        cur = [d for d in Tm.definitions(mm, f) if d['status'] == 'current'][0]
        r.append(Tm.teach(mm, f, definition=it['definition'], symbol=it['symbol'], source=SRC, corrects=cur['instruction']))
    return r
def lit_state(Ep):
    out = {}
    for pid, sha_, th in Ep.lit.execute('SELECT id, literal_sha256, thread FROM passage'):
        xs = unpack_ints(th); units = sorted({xs[i] for i in range(1, len(xs) - 1, 3)} | {xs[i] for i in range(0, len(xs), 3) if xs[i]})
        certs = hashlib.sha256(b''.join(bytes(Ep.lit.execute('SELECT certificate FROM unit WHERE id=?', (u,)).fetchone()[0]) for u in units)).hexdigest()
        out[pid] = (sha_, hashlib.sha256(bytes(th)).hexdigest(), certs)
    return out
def build(purpose, cond, regime):
    root = f'{BASE}/{purpose}-{cond}-{regime}'; os.makedirs(BASE, exist_ok=True); Machine.create_personal(root, EDU); mm = Machine(EDU, root, NL, model=FM); Tm.ensure(mm)
    rec = dict(root=root, duplicates=[], ingested=collections.defaultdict(list), reports=collections.defaultdict(list), early={}, t1={})
    def feed(text, title, it):
        r = mm.ingest(text, title=title, source='stagecplus-t')
        if r['status'] != 'ingested': rec['duplicates'].append(title); return None
        Tm.after_ingest(mm, r['passage']); rec['ingested'][it['nonce']].append(text); return r['passage']
    if purpose == 'ti':
        for it in ITEMS:
            e = next(p for p in it['probe'] if p['id'] == it['early']); pid = feed(e['text'], e['id'], it); rec['early'][it['nonce']] = pid
        rec['questions_t1'] = Tm.questions(mm); rec['t1'] = {f: snapshot(mm, pid, it) for (f, pid), it in zip(rec['early'].items(), ITEMS)}
        rec['ingested'] = collections.defaultdict(list)                     # TI counts only the condition's material
        rec['events_t1'] = {r_[0]: r_[1] for r_ in mm.per.lit.execute("SELECT id, details FROM event WHERE kind='ingest'")}
    for it in ITEMS:
        for r in instruct(mm, it, cond, 'first'): rec['reports'][it['nonce']].append(r)
    if regime == 'experienced':
        for it in ITEMS:
            for a in it['acquisition']: feed(a['text'], a['id'], it)
        if cond == 'U': rec['reinterpret'] = RI.reinterpret(mm)
    if cond == 'Wc':
        rec['lit_before_correction'] = lit_state(mm.per)
        rec['entry_before_correction'] = {it['nonce']: Tm.entry(mm, it['nonce']) for it in ITEMS}
        for it in ITEMS:
            for r in instruct(mm, it, cond, 'correct'): rec['reports'][it['nonce']].append(r)
        rec['lit_after_correction'] = lit_state(mm.per)
    for it in ITEMS:
        for d in Tm.definitions(mm, it['nonce']):
            if d['definition_passage']: rec['ingested'][it['nonce']].append(d['text'])
    return mm, rec
def original_form(it, f):
    if f == it['nonce']: return it['target']
    if f == it['plural']:
        for pl in (it['target'] + 's', it['target'] + 'es'):
            if pl in m0.ttag: return pl
        return it['target'] + 's'
    mm_ = re.fullmatch(r"(.+?)('s|')", f); return (original_form(it, mm_.group(1)) or '') + mm_.group(2) if mm_ else None
def snapshot(mm, pid, it):
    Ep = mm.per; lr = {i: f for f, i in Ep._lex.items()}; sr = {i: zstr(z) for z, i in Ep._sym.items()}
    lx, st = Ep.asc.execute('SELECT lex, type_symbols FROM thread WHERE passage=?', (pid,)).fetchone(); occ = []
    for l, z in zip(unpack_ints(lx), unpack_ints(st)):
        f = lr[l]
        if re.fullmatch(r"(%s|%s)('s|')?" % (it['nonce'], it['plural']), f):
            o = original_form(it, f); occ.append(dict(form=f, symbol=sr[z], original=o, original_symbol=zstr(m0.type_symbol(o))))
    sem = [o['symbol'].split('/')[0] == it['symbol'].split('/')[0] for o in occ]; syn = [o['symbol'].split('/', 1)[1] == o['original_symbol'].split('/', 1)[1] for o in occ]
    return dict(occurrences=occ, semantic=float(np.mean(sem)) if sem else None, syntactic=float(np.mean(syn)) if syn else None, thread=hashlib.sha256(bytes(st)).hexdigest(),
                thread_blob=bytes(st).hex(), literal=lit_state(Ep)[pid])
# ---------------------------------------------------------------- TR machinery
def pool_feats(ws, zs):
    F = dict(words=[], sym=[], lex=[]); W = ['<s>'] + ws + ['</s>']; Z = ['<s>'] + zs + ['</s>']
    for i in range(1, len(W) - 1):
        if Lb.is_punct_sym(Z[i]): continue
        F['words'].append(W[i]); F['sym'].append('%s|%s|%s' % (Z[i - 1], Z[i], Z[i + 1])); F['lex'].append('%s|%s|%s' % (Z[i - 1], W[i], Z[i + 1]))
    return F
log('TR pool indexes'); PF = [pool_feats(ws, zs) for ws, zs in TRAIN]
BMW = Lb.BM25([f['words'] for f in PF]); BMS = Lb.BM25([f['sym'] for f in PF]); BML = Lb.BM25([f['lex'] for f in PF])
LSA = Lb.LSA([f['words'] for f in PF]); LSA_D = LSA.embed([f['words'] for f in PF]); DENSE = Lb.Dense('/home/claude/stagec/minilm')
DENSE_D = DENSE.embed([' '.join(ws) for ws, zs in TRAIN], bs=128); log('pool embedded')
REL = {it['nonce']: np.array([bool({it['target'], it['target'] + 's', it['target'] + 'es', it['target'] + "'s"} & set(ws)) for ws, zs in TRAIN]) for it in ITEMS}
def query_feats(mm, text, it):
    cur = Tm.current_symbol(mm, it['nonce']); fam = Tm.family(it['nonce']); ws, zs = [], []
    if not cur:                                      # uninstructed: the context-inferred symbol, if the Stage C rule gave one
        r = mm.per.asc.execute("SELECT s.sem, s.syn FROM type_tag t JOIN lexeme l ON l.id = t.lexeme JOIN symbol s ON s.id = t.symbol WHERE l.form=? AND t.source='personal reinterpretation'", (it['nonce'],)).fetchone()
        cur = (r[0], r[1], 'inferred') if r else None
    for w in mm.clf.tokenize(text):
        f = mm.clf.fold(w) if w not in C.P and w not in C.PH else w
        if f in fam and cur: z = '%s/%s' % (cur[0], 'NNS' if f == it['plural'] else ('NN.gen' if f.endswith("'s") or f.endswith("'") else cur[1]))
        else: z = zstr(m0.type_symbol(w))
        ws.append(f); zs.append(z)
    return pool_feats(ws, zs)
def p10(scores, rel):
    if np.allclose(scores, scores[0]): return 0.0, True
    top = np.argsort(-scores, kind='stable')[:10]; return float(rel[top].mean()), False
def tr(mm, rec):
    rows = []
    for it in ITEMS:
        defs = [d for d in Tm.definitions(mm, it['nonce']) if d['status'] == 'current' and d['text']]
        text = '\n\n'.join(d['text'] for d in defs) if defs else it['nonce']
        te8 = all(d['text'] == mm.per.literal(d['definition_passage']) for d in defs)
        qf = query_feats(mm, text, it); rel = REL[it['nonce']]
        sw = BMW.scores([qf['words']])[0]; ss = BMS.scores([qf['sym']])[0]; sl = BML.scores([qf['lex']])[0]
        comb = Lb.minmax_rows(sw[None])[0] * 1 + Lb.minmax_rows(ss[None])[0] * 0.25 + Lb.minmax_rows(sl[None])[0] * 0
        lsa = LSA_D @ LSA.embed([qf['words']])[0]; den = DENSE_D @ DENSE.embed([text])[0]
        r = dict(nonce=it['nonce'], target=it['target'], query=text, expansion_is_linked_literal=te8)
        for name, s in (('bm25', sw), ('vssm_combined', comb), ('lsa', lsa), ('dense', den)):
            r[name], r[name + '_abstained'] = p10(s, rel)
        rows.append(r)
    return rows
# ---------------------------------------------------------------- TC machinery
class InstructionLayer:
    def __init__(self, mm):
        self.name = 'instruction'; self.c = {}
        for (f, s), n in Tm.instruction_counts(mm).items(): self.c.setdefault((0, (s,)), {})[f] = n
        self.tot = {k: sum(v.values()) for k, v in self.c.items()}; self.syms = sorted({k[1][0] for k in self.c})
def nonce_rx(it): return re.compile(r'\b(%s|%s)\b' % (re.escape(it['nonce']), re.escape(it['plural'])), re.I)
MASKED = {p['id']: nonce_rx(it).sub('MASKTOKEN', p['text']) for it in ITEMS for p in it['probe']}
SCORER_INPUTS = []
def positions():
    out = []
    for it in ITEMS:
        for p in it['probe']:
            SCORER_INPUTS.append(MASKED[p['id']]); view = FZ.seqs(MASKED[p['id']]); orig = FZ.seqs(p['text'])
            assert [len(w) for w, _ in view] == [len(w) for w, _ in orig]
            for (vw, vz), (ow, oz) in zip(view, orig):
                W = [None if w.startswith('masktoken') else w for w in vw]; Z = [None if w is None else z for w, z in zip(W, vz)]
                for i, w in enumerate(vw):
                    if w.startswith('masktoken'): out.append(dict(nonce=it['nonce'], probe=p['id'], W=W, Z=Z, i=i, target=ow[i]))
    return out
POS = positions()
def ctx(Z, W, i):
    g = lambda s, k, e: s[k] if 0 <= k < len(s) else e
    l1 = g(Z, i - 1, '<s>'); l2 = g(Z, i - 2, '<s>') if l1 is not None else None; r1 = g(Z, i + 1, '</s>'); r2 = g(Z, i + 2, '</s>') if r1 is not None else None
    return l2, l1, r1, r2, g(W, i - 1, '<s>'), g(W, i + 1, '</s>')
def personal_paras(Ep):
    lr = {i: f for f, i in Ep._lex.items()}; sr = {i: zstr(z) for z, i in Ep._sym.items()}; out = []
    for lx, st in Ep.asc.execute('SELECT lex, type_symbols FROM thread'):
        w_, z_ = [], []
        for l, z in zip(unpack_ints(lx), unpack_ints(st)):
            if lr[l] == '</p>':
                if w_: out.append((w_, z_))
                w_, z_ = [], []
            else: w_.append(lr[l]); z_.append(sr[z])
        if w_: out.append((w_, z_))
    return out
def tc(mm):
    IL = InstructionLayer(mm); CM = Lb.Layered([edu_counts, Lb.EstateCounts(mm.per, 'personal'), IL])
    lp = Lb.LitCounts()
    for ws, zs in personal_paras(mm.per): lp.add(ws)
    li = Lb.LitCounts()
    for (f, s), n in Tm.instruction_counts(mm).items(): li.uni[f] += n
    LM = Lb.LitModel([lit_edu, lp, li]); rows = []
    for p in POS:
        l2, l1, r1, r2, lw, rw = ctx(p['Z'], p['W'], p['i'])
        dv, mix = Lb.vssm_repair(CM, l2, l1, r1, r2); P = LM.dist(lw, rw); dc = Lb.product(dv, LM.as_dict(P, dv))
        row = dict(probe=p['probe'], nonce=p['nonce'], target=p['target'], vssm_symbolic=Lb.rank_in(dv, p['target']), literal_context=LM.rank(P, p['target']), vssm_combined=Lb.rank_in(dc, p['target']))
        if row['vssm_combined'] and row['vssm_combined'] <= 10 and mix:
            z = max(mix, key=lambda x: x[1] * Lb.vssm_dist(CM, l2, l1, x[0], r1, r2).get(p['target'], 0))[0]; row['support_S'] = CM.split(0, [z], p['target'])
        rows.append(row)
    return rows
def m1(mm, rec):
    out = dict(probes_absent=True, counts_exact=True, failures=[])
    held = {h for (h,) in mm.per.lit.execute('SELECT literal_sha256 FROM passage')}
    psha = {hashlib.sha256(p['text'].encode()).hexdigest() for it in ITEMS for p in it['probe']} | {hashlib.sha256(t.encode()).hexdigest() for t in MASKED.values()}
    if held & psha: out['probes_absent'] = False
    Ep = mm.per
    for it in ITEMS:
        frx = re.compile(r"(%s|%s)('s|')?" % (re.escape(it['nonce']), re.escape(it['plural']))); ids = [i for f, i in Ep._lex.items() if frx.fullmatch(f)]; got = 0
        for kind, b, blob in Ep.asc.execute('SELECT kind, ctx, entries FROM posting WHERE kind=0'):
            for d in store.decode_bucket(blob).values(): got += sum(d.get(i, 0) for i in ids)
        expect = sum(len(re.findall(r"\b(%s|%s)\b" % (it['nonce'], it['plural']), t, re.I)) for t in rec['ingested'][it['nonce']])
        if got != expect: out['counts_exact'] = False; out['failures'].append((it['nonce'], got, expect))
    return out
# ---------------------------------------------------------------- run every condition
RES = dict(decisions=__doc__.split('scoring (recorded in the output):')[1], TR={}, TC={}, TI={}, TE={}, M1={}, T4={}, TG={}, duplicates={})
STATE = {}
for regime in REG:
    for cond in COND:
        mm, rec = build('tc', cond, regime); RES['duplicates'][f'tc-{cond}-{regime}'] = rec['duplicates']
        RES['TR'][f'{cond}-{regime}'] = tr(mm, rec); RES['TC'][f'{cond}-{regime}'] = tc(mm); RES['M1'][f'{cond}-{regime}'] = m1(mm, rec)
        # TE checks on this estate
        te = dict(definitions_conserved=True, occurrences_linked=True, expansion_literal_unchanged=True, definitions_available=True, instruction_count_apart=True)
        Ep = mm.per; defpids = set()
        for it in ITEMS:
            ds = Tm.definitions(mm, it['nonce'])
            for d in ds:
                if d['definition_passage']:
                    defpids.add(d['definition_passage'])
                    if hashlib.sha256(d['text'].encode()).hexdigest() != Ep.lit.execute('SELECT literal_sha256 FROM passage WHERE id=?', (d['definition_passage'],)).fetchone()[0]: te['definitions_conserved'] = False
            withdef = [d for d in ds if d['definition_passage']]
            if withdef:
                occ = [(p_, k) for p_, k, f in Tm._occurrences(Ep, Tm.family(it['nonce'])) if p_ not in defpids]
                links = set(Ep.lit.execute('SELECT passage, occurrence, instruction FROM definition_link WHERE form=?', (it['nonce'],)))
                if any((p_, k, d['instruction']) not in links for p_, k in occ for d in withdef): te['occurrences_linked'] = False
                for p_ in {p_ for p_, k in occ}:
                    x = Tm.expand(mm, p_)
                    if x['literal_sha256'] != Ep.lit.execute('SELECT literal_sha256 FROM passage WHERE id=?', (p_,)).fetchone()[0]: te['expansion_literal_unchanged'] = False
                    if not x['expansions'] or any(len(e['definitions']) != len(withdef) for e in x['expansions']): te['definitions_available'] = False
            ic = [r for r in Ep.asc.execute('SELECT symbol, superseded_at FROM instruction_count WHERE form=?', (it['nonce'],))]
            want = {'U': 0, 'D': 0, 'Dg': 0, 'S': 1, 'F': 1, 'W': 1, 'Wc': 2}[cond]
            if len(ic) != want or (cond == 'Wc' and sum(1 for s, sup in ic if sup is None) != 1): te['instruction_count_apart'] = False
        te['counts_equal_experience'] = RES['M1'][f'{cond}-{regime}']['counts_exact']
        RES['TE'][f'tc-{cond}-{regime}'] = te
        if cond in ('D', 'Dg'): RES['TG'][f'{cond}-{regime}'] = [dict(nonce=it['nonce'], target=it['target'], genus=(rec['reports'][it['nonce']][0].get('genus') or {}), correct=((rec['reports'][it['nonce']][0].get('genus') or {}).get('symbol', '/').split('/')[0] == it['symbol'].split('/')[0])) for it in ITEMS]
        if cond in ('F', 'Wc'): STATE[(cond, regime)] = (mm, rec)
        if cond == 'Wc':
            mF, rF = STATE[('F', regime)]; t4 = dict(threads_equal_F=True, both_conserved_and_linked=True, history_order=True, literal_identical=True, detail=[])
            def nonce_syms(mm_):
                Ep_ = mm_.per; lr = {i: f for f, i in Ep_._lex.items()}; sr = {i: zstr(z) for z, i in Ep_._sym.items()}; out = {}
                for pid, lx, st in Ep_.asc.execute('SELECT passage, lex, type_symbols FROM thread'):
                    sha_ = Ep_.lit.execute('SELECT literal_sha256 FROM passage WHERE id=?', (pid,)).fetchone()[0]
                    out[sha_] = [sr[z] for l, z in zip(unpack_ints(lx), unpack_ints(st)) if any(re.fullmatch(r"(%s|%s)('s|')?" % (it['nonce'], it['plural']), lr[l]) for it in ITEMS)]
                return out
            a, b = nonce_syms(mm), nonce_syms(mF)
            for k in a:
                if k in b and a[k] != b[k]: t4['threads_equal_F'] = False; t4['detail'].append(('differs', k[:12]))
            for it in ITEMS:                                   # the wrong definition's own thread now carries the corrected symbol
                for d in Tm.definitions(mm, it['nonce']):
                    if d['status'] == 'superseded':
                        k = hashlib.sha256(d['text'].encode()).hexdigest(); want = it['symbol']
                        if a.get(k) and any(s.split('/')[0] != want.split('/')[0] for s in a[k]): t4['threads_equal_F'] = False; t4['detail'].append(('wrong definition thread', it['nonce']))
                ds = Tm.definitions(mm, it['nonce']); e = Tm.entry(mm, it['nonce'])
                if [d['status'] for d in ds] != ['current', 'superseded'] or ds[1]['symbol'] != it['wrong']['symbol'] or ds[0]['symbol'] != it['symbol']: t4['both_conserved_and_linked'] = False
                if [c['basis'] for c in e['components']] != ['supplied', 'supplied'] or e['components'][0]['superseded_at'] is None or e['components'][1]['superseded_at'] is not None: t4['history_order'] = False
            lb, la = rec['lit_before_correction'], rec['lit_after_correction']
            t4['literal_identical'] = all(la.get(p_) == v for p_, v in lb.items())
            RES['T4'][regime] = t4
        log('tc', cond, regime)
for regime in REG:
    for cond in COND:
        mm, rec = build('ti', cond, regime); rows = []
        ev2 = {r_[0]: r_[1] for r_ in mm.per.lit.execute("SELECT id, details FROM event WHERE kind='ingest'")}
        for it in ITEMS:
            pid = rec['early'][it['nonce']]; s1 = rec['t1'][it['nonce']]; s2 = snapshot(mm, pid, it)
            hist = mm.per.asc.execute('SELECT type_symbols FROM thread_history WHERE passage=? ORDER BY rowid LIMIT 1', (pid,)).fetchone()
            rows.append(dict(nonce=it['nonce'], target=it['target'], I1_semantic=s1['semantic'], I2_semantic=s2['semantic'], I1_syntactic=s1['syntactic'], I2_syntactic=s2['syntactic'],
                             I1=s1['occurrences'], I2=s2['occurrences'], literal_preserved=s1['literal'] == s2['literal'],
                             history_recovers_I1=(bytes(hist[0]).hex() == s1['thread_blob']) if hist else (s2['thread'] == s1['thread']), rederived=s2['thread'] != s1['thread'],
                             prospective_unchanged=all(ev2.get(k) == v for k, v in rec['events_t1'].items())))
        q1 = rec['questions_t1']; te1 = True
        for it in ITEMS:
            pid = rec['early'][it['nonce']]; forms = collections.Counter(f for p_, k, f in Tm._occurrences(mm.per, {it['nonce'], it['plural']}) if p_ == pid)
            for f, n in forms.items():
                qs = [q for q in q1 if q['form'] == f]
                if len(qs) != 1 or len([a for a in qs[0]['addresses'] if a['passage'] == pid]) != n: te1 = False
        RES['TI'][f'{cond}-{regime}'] = rows; RES['TE'][f'ti-{cond}-{regime}'] = dict(one_question_per_unfamiliar_form_with_addresses=te1)
        log('ti', cond, regime)
RES['weights_after'] = {os.path.basename(f): sha(f) for f in MODELS}; RES['weights_unchanged'] = RES['weights_after'] == W_BEFORE
RES['education_unchanged'] = all(sha(os.path.join(EDU, f)) == h for f, h in FROZEN.items())
RES['M1_scorer_inputs_clean'] = not any(nonce_rx(it).search(t) for it in ITEMS for t in SCORER_INPUTS) and all(t in set(MASKED.values()) for t in SCORER_INPUTS)
save('T_raw', RES)
# ---------------------------------------------------------------- summaries, decomposition, endpoints
def B(x, cl): return Lb.boot(x, cl)
words = [it['nonce'] for it in ITEMS]
def tr_vec(key, arm): return [r[arm] for r in RES['TR'][key]]
def tc_vec(key, arm, k=10): return [float(r[arm] is not None and r[arm] <= k) for r in RES['TC'][key]]
def ti_vec(key, which='I2_semantic'): return [r[which] if r[which] is not None else 0.0 for r in RES['TI'][key]]
probe_cl = [r['probe'] for r in RES['TC']['U-immediate']]; word_cl = [r['nonce'] for r in RES['TC']['U-immediate']]
S = dict(TR={}, TC={}, TI={}, TG={}, decomposition={})
for key in RES['TR']:
    S['TR'][key] = {a: dict(B(tr_vec(key, a), words), abstained=sum(r[a + '_abstained'] for r in RES['TR'][key])) for a in ('bm25', 'vssm_combined', 'lsa', 'dense')}
    S['TC'][key] = {a: {f'top{k}': dict(probe=B(tc_vec(key, a, k), probe_cl), target_word=B(tc_vec(key, a, k), word_cl)) for k in (1, 10)} for a in ('vssm_symbolic', 'literal_context', 'vssm_combined')}
    succ = [r for r in RES['TC'][key] if 'support_S' in r]
    if succ: S['TC'][key]['instructional_share_of_winning_S_support'] = float(np.mean([r['support_S'].get('instruction', 0) / max(1, sum(r['support_S'].values())) for r in succ]))
for key, rows in RES['TI'].items():
    S['TI'][key] = dict(I1_semantic=B([r['I1_semantic'] or 0 for r in rows], words), I2_semantic=B(ti_vec(key), words), I2_syntactic=B(ti_vec(key, 'I2_syntactic'), words),
                        semantic_change=B([(r['I2_semantic'] or 0) - (r['I1_semantic'] or 0) for r in rows], words), literal_preservation=float(np.mean([r['literal_preserved'] for r in rows])),
                        history_recovery=float(np.mean([r['history_recovers_I1'] for r in rows])), prospective_unchanged=float(np.mean([r['prospective_unchanged'] for r in rows])),
                        rederived=sum(r['rederived'] for r in rows))
for key, rows in RES['TG'].items(): S['TG'][key] = dict(B([float(r['correct']) for r in rows], words), no_genus=sum(1 for r in rows if not r['genus']))
def diff(vec_fn, a, b, cl): return B(np.array(vec_fn(a)) - np.array(vec_fn(b)), cl)
for regime in REG:
    for x, y in (('S', 'U'), ('D', 'U'), ('F', 'S'), ('F', 'D'), ('Wc', 'F'), ('F', 'U'), ('F', 'W'), ('Dg', 'D')):
        a, b = f'{x}-{regime}', f'{y}-{regime}'
        S['decomposition'][f'{x} - {y}, {regime}'] = dict(TR_vssm_combined=diff(lambda k: tr_vec(k, 'vssm_combined'), a, b, words), TR_bm25=diff(lambda k: tr_vec(k, 'bm25'), a, b, words),
                                                         TC_vssm_combined_top10=diff(lambda k: tc_vec(k, 'vssm_combined'), a, b, probe_cl), TC_literal_top10=diff(lambda k: tc_vec(k, 'literal_context'), a, b, probe_cl),
                                                         TI_semantic=diff(ti_vec, a, b, words))
d = S['decomposition']
T1 = d['F - U, immediate']['TR_vssm_combined']; T1w = d['F - W, immediate']['TR_vssm_combined']
T2 = d['F - U, experienced']['TC_vssm_combined_top10']; T2w = d['F - W, experienced']['TC_vssm_combined_top10']
T3 = S['TI']['F-immediate']
ok = lambda b, th: b['mean'] >= th and b['lo'] > 0
t1 = ok(T1, 0.10) and ok(T1w, 0.10); t2 = ok(T2, 0.05) and T2w['mean'] > 0 and T2w['lo'] > 0
t3 = T3['I2_semantic']['mean'] >= 0.90 and T3['literal_preservation'] == 1 and T3['history_recovery'] == 1
t4 = all(all(v for k, v in RES['T4'][r].items() if k != 'detail') for r in REG) and RES['weights_unchanged']
te_all = all(all(v.values()) for v in RES['TE'].values()) and RES['weights_unchanged'] and RES['education_unchanged'] and all(v['probes_absent'] for v in RES['M1'].values()) and RES['M1_scorer_inputs_clean']
te_all = te_all and all(r['expansion_is_linked_literal'] for rows in RES['TR'].values() for r in rows)
DEC = dict(T1=dict(success=t1, F_minus_U=T1, F_minus_W=T1w), T2=dict(success=t2, F_minus_U=T2, F_minus_U_target_clustered=diff(lambda k: tc_vec(k, 'vssm_combined'), 'F-experienced', 'U-experienced', word_cl), F_minus_W=T2w),
           T3=dict(success=t3, F_immediate=T3), T4=dict(success=t4, checks=RES['T4']), TE=dict(all_pass=te_all, checks=RES['TE'], M1=RES['M1'], scorer_inputs_clean=RES['M1_scorer_inputs_clean']),
           verdict=('Teachable' if (te_all and t1 and t3 and t4) else 'Not teachable at the present bounds') + ('; instruction reaches composition' if (te_all and t1 and t3 and t4 and t2) else ('; taught words do not compose at the present bounds' if (te_all and t1 and t3 and t4) else '')),
           runtime_s=round(time.time() - T0))
save('T_summary', S); save('T_decision', DEC); print(json.dumps({k: (v['success'] if isinstance(v, dict) and 'success' in v else v) for k, v in DEC.items() if k != 'TE'}, indent=1, default=float)); print('TE', te_all)
