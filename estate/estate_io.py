"""Estate verification, export, import and restoration (Version 0.1).

Export bundle (zip; optionally encrypted as .pex):
  manifest.json                 estate and generation ids, parent, versions (code, schema, Python, SQLite, libraries),
                                row counts and SHA-256 of every file
  literal/literal.sqlite        consistent snapshot (SQLite backup API)
  literal/units.jsonl           every literal unit: id, kind, form, certificate (hex)
  literal/passages.jsonl        every passage: metadata, provenance, readable literal (rebuilt), literal thread
  literal/sources.jsonl, events.jsonl, conversations.jsonl, turns.jsonl, feedback.jsonl, designations.jsonl
  associative/associative.sqlite
  associative/schema.json, symbols.tsv, lexemes.tsv, type_tags.tsv, threads.jsonl, recruitment.jsonl, queue.jsonl, benchmarks.jsonl
  neural/                        checkpoints (safetensors + JSON), never pickle
Encryption (.pex): b'PEX1' | salt 16 | nonce 12 | AES-256-GCM(zip), key = scrypt(passphrase, salt, n=2^15, r=8, p=1).
The plain dumps alone rebuild an equivalent estate (rebuild_from_dumps); derived tables are recomputed.
"""
import os, io, json, zipfile, sqlite3, hashlib, tempfile, shutil, platform, time, collections, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store, iterator as I, eligibility as EL
from store import Estate, unpack_ints, pack_ints

HERE = os.path.dirname(os.path.abspath(__file__))
def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def sha_file(p): return sha_bytes(open(p, 'rb').read())
CODE_FILES = ['store.py', 'iterator.py', 'classifier.py', 'derive.py', 'estate_io.py', 'ingest.py', 'query.py', 'canonical/verify.py']

# ---------------------------------------------------------------- verification
def verify(root, deep=True):
    """Exact checks: every certificate round-trips; every passage literal rebuilds to its checksum; postings equal a
    recount from the threads. Returns a report; raises nothing (failures are listed)."""
    E = Estate(root); rep = dict(units=0, unit_failures=[], passages=0, passage_failures=[], postings_equal=None)
    for uid, kind, form, cert in E.lit.execute('SELECT id, kind, form, certificate FROM unit'):
        rep['units'] += 1
        if deep and not I.verify_unit(form, bytes(cert)): rep['unit_failures'].append(uid)
    forms = E._forms()
    for pid, th, h in E.lit.execute('SELECT id, thread, literal_sha256 FROM passage'):
        rep['passages'] += 1
        if sha_bytes(E.rebuild(th, forms).encode()) != h: rep['passage_failures'].append(pid)
    if deep:
        rec = recount(E); cur = {}
        for kind, b, blob in E.asc.execute('SELECT kind, ctx, entries FROM posting'): cur[(kind, b)] = store.decode_bucket(blob)
        rep['postings_equal'] = rec == cur; rep['posting_rows'] = len(cur)
        der = recount(E, part='derived')
        if der or EL.has_derived(E.asc):
            cd = {(k, b): store.decode_bucket(x) for k, b, x in E.asc.execute(f'SELECT kind, ctx, entries FROM {EL.DERIVED_TABLE}')} if EL.has_derived(E.asc) else {}
            rep['derived_postings_equal'] = der == cd; rep['derived_posting_rows'] = len(cd)
    rep['ok'] = not rep['unit_failures'] and not rep['passage_failures'] and rep['postings_equal'] in (True, None) and rep.get('derived_postings_equal', True)
    return rep

