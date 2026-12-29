"""Engineering acceptance tests for the read-only exploratory faculty (explore.py). Correctness only; no experimental claims.
Usage: python3 explore_tests.py NLTK EDU WORK_ROOT
Nonce literals 'quorvel' and 'blorrit' are synthetic and appear in no registered set."""
import sys, os, json, hashlib, time, random, sqlite3, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
NL, EDU, ROOT = sys.argv[1:4]
import numpy as np
import explore as X
from store import decode_bucket, BUCKETED, unpack_ints
res = {}; T0 = time.time()
import resource
def mark(tag): print('[%s] %.0fs, peak %.0f MB' % (tag, time.time() - T0, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024), flush=True)
def files_sha(root):
    out = {}
    for dp, _, fs in os.walk(root):
        for f in sorted(fs):
            p = os.path.join(dp, f); out[os.path.relpath(p, root)] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    return out

# ======================================================== A. controlled estate: exhaustive enumeration
def brute(records, slots):
    """Independent enumeration of every window of SLOTS in RECORDS (lists of (lex, typ, occ) strings)."""
    def para_of(rec):
        out, p = [], 0
        for lx, _, _ in rec:
            if lx == X.BOUND: out.append(None); p += 1
            else: out.append(p)
        return out
    def pred(s, tok):
        lx, ty, oc = tok
        if s['kind'] in ('any',) or (s['kind'] == 'open' and s['constraint'] is None): return True
        if s['kind'] == 'open': return pred(s['constraint'], tok)
        if s['kind'] == 'lit': return lx == s['form']
        z = ty if s['layer'] == 'type' else oc; sem, syn = z.split('/')
        return (s['sem'] is None or sem == s['sem']) and (s['syn'] is None or syn == s['syn'])
    wins = []
    for ri, rec in enumerate(records):
        pa = para_of(rec); n = len(rec); W = 40
        P = lambda i: pa[i] if 0 <= i < n else None
        def rec_match(si, pos, acc):
            if si == len(slots): yield list(acc); return
            s = slots[si]
            if s['kind'] == 'gap':
                for g in range(s['k'], s['m'] + 1): yield from rec_match(si + 1, pos + g, acc + [None])
                return
            yield from rec_match(si + 1, pos + 1, acc + [pos])
        for st in range(-W, n + W):
            for acc in rec_match(0, st, []):
                inner = [p for s, p in zip(slots, acc) if s['kind'] not in ('edge', 'gap')]
                pp = {P(p) for p in inner}
                if len(pp) != 1 or None in pp: continue
                q = pp.pop()
                ok = all((P(p) != q) if s['kind'] == 'edge' else (s['kind'] == 'gap' or pred(s, rec[p])) for s, p in zip(slots, acc))
                if ok: wins.append((ri, acc))
    return wins
def brute_tree(records, slots, wins, steps):
    oc = [i for i, s in enumerate(slots) if s['kind'] == 'open']
    def nxt(ri, acc):
        rec = records[ri]; last = max(p for p in acc if p is not None); n = len(rec)
        if slots_last_edge(acc): return X.BOUND, None
        e = last + 1
        if not (0 <= e < n) or rec[e][0] == X.BOUND or not (0 <= last < n) or rec[last][0] == X.BOUND: return X.BOUND, None
        return rec[e][0], e
    def slots_last_edge(acc):
        last = max(p for p in acc if p is not None); i = max(j for j, p in enumerate(acc) if p == last); return i < len(slots) and slots[i]['kind'] == 'edge'
    def tree(ws, k, depth_edge):
        out = {}
        if k == 0: return out
        g = collections.defaultdict(list)
        for ri, acc in ws:
            t, e = nxt(ri, acc) if not depth_edge else (X.BOUND, None)
            g[t].append((ri, acc + [e] if e is not None else acc))
        for t, w2 in g.items(): out[t] = (len(w2), tree(w2, k - 1, False) if t != X.BOUND else {})
        return out
    top = collections.defaultdict(list)
    for ri, acc in wins: top[tuple(records[ri][acc[i]][0] for i in oc)].append((ri, acc))
    return {k: (len(w), tree(w, steps, False)) for k, w in top.items()}
