"""The Jabberwocky Test: engineering gates E1 to E7 (pre-registration section 7), on dev material only.

    python3 gates.py WORK OUT_JSON

The confirmatory set is not opened: E6 reads its bytes for the checksum only. E5 (conservation) is run by the
wrapper before and after. Scores computed here (E4, E7) use a provisional estimator on dev, as engineering checks
only; they are not evidence and fix no registered choice.
"""
import os, sys, json, time, random, collections, math, subprocess, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.spatial import cKDTree
import common as K
WORK, OUTJ = sys.argv[1:3]; os.makedirs(WORK, exist_ok=False)
T0 = time.time(); R = collections.OrderedDict()
def done(k, ok, **kw):
    R[k] = dict(ok=bool(ok), **kw); print(('PASS ' if ok else 'FAIL ') + k, json.dumps(kw, default=str)[:400], flush=True)
rng = random.Random(2027)

# ------------------------------------------------------------------ construction (3.1 to 3.6)
E, clf = K.classifier()
recs, missing = K.corpus_records(E)
train = [r for r in recs if r['role'] == 'education-train']
dev = [r for r in recs if r['role'] == 'education-validation'] + K.phase1_records()
train_paras = [p for r in train for p in K.paragraphs(clf, r['derived'])]
fam_freq = collections.Counter(); fam_tag = collections.defaultdict(collections.Counter)
for ts in train_paras:
    for w, t in zip(ts, clf.tag(ts)):
        if K.is_word(w): f = K.family(clf.fold(w)); fam_freq[f] += 1; fam_tag[f][t] += 1
fam_major = {f: c.most_common(1)[0][0] for f, c in fam_tag.items()}
held = K.split_families(fam_freq, fam_major)
dictionary, tagged = K.build_dictionary(clf, train_paras, held)
codes = K.Codes(E, set(dictionary.values()) | {('punct', p) for p in K.C.P} | set(K.C.PH.values()))
masked_tokens = sum(1 for ts, m, tg in tagged for a, b in zip(ts, m) if a != b); train_tokens = sum(len(ts) for ts in train_paras)
construction = dict(corpus_records_joined=len(recs), corpus_records_unmatched=missing, train_passages=len(train), dev_passages=len(dev),
                    train_tokens=train_tokens, families=len(fam_freq), eligible_open_class_families=sum(1 for f in fam_freq if fam_major[f] in K.OPEN),
                    held_out_families=len(held), training_tokens_masked_before_tagging=masked_tokens, dictionary_entries=len(dictionary),
                    code_set=len(codes.symbols), placeholder=K.PLACEHOLDER)
print('construction', json.dumps(construction), flush=True)

def targets_from(paras_tags, kind):
    """Targets (3.1-3.3): open-class occurrences. kind 'reference': visible families; 'dev': held-out or absent families."""
    out = []
    for ts, tg in paras_tags:
        seq = [K.symbol_of(clf, w, dictionary) for w in ts]
        fams = [K.family(clf.fold(w)) if K.is_word(w) else None for w in ts]
        for i, (w, t) in enumerate(zip(ts, tg)):
            if not K.is_word(w) or t not in K.OPEN: continue
            f = fams[i]
            if kind == 'reference' and f in held: continue
            if kind == 'dev' and f not in held and f in fam_freq: continue
            out.append(dict(seq=seq, fams=fams, toks=ts, i=i, fam=f, label=t, absent=f not in fam_freq))
    return out
def masked_chain(tg, n, side):
    """Chain with masking 3.3 (i): members of the target's family in the window become UNKNOWN."""
    s = list(tg['seq']); i = tg['i']
    for j, f in enumerate(tg['fams']):
        if j != i and f == tg['fam']: s[j] = None
    return K.chain(s, i, n, side)

ref = targets_from([(ts, tg) for ts, m, tg in tagged], 'reference')
dev_pt = [(ts, clf.tag(ts)) for r in dev for ts in K.paragraphs(clf, r['derived'])]
devt = targets_from(dev_pt, 'dev')
print('targets: reference', len(ref), 'dev', len(devt), '(absent from estate:', sum(t['absent'] for t in devt), ')', flush=True)
construction.update(reference_targets=len(ref), dev_targets=len(devt), dev_targets_absent=sum(t['absent'] for t in devt))

