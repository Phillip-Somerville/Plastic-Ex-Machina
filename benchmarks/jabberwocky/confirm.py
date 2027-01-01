"""The Jabberwocky Test: the one confirmatory opening (pre-registration sections 5 and 6; Addendum A).

    python3 confirm.py WORK CHOICES CHOICES_SHA256 OUT_JSON

Refuses to run unless CHOICES is committed, unmodified, and has the given sha256. It records the opening, verifies the
sealed set's checksum from its bytes, generates and checksums the 6.2 nonce set, and only then scores.
"""
import os, sys, json, time, random, collections, hashlib, subprocess, math, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import common as K, engine as G, run as RN

WORK, CHOICES, CHOICES_SHA, OUTJ = sys.argv[1:5]
SEALED = os.path.join(K.ROOT, 'benchmarks', 'stagecplus', 'fresh', 'fresh_phase2_sealed.jsonl')
SEALED_SHA = '2d6b46664321b5cbff725ae2d145fe9345c0f9a353942ebdda445ac62a306a81'
STEM = '/home/claude/estates/education-gen2/neural/sym_type_s0_n3000'
CHECKPOINT = '/home/claude/estates/exports/personal-2026-12-30-jabberwocky.pex'
ENCS = RN.ENCS; COMPARATORS = ('A', 'B', 'C_mu10', 'C_half', 'Gs', 'Gp', 'S')
SMOKE = os.environ.get('JBW_SMOKE') == '1'      # engineering smoke test on dev material: the sealed set is not touched
if SMOKE: SEALED = K.PHASE1; SEALED_SHA = hashlib.sha256(open(SEALED, 'rb').read()).hexdigest()
T0 = time.time(); OUT = collections.OrderedDict(); log = lambda *a: print(*a, flush=True)
def save(): json.dump(OUT, open(OUTJ, 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))

