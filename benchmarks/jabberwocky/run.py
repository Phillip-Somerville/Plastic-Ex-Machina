"""The Jabberwocky Test: construction, registered dev choices, and the one confirmatory opening.
Pre-registration sha256 43b8819c..., Addendum A sha256 4141dce3....

    python3 run.py build WORK          construction from the training and dev partitions only (as in the gates)
    python3 run.py dev   WORK OUT      registered dev grid (4.5) on the seeded dev subsample; writes the choices file
    (the confirmatory stage is confirm.py; it refuses to run without the committed choices file)

Nothing in this file reads the sealed confirmatory set.
"""
import os, sys, json, time, random, collections, pickle, functools, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import common as K, engine as G

OPEN = K.OPEN; GI = {t: i for i, t in enumerate(OPEN)}
KS, BETAS, WINDOWS = (16, 64, 256), (2.0, 8.0, 32.0), (1, 2, 4, 8)
DEV_N, DEV_SEED = 12000, 0
ENCS = ('E0', 'E1', 'E2', 'E3')

class World:
    """Everything the construction fixes: classifier, split, dictionaries, codes, label spaces."""
    def __init__(self, work):
        self.work = work; self.E, self.clf = K.classifier()
        b = pickle.load(open(os.path.join(work, 'build.pkl'), 'rb')); self.__dict__.update(b)
        self.codes = K.Codes(self.E, set(self.dictionary.values()) | {('punct', p) for p in K.C.P} | set(K.C.PH.values()))
        assert self.codes.symbols == self.symbols
        self.SID = self.codes.tables['E0']; self.UNK, self.BND = self.SID['UNKNOWN'], self.SID['BOUNDARY']
        self.NS = len(self.symbols)
        self.perm = {e: np.array([self.codes.tables[e][z] for z in self.symbols], dtype=np.int64) for e in ENCS}
        self.SEMS = sorted({z[0] for z in self.E._sym} | {'unknown'}); self.SEMI = {s: i for i, s in enumerate(self.SEMS)}
        self.ks = dict(gram=16, sem=len(self.SEMS), joint=16 * len(self.SEMS))
    @functools.lru_cache(maxsize=None)
    def sym(self, fold, tag): return self.clf.symbol(fold, tag)
    def seq_ids(self, ts, dic, sid=None, unk=None):
        sid = sid or self.SID; unk = self.UNK if unk is None else unk; out = []
        for w in ts:
            z = K.symbol_of(self.clf, w, dic); out.append(sid.get(z, unk) if z is not None else unk)
        return out
    def targets(self, paras, tags, kind, seqs, deriv=False, positions=None):
        """Targets (3.1-3.3) as arrays. kind 'reference': visible families; 'query': held-out or absent families.
        positions: optional explicit list of (paragraph, index) to use instead (nonce set)."""
        clf = self.clf; L, R, g, se, fam, absent, pos = [], [], [], [], [], [], []
        want = None if positions is None else collections.defaultdict(set)
        if positions is not None:
            for p, i in positions: want[p].add(i)
        for pi, (ts, tg) in enumerate(zip(paras, tags)):
            if want is not None and pi not in want: continue
            seq = seqs[pi]; n = len(ts)
            fams = [K.family(clf.fold(w)) if K.is_word(w) else None for w in ts]
            stems = [K.stem(clf.fold(w)) if K.is_word(w) else None for w in ts] if deriv else None
            for i, (w, t) in enumerate(zip(ts, tg)):
                if want is not None:
                    if i not in want[pi]: continue
                else:
                    if not K.is_word(w) or t not in GI: continue
                    f = fams[i]
                    if kind == 'reference' and f in self.held: continue
                    if kind == 'query' and f not in self.held and f in self.fam_freq: continue
                f = fams[i]
                def z(j):
                    if j < 0 or j >= n: return self.BND
                    if fams[j] is not None and (fams[j] == f or (deriv and stems[j] == stems[i])): return self.UNK
                    return seq[j]
                L.append([z(j) for j in range(i - 8, i)]); R.append([z(j) for j in range(i + 8, i, -1)])
                s = self.sym(clf.fold(w), t); g.append(GI[t]); se.append(self.SEMI.get(s[0], self.SEMI['unknown']))
                fam.append(f); absent.append(f not in self.fam_freq); pos.append((pi, i))
        g, se = np.array(g, np.int64), np.array(se, np.int64)
        return dict(L=np.array(L, np.int64).reshape(-1, 8), R=np.array(R, np.int64).reshape(-1, 8),
                    labels=dict(gram=g, sem=se, joint=se * 16 + g), fam=fam, absent=np.array(absent, bool), pos=pos)

