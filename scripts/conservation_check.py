"""Conservation check for experimental stages (read-only). Run before and after every stage; any discrepancy is a stop.

Checks
 1 every file of the frozen education estate against the checksums sealed in its FROZEN.json
 2 exact reconstruction of that estate: every unit certificate decodes, closes on the canonical seed and re-encodes
   identically; every passage literal rebuilds from its thread to its recorded checksum; postings equal a recount
 3 the canonical iterator reference (canonical/verify.py) against the checksum recorded in the estate manifest
 4 byte checksums of every trained model checkpoint that must stay frozen (the estate's own, and the Stage A runs)
 5 optional personal estates: exact reconstruction, and byte checksums of their literal and associative files

Usage: python3 conservation_check.py RECORD_JSON [--compare BASELINE_JSON] --edu EDU [--personal P ...] [--models DIR ...]
Exit status 0 when every check passes (and, with --compare, every recorded checksum is unchanged); 1 otherwise.
"""
import argparse, glob, hashlib, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'estate'))
import estate_io as X, iterator as I

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

ap = argparse.ArgumentParser(); ap.add_argument('record'); ap.add_argument('--compare'); ap.add_argument('--edu', required=True)
ap.add_argument('--personal', nargs='*', default=[]); ap.add_argument('--models', nargs='*', default=[])
a = ap.parse_args(); t0 = time.time(); rec = dict(at=time.strftime('%Y-%m-%dT%H:%M:%S%z'), checks={}, checksums={}); ok = True

frozen = json.load(open(os.path.join(a.edu, 'FROZEN.json')))
files = {f: sha(os.path.join(a.edu, f)) for f in frozen['files']}
bad = [f for f, h in files.items() if h != frozen['files'][f]]
rec['checks']['frozen_estate_files_match_seal'] = not bad; rec['checks']['frozen_estate_mismatches'] = bad; ok &= not bad
rec['checksums'].update({'edu/' + f: h for f, h in files.items()})

v = X.verify(a.edu, deep=True)
rec['checks']['frozen_estate_exact_reconstruction'] = dict(units=v['units'], unit_failures=len(v['unit_failures']), passages=v['passages'],
    passage_failures=len(v['passage_failures']), postings_equal_recount=v['postings_equal'], ok=v['ok'])
ok &= bool(v['ok']) and v['units'] == frozen['verification']['certificates'] and v['passages'] == frozen['verification']['passages']

man = json.load(open(os.path.join(HERE, '..', 'archives', 'education-estate-gen1', 'manifest.json')))
ref = man['estate']['iterator']['verify_sha256']
rec['checks']['iterator_reference_unchanged'] = I.VERIFY_FILE_SHA256 == ref; ok &= I.VERIFY_FILE_SHA256 == ref
rec['checksums']['iterator/verify.py'] = I.VERIFY_FILE_SHA256

for d in a.models:
    for p in sorted(glob.glob(os.path.join(d, '*.safetensors')) + glob.glob(os.path.join(d, '*.json'))):
        rec['checksums']['models/' + os.path.relpath(p, os.path.dirname(d.rstrip('/')))] = sha(p)

for p in a.personal:
    vp = X.verify(p, deep=True)
    rec['checks']['personal:' + os.path.basename(p.rstrip('/'))] = dict(units=vp['units'], passages=vp['passages'], ok=vp['ok'])
    ok &= bool(vp['ok'])
    for f in ('literal.sqlite', 'associative.sqlite'): rec['checksums'][f'personal/{os.path.basename(p.rstrip("/"))}/{f}'] = sha(os.path.join(p, f))

if a.compare:
    base = json.load(open(a.compare))['checksums']
    changed = sorted(k for k in base if rec['checksums'].get(k) != base[k]); missing = sorted(k for k in base if k not in rec['checksums'])
    rec['checks']['compare_baseline'] = a.compare; rec['checks']['changed_since_baseline'] = changed; rec['checks']['missing_since_baseline'] = missing
    ok &= not changed and not missing
rec['ok'] = bool(ok); rec['seconds'] = round(time.time() - t0, 1)
json.dump(rec, open(a.record, 'w'), indent=1)
print(json.dumps({k: rec[k] for k in ('ok', 'seconds')} | {'checks': rec['checks']}, indent=1))
sys.exit(0 if ok else 1)