def recount(E, roles=('education-train', 'personal'), part='evidence', policy=EL.POLICY):
    """Composition counts recomputed from the stored symbol threads of passages that are counted. part='evidence'
    gives the experiential partition (table posting); part='derived' the conserved passages that are not evidence
    (table posting_derived), under the eligibility policy."""
    BOUND = E._lex['</p>']; punct = {i for (s, y), i in E._sym.items() if s == 'punct' or y == 'PH'}
    el = EL.eligible(E.lit, policy)
    pids = [p for p, r in E.lit.execute('SELECT id, role FROM passage') if r in roles and ((p in el) == (part == 'evidence'))]
    cnt = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for pid in pids:
        row = E.asc.execute('SELECT lex, type_symbols, occ_symbols FROM thread WHERE passage=?', (pid,)).fetchone()
        if not row: continue
        lex = unpack_ints(row[0])
        for off, zb in ((0, row[1]), (10, row[2])):
            z = unpack_ints(zb); start = 0
            for i in range(len(lex) + 1):
                if i == len(lex) or lex[i] == BOUND:
                    L, Z = lex[start:i], z[start:i]
                    zz = lambda k: Z[k] if 0 <= k < len(Z) else (-1 if k < 0 else 4094)
                    for j, w in enumerate(L):
                        if Z[j] in punct: continue
                        for kind, ks in (('S', (0,)), ('L', (-1, 0)), ('R', (0, 1)), ('L3', (-2, -1, 0)), ('R3', (0, 1, 2))):
                            k = store.KIND[kind] + off; b, sub = store.bucket(k, store.ctx_key(kind, [zz(j + x) for x in ks]))
                            cnt[(k, b)][sub][w] += 1
                    start = i + 1
    return {key: {sub: dict(c) for sub, c in subs.items()} for key, subs in cnt.items()}

# ---------------------------------------------------------------- export
def _dump(conn, sql, path, cols, enc=None):
    with open(path, 'w', encoding='utf-8') as f:
        for row in conn.execute(sql):
            d = dict(zip(cols, row))
            if enc: d = enc(d)
            f.write(json.dumps(d, ensure_ascii=False) + '\n')