def sub(T, m):
    return dict(L=T['L'][m], R=T['R'][m], labels={k: v[m] for k, v in T['labels'].items()}, fam=[T['fam'][i] for i in np.flatnonzero(m)],
                absent=T['absent'][m], pos=[T['pos'][i] for i in np.flatnonzero(m)])

# ------------------------------------------------------------------ arms
class Arms:
    """Computes every registered arm for a reference and a query set, caching signatures by (set, condition)."""
    def __init__(self, W, ref, qry, ns=None, tag='', kinds=('gram',)):
        self.W, self.ref, self.qry, self.ns = W, ref, qry, ns or W.NS; self.tag = tag; self.kinds = kinds
        self.labs = {k: ref['labels'][k] for k in kinds}; self.P0 = G.prior(self.labs, W.ks); self.cache = {}; self.cost = collections.defaultdict(float)
    def win(self, T, n): return T['L'][:, 8 - n:], T['R'][:, 8 - n:]
    def codes(self, T, n, enc, shuffled=False):
        Lw, Rw = self.win(T, n)
        if shuffled: Lw, Rw = G.shuffle_rows(Lw, 101), G.shuffle_rows(Rw, 102)
        p = self.W.perm[enc] if enc in self.W.perm else np.arange(self.ns)
        return p[Lw], p[Rw]
    def sig(self, which, T, n, enc, shuffled=False):
        key = (which, id(T), n, enc, shuffled)
        if key not in self.cache:
            t = G.cpu(); Lc, Rc = self.codes(T, n, enc, shuffled)
            if which == 'I': s = np.stack([G.scale(G.digest_rows(Lc)), G.scale(G.digest_rows(Rc))], 1)
            else: s = np.stack([G.affine_rows(Lc, which == 'Gs'), G.affine_rows(Rc, which == 'Gs')], 1)
            self.cost[(which, n, enc, shuffled, 'ref' if T is self.ref else 'qry')] += G.cpu() - t; self.cache[key] = s
        return self.cache[key]
    def knn(self, which, n, enc='E0', shuffled=False, side=None):
        """which in I, Gs, Gp; side 'L' or 'R' for the one-sided arm D."""
        sr, sq = self.sig(which, self.ref, n, enc, shuffled), self.sig(which, self.qry, n, enc, shuffled)
        if side: c = 0 if side == 'L' else 1; sr, sq = sr[:, c:c + 1], sq[:, c:c + 1]
        return G.KNN(sr, self.labs, self.W.ks).query(sq)
    def cos(self, n, decay):
        t = G.cpu(); Lr, Rr = self.win(self.ref, n); m = G.COS(Lr, Rr, self.labs, self.W.ks, decay, self.ns)
        Lq, Rq = self.win(self.qry, n); m.query(Lq, Rq); return m
    def backoff_B(self, n):
        Lr, Rr = self.win(self.ref, n); Lq, Rq = self.win(self.qry, n); t = G.cpu()
        kr, kq = G.sym_keys(Lr, Rr), G.sym_keys(Lq, Rq); c = G.cpu() - t
        m = G.Backoff(kr, self.labs, self.W.ks).query(kq); m.construct_cpu = c; return m
    def backoff_S(self, n, enc='E0'):
        t = G.cpu(); Lr, Rr = self.codes(self.ref, n, enc); Lq, Rq = self.codes(self.qry, n, enc)
        kr, kq = G.bit_keys(Lr, Rr), G.bit_keys(Lq, Rq); c = G.cpu() - t
        m = G.Backoff(kr, self.labs, self.W.ks).query(kq); m.construct_cpu = c; return m

def grid_knn(model, y, P0):
    out = {}
    for k in KS:
        cnt = model.counts('gram', k)
        for b in BETAS: out[(k, b)] = float(G.logloss(G.knn_probs(cnt, k, b, P0), y).mean())
    return out

