"""Exact reconstruction by replaying conserved history (work package C3).
replay(src, dst): rebuild a personal estate from its conserved literals, the v1 derivation, the event log and the
instruction records, re-executing ingests and teaching in event order into a fresh estate. derived(root): every
derived table (threads, thread history, postings, type tags, lexemes, symbols), keyed by literal SHA-256 so that
passage ids (fresh UUIDs) do not matter."""
import os, sys, json, sqlite3
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import substrate as S, teach as TE
from ingest import Machine
GEN2 = '/home/claude/estates/education-gen2'; NL = '/home/claude/stageA/nltk_data'
def replay(src, dst):
    Machine.create_personal(dst, GEN2); r = Machine(GEN2, dst, NL, model=None); L = sqlite3.connect(f'file:{src}/literal.sqlite?mode=ro', uri=True)
    lit = Machine(GEN2, src, NL, model=None); imap = {}
    for eid, kind, d in L.execute('SELECT id, kind, details FROM event ORDER BY id'):
        d = json.loads(d)
        if kind == 'ingest':
            pid = d['passage']; prov = json.loads(L.execute('SELECT provenance FROM passage WHERE id=?', (pid,)).fetchone()[0])
            if prov.get('kind') == 'definition': continue                       # re-created by its teach event, in its original order
            std = {'id', 'source', 'item', 'split', 'role', 'protected', 'literal_sha256', 'kind', 'corrects', 'family', 'title'}
            r.ingest(lit.per.literal(pid), title=prov.get('title'), source=L.execute('SELECT source FROM passage WHERE id=?', (pid,)).fetchone()[0], protected=bool(prov.get('protected')),
                     kind=prov.get('kind', 'passage'), corrects=prov.get('corrects'), extra={k: v for k, v in prov.items() if k not in std} or None)
        elif kind == 'teach':
            dp = d.get('definition_passage'); res = TE.teach(r, d['form'], definition=lit.per.literal(dp) if dp else None, symbol=d.get('symbol'), source=d.get('source', 'operator'),
                                                         authorised_by=d.get('authorised_by', 'operator'), corrects=imap.get(d.get('corrects')), apply_genus=bool(d.get('apply_genus')))
            imap[d['instruction']] = res['instruction']
    L.close()
def derived(root):
    A = sqlite3.connect(f'file:{root}/associative.sqlite?mode=ro', uri=True); L = sqlite3.connect(f'file:{root}/literal.sqlite?mode=ro', uri=True)
    lexf = dict(A.execute('SELECT id, form FROM lexeme')); symf = {i: (s, y) for i, s, y in A.execute('SELECT id, sem, syn FROM symbol')}
    sh = dict(L.execute('SELECT id, literal_sha256 FROM passage')); dec = lambda b, f: [f[i] for i in S.unpack_ints(b)]
    th = {sh[p]: (dec(lx, lexf), dec(o, symf), dec(t, symf), list(S.unpack_ints(al))) for p, lx, o, t, al in A.execute('SELECT passage, lex, occ_symbols, type_symbols, align FROM thread')}
    has = A.execute("SELECT name FROM sqlite_master WHERE name='thread_history'").fetchone()
    hist = sorted((sh[p], tuple(map(tuple, dec(t, symf))), rs) for p, t, rs in A.execute('SELECT passage, type_symbols, reason FROM thread_history')) if has else []
    post = sorted((k, c, e, n) for k, c, e, n in A.execute('SELECT kind, ctx, entries, total FROM posting'))
    tags = sorted((lexf[l], tg, symf[s]) for l, tg, s, src in A.execute('SELECT lexeme, tag, symbol, source FROM type_tag'))
    lexo = sorted(lexf.items()); symo = sorted(symf.items())
    A.close(); L.close(); return dict(threads=th, history=hist, postings=post, type_tags=tags, lexemes=lexo, symbols=symo)