def export(root, out, passphrase=None, generation=None, parent=None, note=None):
    E = Estate(root); tmp = tempfile.mkdtemp(); counts = {}
    for layer, conn in (('literal', E.lit), ('associative', E.asc)):
        os.makedirs(f'{tmp}/{layer}'); dst = sqlite3.connect(f'{tmp}/{layer}/{layer}.sqlite'); conn.commit(); conn.backup(dst); dst.close()
        counts[layer] = {t: conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    L = f'{tmp}/literal'; A = f'{tmp}/associative'; forms = E._forms()
    _dump(E.lit, 'SELECT id, kind, form, certificate, first_passage FROM unit', f'{L}/units.jsonl', ['id', 'kind', 'form', 'certificate', 'first_passage'],
          lambda d: {**d, 'certificate': bytes(d['certificate']).hex()})
    _dump(E.lit, 'SELECT id, source, item, split, role, protected, ingested, literal_sha256, thread, n_occ, provenance, replay, corrects FROM passage',
          f'{L}/passages.jsonl', ['id', 'source', 'item', 'split', 'role', 'protected', 'ingested', 'literal_sha256', 'thread', 'n_occ', 'provenance', 'replay', 'corrects'],
          lambda d: {**d, 'literal': E.rebuild(d['thread'], forms), 'thread': unpack_ints(d['thread']), 'provenance': json.loads(d['provenance'] or '{}')})
    for t, cols in (('source', ['id', 'family', 'domain', 'author', 'title', 'date', 'licence', 'url', 'role', 'extra']),
                    ('event', ['id', 'at', 'kind', 'details']), ('conversation', ['id', 'generation', 'started', 'ended']),
                    ('turn', ['id', 'conversation', 'ordinal', 'speaker', 'mode', 'text', 'basis', 'abstained', 'versions', 'at']),
                    ('feedback', ['id', 'turn', 'accurate', 'relevant', 'appropriate', 'comment', 'at']), ('designation', ['id', 'turn', 'kind', 'passage', 'at'])):
        _dump(E.lit, f'SELECT {", ".join(cols)} FROM {t}', f'{L}/{t}s.jsonl' if not t.endswith('s') else f'{L}/{t}.jsonl', cols)
    json.dump([dict(version=v, rules=json.loads(r), checksum=c) for v, r, c in E.asc.execute('SELECT version, rules, checksum FROM schema')], open(f'{A}/schema.json', 'w'), indent=1, ensure_ascii=False)
    for t, cols in (('symbol', ['id', 'sem', 'syn']), ('lexeme', ['id', 'form']), ('type_tag', ['lexeme', 'tag', 'symbol', 'source'])):
        with open(f'{A}/{t}s.tsv', 'w', encoding='utf-8') as f:
            f.write('\t'.join(cols) + '\n')
            for row in E.asc.execute(f'SELECT {", ".join(cols)} FROM {t}'): f.write('\t'.join(str(x) for x in row) + '\n')
    _dump(E.asc, 'SELECT passage, schema, lex, occ_symbols, type_symbols, align, n_tokens, aligned_share FROM thread', f'{A}/threads.jsonl',
          ['passage', 'schema', 'lex', 'occ_symbols', 'type_symbols', 'align', 'n_tokens', 'aligned_share'],
          lambda d: {**d, **{k: unpack_ints(d[k]) for k in ('lex', 'occ_symbols', 'type_symbols', 'align')}})
    for t, cols in (('recruitment', ['object', 'n', 'last']), ('queue', ['passage', 'reason', 'score', 'at']), ('benchmark', ['name', 'generation', 'at', 'spec_sha256', 'result'])):
        _dump(E.asc, f'SELECT {", ".join(cols)} FROM {t}', f'{A}/{t}.jsonl', cols)
    if os.path.isdir(f'{root}/neural'): shutil.copytree(f'{root}/neural', f'{tmp}/neural')
    else: os.makedirs(f'{tmp}/neural')
    if any(f.endswith(('.pt', '.pkl', '.pickle')) for f in os.listdir(f'{tmp}/neural')): raise RuntimeError('pickle files are not allowed in an estate')
    import sqlite3 as _s
    vers = dict(python=platform.python_version(), sqlite=_s.sqlite_version)
    for mod in ('numpy', 'torch', 'nltk', 'safetensors', 'cryptography'):
        try: vers[mod] = __import__(mod).__version__
        except Exception: vers[mod] = None
    files = {}
    for dp, _, fs in os.walk(tmp):
        for f in fs: p = os.path.join(dp, f); files[os.path.relpath(p, tmp)] = dict(bytes=os.path.getsize(p), sha256=sha_file(p))
    est = E.meta('literal', 'estate') or {}
    man = dict(format='plastic-ex-machina estate export 1', estate=est, generation=generation or est.get('generation'), parent=parent, note=note,
               exported=store.now(), versions=vers, code={f: sha_file(os.path.join(HERE, f)) for f in CODE_FILES if os.path.exists(os.path.join(HERE, f))},
               schema=[dict(version=v, checksum=c) for v, c in E.asc.execute('SELECT version, checksum FROM schema')],
               iterator=dict(verify_sha256=I.VERIFY_FILE_SHA256, seed=I.SEED), rows=counts, files=files,
               bytes=dict(total=sum(v['bytes'] for v in files.values()), **{l: sum(v['bytes'] for k, v in files.items() if k.startswith(l + '/')) for l in ('literal', 'associative', 'neural')}))
    json.dump(man, open(f'{tmp}/manifest.json', 'w'), indent=1, ensure_ascii=False)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for dp, _, fs in os.walk(tmp):
            for f in sorted(fs): p = os.path.join(dp, f); z.write(p, os.path.relpath(p, tmp))
    data = buf.getvalue(); shutil.rmtree(tmp)
    if passphrase: data = encrypt(data, passphrase)
    open(out, 'wb').write(data)
    if not (est or {}).get('frozen'):
        E.log('export', file=os.path.basename(out), sha256=sha_bytes(data), encrypted=bool(passphrase), generation=man['generation']); E.lit.commit()
    return dict(file=out, bytes=len(data), sha256=sha_bytes(data), manifest=man)

def encrypt(data, passphrase):
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    salt, nonce = os.urandom(16), os.urandom(12)
    key = Scrypt(salt=salt, length=32, n=2 ** 15, r=8, p=1).derive(passphrase.encode())
    return b'PEX1' + salt + nonce + AESGCM(key).encrypt(nonce, data, b'PEX1')
def decrypt(blob, passphrase):
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if blob[:4] != b'PEX1': raise ValueError('not an encrypted estate export')
    salt, nonce = blob[4:20], blob[20:32]; key = Scrypt(salt=salt, length=32, n=2 ** 15, r=8, p=1).derive(passphrase.encode())
    return AESGCM(key).decrypt(nonce, blob[32:], b'PEX1')

# ---------------------------------------------------------------- import / restore
def unpack(bundle, target, passphrase=None):
    data = open(bundle, 'rb').read()
    if data[:4] == b'PEX1': data = decrypt(data, passphrase)
    z = zipfile.ZipFile(io.BytesIO(data)); os.makedirs(target, exist_ok=False); z.extractall(target)
    man = json.load(open(f'{target}/manifest.json'))
    bad = [k for k, v in man['files'].items() if sha_file(os.path.join(target, k)) != v['sha256'] or os.path.getsize(os.path.join(target, k)) != v['bytes']]
    return man, bad
def _neural(src, dst):
    if os.path.isdir(src): shutil.copytree(src, dst, dirs_exist_ok=True)
    else: os.makedirs(dst, exist_ok=True)
def restore(bundle, root, passphrase=None):
    """Exact restoration from the SQLite snapshots in the bundle."""
    tmp = tempfile.mkdtemp(); man, bad = unpack(bundle, tmp + '/x', passphrase)
    if bad: raise RuntimeError(f'manifest mismatch: {bad[:5]}')
    os.makedirs(root, exist_ok=False)
    shutil.copy(f'{tmp}/x/literal/literal.sqlite', f'{root}/literal.sqlite'); shutil.copy(f'{tmp}/x/associative/associative.sqlite', f'{root}/associative.sqlite')
    _neural(f'{tmp}/x/neural', f'{root}/neural'); shutil.rmtree(tmp)
    E = Estate(root)
    if not (E.meta('literal', 'estate') or {}).get('frozen'): E.log('restore', bundle=os.path.basename(bundle), generation=man.get('generation')); E.lit.commit()
    return man

def rebuild_from_dumps(bundle, root, passphrase=None):
    """Independence from SQLite: rebuild an equivalent estate from the plain dumps alone; postings are recounted."""
    tmp = tempfile.mkdtemp(); man, bad = unpack(bundle, tmp + '/x', passphrase); X = tmp + '/x'
    if bad: raise RuntimeError(f'manifest mismatch: {bad[:5]}')
    E = Estate(root, create=True); rd = lambda p: [json.loads(l) for l in open(p, encoding='utf-8')]
    for u in rd(f'{X}/literal/units.jsonl'):
        cert = bytes.fromhex(u['certificate'])
        if not I.verify_unit(u['form'], cert): raise RuntimeError('certificate failed: %r' % u['form'])
        E.lit.execute('INSERT INTO unit(id, kind, form, certificate, first_passage) VALUES(?,?,?,?,?)', (u['id'], u['kind'], u['form'], cert, u['first_passage']))
    E._units = {(k, f): i for i, k, f in E.lit.execute('SELECT id, kind, form FROM unit')}
    for s in rd(f'{X}/literal/sources.jsonl'): E.lit.execute('INSERT INTO source VALUES(?,?,?,?,?,?,?,?,?,?)', tuple(s[k] for k in ('id', 'family', 'domain', 'author', 'title', 'date', 'licence', 'url', 'role', 'extra')))
    for p in rd(f'{X}/literal/passages.jsonl'):
        th = pack_ints(p['thread'])
        if E.rebuild(th) != p['literal'] or sha_bytes(p['literal'].encode()) != p['literal_sha256']: raise RuntimeError('passage failed: ' + p['id'])
        E.lit.execute('INSERT INTO passage(id, source, item, split, role, protected, ingested, literal_sha256, thread, n_occ, provenance, replay, corrects) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                      (p['id'], p['source'], p['item'], p['split'], p['role'], p['protected'], p['ingested'], p['literal_sha256'], th, p['n_occ'],
                       json.dumps(p['provenance'], ensure_ascii=False), p['replay'], p['corrects']))
    for t, cols in (('event', ['id', 'at', 'kind', 'details']), ('conversation', ['id', 'generation', 'started', 'ended']),
                    ('turn', ['id', 'conversation', 'ordinal', 'speaker', 'mode', 'text', 'basis', 'abstained', 'versions', 'at']),
                    ('feedback', ['id', 'turn', 'accurate', 'relevant', 'appropriate', 'comment', 'at']), ('designation', ['id', 'turn', 'kind', 'passage', 'at'])):
        p = f'{X}/literal/{t}s.jsonl' if not t.endswith('s') else f'{X}/literal/{t}.jsonl'
        for r in rd(p): E.lit.execute(f'INSERT INTO {t}({", ".join(cols)}) VALUES({",".join("?" * len(cols))})', tuple(r[c] for c in cols))
    for s in json.load(open(f'{X}/associative/schema.json')):
        blob = json.dumps(s['rules'], sort_keys=True, ensure_ascii=False); assert sha_bytes(blob.encode()) == s['checksum']
        E.asc.execute('INSERT INTO schema VALUES(?,?,?)', (s['version'], blob, s['checksum']))
    for t in ('symbol', 'lexeme', 'type_tag'):
        rows = [l.rstrip('\n').split('\t') for l in open(f'{X}/associative/{t}s.tsv', encoding='utf-8')][1:]
        conv = {'symbol': lambda r: (int(r[0]), r[1], r[2]), 'lexeme': lambda r: (int(r[0]), r[1]), 'type_tag': lambda r: (int(r[0]), r[1], int(r[2]), r[3])}[t]
        E.asc.executemany(f'INSERT INTO {t} VALUES({",".join("?" * len(rows[0]))})', [conv(r) for r in rows])
    for r in rd(f'{X}/associative/threads.jsonl'):
        E.asc.execute('INSERT INTO thread VALUES(?,?,?,?,?,?,?,?)', (r['passage'], r['schema'], pack_ints(r['lex']), pack_ints(r['occ_symbols']), pack_ints(r['type_symbols']),
                                                                     pack_ints(r['align']), r['n_tokens'], r['aligned_share']))
    for t, cols in (('recruitment', ['object', 'n', 'last']), ('queue', ['passage', 'reason', 'score', 'at']), ('benchmark', ['name', 'generation', 'at', 'spec_sha256', 'result'])):
        for r in rd(f'{X}/associative/{t}.jsonl'): E.asc.execute(f'INSERT INTO {t} VALUES({",".join("?" * len(cols))})', tuple(r[c] for c in cols))
    E._lex = {f: i for i, f in E.asc.execute('SELECT id, form FROM lexeme')}; E._sym = {(s, y): i for i, s, y in E.asc.execute('SELECT id, sem, syn FROM symbol')}
    rec = recount(E)
    E.asc.executemany('INSERT INTO posting VALUES(?,?,?,?)', [(k, b, store.encode_bucket(subs), sum(sum(c.values()) for c in subs.values())) for (k, b), subs in rec.items()])
    der = recount(E, part='derived')
    if der:
        EL.ensure_derived(E.asc)
        E.asc.executemany(f'INSERT INTO {EL.DERIVED_TABLE} VALUES(?,?,?,?)', [(k, b, store.encode_bucket(subs), sum(sum(c.values()) for c in subs.values())) for (k, b), subs in der.items()])
    for key in ('estate',):
        v = json.load(open(f'{X}/manifest.json'))['estate']; E.meta('literal', key, v)
    A0 = sqlite3.connect(f'{X}/associative/associative.sqlite')
    for k, v in A0.execute('SELECT key, value FROM meta'): E.asc.execute('INSERT OR REPLACE INTO meta VALUES(?,?)', (k, v))
    E.lit.commit(); E.asc.commit(); _neural(f'{X}/neural', f'{root}/neural'); shutil.rmtree(tmp)
    return man

