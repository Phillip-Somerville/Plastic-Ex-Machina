"""Version 0.1 export and restoration tests (proposal, 'Export and restoration tests'), run from the command line.

  1 integrity            every file in an export matches the manifest (SHA-256 and size)
  2 exact restoration    a restored estate equals the original on every table; queries answer identically
  3 derivation           threads re-derived from the literal and the frozen schema, and counts recounted, equal the stored ones
  4 independence         the plain dumps alone rebuild an equivalent estate (certificates re-verified, counts recomputed)
  5 model reload         the frozen model reloads from safetensors and scores a fixed probe exactly as recorded (1e-6)
  6 round trip           export, restore, ingest one passage, hold one conversation, export: only those additions differ
  7 fork                 two forks of one bundle start identical, name the same parent, then diverge independently
  8 host loss            deferred with hosting (agreed 29 Dec 2026)
  9 migration rehearsal  schema v1 -> v1.1 (one symbol split) through symbol_map; re-derive, recount, benchmark
 10 personal privacy     encrypted personal export; wrong passphrase fails; restores identically onto the education estate;
                         the code repository holds no estate data
Usage: python3 estate_tests.py EDUCATION_ESTATE NLTK_DIR WORK_DIR [MODEL_STEM]
"""
import sys, os, json, time, shutil, collections, subprocess, hashlib, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
EDU, NL, WORK = sys.argv[1:4]; MODEL = sys.argv[4] if len(sys.argv) > 4 else None
import nltk; nltk.data.path.insert(0, NL)
import store, estate_io as X, classifier as C, derive as DV
from store import Estate, unpack_ints, pack_ints
from ingest import Machine, start_conversation, record_turn, record_feedback, designate
from query import Query
os.makedirs(WORK, exist_ok=False)
R = {}; t00 = time.time()
def done(n, ok, **kw): R[n] = dict(ok=bool(ok), **kw); print(f'test {n}: {"PASS" if ok else "FAIL"}', json.dumps(kw, ensure_ascii=False)[:400], flush=True)

# 1 + 2: export, check, restore exactly
b1 = f'{WORK}/edu.zip'; e = X.export(EDU, b1, generation='education-v1')
man, bad = X.unpack(b1, f'{WORK}/unpacked'); done(1, not bad, files=len(man['files']), mismatched=bad, bytes=e['bytes'])
X.restore(b1, f'{WORK}/edu-restored'); fa, fb = X.fingerprint(EDU), X.fingerprint(f'{WORK}/edu-restored')
Machine.create_personal(f'{WORK}/p0', EDU); Machine.create_personal(f'{WORK}/p0r', f'{WORK}/edu-restored')
qa = Query(Machine(EDU, f'{WORK}/p0', NL)); qb = Query(Machine(f'{WORK}/edu-restored', f'{WORK}/p0r', NL))
probe = [([('fn.det', 'DT')], ('noun.artifact', 'NN'), [('fn.role', 'IN')]), ([('fn.person', 'PRP.3sg.nom')], ('verb.motion', 'VBD'), [('fn.space', 'IN')])]
same_q = all(qa.resolve(*p, mechanism='composed triples') == qb.resolve(*p, mechanism='composed triples') for p in probe) and qa.lookup('light') == qb.lookup('light')
done(2, fa == fb and same_q, tables=len(fa), differing=[k for k in fa if fa[k] != fb[k]], queries_identical=same_q)

# 3: derivation from literal + frozen schema
m = Machine(EDU, f'{WORK}/p0', NL); E = Estate(EDU); mism = 0; checked = 0
for pid, prov in E.lit.execute('SELECT id, provenance FROM passage'):
    prov = json.loads(prov); fam = prov.get('family'); sf = ('html' if prov.get('source_file', '').endswith('.htm') else 'tex') if prov.get('source_format') else None
    lit = E.literal(pid); d = DV.derive(lit, fam, sf)
    paras = [t for t in (m.clf.tokenize(p) for p in d.split('\n\n')) if t]
    flat, so, st, _ = m.classify(paras)
    lex, zo, zt, al = (unpack_ints(x) for x in E.asc.execute('SELECT lex, occ_symbols, type_symbols, align FROM thread WHERE passage=?', (pid,)).fetchone())
    rev_l = {i: f for f, i in E._lex.items()}; rev_s = {i: z for z, i in E._sym.items()}
    ok = ([rev_l[i] for i in lex] == [m.clf.fold(w) if w != '</p>' else '</p>' for w in flat] and [rev_s[i] for i in zo] == so and [rev_s[i] for i in zt] == st)
    spans = [(x.start(), x.end()) for x in store.WORD.finditer(lit)]
    ok = ok and store.align(lit, spans, flat) == al
    mism += not ok; checked += 1
v = X.verify(EDU); done(3, mism == 0 and v['ok'], passages_rederived=checked, thread_mismatches=mism, certificates=v['units'], certificate_failures=len(v['unit_failures']),
                        literal_failures=len(v['passage_failures']), postings_equal_recount=v['postings_equal'])

