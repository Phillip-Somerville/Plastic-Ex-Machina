"""Derivation v2: the seven acceptance tests (isolated; scratch copies only; no generation built or designated).
Usage: python3 derive_v2_tests.py WORK OUT_JSON"""
import os, sys, json, shutil, sqlite3, hashlib, collections, re
HERE = os.path.dirname(os.path.abspath(__file__)); EST = os.path.join(HERE, '..'); sys.path.insert(0, EST)
WORK, OUTJ = sys.argv[1:3]; os.makedirs(WORK, exist_ok=False)
NL = '/home/claude/stageA/nltk_data'; GEN2 = '/home/claude/estates/education-gen2'; CK2 = '/home/claude/estates/exports/personal-2026-12-31-humpty-dumpty.pex'
import nltk; nltk.data.path.insert(0, NL)
import derive_v2 as D, substrate as S, estate_io as IO, generation as GEN, store
from ingest import Machine
R = {}
def done(k, ok, **kw): R[k] = dict(ok=bool(ok), **kw); print(k, 'PASS' if ok else 'FAIL', json.dumps(kw, default=str, ensure_ascii=False)[:300], flush=True)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def toks(txt): return [(t['exact'], t['norm'], t['role'], t['note'][0]) for p in D.tokenize(txt) for t in p]
# ---------------------------------------------------------------- T1 fixtures
F = [  # (text, expected (exact, norm, role, certainty) subsequence, what it tests)
 ("He said ‘no’ to her.", [('‘', "'", 'quote-open', 'certain'), ('no', 'no', 'word', 'certain'), ('’', "'", 'quote-close', 'certain')], 'curly single quotation'),
 ("Well, ‘toves’ are odd.", [('toves', 'toves', 'word', 'certain'), ('’', "'", 'quote-close', 'ambiguous')], 'quotation closing after s: ambiguous with plural possessive'),
 ("He said 'no' to her.", [("'", "'", 'quote-open', 'ambiguous'), ('no', 'no', 'word', 'certain'), ("'", "'", 'quote-close', 'ambiguous')], 'straight single quotes: ambiguous'),
 ("She said “I said ‘no’ twice.”", [('“', '"', 'quote-open', 'certain'), ('‘', "'", 'quote-open', 'certain'), ('’', "'", 'quote-close', 'certain'), ('”', '"', 'quote-close', 'certain')], 'nested quotation'),
 ("He said ‘no and left.", [('‘', "'", 'quote-open', 'unmatched')], 'unmatched opening quote'),
 ("It ended.’ Then silence.", [('’', "'", 'quote-close', 'unmatched')], 'unmatched closing quote'),
 ("“Go,” he said. “Now.", [('“', '"', 'quote-open', 'unmatched')], 'unmatched second double quote'),
 ("I don’t know; it’s late; we’ll see; can’t.", [('do', 'do', 'word', 'certain'), ('n’t', "n't", 'word', 'certain'), ('it', 'it', 'word', 'certain'), ('’s', "'s", 'word', 'certain'), ('we', 'we', 'word', 'certain'), ('’ll', "'ll", 'word', 'certain'), ('ca', 'can', 'word', 'certain'), ('n’t', "n't", 'word', 'certain')], 'contractions (v1 clitic rule)'),
 ("’Twas cold; ’tis late; 'em all.", [('’Twas', 'twas', 'word', 'probable'), ('’tis', 'tis', 'word', 'probable'), ("'em", 'em', 'word', 'ambiguous')], 'front elisions'),
 ("He was goin’ home.", [('goin’', "goin'", 'word', 'ambiguous')], 'end elision: ambiguous'),
 ("James’s hat and the boys’ dog.", [('James’s', "james's", 'word', 'probable'), ('boys’', "boys'", 'word', 'probable')], 'singular and plural possessives'),
 ("O’Brien wrote o’clock.", [('O’Brien', "o'brien", 'word', 'certain'), ('o’clock', "o'clock", 'word', 'certain')], 'internal apostrophes'),
 ('The "plain" word.', [('"', '"', 'quote-open', 'ambiguous'), ('"', '"', 'quote-close', 'ambiguous')], 'straight double quotes'),
]
res = []
for txt, want, what in F:
    got = toks(txt); it = iter(got); ok = all(any(g == w for g in it) for w in want); res.append(dict(case=what, ok=ok, got=got if not ok else None))