def brute_trims(slots):
    out = [list(slots)]; cur = list(slots); dep = lambda sl: sum(1 for s in sl if s['kind'] not in ('open', 'gap'))
    while dep(cur) > 0:
        o = [i for i, s in enumerate(cur) if s['kind'] == 'open']; dl, dr = o[0], len(cur) - 1 - o[-1]
        cur = cur[1:] if (dl >= dr and dl > 0) else cur[:-1]
        while cur and cur[0]['kind'] == 'gap': cur = cur[1:]
        while cur and cur[-1]['kind'] == 'gap': cur = cur[:-1]
        out.append(cur)
    return out
def ours_tree(r, level, steps):
    def conv(bs): return {tuple(b['fillers']) if 'path' not in b else b['fillers'][0]: (b['count'], conv(b.get('children', []))) for b in bs}
    return conv(r.branches(level, continuation=steps))
def make_controlled(seed):
    rng = random.Random(seed); lexes = list('abcdefghijkl'); syms = ['s%d/%s' % (i % 3, 'XYZ'[i % 2 + (i > 3)]) for i in range(6)]
    typ_of = {w: syms[rng.randrange(6)] for w in lexes}; occ_syms = ['o%d/%s' % (i, y) for i in range(3) for y in 'XY']
    recs = []
    for p in range(6):
        rec = []
        for para in range(rng.randint(2, 5)):
            for _ in range(rng.randint(1, 14)):
                w = rng.choice(lexes[:6] if rng.random() < 0.6 else lexes); rec.append((w, typ_of[w], rng.choice(occ_syms)))
            rec.append((X.BOUND, 'punct/' + X.BOUND, 'punct/' + X.BOUND))
        recs.append(rec)
    return recs, lexes, syms + occ_syms + ['punct/' + X.BOUND]
def view_of(recs, lexes, syms, retro=True):
    L = [X.BOUND] + lexes; S = list(syms); li = {f: i for i, f in enumerate(L)}; si = {z: i for i, z in enumerate(S)}
    rr = [dict(estate='controlled', passage='c%d' % i, lex=[li[a] for a, _, _ in r], typ=[si[b] for _, b, _ in r], occ=[si[c] for _, _, c in r] if retro else None,
               kind_id=0, estate_id=0) for i, r in enumerate(recs)]
    return X.View(rr, L, S, retro)
def rand_config(rng, lexes, syms):
    def ctx():
        k = rng.random()
        if k < 0.35: return rng.choice(lexes)
        if k < 0.55: return 'T:' + rng.choice(syms[:6])
        if k < 0.65: return 'T:%s/*' % rng.choice(syms[:6]).split('/')[0]
        if k < 0.75: return 'O:*/' + rng.choice('XY')
        if k < 0.85: return 'O:' + rng.choice(syms[6:12])
        return '*'
    left = [ctx() for _ in range(rng.randint(0, 3))]; right = [ctx() for _ in range(rng.randint(0, 2))]
    opens = ['?'] if rng.random() < 0.7 else ['?', ctx(), '?'] if rng.random() < 0.5 else ['?', '?']
    if rng.random() < 0.2: opens[0] = '?T:*/' + rng.choice('XYZ')
    seq = left + opens + right
    if len(seq) > 2 and rng.random() < 0.4:
        i = rng.randrange(1, len(seq)); seq.insert(i, '~%d-%d' % ((a := rng.randint(0, 1)), a + rng.randint(0, 2)))
    if rng.random() < 0.25: seq = ['#'] + seq
    if rng.random() < 0.25: seq = seq + ['#']
    return ' '.join(seq)
ok_n = 0; bad = []; ncfg = 0; seen_depth = collections.Counter()
for seed in range(4):
    recs, lexes, syms = make_controlled(seed); v = view_of(recs, lexes, syms); rng = random.Random(100 + seed)
    for _ in range(60):
        cfg = rand_config(rng, lexes, syms)
        try: slots = X.parse(cfg)
        except ValueError: continue
        mark('A ' + cfg) if os.environ.get('VERBOSE') else None
        ncfg += 1; r = X.Explorer(view=v).explore(cfg, view=v, continuation=2, top=10 ** 9, certify=False)
        bt = brute_trims(slots)
        same = len(bt) == len(r.levels) and all(X.config_str(a) == X.config_str(L['slots']) for a, L in zip(bt, r.levels))
        for li, sl in enumerate(bt):
            if not same: break
            bw = brute(recs, sl); exp = brute_tree(recs, sl, bw, 2); got = ours_tree(r, li, 2)
            same = same and (len(bw) == len(r.levels[li]['windows'])) and exp == got
            seen_depth[r.levels[li]['depth']] += 1
        bdeep = next((i for i, sl in enumerate(bt) if len(brute(recs, sl)) >= 1), None)
        same = same and bdeep == r.deepest_supported()
        ok_n += same
        if not same: bad.append(cfg)