# ------------------------------------------------------------------ E1 leakage
family_visible = leak_ii = same_class = total_nb = 0
for tg in devt + rng.sample(ref, min(50000, len(ref))):
    i = tg['i']
    for side in 'LR':
        s8 = masked_chain(tg, 8, side)
        idx = list(range(i - 8, i)) if side == 'L' else list(range(i + 8, i, -1))    # aligned with chain positions
        for pos, j in zip(range(8), idx):
            if not (0 <= j < len(tg['toks'])): continue
            total_nb += 1; w = tg['toks'][j]
            if not K.is_word(w): continue
            f = tg['fams'][j]; z = s8[pos]
            if f == tg['fam'] and z is not None: family_visible += 1                   # (i): must be 0
            elif f != tg['fam'] and K.stem(clf.fold(w)) == K.stem(clf.fold(tg['toks'][i])): leak_ii += 1   # (ii)
            if z is not None and z[1] == tg['label']: same_class += 1                  # (iii)
dict_held = sum(1 for w in dictionary if K.family(w) in held)
done('E1 leakage', family_visible == 0 and dict_held == 0,
     target_family_symbols_visible_in_chains=family_visible, dictionary_entries_from_held_out_families=dict_held,
     derivational_relatives_in_windows=leak_ii, same_class_neighbours=same_class, neighbours_examined=total_nb,
     occurrence_symbols_read=0, note='(ii) and (iii) are reported, as registered; (iii) is legitimate evidence')

# ------------------------------------------------------------------ E2 iterator conformance
vp = os.path.join(K.ROOT, 'estate', 'canonical', 'verify.py')
out = subprocess.run([sys.executable, vp], capture_output=True, text=True).stdout.strip().splitlines()
inv_ok, steps = True, 0
for tg in rng.sample(devt, min(2000, len(devt))):
    for side in 'LR':
        h = K.V.SEED
        for b in K.bits_of_codes([codes.code('E0', z) for z in masked_chain(tg, 8, side)]):
            h = K.V.fwd(h, 1096 if b else 1094); steps += 1
            if not (K.V.A <= h <= K.V.B): inv_ok = False
fwd_is_frozen = K.digest.__code__.co_names.count('fwd') >= 1 and K.V.fwd.__module__ == 'verify_frozen'
done('E2 iterator conformance', out[-1:] == ['ALL CHECKS PASSED'] and inv_ok and fwd_is_frozen,
     verify_py_sha256=hashlib.sha256(open(vp, 'rb').read()).hexdigest(), verify_py_last_line=out[-1] if out else None,
     published_vectors='forward-map, inverse-candidate, six certificate vectors and exhaustive L<=10 round trip',
     open_loop_steps_checked=steps, all_states_in_invariant_interval=inv_ok, digestion_uses_frozen_fwd=fwd_is_frozen)

# ------------------------------------------------------------------ E3 horizon
# (a) exact recoverability by the canonical inverse, on real chains and on random histories
hist = [[rng.randint(0, 1) for _ in range(80)] for _ in range(20000)]
real = [K.bits_of_codes([codes.code(e, z) for z in masked_chain(tg, 8, s)]) for tg in rng.sample(devt, min(5000, len(devt))) for s in 'LR' for e in ('E0', 'E1')]
first_bad = collections.Counter(); Lmax = 40
for bits in hist + real:
    h = K.V.SEED
    for b in bits: h = K.V.fwd(h, 1096 if b else 1094)
    got = K.recover(h, Lmax); true = bits[::-1][:Lmax]
    bad = next((j for j in range(Lmax) if got[j] != true[j]), Lmax); first_bad[bad] += 1
L_exact = min(first_bad)                      # every tested history recovers exactly its last L_exact bits
rec_curve = {L: round(sum(n for b, n in first_bad.items() if b >= L) / sum(first_bad.values()), 6) for L in (20, 24, 26, 28, 30, 32, 36, 40)}
# (c) contraction along reference trajectories
logs = []
for tg in rng.sample(ref, 3000):
    h = K.V.SEED
    for b in K.bits_of_codes([codes.code('E0', z) for z in masked_chain(tg, 8, 'L')]):
        c = (1096 if b else 1094) / 1000; hr = h / 1e14; logs.append(math.log(abs(4 * hr * (hr * hr - c)))); h = K.V.fwd(h, 1096 if b else 1094)