def fingerprint(root):
    """Content fingerprint of an estate: primary and derived tables, order-independent."""
    E = Estate(root); h = {}
    for name, conn, sql in (('units', E.lit, 'SELECT id, kind, form, certificate FROM unit ORDER BY id'),
                            ('passages', E.lit, 'SELECT id, source, role, literal_sha256, thread FROM passage ORDER BY id'),
                            ('sources', E.lit, 'SELECT * FROM source ORDER BY id'),
                            ('turns', E.lit, 'SELECT id, conversation, ordinal, speaker, mode, text, basis FROM turn ORDER BY id'),
                            ('feedback', E.lit, 'SELECT * FROM feedback ORDER BY id'), ('designations', E.lit, 'SELECT * FROM designation ORDER BY id'),
                            ('schema', E.asc, 'SELECT * FROM schema ORDER BY version'), ('symbols', E.asc, 'SELECT * FROM symbol ORDER BY id'),
                            ('lexemes', E.asc, 'SELECT * FROM lexeme ORDER BY id'), ('type_tags', E.asc, 'SELECT * FROM type_tag ORDER BY lexeme'),
                            ('threads', E.asc, 'SELECT passage, lex, occ_symbols, type_symbols, align FROM thread ORDER BY passage'),
                            ('postings', E.asc, 'SELECT kind, ctx, entries FROM posting ORDER BY kind, ctx'),
                            ('recruitment', E.asc, 'SELECT * FROM recruitment ORDER BY object'), ('queue', E.asc, 'SELECT * FROM queue ORDER BY passage, reason')):
        m = hashlib.sha256()
        for row in conn.execute(sql): m.update(repr(tuple(bytes(x) if isinstance(x, (bytes, memoryview)) else x for x in row)).encode())
        h[name] = m.hexdigest()
    if EL.has_derived(E.asc): h['postings_derived'] = partition_digest(E.asc, EL.DERIVED_TABLE)
    return h