mark('A done'); res['A_exhaustive_configs'] = ncfg; res['A_exhaustive_identical'] = ok_n == ncfg; res['A_failures'] = bad[:5]; res['A_depths_covered'] = dict(sorted(seen_depth.items()))

# joint provenance: fragments 'a b' + 'b x' and 'y b c' are each supported, 'a b c' never occurs
recs = [[('a', 's0/X', 'o0/X'), ('b', 's1/X', 'o0/X'), ('x', 's2/X', 'o0/X'), (X.BOUND, 'punct/' + X.BOUND, 'punct/' + X.BOUND)],
        [('y', 's2/X', 'o0/X'), ('b', 's1/X', 'o0/X'), ('c', 's0/X', 'o0/X'), (X.BOUND, 'punct/' + X.BOUND, 'punct/' + X.BOUND)]]
v = view_of(recs, list('abcxy'), ['s0/X', 's1/X', 's2/X', 'o0/X', 'punct/' + X.BOUND])
r = X.Explorer(view=v).explore('a ?', view=v, variable_depth=False, continuation=2, certify=False)
paths = [(b['fillers'][0], c['fillers'][0]) for b in r.branches(0) for c in b.get('children', [])]
res['joint_provenance_no_conjunction'] = paths == [('b', 'x')]
bc = X.Explorer(view=v).explore('b ?', view=v, variable_depth=False, certify=False)
res['joint_provenance_fragments_exist'] = sorted(b['fillers'][0] for b in bc.branches(0)) == ['c', 'x']