mu = math.exp(sum(logs) / len(logs))
# (b) discriminative persistence relative to ordinary between-signature variation
refs = rng.sample(ref, min(100000, len(ref)))
def pair(tg, n=8, enc='E0'): return (K.digest([codes.code(enc, z) for z in masked_chain(tg, n, 'L')]), K.digest([codes.code(enc, z) for z in masked_chain(tg, n, 'R')]))
P_ref = np.array([[K.scale(a), K.scale(b)] for a, b in (pair(t) for t in refs)])
tree = cKDTree(P_ref)
probe = rng.sample(devt, min(5000, len(devt))); change = collections.Counter(); ratios = collections.defaultdict(list); disp = collections.defaultdict(list)
r64 = tree.query(np.array([[K.scale(a), K.scale(b)] for a, b in (pair(t) for t in probe)]), k=64)[0][:, -1]
for t, rad in zip(probe, r64):
    c0 = [codes.code('E0', z) for z in masked_chain(t, 8, 'L')]; h0 = K.digest(c0)
    for d in range(1, 9):
        c1 = list(c0); pos = 8 - d; alt = rng.randrange(len(codes.symbols))
        while alt == c1[pos]: alt = rng.randrange(len(codes.symbols))
        c1[pos] = alt; h1 = K.digest(c1)
        change[d] += h1 != h0; dd = abs(K.scale(h1) - K.scale(h0)); disp[d].append(dd); ratios[d].append(dd / rad if rad > 0 else float('inf'))
n = len(probe)
persist = {d: dict(p_changed=round(change[d] / n, 6), median_displacement=float(np.median(disp[d])), median_ratio_to_r64=float(np.median(ratios[d])),
                   share_ratio_ge_1=round(float(np.mean(np.array(ratios[d]) >= 1)), 4)) for d in range(1, 9)}
H_persist = max([d for d in range(1, 9) if persist[d]['median_ratio_to_r64'] >= 1], default=0)
done('E3 horizon', L_exact > 0 and 0 < mu < 1,
     L_exact_bits=L_exact, L_exact_symbols=round(L_exact / K.BITS, 2),
     recovery_criterion='largest L such that the canonical decoder (branch by the threshold T, inverse k_of) recovers the last L control bits exactly in every tested history: %d random 80-bit histories and %d real dev chains' % (len(hist), len(real)),
     recovery_share_by_L=rec_curve, mu_per_bit=round(mu, 6), mu_per_symbol=mu ** K.BITS, median_r64=float(np.median(r64)),
     persistence_by_distance=persist, discriminative_persistence_horizon_symbols=H_persist, reference_signatures=len(refs), probes=n)

# ------------------------------------------------------------------ E4 determinism (and a provisional dev score)
P0c = collections.Counter(t['label'] for t in ref); N0 = sum(P0c.values())
P0 = {c: (P0c[c] + 1) / (N0 + 16) for c in K.OPEN}
def provisional(enc='E0', n=4, k=64, beta=8.0):
    K._DIG.clear(); rs = refs
    Pr = np.array([[K.scale(a), K.scale(b)] for a, b in (pair(t, n, enc) for t in rs)]); lab = [t['label'] for t in rs]
    Pd = np.array([[K.scale(a), K.scale(b)] for a, b in (pair(t, n, enc) for t in devt)])
    idx = cKDTree(Pr).query(Pd, k=k)[1]; ll = 0.0
    for t, row in zip(devt, idx):
        cnt = collections.Counter(lab[j] for j in row); p = (cnt[t['label']] + beta * P0[t['label']]) / (k + beta); ll -= math.log2(p)
    sig = hashlib.sha256(Pd.tobytes()).hexdigest()
    return sig, ll / len(devt)
a, b = provisional(), provisional()
prior_ll = -sum(math.log2(P0[t['label']]) for t in devt) / len(devt)
done('E4 determinism', a == b, signatures_sha256=a[0], run1_bits=a[1], run2_bits=b[1],
     provisional_dev_log_loss_bits=round(a[1], 4), unconditional_prior_dev_bits=round(prior_ll, 4),
     note='provisional estimator (k=64, beta=8, window 4, E0) on dev, for the determinism check only: not evidence, fixes no registered choice')