# ---------------------------------------------------------------- evidence eligibility (I5)
def partition_digest(conn, table):
    m = hashlib.sha256()
    for row in conn.execute(f'SELECT kind, ctx, entries FROM {table} ORDER BY kind, ctx'): m.update(repr((row[0], row[1], bytes(row[2]).hex())).encode())
    return m.hexdigest()
def _write(E, table, rec):
    E.asc.execute(f'DELETE FROM {table}')
    E.asc.executemany(f'INSERT INTO {table} VALUES(?,?,?,?)', [(k, b, store.encode_bucket(subs), sum(sum(c.values()) for c in subs.values())) for (k, b), subs in sorted(rec.items())])
def apply_eligibility(root, policy=EL.POLICY, isolated=False, roles=('personal',)):
    """Bring an estate's derived counts into line with an eligibility policy. Reads only; writes nothing unless the
    partitioned recount differs from what is stored. A change is an exact recount from the threads, recorded by one
    appended event (policy, rules, before and after partition digests); the literal store, threads, thread_history
    and every earlier event are untouched. The reference policy (Version 0.1 counting) is refused unless isolated=True:
    it exists for historical verification and isolated rollback testing only."""
    if policy == EL.REFERENCE_POLICY and not isolated: raise PermissionError('the reference policy is for historical verification in an isolated estate only')
    E = Estate(root)
    if E.frozen: raise PermissionError('frozen estate: nothing may be written to it')
    ev, der = recount(E, roles, 'evidence', policy), recount(E, roles, 'derived', policy)
    cur = {(k, b): store.decode_bucket(x) for k, b, x in E.asc.execute('SELECT kind, ctx, entries FROM posting')}
    curd = {(k, b): store.decode_bucket(x) for k, b, x in E.asc.execute(f'SELECT kind, ctx, entries FROM {EL.DERIVED_TABLE}')} if EL.has_derived(E.asc) else {}
    st = collections.Counter(s for s, _ in EL.statuses(E.lit, policy).values())
    if ev == cur and der == curd: return dict(changed=False, policy=policy, passages=dict(st))
    before = dict(posting=partition_digest(E.asc, 'posting'), posting_derived=partition_digest(E.asc, EL.DERIVED_TABLE) if EL.has_derived(E.asc) else None)
    _write(E, 'posting', ev); EL.ensure_derived(E.asc); _write(E, EL.DERIVED_TABLE, der)
    after = dict(posting=partition_digest(E.asc, 'posting'), posting_derived=partition_digest(E.asc, EL.DERIVED_TABLE))
    details = dict(policy=policy, rules_sha256=EL.RULES_SHA256 if policy == EL.POLICY else None, passages=dict(st), before=before, after=after,
                   label='reference counting policy: historical verification / isolated rollback only' if policy == EL.REFERENCE_POLICY else 'evidence eligibility recount')
    E.log('eligibility_recount', **details); E.lit.commit(); E.asc.commit()
    return dict(changed=True, **details)