# ------------------------------------------------------------------ stages
def build(work):
    os.makedirs(work, exist_ok=False); T0 = time.time()
    E, clf = K.classifier(); recs, missing = K.corpus_records(E)
    train = [r for r in recs if r['role'] == 'education-train']
    dev = [r for r in recs if r['role'] == 'education-validation'] + K.phase1_records()
    train_paras = [p for r in train for p in K.paragraphs(clf, r['derived'])]
    fam_freq = collections.Counter(); fam_tag = collections.defaultdict(collections.Counter); train_tags_unmasked = []
    for ts in train_paras:
        tg = clf.tag(ts); train_tags_unmasked.append(tg)
        for w, t in zip(ts, tg):
            if K.is_word(w): f = K.family(clf.fold(w)); fam_freq[f] += 1; fam_tag[f][t] += 1
    fam_major = {f: c.most_common(1)[0][0] for f, c in fam_tag.items()}
    held = K.split_families(fam_freq, fam_major)
    dictionary, tagged = K.build_dictionary(clf, train_paras, held)
    codes = K.Codes(E, set(dictionary.values()) | {('punct', p) for p in K.C.P} | set(K.C.PH.values()))
    dev_paras = [ts for r in dev for ts in K.paragraphs(clf, r['derived'])]
    b = dict(held=held, fam_freq=dict(fam_freq), dictionary=dictionary, symbols=codes.symbols, train_paras=train_paras,
             train_tags_masked=[tg for ts, m, tg in tagged], train_tags_unmasked=train_tags_unmasked,
             dev_paras=dev_paras, dev_tags=[clf.tag(ts) for ts in dev_paras])
    pickle.dump(b, open(os.path.join(work, 'build.pkl'), 'wb'))
    W = World(work)
    ref = W.targets(b['train_paras'], b['train_tags_masked'], 'reference', [W.seq_ids(ts, W.dictionary) for ts in b['train_paras']])
    devt = W.targets(b['dev_paras'], b['dev_tags'], 'query', [W.seq_ids(ts, W.dictionary) for ts in b['dev_paras']])
    pickle.dump(dict(ref=ref, dev=devt), open(os.path.join(work, 'targets.pkl'), 'wb'))
    info = dict(held_out_families=len(held), families=len(fam_freq), dictionary_entries=len(dictionary), code_set=len(codes.symbols),
                reference_targets=len(ref['fam']), dev_targets=len(devt['fam']), dev_absent=int(devt['absent'].sum()), seconds=round(time.time() - T0))
    json.dump(info, open(os.path.join(work, 'build.json'), 'w'), indent=1); print('build', json.dumps(info), flush=True)

def load(work):
    W = World(work); t = pickle.load(open(os.path.join(work, 'targets.pkl'), 'rb')); return W, t['ref'], t['dev']

def dev_subsample(devt):
    """Addendum A4 h: one seeded subsample of 12,000 held-out (not absent) dev targets, identical for every arm."""
    idx = np.flatnonzero(~devt['absent']); r = np.random.default_rng(DEV_SEED)
    m = np.zeros(len(devt['fam']), bool); m[np.sort(r.choice(idx, size=min(DEV_N, len(idx)), replace=False))] = True
    return sub(devt, m)

