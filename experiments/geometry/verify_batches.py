"""Addendum A5: independent check that every Part II arm with the same seed saw identical training batches.
Regenerates the window starts from the seed alone (no model is built, so initialisation cannot affect them) and
compares their digest with the digest each arm logged. Usage: python3 verify_batches.py MODELS_DIR [STEPS]"""
import glob, hashlib, json, os, sys
import numpy as np
D = np.load(os.environ.get('GEO_DATA', '/home/claude/stageA/seq/data.npz')); N0 = int((D['fold'] == 0).sum()); T, B = 64, 32
steps = int(sys.argv[2]) if len(sys.argv) > 2 else 3000; out = {}; ok = True
for seed in (0, 1):
    np.random.seed(seed); h = hashlib.sha256()
    for _ in range(steps): h.update(np.random.randint(0, N0 - T - 1, B).astype(np.int64).tobytes())
    ref = h.hexdigest(); logs = {}
    for f in sorted(glob.glob(os.path.join(sys.argv[1], f'arm*_s{seed}_n{steps}.json'))):
        logs[os.path.basename(f)] = json.load(open(f)).get('batch_sha256')
    out[seed] = dict(regenerated=ref, logged=logs, all_identical=bool(logs) and all(v == ref for v in logs.values())); ok &= out[seed]['all_identical']
print(json.dumps(out, indent=1)); sys.exit(0 if ok else 1)