# ======================================================== B. depth <= 2: equality with the conserved postings
NAMES = {0: 'S', 1: 'L', 2: 'R', 3: 'L3', 4: 'R3'}; LAYOUT = {'S': (0,), 'L': (-1, 0), 'R': (0, 1), 'L3': (-2, -1, 0), 'R3': (0, 1, 2)}
def posting_check(root, estates, n_per_kind, seed, view_type, view_occ):
    A = sqlite3.connect(f'file:{os.path.join(root, "associative.sqlite")}?mode=ro', uri=True)
    lexrev = dict(A.execute('SELECT id, form FROM lexeme')); symrev = {i: '%s/%s' % (s, y) for i, s, y in A.execute('SELECT id, sem, syn FROM symbol')}
    rng = random.Random(seed); checked = 0; mism = []
    for kind_code in (0, 1, 2, 3, 4, 10, 11, 12, 13, 14):
        name = NAMES[kind_code % 10]; occ = kind_code >= 10; lay = 'O' if occ else 'T'; v = view_occ if occ else view_type
        if n_per_kind is None: rows = A.execute('SELECT ctx, entries FROM posting WHERE kind=?', (kind_code,)).fetchall()
        else: rows = A.execute('SELECT ctx, entries FROM posting WHERE kind=? ORDER BY ((ctx * 2654435761 + ?) % 1000003) LIMIT 400', (kind_code, seed)).fetchall()
        items = []
        for b, ent in rows:
            for sub, d in decode_bucket(ent).items(): items.append(((b << 12) | sub if kind_code in BUCKETED else b, d))
        edge_items = [it for it in items if any(((it[0] >> (12 * (len(LAYOUT[name]) - 1 - i))) & 0xFFF) in (0, 4095) for i in range(len(LAYOUT[name])))]
        pick = items if n_per_kind is None or len(items) <= n_per_kind else rng.sample(items, n_per_kind // 2) + rng.sample(edge_items, min(len(edge_items), n_per_kind // 2))
        for ctx, d in pick:
            n = len(LAYOUT[name]); zs = [((ctx >> (12 * (n - 1 - i))) & 0xFFF) - 1 for i in range(n)]
            slots = []
            for off, z in zip(LAYOUT[name], zs):
                if off == 0: slots.append('?%s:%s' % (lay, symrev[z]))
                elif z in (-1, 4094): slots.append('#')
                else: slots.append('%s:%s' % (lay, symrev[z]))
            r = X.Explorer(view=v).explore(' '.join(slots), view=v, variable_depth=False, top=10 ** 9, certify=False)
            got = {b['fillers'][0]: b['count'] for b in r.branches(0)}; exp = {lexrev[w]: c for w, c in d.items()}
            checked += 1
            if got != exp: mism.append((kind_code, ' '.join(slots), sum(exp.values()), sum(got.values())))
    A.close(); return checked, mism
mark('joint done'); ex_edu = X.Explorer(EDU, education_splits=('train',)); edu_sha0 = files_sha(EDU)
vt = ex_edu.view('retrospective', estates=('education',)); vo = vt
t0 = time.time(); n_e, mm_e = posting_check(EDU, ('education',), 80, 7, vt, vo)
mark('B edu done'); res['B_education_split'] = 'train (the postings count training passages only, by design)'; res['B_education_contexts_checked'] = n_e; res['B_education_postings_equal'] = not mm_e; res['B_education_mismatches'] = mm_e[:5]; res['B_seconds'] = round(time.time() - t0, 1)

# ======================================================== personal estate: new literals, read-only, prospective leakage
from ingest import Machine
import teach as TE, reinterpret as RI
def snapshot(src, dst):
    os.makedirs(dst, exist_ok=True)
    for f in ('literal.sqlite', 'associative.sqlite'):
        s = sqlite3.connect(os.path.join(src, f)); d = sqlite3.connect(os.path.join(dst, f)); s.backup(d); d.close(); s.close()
Machine.create_personal(ROOT, EDU); m = Machine(EDU, ROOT, NL)
TE.teach(m, 'blorrit', symbol='noun.artifact/NN')                       # instruction BEFORE the cursor: legitimate past
time.sleep(1.2)
p0 = m.ingest('The quorvel waded slowly through the shallow water near the reeds, and a blorrit lay on the bank.')['passage']
time.sleep(1.2)
p1 = m.ingest('At dawn the quorvel stood in the marsh while the blorrit rusted quietly.')['passage']
snapshot(ROOT, ROOT + '-snapshot-at-p1')                                 # the estate exactly as of the cursor
time.sleep(1.2)
mark('ingested'); # C. new literal, literal slot, immediately after ingestion
exP = X.Explorer(EDU, ROOT)
r = exP.explore('the ?', estates=('personal',), variable_depth=False, top=10 ** 9, certify=False)
res['C_new_literal_found_by_literal_context'] = any(b['fillers'] == ['quorvel'] for b in r.branches(0))
r = exP.explore('quorvel ?', estates=('personal',), variable_depth=False, top=10 ** 9)
res['C_new_literal_as_context'] = sorted(b['fillers'][0] for b in r.branches(0)) == ['stood', 'waded']
cert_q = exP.explore('the ?', estates=('personal',), variable_depth=False, top=10 ** 9).branches(0)
res['C_returned_literals_certified'] = all(b['certified'][0] in (True, None) for b in cert_q) and any(b['certified'][0] is True for b in cert_q if b['fillers'] == ['quorvel'])
# later experience and instruction, AFTER the cursor
p2 = m.ingest('Another quorvel called from the reeds as the light grew.')['passage']
p3 = m.ingest('We watched the quorvel lift its long neck and wade on.')['passage']
ri = RI.reinterpret(m)
tq = TE.teach(m, 'quorvel', definition='quorvel: a large wading bird with long legs and a long neck', symbol='noun.animal/NN')
res['C_reinterpretation_or_instruction_rewrote_history'] = bool(ri['threads_rederived']) or tq['assimilated']['threads_rederived'] > 0
r = exP.explore('?T:noun.animal/NN', estates=('personal',), variable_depth=False, top=10 ** 9, certify=False)
res['C_new_literal_found_by_type_symbol_after_instruction'] = any(b['fillers'] == ['quorvel'] for b in r.branches(0))
vr = exP.view('retrospective', estates=('personal',)); qi = vr.lex_ix['quorvel']
res['C_type_symbol_now'] = sorted({vr.symbols[z] for z in vr.typ[vr.lex == qi]})
mark('C done'); # E. prospective guard
def raises(fn, exc=PermissionError):
    try: fn()
    except exc: return True
    return False
cur = exP.cursor(passage=p1)
res['E_guard_rejects_occurrence_symbols'] = raises(lambda: exP.explore('O:fn.det/DT ?', 'prospective', cur))
res['E_guard_rejects_right_context'] = raises(lambda: exP.explore('the ? T:*/NN', 'prospective', cur)) and raises(lambda: exP.explore('? water', 'prospective', cur))
res['E_guard_needs_cursor'] = raises(lambda: exP.explore('the ?', 'prospective', None))
res['E_guard_view_mode_agree'] = raises(lambda: exP.explore('the ?', 'prospective', cur, view=vr))
# F. prospective cannot reach future-derived information: as-of view on the later estate == the snapshot at the cursor
exS = X.Explorer(EDU, ROOT + '-snapshot-at-p1'); curS = exS.cursor(passage=p1)
battery = ['the ?', 'quorvel ?', 'the quorvel ?', '?T:noun.animal/NN', 'T:fn.det/DT ?', '# ?', 'the ~0-2 ?', '? ?', 'a ?T:*/NN']
def pv(ex, c, est):
    vv = ex.view('prospective', c, estates=est)
    return [ex.explore(b, 'prospective', c, view=vv, continuation=1, top=300).to_dict() for b in battery], vv
eq_all = True; leak_q = None
for est in (('personal',), ('education', 'personal')):
    a, va = pv(exP, cur, est); b, vb = pv(exS, curS, est); eq_all &= json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    if est == ('personal',): leak_q = sorted({va.symbols[z] for z in va.typ[va.lex == va.lex_ix['quorvel']]})
res['F_prospective_equals_snapshot_at_cursor'] = eq_all
res['F_type_symbol_as_of_cursor'] = leak_q
res['F_future_passages_invisible'] = all(p not in {pp for _, pp in exP.view('prospective', cur, estates=('personal',)).passages} for p in (p2, p3))
k = 4; curK = exP.cursor(passage=p1, position=k); curKS = exS.cursor(passage=p1, position=k)
vk = exP.view('prospective', curK, estates=('personal',)); pi = [i for i, pp in enumerate(vk.passages) if pp[1] == p1][0]
res['F_cursor_position_bounds_own_passage'] = int(vk.off[vk.pas == pi].max()) == k - 1
vK = exP.view('prospective', curK); vKS = exS.view('prospective', curKS)
a = [exP.explore(b, 'prospective', curK, view=vK, continuation=1, top=300).to_dict() for b in battery]
b = [exS.explore(b, 'prospective', curKS, view=vKS, continuation=1, top=300).to_dict() for b in battery]
res['F_prospective_at_position_equals_snapshot'] = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
vR = exP.view('retrospective')
res['F_retrospective_differs_so_test_is_sensitive'] = json.dumps(a, sort_keys=True) != json.dumps([exP.explore(bb, view=vR, continuation=1, top=300).to_dict() for bb in battery], sort_keys=True)
mark('F done'); # B (personal): postings equality on the full personal estate, after reinterpretation and instruction
vpt = exP.view('retrospective', estates=('personal',))
n_p, mm_p = posting_check(ROOT, ('personal',), None, 3, vpt, vpt)
res['B_personal_contexts_checked'] = n_p; res['B_personal_postings_equal'] = not mm_p; res['B_personal_mismatches'] = mm_p[:5]
# D. read-only: no interrogation changed a byte of either estate
per_sha0 = files_sha(ROOT)
vE = exP.view('retrospective', estates=('education',)); vC = exP.view('prospective', cur)
for b in battery + ['O:fn.det/DT ?', 'the ? of', '? ~1-3 ?']:
    exP.explore(b, view=vR, continuation=2, top=50).to_dict(); exP.explore(b, view=vE, top=50).to_dict()
for b in battery: exP.explore(b, 'prospective', cur, view=vC, continuation=2, top=50).to_dict()
res['D_education_estate_unchanged'] = files_sha(EDU) == edu_sha0
res['D_personal_estate_unchanged'] = files_sha(ROOT) == per_sha0
res['seconds'] = round(time.time() - T0, 1)
res['all_pass'] = all(v for k, v in res.items() if k.split('_')[0] in ('A', 'B', 'C', 'D', 'E', 'F', 'joint') and isinstance(v, bool))
print(json.dumps(res, indent=1, default=str)); json.dump(res, open(os.path.join(HERE, 'results_explore.json'), 'w'), indent=1, default=str)