# ------------------------------------------------------------------ E6 sealed set checksum (bytes only; not parsed)
sealed = os.path.join(K.ROOT, 'benchmarks', 'stagecplus', 'fresh', 'fresh_phase2_sealed.jsonl')
hs = hashlib.sha256(open(sealed, 'rb').read()).hexdigest()
done('E6 sealed-set checksum', hs.startswith('2d6b46664321b5cb'), sha256=hs, note='bytes read for the checksum only; not parsed, not scored')

# ------------------------------------------------------------------ E7 nonce invariance
sys.path.insert(0, os.path.join(K.ROOT, 'estate')); import estate_io as IO, derive as DV
ck1 = os.path.join(WORK, 'checkpoint1'); IO.restore('/home/claude/estates/exports/personal-2026-12-30-jabberwocky.pex', ck1)
P1 = K.store.Estate(ck1); poem = [P1.literal(pid) for (pid,) in P1.lit.execute("SELECT id FROM passage WHERE role='personal'")][0]
lex = set(E._lex)
SUF = __import__('re').compile(r'(ing|ous|ish|ed|es|er|s|y)$')
def nonce(word, keep_suffix, r):
    suf = SUF.search(word.lower()).group(1) if keep_suffix and SUF.search(word.lower()) else ''
    n, tries = max(1, len(word) - len(suf)), 0
    while True:                                   # lengthened by one letter after 50 tries: always terminates
        w = ''.join(r.choice('bcdfghjklmnprstvwz' if i % 2 == 0 else 'aeiou') for i in range(n)) + suf
        if w not in lex and w not in dictionary: break
        tries += 1
        if tries % 50 == 0: n += 1
    return w.capitalize() if word[:1].isupper() else w
def variant(paras, invented, keep, seed):
    r = random.Random(seed); out = []
    for ts in paras: out.append([nonce(w, keep, r) if (K.is_word(w) and clf.fold(w) in invented) else w for w in ts])
    return out
def sigs(paras, invented):
    s = []
    for ts in paras:
        seq = [K.symbol_of(clf, w, dictionary) for w in ts]
        for i, w in enumerate(ts):
            if K.is_word(w) and seq[i] is None:
                for n in (1, 2, 4, 8):
                    for e in ('E0', 'E1', 'E2', 'E3'):
                        s.append((i, n, e, K.digest([codes.code(e, z) for z in K.chain(seq, i, n, 'L')]), K.digest([codes.code(e, z) for z in K.chain(seq, i, n, 'R')])))
    return s
pp = K.paragraphs(clf, DV.derive_personal(poem))
invented = {clf.fold(w) for ts in pp for w in ts if K.is_word(w) and clf.fold(w) not in lex}
kept, stripped = variant(pp, invented, True, 11), variant(pp, invented, False, 11)
poem_same = sigs(kept, invented) == sigs(stripped, invented)
dev_pp = [ts for ts, tg in rng.sample(dev_pt, 300)]
dev_inv = {clf.fold(w) for ts, tg in dev_pt for w, t in zip(ts, tg) if K.is_word(w) and t in K.OPEN}
dk, ds = variant(dev_pp, dev_inv, True, 12), variant(dev_pp, dev_inv, False, 12)
dev_same = sigs(dk, dev_inv) == sigs(ds, dev_inv)
done('E7 nonce invariance', poem_same and dev_same, jabberwocky_invented_words=sorted(invented), poem_signatures_identical=poem_same,
     dev_sample_paragraphs=len(dev_pp), dev_signatures_identical=dev_same,
     note='under the primary UNKNOWN encoding, suffix-kept and suffix-stripped nonces give identical chains and signatures in all windows and encodings')

R['construction'] = construction; R['all_pass'] = all(v['ok'] for k, v in R.items() if isinstance(v, dict) and 'ok' in v)
R['seconds'] = round(time.time() - T0)
json.dump(R, open(OUTJ, 'w'), indent=1, default=str); print('ALL GATES PASS' if R['all_pass'] else 'GATE FAILURE', '(%d s)' % R['seconds'], flush=True)