done('T1 quotation fixtures', all(r['ok'] for r in res), cases=len(res), failed=[r for r in res if not r['ok']])
# ---------------------------------------------------------------- build v2 on scratch copies
P = WORK + '/personal'; IO.restore(CK2, P); EDU = WORK + '/education-copy'; os.makedirs(EDU)
for f in ('literal.sqlite', 'associative.sqlite'): shutil.copyfile(os.path.join(GEN2, f), os.path.join(EDU, f))
model, _ = GEN.load_operational(GEN2); m = Machine(GEN2, P, NL, model=model); sub1 = S.Substrate(GEN2, P, m)   # opening sets WAL mode (a v1 property, before v2)
before = {p: {f: sha(os.path.join(p, f)) for f in ('literal.sqlite', 'associative.sqlite')} for p in (P, EDU)}
import anticipate as AN
CTX = ['A rath is a sort of green', "’Twas brillig, and the slithy", 'The toves are something like']
dist_before = [json.dumps(sub1.distribution(sub1.context(c))['symbols']) for c in CTX]
an_before = [json.dumps({k: v for k, v in AN.anticipate(m, c, require_active=False).items() if k != 'state'}, sort_keys=True) for c in CTX]
bp = D.build(m, P); be = D.build(Machine(GEN2, P, NL, model=None), EDU, split=None)
after = {p: {f: sha(os.path.join(p, f)) for f in ('literal.sqlite', 'associative.sqlite')} for p in (P, EDU)}
# ---------------------------------------------------------------- T2 Humpty Dumpty
C = sqlite3.connect(f'file:{P}/derived_v2.sqlite?mode=ro', uri=True); Lp = sqlite3.connect(f'file:{P}/literal.sqlite?mode=ro', uri=True)
pid_h = [p for p, t in Lp.execute('SELECT id, item FROM passage') if t and 'Humpty' in t][0]; pid_p = [p for p, t in Lp.execute('SELECT id, item FROM passage') if t == 'Jabberwocky'][0]
v2h = [r for r in C.execute('SELECT exact, norm, role, certainty FROM token WHERE passage=? ORDER BY ordinal', (pid_h,))]
EXPL = ['brillig', 'slithy', 'lithe', 'toves', 'gyre', 'gimble', 'wabe', 'mimsy', 'borogove', 'rath', 'mome', 'outgrabe', 'outgrabing', 'miserable']
v2_norms = collections.Counter(r[1] for r in v2h if r[2] == 'word'); stray = sorted(w for w in v2_norms if w.endswith("'") and w.rstrip("'") in EXPL)
A1 = sqlite3.connect(f'file:{P}/associative.sqlite?mode=ro', uri=True); lexf = dict(A1.execute('SELECT id, form FROM lexeme'))
v1h = [lexf[i] for i in S.unpack_ints(A1.execute('SELECT lex FROM thread WHERE passage=?', (pid_h,)).fetchone()[0])]
v1p = {lexf[i] for i in S.unpack_ints(A1.execute('SELECT lex FROM thread WHERE passage=?', (pid_p,)).fetchone()[0])}
v2p = {r[0] for r in C.execute("SELECT norm FROM token WHERE passage=? AND role='word'", (pid_p,))}
shared_v1 = sorted(w for w in set(v1h) & v1p if w in EXPL or w.rstrip("'") in EXPL); shared_v2 = sorted(w for w in set(v2_norms) & v2p if w in EXPL)
quoted_close = collections.Counter(r[3] for r in v2h if r[2] == 'quote-close')
done('T2 Humpty Dumpty quotation correction', not stray and all(v2_norms[w] > 0 for w in ('toves', 'rath', 'borogove', 'mimsy', 'slithy', 'outgrabing', 'miserable')) and "toves'" in v1h,
     explained_words_as_plain_lexemes={w: v2_norms[w] for w in EXPL}, stray_quote_lexemes=stray, v1_unchanged_still_has=sorted(w for w in set(v1h) if w.endswith("'") and w.rstrip("'") in EXPL),
     explained_words_shared_with_the_poem=dict(v1=shared_v1, v2=shared_v2), closing_quote_certainty=dict(quoted_close),
     note='lexical identity only: a shared lexeme is not semantic generalisation, and none is claimed')
# ---------------------------------------------------------------- T3 exact alignment
bad = 0; untok = collections.Counter(); ntok = 0
for root in (P, EDU):
    E = store.Estate(root) if root == EDU else m.per; Cc = sqlite3.connect(f'file:{root}/derived_v2.sqlite?mode=ro', uri=True)
    rows = collections.defaultdict(list)
    for pid, s0, e0, ex in Cc.execute('SELECT passage, start, "end", exact FROM token ORDER BY passage, ordinal'): rows[pid].append((s0, e0, ex))
    for pid, ts in rows.items():
        lit = E.literal(pid); ntok += len(ts); covered = [False] * len(lit); last = -1
        for s0, e0, ex in ts:
            if lit[s0:e0] != ex or s0 < last: bad += 1
            last = e0
            for k in range(s0, e0): covered[k] = True
        for k, ch in enumerate(lit):
            if not covered[k] and not ch.isspace(): untok[('letter' if ch.isalpha() else 'digit' if ch.isdigit() else 'dash' if ch in '-\u2013\u2014' else 'bracket' if ch in '()[]{}' else 'other')] += 1
done('T3 exact alignment with conserved literal spans', bad == 0, tokens=ntok, span_mismatches=bad, untokenised_non_whitespace_by_class=dict(untok),
     note='every token reproduces its exact form from the conserved literal, in order; characters not tokenised (dashes, brackets, skipped notes, other symbols) are reported, not hidden')