def dev(work, outj):
    T0 = time.time(); W, ref, devt = load(work); q = dev_subsample(devt); y = q['labels']['gram']
    A = Arms(W, ref, q); P0 = A.P0['gram']; grid = collections.defaultdict(dict); log = lambda *a: print(*a, flush=True)
    log('dev subsample', len(y), 'reference', len(ref['fam']))
    grid['A'][('-', '-', '-')] = float(G.logloss(np.tile(P0, (len(y), 1)), y).mean())
    for n in WINDOWS:
        for arm in ('I', 'Gs', 'Gp'):
            m = A.knn(arm, n)
            for (k, b), v in grid_knn(m, y, P0).items(): grid[arm][(n, k, b)] = v
        m = A.knn('I', n, side='L')
        for (k, b), v in grid_knn(m, y, P0).items(): grid['D'][(n, k, b)] = v
        for dname, decay in (('C_mu10', G.MU ** 10), ('C_half', 0.5)):
            m = A.cos(n, decay)
            for (k, b), v in grid_knn(m, y, P0).items(): grid[dname][(n, k, b)] = v
        mB, mS = A.backoff_B(n), A.backoff_S(n)
        for b in BETAS:
            grid['B'][(n, '-', b)] = float(G.logloss(mB.probs('gram', b, P0), y).mean())
            grid['S'][(n, '-', b)] = float(G.logloss(mS.probs('gram', b, P0), y).mean())
        log('window', n, {a: round(min(v for (nn, k, b), v in grid[a].items() if nn == n), 4) for a in grid if a != 'A'}, round(time.time() - T0))
    choices = {}
    for arm, g in grid.items():
        (n, k, b), v = min(g.items(), key=lambda kv: (kv[1], str(kv[0])))
        choices[arm] = dict(window=n, k=k, beta=b, dev_log_loss_bits=round(v, 6))
    choices['E'] = dict(choices['I'], note='E (encodings E1 to E3 and shuffled window order) uses the choices of I')
    for a in ('Gs', 'Gp', 'S'): choices[a]['note'] = 'chosen under E0 and applied unchanged to E1 to E3 (Addendum A4 f)'
    choices['F'] = dict(window=choices['D']['window'], note='frozen Arm A generator, left chain of D\'s window; UNKNOWN given as (unknown, NN); qualified, excluded from decisions')
    # 5.3 (a): log-linear mixture weight of I with each comparator, per encoding, fitted on dev only
    memo = {}
    def probs(arm, enc):
        key = (arm, enc if arm in ('I', 'Gs', 'Gp', 'S') else '-')
        if key not in memo: memo[key] = _probs(arm, enc)
        return memo[key]
    def _probs(arm, enc):
        c = choices[arm]; n = c['window']
        if arm == 'A': return np.tile(P0, (len(y), 1))
        if arm == 'B': return A.backoff_B(n).probs('gram', c['beta'], P0)
        if arm == 'S': return A.backoff_S(n, enc).probs('gram', c['beta'], P0)
        if arm.startswith('C'): m = A.cos(n, G.MU ** 10 if arm == 'C_mu10' else 0.5)
        else: m = A.knn(arm, n, enc)
        return G.knn_probs(m.counts('gram', c['k']), c['k'], c['beta'], P0)
    wgrid = np.round(np.arange(0, 1.0001, 0.01), 2); mix = {}
    for enc in ENCS:
        PI = np.log(probs('I', enc)); mix[enc] = {}
        for arm in ('A', 'B', 'C_mu10', 'C_half', 'Gs', 'Gp', 'S'):
            PR = np.log(probs(arm, enc)); best = None
            for w in wgrid:
                lp = (1 - w) * PR + w * PI; lp -= np.log(np.exp(lp - lp.max(1, keepdims=True)).sum(1, keepdims=True)) + lp.max(1, keepdims=True)
                v = float(-lp[np.arange(len(y)), y].mean() / np.log(2))
                if best is None or v < best[1] - 1e-12: best = (float(w), v)
            mix[enc][arm] = dict(weight_of_I=best[0], dev_log_loss_bits=round(best[1], 6))
        log('mixture', enc, {a: m['weight_of_I'] for a, m in mix[enc].items()})
    out = dict(stage='dev choices (pre-registration 4.5, Addendum A), made before the confirmatory set is opened',
               fixed=dict(mu_per_bit=G.MU, L_bits=G.LEX, k_grid=KS, beta_grid=BETAS, windows=WINDOWS, C_decays=dict(primary='mu^10', secondary=0.5),
                          affine_quantisation_states=int(G.QN), tie_rule='groups tied at the k-th place contribute in proportion to their class counts',
                          B_S_root='(N_c + beta*P0(c)) / (N + beta) over the whole reference; Witten-Bell above',
                          S_levels='0 to min(22, 10n) recent bits, both sides together', dev_subsample=dict(n=len(y), seed=DEV_SEED, source='held-out, non-absent dev targets'),
                          reference_targets=len(ref['fam']), selection='lowest dev log loss of the 16-class grammatical label; ties broken by setting order'),
               choices=choices, mixture=mix, grid={a: {'|'.join(map(str, k)): round(v, 6) for k, v in g.items()} for a, g in grid.items()},
               seconds=round(time.time() - T0))
    json.dump(out, open(outj, 'w'), indent=1); print('choices', json.dumps(choices), flush=True)

if __name__ == '__main__':
    st = sys.argv[1]
    if st == 'build': build(sys.argv[2])
    elif st == 'dev': dev(sys.argv[2], sys.argv[3])
