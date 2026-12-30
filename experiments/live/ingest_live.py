"""Live ingestion of a registered passage list into a fresh experimental personal estate bound to education-gen2,
through the operational ingestion faculty (Machine.ingest) with the operational generator (Arm A). Read-only on the
education generation. Paced at least 1.1 s apart. After every ingest the log records: the event id; the thread as
stored (lexeme forms and type symbols, the cursor snapshot); and the immediate-availability checks.

Usage: python3 ingest_live.py ESTATE_ROOT PASSAGES_JSON LOG_JSONL [--education-duplicates]
PASSAGES_JSON: [{"tag", "title", "source", "text"}] in registered order. ESTATE_ROOT must not exist.
"""
import os, sys, json, time, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
ROOT, PJ, LOG = sys.argv[1:4]; EDUP = '--education-duplicates' in sys.argv
NL = '/home/claude/stageA/nltk_data'; GEN2 = '/home/claude/estates/education-gen2'; REG = 'live-ingestion-2026-12-30'
if os.path.exists(ROOT): raise SystemExit('estate exists; the registered ingestion is once')
import nltk; nltk.data.path.insert(0, NL)
import generation as GEN, explore as EX
from ingest import Machine
Machine.create_experimental(ROOT, GEN2, REG)
model, g = GEN.load_operational(GEN2); assert model.arch == 'sym' and g['generation'] == 'education-gen2'
m = Machine(GEN2, ROOT, NL, model=model); assert m.experimental['registration'] == REG
seen = set(); last = 0.0; log = open(LOG, 'w')
for k, p in enumerate(json.load(open(PJ))):
    wait = 1.1 - (time.time() - last)
    if wait > 0: time.sleep(wait)
    r = m.ingest(p['text'], title=p['title'], source=p['source'], allow_education_duplicate=EDUP); last = time.time()   # pace from the commit
    if r.get('status') != 'ingested': log.write(json.dumps(dict(k=k, tag=p['tag'], status=r.get('status'), report=r)) + '\n'); log.flush(); continue
    eid, at = m.per.lit.execute("SELECT id, at FROM event WHERE kind='ingest' ORDER BY id DESC LIMIT 1").fetchone()
    lexf = dict(m.per.asc.execute('SELECT id, form FROM lexeme')); symf = {i: (s, y) for i, s, y in m.per.asc.execute('SELECT id, sem, syn FROM symbol')}
    lx_ids, ts_ids = m.per.asc.execute('SELECT lex, type_symbols FROM thread WHERE passage=?', (r['passage'],)).fetchone()
    from store import unpack_ints
    lx = [lexf[i] for i in unpack_ints(lx_ids)]; st = [list(symf[i]) for i in unpack_ints(ts_ids)]
    # immediate availability: three literals first met in this passage (rarest first), found at once by a fresh explorer over the personal estate
    cnt = collections.Counter(w for w in lx if w.isalpha()); new = sorted((w for w in cnt if w not in seen), key=lambda w: (cnt[w], w))[:3]; avail = []
    for w in new:
        res = EX.Explorer(GEN2, ROOT).explore(w + ' ?', estates=('personal',), variable_depth=False, top=10 ** 9, certify=False)
        avail.append(dict(form=w, occurrences=cnt[w], explorer_windows=len(res.levels[0]['windows'])))
    seen.update(cnt); lit_ok = m.per.literal(r['passage']) == p['text']   # L1: the conserved literal is byte-identical to the source
    log.write(json.dumps(dict(k=k, tag=p['tag'], status='ingested', event=eid, at=at, passage=r['passage'], t=last, lex=lx, st=st,
                              education_duplicate_exception=r.get('education_duplicate_exception'), provenance=r['provenance'],
                              surprise=dict(model=r['surprise']['model'], sha256=r['surprise']['sha256'], bits=r['surprise']['symbol_bits']),
                              queued=r['queued'], availability=avail, literal_exact=lit_ok)) + '\n'); log.flush()
log.close(); print('ingested', ROOT)