# 4: independence from SQLite
X.rebuild_from_dumps(b1, f'{WORK}/edu-from-dumps'); fc = X.fingerprint(f'{WORK}/edu-from-dumps')
done(4, fa == fc, differing=[k for k in fa if fa[k] != fc[k]])

# 5: model reload
if MODEL:
    from seqmodel import FrozenModel
    ref = json.load(open(MODEL + '.probe.json')); fm = FrozenModel(MODEL)
    got = fm.score(ref['flat'], [tuple(z) for z in ref['st']])['per_token']
    dev = max(abs(a - b) for a, b in zip(got, ref['per_token'])); done(5, dev <= 1e-6 and len(got) == len(ref['per_token']), max_deviation=dev, tokens=len(got), file=os.path.basename(MODEL) + '.safetensors')
else: done(5, False, note='no model supplied')

# 6: round trip in operation (personal estate)
Machine.create_personal(f'{WORK}/p6', EDU); m6 = Machine(EDU, f'{WORK}/p6', NL); m6.ingest('A first note, kept as personal experience.', title='first')
bA = f'{WORK}/p6-A.zip'; X.export(f'{WORK}/p6', bA); X.restore(bA, f'{WORK}/p6-restored')
m6r = Machine(EDU, f'{WORK}/p6-restored', NL)
r = m6r.ingest('The reconstruction certificate is conserved; integer identifiers are addresses only.', title='second')
c = start_conversation(m6r); t = record_turn(m6r, c, 'operator', 'Ask', 'Which words fill this context?'); record_feedback(m6r, t, accurate=1, relevant=1, appropriate=1, comment='test')
bB = f'{WORK}/p6-B.zip'; X.export(f'{WORK}/p6-restored', bB)
mA, _ = X.unpack(bA, f'{WORK}/uA'); mB, _ = X.unpack(bB, f'{WORK}/uB')
rd = lambda p: [json.loads(l) for l in open(p, encoding='utf-8')]
pa, pb = {p['id'] for p in rd(f'{WORK}/uA/literal/passages.jsonl')}, {p['id'] for p in rd(f'{WORK}/uB/literal/passages.jsonl')}
ua, ub = {(u['kind'], u['form']): u['certificate'] for u in rd(f'{WORK}/uA/literal/units.jsonl')}, {(u['kind'], u['form']): u['certificate'] for u in rd(f'{WORK}/uB/literal/units.jsonl')}
kept = all(ub.get(k) == v for k, v in ua.items()) and pa <= pb
diff_p = pb - pa; turns = rd(f'{WORK}/uB/literal/turns.jsonl'); fb_ = rd(f'{WORK}/uB/literal/feedbacks.jsonl')
done(6, kept and diff_p == {r['passage']} and len(turns) == 1 and len(fb_) == 1, new_passages=len(diff_p), new_units=len(set(ub) - set(ua)), turns=len(turns), feedback=len(fb_),
     earlier_content_unchanged=kept)

# 7: fork
X.restore(bA, f'{WORK}/fork1'); X.restore(bA, f'{WORK}/fork2'); s1, s2 = X.fingerprint(f'{WORK}/fork1'), X.fingerprint(f'{WORK}/fork2')
start_same = s1 == s2
Machine(EDU, f'{WORK}/fork1', NL).ingest('Fork one learns about tides and the moon.', title='f1')
Machine(EDU, f'{WORK}/fork2', NL).ingest('Fork two learns about bread and yeast.', title='f2')
f1b, f2b = X.export(f'{WORK}/fork1', f'{WORK}/f1.zip', parent=mA['generation'])['manifest'], X.export(f'{WORK}/fork2', f'{WORK}/f2.zip', parent=mA['generation'])['manifest']
d1, d2 = X.fingerprint(f'{WORK}/fork1'), X.fingerprint(f'{WORK}/fork2')
done(7, start_same and d1 != d2 and f1b['parent'] == f2b['parent'] == mA['generation'], identical_at_start=start_same, diverged=d1 != d2, parent=f1b['parent'])

# 8: host loss
R[8] = dict(ok=None, status='deferred until hosting (agreed 29 Dec 2026)'); print('test 8: DEFERRED')

# 9: migration rehearsal on a restored copy: split noun.artifact/NN by lexeme length (<= 6 letters, > 6)
M = f'{WORK}/edu-v1.1'; X.restore(b1, M); E9 = Estate(M)
old = ('noun.artifact', 'NN'); new = ('noun.artifact.long', 'NN'); oid = E9._sym[old]; nid = E9.symbol(new)
rev_l = {i: f for f, i in E9._lex.items()}; moved = kept_ = 0
for pid, lex, zo, zt in E9.asc.execute('SELECT passage, lex, occ_symbols, type_symbols FROM thread').fetchall():
    L, O, T = unpack_ints(lex), unpack_ints(zo), unpack_ints(zt)
    for arr in (O, T):
        for i, z in enumerate(arr):
            if z == oid:
                if len(rev_l[L[i]]) > 6: arr[i] = nid; moved += 1
                else: kept_ += 1
    E9.asc.execute('UPDATE thread SET occ_symbols=?, type_symbols=?, schema=? WHERE passage=?', (pack_ints(O), pack_ints(T), 'v1.1', pid))