# ------------------------------------------------------------------ preconditions and the opening
rel = os.path.relpath(os.path.abspath(CHOICES), K.ROOT)
assert hashlib.sha256(open(CHOICES, 'rb').read()).hexdigest() == CHOICES_SHA, 'choices checksum mismatch'
assert SMOKE or subprocess.run(['git', '-C', K.ROOT, 'ls-files', '--error-unmatch', rel], capture_output=True).returncode == 0, 'choices not committed'
assert SMOKE or subprocess.run(['git', '-C', K.ROOT, 'diff', '--quiet', 'HEAD', '--', rel]).returncode == 0, 'choices modified since commit'
CH = json.load(open(CHOICES)); C = CH['choices']; MIX = CH['mixture']
commit = subprocess.run(['git', '-C', K.ROOT, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
OUT['opening'] = dict(at=time.strftime('%Y-%m-%dT%H:%M:%S%z'), choices_file=rel, choices_sha256=CHOICES_SHA, head_commit=commit)
raw = open(SEALED, 'rb').read(); hs = hashlib.sha256(raw).hexdigest()
OUT['opening'].update(sealed_sha256=hs, checksum_verified=hs == SEALED_SHA); save()
assert hs == SEALED_SHA, 'sealed set checksum mismatch: not scored'
log('opened; checksum verified', hs)

W, ref, _ = RN.load(WORK); clf = W.clf
if SMOKE:
    mk = np.zeros(len(ref['fam']), bool); mk[np.random.default_rng(5).choice(len(mk), 20000, replace=False)] = True; ref = RN.sub(ref, mk); OUT['SMOKE'] = 'dev material, reduced reference: not results'
recs = [json.loads(l) for l in raw.decode().splitlines() if l.strip()]
c_paras = [ts for r in recs for ts in K.paragraphs(clf, r['derived'])]; c_tags = [clf.tag(ts) for ts in c_paras]
c_seqs = [W.seq_ids(ts, W.dictionary) for ts in c_paras]
conf = W.targets(c_paras, c_tags, 'query', c_seqs)
held_m = ~conf['absent']; Q = RN.sub(conf, held_m); QA = RN.sub(conf, conf['absent'])
OUT['confirmatory'] = dict(passages=len(recs), words=sum(1 for ts in c_paras for w in ts if K.is_word(w)), paragraphs=len(c_paras),
                           targets_held_out=int(held_m.sum()), targets_absent=int(conf['absent'].sum()), held_out_families_scored=len(set(Q['fam'])))
log('confirmatory', OUT['confirmatory'])

# ------------------------------------------------------------------ 6.2 nonce set: generated and checksummed before any scoring
lex = set(W.E._lex)
def nonce(word, r, keep_suffix=False):
    SUF = re.compile(r'(ing|ous|ish|ed|es|er|s|y)$'); m = SUF.search(word.lower()) if keep_suffix else None
    suf = m.group(1) if m else ''; n, tries = max(1, len(word) - len(suf)), 0
    while True:
        w = ''.join(r.choice('bcdfghjklmnprstvwz' if i % 2 == 0 else 'aeiou') for i in range(n)) + suf
        if w not in lex and w not in W.dictionary: break
        tries += 1
        if tries % 50 == 0: n += 1
    return w.capitalize() if word[:1].isupper() else w
r62, r63 = random.Random(62), random.Random(63)
open_pos = [(pi, i) for pi, (ts, tg) in enumerate(zip(c_paras, c_tags)) for i, (w, t) in enumerate(zip(ts, tg)) if K.is_word(w) and t in RN.GI]
npos = sorted(r62.sample(open_pos, 200 if SMOKE else 2000))
n_paras = [[nonce(w, r63) if (K.is_word(w) and t in RN.GI) else w for w, t in zip(ts, tg)] for ts, tg in zip(c_paras, c_tags)]
ns_lines = [json.dumps(dict(p=pi, i=i, tag=c_tags[pi][i], family=K.family(clf.fold(c_paras[pi][i])), tokens=n_paras[pi]), sort_keys=True) for pi, i in npos]
ns_bytes = ('\n'.join(ns_lines) + '\n').encode(); open(os.path.join(WORK, 'nonce_set.jsonl'), 'wb').write(ns_bytes)
OUT['nonce_set'] = dict(targets=len(npos), sha256=hashlib.sha256(ns_bytes).hexdigest(), file='scratch only (derived from the confirmatory text)',
                        generated_before_scoring=True, seeds=dict(sample=62, nonces=63)); save()
log('nonce set', OUT['nonce_set']['sha256'])

# ------------------------------------------------------------------ the arms at their frozen choices
KINDS = ('gram', 'sem', 'joint')
def score(A, arm, enc='E0', shuffled=False, kinds=KINDS):
    """Probabilities for each label kind, with index bytes and costs, for one arm at its frozen choice."""
    c = C['D' if arm == 'D_R' else 'I' if arm == 'E' else arm]; n = c['window']; P0 = A.P0; res = dict(arm=arm, enc=enc)
    t0 = G.cpu()
    if arm == 'A':
        res['P'] = {k: np.tile(P0[k], (len(A.qry['fam']), 1)) for k in kinds}; res.update(index_bytes=16 * 4, cpu=dict(construct=0, index=0, interrogate=G.cpu() - t0)); return res
    if arm in ('B', 'S'):
        m = A.backoff_B(n) if arm == 'B' else A.backoff_S(n, enc); t1 = G.cpu()
        res['P'] = {k: m.probs(k, c['beta'], P0[k]) for k in kinds}
        res.update(index_bytes=m.index_bytes, cpu=dict(construct=m.construct_cpu, index=m.index_cpu, interrogate=m.query_cpu + G.cpu() - t1)); return res
    if arm.startswith('C'):
        m = A.cos(n, G.MU ** 10 if arm == 'C_mu10' else 0.5); t1 = G.cpu()
        res['P'] = {k: G.knn_probs(m.counts(k, c['k']), c['k'], c['beta'], P0[k]) for k in kinds}
        res.update(index_bytes=m.index_bytes, cpu=dict(construct=0.0, index=m.index_cpu, interrogate=m.query_cpu + G.cpu() - t1)); return res
    which = 'I' if arm in ('I', 'E', 'D', 'D_R') else arm; side = {'D': 'L', 'D_R': 'R'}.get(arm)
    m = A.knn(which, n, enc, shuffled, side); t1 = G.cpu()
    res['P'] = {k: G.knn_probs(m.counts(k, c['k']), c['k'], c['beta'], P0[k]) for k in kinds}
    cr = A.cost[(which, n, enc, shuffled, 'ref')]; cq = A.cost[(which, n, enc, shuffled, 'qry')]
    res.update(index_bytes=m.index_bytes, cpu=dict(construct=cr, index=m.index_cpu, interrogate=cq + m.query_cpu + G.cpu() - t1)); return res

def summary(res, T, with_curve=False):
    out = {}
    for k in res['P']:
        y = T['labels'][k]; ll = G.logloss(res['P'][k], y); out[k + '_log_loss_bits'] = float(ll.mean())
        if k == 'gram':
            e, curve = G.ece(res['P'][k], y); out.update(accuracy=float((res['P'][k].argmax(1) == y).mean()), ece_15=e)
            if with_curve: out['reliability'] = curve
    q = max(1, len(T['fam'])); cp = res['cpu']
    out.update(index_bytes=int(res['index_bytes']), cpu_construct_s=round(cp['construct'], 3), cpu_index_s=round(cp['index'], 3),
               cpu_interrogate_s=round(cp['interrogate'], 3), interrogation_ms_per_query=round(1000 * cp['interrogate'] / q, 4),
               total_cpu_s=round(cp['construct'] + cp['index'] + cp['interrogate'], 3))
    return out

A = RN.Arms(W, ref, Q, kinds=KINDS); R = {}
arms = [('A', 'E0'), ('B', 'E0'), ('C_mu10', 'E0'), ('C_half', 'E0'), ('D', 'E0'), ('D_R', 'E0')] + [(a, e) for e in ENCS for a in ('I', 'Gs', 'Gp', 'S')]
OUT['arms'] = {}
for a, e in arms + [('E_shuffled', 'E0')]:
    R[(a, e)] = score(A, 'E' if a == 'E_shuffled' else a, e, shuffled=a == 'E_shuffled')
    OUT['arms']['%s|%s' % (a, e)] = summary(R[(a, e)], Q, with_curve=True); del R[(a, e)]['P']['joint']     # joint: only its loss is needed
    log('scored', a, e, round(OUT['arms']['%s|%s' % (a, e)]['gram_log_loss_bits'], 4), round(time.time() - T0))
save()

# ------------------------------------------------------------------ F, the frozen Arm A generator (qualified)
def arm_F(T, nD):
    sys.path.insert(0, os.path.join(K.ROOT, 'estate')); import torch
    from seqmodel import FrozenModel
    fm = FrozenModel(STEM); msyms = json.load(open(STEM + '.maps.json'))['symbols']
    cls = np.array([RN.GI.get(s[1].split('.')[0], -1) for s in msyms]); P0 = A.P0['gram']; out = []; t = G.cpu()
    for L in T['L'][:, 8 - nD:]:
        st = [('unknown', 'NN') if s == W.UNK else tuple(W.symbols[s]) for s in L if s != W.BND]
        if not st: out.append(P0); continue
        x, z = fm.ids(['<unk>'] * len(st), st)
        with torch.no_grad(): p = torch.softmax(fm.net(torch.tensor([x]), torch.tensor([z])), -1)[0, -1].numpy().astype(np.float64)
        q = np.bincount(cls[cls >= 0], weights=p[cls >= 0], minlength=16); q /= q.sum()
        kD, bD = C['D']['k'], C['D']['beta']; out.append((kD * q + bD * P0) / (kD + bD))   # D's estimator form, D's frozen k and beta: strictly positive
    return dict(P=dict(gram=np.array(out)), index_bytes=os.path.getsize(STEM + '.safetensors'), cpu=dict(construct=0, index=0, interrogate=G.cpu() - t))
RF = arm_F(Q, C['D']['window']); OUT['arms']['F|E0'] = dict(summary(RF, Q), note='qualified (Arm A education saw held-out families); excluded from decisions; compare with D. The generator distribution, marginalised to the 16 classes, is smoothed as k pseudo-counts in the registered estimator form with D\'s frozen k and beta (the generator has no NNPS symbol)')
save(); log('F done')

# ------------------------------------------------------------------ 5.1-5.2 principal endpoint, bootstrap, decisions
y = Q['labels']['gram']; fams = sorted(set(Q['fam'])); fi = {f: i for i, f in enumerate(fams)}; fidx = np.array([fi[f] for f in Q['fam']])
nf = np.bincount(fidx, minlength=len(fams)).astype(float)
def famsum(ll): return np.bincount(fidx, weights=ll, minlength=len(fams))
LL = {k: G.logloss(v['P']['gram'], y) for k, v in R.items()}
rng = np.random.default_rng(0); B = 10000
draws = np.concatenate([rng.multinomial(len(fams), np.full(len(fams), 1 / len(fams)), size=1000) for _ in range(B // 1000)]).astype(float)
den = draws @ nf
def boot(ll): return (draws @ famsum(ll)) / den
principal = {}
for e in ENCS:
    comp = {a: LL[(a, e if a in ('Gs', 'Gp', 'S') else 'E0')] for a in COMPARATORS}
    point = {a: float(v.mean()) for a, v in comp.items()}; Rname = min(point, key=point.get); llI = float(LL[('I', e)].mean())
    bI = boot(LL[('I', e)]); bc = np.stack([boot(v) for v in comp.values()]); bR = bc.min(0); d = bR - bI
    lo, hi = np.percentile(d, [2.5, 97.5])
    Rsel = collections.Counter(np.array(list(comp))[bc.argmin(0)])
    bytes_I = R[('I', e)]['index_bytes']; bytes_R = R[(Rname, e if Rname in ('Gs', 'Gp', 'S') else 'E0')]['index_bytes']
    tot = lambda r: sum(r['cpu'].values()); cpu_I = tot(R[('I', e)]); cpu_R = tot(R[(Rname, e if Rname in ('Gs', 'Gp', 'S') else 'E0')])
    delta = point[Rname] - llI
    o3 = delta >= 0.05 and lo > 0
    noninf = delta >= -0.02 and lo > -0.05; cost = bytes_I <= 0.5 * bytes_R or cpu_I <= 0.5 * cpu_R
    attrib = {a: round(point[a] - llI, 6) for a in ('Gs', 'S')}
    principal[e] = dict(I_log_loss_bits=llI, comparator_log_loss_bits=point, R=Rname, delta_bits=delta, ci95=[float(lo), float(hi)],
                        R_selected_in_resamples=dict(Rsel), O3_criterion=bool(o3), noninferior=bool(noninf),
                        index_bytes=dict(I=int(bytes_I), R=int(bytes_R), ratio=bytes_I / bytes_R), total_cpu_s=dict(I=cpu_I, R=cpu_R, ratio=cpu_I / cpu_R),
                        cost_advantage=bool(cost), O2_criterion=bool(noninf and cost),
                        attribution_gap_bits=attrib, attributed_to_contraction_or_suffix=bool(any(v <= 0.02 for v in attrib.values())))
O3 = all(principal[e]['O3_criterion'] for e in ENCS); O2 = (not O3) and all(principal[e]['O2_criterion'] for e in ENCS)
OUT['principal'] = dict(per_encoding=principal, verdict='O3' if O3 else 'O2' if O2 else 'O1', bootstrap=dict(resamples=B, seed=0, unit='lemma family', families=len(fams)))
save(); log('VERDICT', OUT['principal']['verdict'], {e: (principal[e]['R'], round(principal[e]['delta_bits'], 4), [round(x, 4) for x in principal[e]['ci95']]) for e in ENCS})

# ------------------------------------------------------------------ 5.3 (a) incremental informational utility
def mixll(PR, PI, w):
    lp = (1 - w) * np.log(PR) + w * np.log(PI); mx = lp.max(1, keepdims=True); lp -= mx + np.log(np.exp(lp - mx).sum(1, keepdims=True))
    return -lp[np.arange(len(y)), y] / np.log(2)
dC = {}
for e in ENCS:
    dC[e] = {}
    for a in COMPARATORS:
        ae = e if a in ('Gs', 'Gp', 'S') else 'E0'; w = MIX[e][a]['weight_of_I']
        dC[e][a] = dict(weight_of_I=w, delta_C_bits=float(LL[(a, ae)].mean() - mixll(R[(a, ae)]['P']['gram'], R[('I', e)]['P']['gram'], w).mean()))
    dC[e]['principal'] = dict(R=principal[e]['R'], **dC[e][principal[e]['R']])
OUT['informational_utility'] = dC; save()

# ------------------------------------------------------------------ 5.3 (b) capacity response and -dC/dB
order = np.random.default_rng(0).permutation(len(ref['fam'])); cap = {}
for frac in (0.125, 0.25, 0.5, 1.0):
    m = np.zeros(len(order), bool); m[order[:int(round(frac * len(order)))]] = True; rs = RN.sub(ref, m)
    Asub = RN.Arms(W, rs, Q, kinds=('gram',))
    for key, val in list(A.cache.items()):                       # signatures are per occurrence: reuse them, sliced
        which, tid, n, enc, sh = key
        if tid == id(ref): Asub.cache[(which, id(rs), n, enc, sh)] = val[m]
        elif tid == id(Q): Asub.cache[key] = val
    for a in ('A', 'B', 'C_mu10', 'C_half', 'D', 'I', 'Gs', 'Gp', 'S'):
        r_ = score(Asub, a, 'E0', kinds=('gram',))
        cap.setdefault(a, []).append(dict(fraction=frac, reference_occurrences=int(m.sum()), index_MB=r_['index_bytes'] / 1e6,
                                          log_loss_bits=float(G.logloss(r_['P']['gram'], y).mean()), total_cpu_s=round(sum(r_['cpu'].values()), 3)))
    log('capacity', frac, {a: round(v[-1]['log_loss_bits'], 4) for a, v in cap.items()}, round(time.time() - T0))
for a, pts in cap.items():
    for p0, p1 in zip(pts, pts[1:]):
        dB = p1['index_MB'] - p0['index_MB']
        p1['minus_dC_dB_bits_per_occurrence_per_MB'] = (p0['log_loss_bits'] - p1['log_loss_bits']) / dB if dB > 0 else None
OUT['capacity_response'] = cap; save()

# ------------------------------------------------------------------ 4.4 accumulation
acc = {}; r44 = np.random.default_rng(44); byfam = collections.defaultdict(list)
for j, f in enumerate(Q['fam']): byfam[f].append(j)
for mm in (1, 2, 4, 8):
    elig = [f for f in fams if len(byfam[f]) >= mm]; picks = [np.sort(r44.choice(byfam[f], mm, replace=False)) for f in elig]
    yg = np.array([np.bincount(Q['labels']['gram'][p], minlength=16).argmax() for p in picks])
    ys = np.array([np.bincount(Q['labels']['sem'][p], minlength=W.ks['sem']).argmax() for p in picks])
    for (a, e), r_ in R.items():
        if a == 'D_R' or (e != 'E0' and a != 'I'): continue
        for kind, yy in (('gram', yg), ('sem', ys)):
            Pm = [r_['P'][kind][p] for p in picks]; P0 = A.P0[kind]
            lin = np.array([p.mean(0) for p in Pm])
            lp = np.array([np.log(p).sum(0) - (mm - 1) * np.log(P0) for p in Pm]); lp -= lp.max(1, keepdims=True); prod = np.exp(lp); prod /= prod.sum(1, keepdims=True)
            for pool, P in (('product', prod), ('linear', lin)):
                acc.setdefault('%s|%s|%s|%s' % (a, e, kind, pool), []).append(dict(m=mm, families=len(elig), log_loss_bits=float(G.logloss(P, yy).mean()),
                                                                              accuracy=float((P.argmax(1) == yy).mean()), ece_15=G.ece(P, yy)[0]))
OUT['accumulation'] = acc; save(); log('accumulation done')

# ------------------------------------------------------------------ 5.4 geometry: fibre separation, effective dimension, collisions
def fibre(X, lab):
    X = np.asarray(X, float); mu = X.mean(0); wv = bv = 0.0
    for c in np.unique(lab):
        Xc = X[lab == c]; mc = Xc.mean(0); wv += ((Xc - mc) ** 2).sum(); bv += len(Xc) * ((mc - mu) ** 2).sum()
    ev = np.clip(np.linalg.eigvalsh(np.cov(X.T).reshape(X.shape[1], X.shape[1])), 0, None)
    return dict(between_to_within=float(bv / wv) if wv > 0 else None, participation_ratio=float(ev.sum() ** 2 / (ev ** 2).sum()) if ev.sum() > 0 else None)
geo = {}
for a in ('I', 'Gs', 'Gp', 'D'):
    which = 'I' if a == 'D' else a; n = C[a]['window']; sq = A.sig(which, Q, n, 'E0'); sr = A.sig(which, ref, n, 'E0')
    if a == 'D': sq, sr = sq[:, :1], sr[:, :1]
    rows = np.concatenate(A.codes(ref, n, 'E0'), 1) if a != 'D' else A.codes(ref, n, 'E0')[0]
    geo[a] = dict(fibre(sq, y), reference_distinct_chains=int(len(np.unique(rows, axis=0))), reference_distinct_signatures=int(len(np.unique(sr, axis=0))))
    geo[a]['signature_collisions'] = geo[a]['reference_distinct_chains'] - geo[a]['reference_distinct_signatures']
for a in ('C_mu10', 'C_half'):
    n = C[a]['window']; Lq, Rq = A.win(Q, n); X = G.ew_vectors(Lq, Rq, G.MU ** 10 if a == 'C_mu10' else 0.5, W.NS).toarray(); keep = X.std(0) > 0
    geo[a] = fibre(X[:, keep], y)
OUT['geometry'] = geo; save(); log('geometry done')

# ------------------------------------------------------------------ 5.4 words absent from the estate
Aab = RN.Arms(W, ref, QA, kinds=('gram',)); ab = {}
for a, e in [('A', 'E0'), ('B', 'E0'), ('C_mu10', 'E0'), ('C_half', 'E0'), ('D', 'E0')] + [(a, e) for e in ENCS for a in ('I', 'Gs', 'Gp', 'S')]:
    ab['%s|%s' % (a, e)] = summary(score(Aab, a, e, kinds=('gram',)), QA)
OUT['absent_words'] = dict(targets=len(QA['fam']), arms=ab); save(); log('absent done')

# ------------------------------------------------------------------ 3.3 (ii) derivational masking and 3.4 secondary dictionaries
def extended(symbols_needed):
    ext = list(W.symbols) + sorted(set(symbols_needed) - set(W.symbols), key=str)
    over = max(0, len(ext) - 1024); ext = ext[:1024]; return {z: i for i, z in enumerate(ext)}, len(ext), over
def condition(name, ref_c, q_c, ns):
    Ac = RN.Arms(W, ref_c, q_c, ns=ns, kinds=('gram',)); enc = 'E0' if ns == W.NS else 'X0'; out = {}
    for a in ('A', 'B', 'C_mu10', 'C_half', 'D', 'I', 'Gs', 'Gp', 'S'):
        out[a] = summary(score(Ac, a, enc, kinds=('gram',)), q_c)
    log('condition', name, {a: round(v['gram_log_loss_bits'], 4) for a, v in out.items()}, round(time.time() - T0)); return out
sec = {}
tp, tm = W.train_paras, W.train_tags_masked; r_seqs = [W.seq_ids(ts, W.dictionary) for ts in tp]
sec['derivational_masking'] = condition('deriv', W.targets(tp, tm, 'reference', r_seqs, deriv=True, positions=ref['pos']), RN.sub(W.targets(c_paras, c_tags, 'query', c_seqs, deriv=True), held_m), W.NS)
tt = {form: (sem, syn) for form, sem, syn in W.E.asc.execute('SELECT l.form, s.sem, s.syn FROM type_tag t JOIN lexeme l ON l.id = t.lexeme JOIN symbol s ON s.id = t.symbol')}
sid, ns, over = extended(set(tt.values()))
sec['type_tag_table'] = dict(condition('type_tag', W.targets(tp, tm, 'reference', [W.seq_ids(ts, tt, sid) for ts in tp], positions=ref['pos']),
                                       RN.sub(W.targets(c_paras, c_tags, 'query', [W.seq_ids(ts, tt, sid) for ts in c_paras]), held_m), ns), symbols_beyond_10_bits=over)
def occ_targets(paras, T):
    """Secondary dictionary 3.4: occurrence symbols of the neighbours, retagged with the target replaced by the placeholder
    (local retagging of the 12 tokens each side); held-out-family masking (i) as everywhere."""
    need, rows = set(), []
    for pi, i in T['pos']:
        ts = paras[pi]; a, b = max(0, i - 12), min(len(ts), i + 13); seg = list(ts[a:b]); seg[i - a] = K.PLACEHOLDER; tg = clf.tag(seg); z = {}
        for j in range(max(0, i - 8), min(len(ts), i + 9)):
            if j == i: continue
            w = ts[j]; z[j] = ('punct', w) if w in K.C.P else K.C.PH[w] if w in K.C.PH else W.sym(clf.fold(w), tg[j - a])
        rows.append((pi, i, z)); need |= set(z.values())
    return rows, need
ro, need_r = occ_targets(tp, ref)
qo, need_q = occ_targets(c_paras, Q); sid2, ns2, over2 = extended(need_r | need_q)
def occ_arrays(rows, paras, T):
    Tn = dict(T); L, Rr = [], []
    for (pi, i, z), f in zip(rows, T['fam']):
        ts = paras[pi]; n = len(ts)
        def s(j):
            if j < 0 or j >= n: return W.BND
            w = ts[j]
            if K.is_word(w) and K.family(clf.fold(w)) == f: return W.UNK
            return sid2.get(z[j], W.UNK)
        L.append([s(j) for j in range(i - 8, i)]); Rr.append([s(j) for j in range(i + 8, i, -1)])
    Tn['L'], Tn['R'] = np.array(L, np.int64), np.array(Rr, np.int64); return Tn
sec['occurrence_symbols_target_masked'] = dict(condition('occurrence', occ_arrays(ro, tp, ref), occ_arrays(qo, c_paras, Q), ns2), symbols_beyond_10_bits=over2)
OUT['secondary_dictionaries'] = sec; save()

# ------------------------------------------------------------------ 6.2 nonce set scored
ntags = c_tags; nseqs = [W.seq_ids(ts, W.dictionary) for ts in n_paras]
NT = W.targets(n_paras, ntags, 'query', nseqs, positions=npos); NT['fam'] = [K.family(clf.fold(c_paras[pi][i])) for pi, i in NT['pos']]
An = RN.Arms(W, ref, NT, kinds=('gram', 'sem')); RNc = {}
for a, e in [('A', 'E0'), ('B', 'E0'), ('C_mu10', 'E0'), ('C_half', 'E0'), ('D', 'E0')] + [(a, e) for e in ENCS for a in ('I', 'Gs', 'Gp', 'S')]:
    RNc[(a, e)] = score(An, a, e, kinds=('gram', 'sem'))
yN = NT['labels']['gram']; nfam = sorted(set(NT['fam'])); nfi = np.array([nfam.index(f) for f in NT['fam']]); nnf = np.bincount(nfi).astype(float)
ndraw = np.random.default_rng(0).multinomial(len(nfam), np.full(len(nfam), 1 / len(nfam)), size=10000).astype(float); nden = ndraw @ nnf
nb = lambda ll: (ndraw @ np.bincount(nfi, weights=ll, minlength=len(nfam))) / nden
nres = {}
for e in ENCS:
    comp = {a: G.logloss(RNc[(a, e if a in ('Gs', 'Gp', 'S') else 'E0')]['P']['gram'], yN) for a in COMPARATORS}
    lI = G.logloss(RNc[('I', e)]['P']['gram'], yN); pt = {a: float(v.mean()) for a, v in comp.items()}; Rn_ = min(pt, key=pt.get)
    d = np.stack([nb(v) for v in comp.values()]).min(0) - nb(lI); lo, hi = np.percentile(d, [2.5, 97.5])
    nres[e] = dict(I_log_loss_bits=float(lI.mean()), comparator_log_loss_bits=pt, R=Rn_, delta_bits=pt[Rn_] - float(lI.mean()), ci95=[float(lo), float(hi)])
OUT['nonce_set'].update(scored=nres, arms={'%s|%s' % k: summary(v, NT) for k, v in RNc.items()}); save(); log('nonce set scored')

# ------------------------------------------------------------------ 6.1 Jabberwocky (qualitative; excluded from fitting and calibration)
sys.path.insert(0, os.path.join(K.ROOT, 'estate')); import estate_io as IO, derive as DV
ck = os.path.join(WORK, 'checkpoint-jabberwocky'); IO.restore(CHECKPOINT, ck)
P1 = K.store.Estate(ck); poem = [P1.literal(pid) for (pid,) in P1.lit.execute("SELECT id FROM passage WHERE role='personal'")][0]
pp = K.paragraphs(clf, DV.derive_personal(poem)); ptags = [clf.tag(ts) for ts in pp]
invented = sorted({clf.fold(w) for ts in pp for w in ts if K.is_word(w) and clf.fold(w) not in lex})
inv_pos = [(pi, i) for pi, (ts, tg) in enumerate(zip(pp, ptags)) for i, (w, t) in enumerate(zip(ts, tg)) if K.is_word(w) and clf.fold(w) in invented and t in RN.GI]
suffix_class = {}
for L_ in (4, 3, 2, 1):                                           # secondary condition: suffix-derived classes from the reference dictionary
    cnt = collections.defaultdict(collections.Counter)
    for w, z in W.dictionary.items():
        if len(w) > L_ and z[1] in RN.GI: cnt[w[-L_:]][z] += 1
    for s, c in cnt.items():
        if sum(c.values()) >= 5: suffix_class.setdefault(L_, {})[s] = c.most_common(1)[0][0]
def suffix_seq(ts):
    out = []
    for w in ts:
        z = K.symbol_of(clf, w, W.dictionary)
        if z is None and K.is_word(w):
            f = clf.fold(w); z = next((suffix_class[L_][f[-L_:]] for L_ in (4, 3, 2, 1) if len(f) > L_ and f[-L_:] in suffix_class.get(L_, {})), None)
        out.append(W.SID.get(z, W.UNK) if z is not None else W.UNK)
    return out
def variant_paras(keep, seed):
    r = random.Random(seed); return [[nonce(w, r, keep) if (K.is_word(w) and clf.fold(w) in invented) else w for w in ts] for ts in pp]
oracle = [[W.SID.get(W.sym(clf.fold(w), t), W.UNK) if (K.is_word(w) and clf.fold(w) in invented) else s for w, t, s in zip(ts, tg, W.seq_ids(ts, W.dictionary))] for ts, tg in zip(pp, ptags)]
kept, stripped = variant_paras(True, 11), variant_paras(False, 11)
variants = {'a_original': (pp, [W.seq_ids(ts, W.dictionary) for ts in pp], False), 'a_oracle': (pp, oracle, False),
            'b_suffix_kept': (kept, [W.seq_ids(ts, W.dictionary) for ts in kept], False), 'b_suffix_stripped': (stripped, [W.seq_ids(ts, W.dictionary) for ts in stripped], False),
            'b_kept_suffix_classes': (kept, [suffix_seq(ts) for ts in kept], False), 'b_stripped_suffix_classes': (stripped, [suffix_seq(ts) for ts in stripped], False),
            'c_shuffled': (pp, [W.seq_ids(ts, W.dictionary) for ts in pp], True)}
jab = dict(invented_words=invented, scored_occurrences=len(inv_pos), variants={}); P0s = None
for vname, (vp, vs, shuf) in variants.items():
    JT = W.targets(vp, ptags, 'query', vs, positions=inv_pos); Aj = RN.Arms(W, ref, JT, kinds=('gram', 'sem')); P0s = Aj.P0['sem']; vres = {}
    for a in ('A', 'B', 'C_mu10', 'C_half', 'D', 'I', 'Gs', 'Gp', 'S'):
        if shuf:                                                 # the poem's windows only; the reference is untouched
            Jsh = dict(JT); n = C[a].get('window', 8) if a != 'A' else 8
            Jsh['L'], Jsh['R'] = JT['L'].copy(), JT['R'].copy()
            if a != 'A': Jsh['L'][:, 8 - n:], Jsh['R'][:, 8 - n:] = G.shuffle_rows(JT['L'][:, 8 - n:], 101), G.shuffle_rows(JT['R'][:, 8 - n:], 102)
            r_ = score(RN.Arms(W, ref, Jsh, kinds=('gram', 'sem')), a, 'E0', kinds=('gram', 'sem'))
        else: r_ = score(Aj, a, 'E0', kinds=('gram', 'sem'))
        Pg, Ps = r_['P']['gram'], r_['P']['sem']; yy = JT['labels']['gram']
        kl = float(np.mean((Ps * np.log2(Ps / P0s)).sum(1)))
        words = {}
        for (pi, i), pg, ps in zip(JT['pos'], Pg, Ps):
            w = clf.fold(pp[pi][i]); d = words.setdefault(w, dict(n=0, g=np.zeros(16), s=np.zeros(len(P0s)), tag=collections.Counter())); d['n'] += 1; d['g'] += pg; d['s'] += ps; d['tag'][ptags[pi][i]] += 1
        vres[a] = dict(gram_log_loss_bits=float(G.logloss(Pg, yy).mean()), sem_KL_from_prior_bits=kl,
                       signatures_sha256=hashlib.sha256(np.round(Pg, 12).tobytes()).hexdigest(),
                       per_word={w: dict(occurrences=d['n'], poem_tag=d['tag'].most_common(1)[0][0],
                                         grammatical_top3=[[RN.OPEN[j], round(float(d['g'][j] / d['n']), 3)] for j in np.argsort(-d['g'])[:3]],
                                         semantic_top3=[[W.SEMS[j], round(float(d['s'][j] / d['n']), 3)] for j in np.argsort(-d['s'])[:3]]) for w, d in sorted(words.items())})
    jab['variants'][vname] = vres; log('jabberwocky', vname, {a: round(v['gram_log_loss_bits'], 3) for a, v in vres.items()})
jab['invariance_kept_equals_stripped'] = all(jab['variants']['b_suffix_kept'][a]['signatures_sha256'] == jab['variants']['b_suffix_stripped'][a]['signatures_sha256'] for a in jab['variants']['a_original'])
jab['suffix_condition_differs'] = any(jab['variants']['b_kept_suffix_classes'][a]['signatures_sha256'] != jab['variants']['b_stripped_suffix_classes'][a]['signatures_sha256'] for a in ('I', 'B', 'S'))
jab['prior_log_loss_bits'] = jab['variants']['a_original']['A']['gram_log_loss_bits']
OUT['jabberwocky'] = jab
OUT['seconds'] = round(time.time() - T0); save(); log('DONE', OUT['seconds'], 's')