# ---------------------------------------------------------------- T4 byte identity of v1
done('T4 v1 stores byte-identical before and after v2', before == after, personal=after[P], education_copy=after[EDU], gen2_reference={f: sha(os.path.join(GEN2, f)) for f in ('literal.sqlite', 'associative.sqlite')})
# ---------------------------------------------------------------- T5 v1 results unchanged (Arm A reads v1 only)
dist_after = [json.dumps(sub1.distribution(sub1.context(c))['symbols']) for c in CTX]
an_after = [json.dumps({k: v for k, v in AN.anticipate(m, c, require_active=False).items() if k != 'state'}, sort_keys=True) for c in CTX]
done('T5 v1 substrate and Arm A anticipation unchanged by v2', dist_before == dist_after and an_before == an_after, contexts=len(CTX),
     note='the sealed-array reproduction (gate A1) is rerun in the operational adoption suite on the final code')
# ---------------------------------------------------------------- T6 separate populations, no pooling
def idx_from(thr, split_ok=None):
    I = S.Index()
    for pid, lx, st in thr:
        if split_ok is None or pid in split_ok: I.add_passage((pid, lx, st, S.par_starts(lx)))
    return I
Le = sqlite3.connect(f'file:{EDU}/literal.sqlite?mode=ro', uri=True); train = {p for p, s in Le.execute('SELECT id, split FROM passage') if s == 'train'}
b2 = idx_from(D.threads(EDU + '/derived_v2.sqlite'), train); p2 = idx_from(D.threads(P + '/derived_v2.sqlite'))
b1, _ = S.education_base(GEN2); p1, ev1, _ = S.personal_evidence(P)
V1 = S.View(b1, p1); V2 = S.View(b2, p2); k1 = sub1.context('A rath is a sort of green')['keys']
qtok = sum(1 for _ in C.execute("SELECT 1 FROM token WHERE role LIKE 'quote%'"))
v2tokens = sum(1 for _ in C.execute("SELECT 1 FROM token WHERE role NOT LIKE 'quote%'"))
lx2, st2 = [w for w in ['a', 'rath', 'is', 'a', 'sort', 'of', 'green']], None
r1a = S.sym_lift(V1, k1).tolist(); r1b = S.sym_lift(S.View(*S.education_base(GEN2)[:1], S.personal_evidence(P)[0]), k1).tolist()
done('T6 independent v1 and v2 evidence populations', p1.tokens == sum(len(x[1]) for x in [(0, pp['lex']) for pp in S.personal_history(P)[0]]) and p2.tokens - (v2tokens + sum(1 for _ in C.execute('SELECT DISTINCT passage, paragraph FROM token'))) == 0
     and b2.tokens > 0 and r1a == r1b and p1 is not p2,
     v1_personal_tokens=p1.tokens, v2_personal_tokens=p2.tokens, v2_quote_tokens_excluded_from_contexts=qtok, v1_training_tokens=b1.tokens, v2_training_tokens=b2.tokens,
     v1_query_reproducible=r1a == r1b, rath_seen=dict(v1='rath' in p1.c.get((4, 'rath'), {}) or bool(p1.symof.get('rath')), v2=bool(p2.symof.get('rath'))),
     note='v1 and v2 indices are built from different files and never merged; each derivation is named in its record')
# ---------------------------------------------------------------- T7 reconstruction of derived_v2
D.build(m, P, out=WORK + '/personal-v2-rebuild.sqlite')
def dump(p):
    c = sqlite3.connect(f'file:{p}?mode=ro', uri=True); r = dict(token=c.execute('SELECT * FROM token ORDER BY passage, ordinal').fetchall(), posting=c.execute('SELECT * FROM posting_v2 ORDER BY kind, key').fetchall(),
         derivation=[x[:3] + x[4:] for x in c.execute('SELECT * FROM derivation').fetchall()]); c.close(); return r
a, b = dump(P + '/derived_v2.sqlite'), dump(WORK + '/personal-v2-rebuild.sqlite')
recount = collections.Counter()
for pid, lx, st in D.threads(P + '/derived_v2.sqlite'):
    prev = None
    for w in lx:
        if w == '</p>': prev = None; continue
        recount[('S', w)] += 1
        if prev is not None: recount[('L', prev + '\t' + w)] += 1
        prev = w
done('T7 derived_v2 rebuilds exactly from the literal layer', a == b and sorted((k, kk, n) for (k, kk), n in recount.items()) == [tuple(x) for x in a['posting']],
     tokens=len(a['token']), postings=len(a['posting']), tables_identical=a == b, postings_equal_recount=sorted((k, kk, n) for (k, kk), n in recount.items()) == [tuple(x) for x in a['posting']],
     education_copy=be, personal=bp)
R['all_pass'] = all(v['ok'] for v in R.values() if isinstance(v, dict) and 'ok' in v)
json.dump(R, open(OUTJ, 'w'), indent=1, default=str, ensure_ascii=False); print('ALL PASS' if R['all_pass'] else 'FAILURES')