E9.asc.execute('INSERT INTO symbol_map VALUES(?,?,?,?,?)', ('v1', oid, 'v1.1', oid, kept_ / (kept_ + moved)))
E9.asc.execute('INSERT INTO symbol_map VALUES(?,?,?,?,?)', ('v1', oid, 'v1.1', nid, moved / (kept_ + moved)))
E9.asc.execute('DELETE FROM posting'); rec = X.recount(E9)
E9.asc.executemany('INSERT INTO posting VALUES(?,?,?,?)', [(k, b, store.encode_bucket(s), sum(sum(c.values()) for c in s.values())) for (k, b), s in rec.items()]); E9.asc.commit()
def acc(root, n=3000):
    Ex = Estate(root); Machine.create_personal(root + '-p', root); q = Query(Machine(root, root + '-p', NL)); rv = {i: z for z, i in Ex._sym.items()}; rl = {i: f for f, i in Ex._lex.items()}
    ok = tot = 0
    for pid, in Ex.lit.execute("SELECT id FROM passage WHERE role='education-validation' ORDER BY id"):
        lex, zt = (unpack_ints(x) for x in Ex.asc.execute('SELECT lex, type_symbols FROM thread WHERE passage=?', (pid,)).fetchone())
        for i in range(1, len(lex) - 1):
            z = rv[zt[i]]
            if z[0] == 'punct' or z[1] == 'PH' or rl[lex[i]] == '</p>' or rl[lex[i - 1]] == '</p>' or rl[lex[i + 1]] == '</p>': continue
            res = q.resolve([rv[zt[i - 1]]], z, [rv[zt[i + 1]]], 'composed')
            ok += bool(res['candidates']) and res['candidates'][0]['word'] == rl[lex[i]]; tot += 1
            if tot >= n: return ok / tot
    return ok / max(1, tot)
a1, a2 = acc(f'{WORK}/edu-restored'), acc(M); v9 = X.verify(M, deep=False)
done(9, v9['ok'], symbol_split='noun.artifact/NN -> (<= 6 letters) + noun.artifact.long/NN (> 6)', tokens_moved=moved, tokens_kept=kept_,
     composed_pairs_accuracy_first_3000_validation_words=dict(v1=round(a1, 4), v1_1=round(a2, 4)), literal_untouched=v9['passage_failures'] == [])

# 10: personal privacy and encryption
bP = f'{WORK}/p6.pex'; X.export(f'{WORK}/p6-restored', bP, passphrase='correct horse battery staple')
try: X.unpack(bP, f'{WORK}/wrong', 'wrong passphrase'); wrong_fails = False
except Exception: wrong_fails = True
X.restore(bP, f'{WORK}/p6-decrypted', 'correct horse battery staple'); same = X.fingerprint(f'{WORK}/p6-decrypted') == X.fingerprint(f'{WORK}/p6-restored')
onto = Machine(f'{WORK}/edu-restored', f'{WORK}/p6-decrypted', NL).per.meta('literal', 'estate')['schema_checksum'] == Estate(EDU).asc.execute("SELECT checksum FROM schema").fetchone()[0]
repo = subprocess.run(['git', '-C', os.path.join(HERE, '..', '..'), 'ls-files'], capture_output=True, text=True).stdout.split('\n')
leaks = [f for f in repo if f.endswith(('.sqlite', '.pex', '.sqlite-wal')) or '/estates/' in f]
plain = open(bP, 'rb').read(); no_plaintext = b'reconstruction certificate' not in plain
done(10, wrong_fails and same and onto and not leaks and no_plaintext, wrong_passphrase_rejected=wrong_fails, restored_identically=same, compatible_with_education=onto,
     repository_estate_files=leaks, ciphertext_contains_no_plaintext=no_plaintext)
# immutability of a frozen education estate: every file byte-identical to FROZEN.json after all tests
if os.path.exists(os.path.join(EDU, 'FROZEN.json')):
    fz = json.load(open(os.path.join(EDU, 'FROZEN.json')))['files']
    changed = [f for f, h in fz.items() if hashlib.sha256(open(os.path.join(EDU, f), 'rb').read()).hexdigest() != h]
    done(11, not changed, frozen_files=len(fz), changed=changed)
R['seconds'] = round(time.time() - t00)
json.dump(R, open(f'{WORK}/results.json', 'w'), indent=1, ensure_ascii=False)
print('ALL', 'PASS' if all(v['ok'] for k, v in R.items() if isinstance(v, dict) and v.get('ok') is not None) else 'FAIL', R['seconds'], 's')
