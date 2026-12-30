"""Both generation seals and the operational designation, against the values recorded at freeze. Exit 2 on any change."""
import json, hashlib, glob, os, sys
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
out = {}
for g in ('education-gen1', 'education-gen2'):
    root = f'/home/claude/estates/{g}'; f = json.load(open(root + '/FROZEN.json'))['files']
    bad = [k for k, h in f.items() if sha(os.path.join(root, k)) != h]
    extra = [os.path.relpath(p, root) for p in glob.glob(root + '/**', recursive=True) if os.path.isfile(p) and not p.endswith(('FROZEN.json', '-wal', '-shm')) and os.path.relpath(p, root) not in f]
    out[g] = dict(files=len(f), mismatch=bad, unsealed=extra, seal_sha256=sha(root + '/FROZEN.json'))
out['designation_sha256'] = sha('/home/claude/estates/OPERATIONAL.json')
ref = json.load(open(sys.argv[1])) if len(sys.argv) > 1 and os.path.exists(sys.argv[1]) else None
ok = all(not out[g]['mismatch'] and not out[g]['unsealed'] for g in ('education-gen1', 'education-gen2')) and (ref is None or ref == out)
print(json.dumps(dict(ok=ok, **out))); sys.exit(0 if ok else 2)
