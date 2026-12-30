"""Regenerate the batch-start digest of the inherited Stage A training for a seed (np.random.seed(seed); one
randint(0, N0 - T - 1, B) per step; nothing else draws from numpy in the script). No training."""
import sys, json, hashlib, numpy as np
D = np.load(sys.argv[1]); steps = int(sys.argv[3]); T, B = 64, 32; N0 = int((D['fold'] == 0).sum())
out = {}
for seed in map(int, sys.argv[2].split(',')):
    np.random.seed(seed); h = hashlib.sha256()
    for _ in range(steps): h.update(np.random.randint(0, N0 - T - 1, B).astype(np.int64).tobytes())
    out[seed] = h.hexdigest()
print(json.dumps(dict(steps=steps, N0=N0, digests=out)))
