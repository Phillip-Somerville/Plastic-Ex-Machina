"""Retrospective reinterpretation (Stage C registration, deterministic rule; operation, not training).

A word unseen in the education estate receives a personal type tag once it has MIN_OCC or more personal occurrences:
the majority of its occurrence syntactic classes. Every personal thread containing it is re-derived; the previous
type-symbol thread is kept in thread_history with its time and reason; the personal type postings are recounted.
Literal passages, units, certificates and literal threads are never touched. Prospective scoring is unaffected: it
uses education type symbols only (Machine.type_symbol).
"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store, classifier as C, eligibility as EL
from store import pack_ints, unpack_ints, ctx_key, KIND

MIN_OCC = 3
HISTORY = 'CREATE TABLE IF NOT EXISTS thread_history(passage TEXT, schema TEXT, type_symbols BLOB, superseded_at TEXT, reason TEXT)'

def reinterpret(m, min_occ=MIN_OCC):
    P = m.per; P.asc.execute(HISTORY)
    symrev = {i: z for z, i in P._sym.items()}; lexrev = {i: f for f, i in P._lex.items()}
    rows = list(P.asc.execute('SELECT passage, lex, occ_symbols, type_symbols FROM thread'))
    occ = collections.defaultdict(collections.Counter); el = P.eligible()
    for pid, lx, so, st in rows:
        if pid not in el: continue            # type assignments are inferred from experiential evidence only (I5)
        for l, z in zip(unpack_ints(lx), unpack_ints(so)):
            f = lexrev[l]
            if f == '</p>' or f in C.P or f in C.PH or symrev[z][0] == 'punct': continue
            if f not in m.ttag: occ[f][symrev[z][1]] += 1
    instructed = {lexrev[l] for (l,) in P.asc.execute("SELECT lexeme FROM type_tag WHERE source LIKE 'instruction:%'")}
    new = {}
    for f, c in occ.items():
        if f in instructed: continue          # an instructed entry is never overridden by inference
        if sum(c.values()) >= min_occ:
            tag = sorted(c.items(), key=lambda x: (-x[1], x[0]))[0][0]
            z = m.clf.symbol(f, tag)
            prev = P.asc.execute('SELECT symbol FROM type_tag WHERE lexeme=?', (P._lex[f],)).fetchone()
            if prev and symrev.get(prev[0]) == z: continue
            new[f] = z
    if not new: return dict(reinterpreted={}, threads_rederived=0)
    for f, z in new.items():
        P.asc.execute('INSERT OR REPLACE INTO type_tag VALUES(?,?,?,?)', (P._lex[f], z[1], P.symbol(z), 'personal reinterpretation'))
    ids = {P._lex[f]: P._sym[z] for f, z in new.items()}; n = 0; at = store.now()
    for pid, lx, so, st in rows:
        L = unpack_ints(lx); Z = unpack_ints(st)
        if not any(l in ids for l in L): continue
        Z2 = [ids.get(l, z) for l, z in zip(L, Z)]
        if Z2 == Z: continue
        P.asc.execute('INSERT INTO thread_history VALUES(?,?,?,?,?)', (pid, 'v1', st, at, 'personal type tag: ' + ', '.join(sorted(lexrev[l] for l in set(L) if l in ids))))
        P.asc.execute('UPDATE thread SET type_symbols=? WHERE passage=?', (pack_ints(Z2), pid)); n += 1
    recount_type(m)
    P.log('reinterpret', words={f: '%s/%s' % z for f, z in new.items()}, threads_rederived=n, min_occurrences=min_occ)
    P.lit.commit(); P.asc.commit()
    return dict(reinterpreted={f: '%s/%s' % z for f, z in new.items()}, threads_rederived=n)

def recount_type(m):
    """Recount the type postings from the threads, partitioned by evidence eligibility (I5)."""
    P = m.per; P.asc.execute('DELETE FROM posting WHERE kind BETWEEN 0 AND 4')
    if EL.has_derived(P.asc): P.asc.execute(f'DELETE FROM {EL.DERIVED_TABLE} WHERE kind BETWEEN 0 AND 4')
    punct = {i for z, i in P._sym.items() if z[0] == 'punct' or z[1] == 'PH'}; bound = P._lex['</p>']; el = P.eligible()
    cnt = collections.defaultdict(collections.Counter); der = collections.defaultdict(collections.Counter)
    for pid, lx, st in P.asc.execute('SELECT passage, lex, type_symbols FROM thread').fetchall():
        L = unpack_ints(lx); Z = unpack_ints(st)
        flat = ['</p>' if l == bound else 'w' for l in L]
        for k, c in m.counts_of(flat, Z, L, punct, 0).items(): (cnt if pid in el else der)[k].update(c)
    P.add_counts(cnt)
    if der: P.add_counts(der, EL.DERIVED_TABLE)
