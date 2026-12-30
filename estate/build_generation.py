"""Build a successor education generation (Arm A migration, stage 1). Read-only on the parent.

The conserved stores (literal.sqlite, associative.sqlite) are copied byte for byte from the parent and verified
against the parent's FROZEN.json. The sealed generator and comparison instrument are copied into neural/ with their
configuration, the maps they were trained with, and a probe scored on the parent's fixed probe tokens.
GENERATION.json names the generation, its parent and its designated operational generator. FROZEN.json seals every
file of the new generation. Nothing is written to the parent, and an existing target is never overwritten.

Usage: python3 build_generation.py PARENT TARGET GENERATION_NAME GENERATOR_STEM GENERATOR_SHA256 INSTRUMENT_STEM
"""
import sys, os, json, shutil, time, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generation as GEN, estate_io as X
PARENT, TARGET, NAME, GSTEM, GSHA, ISTEM = sys.argv[1:7]
if os.path.exists(TARGET): raise SystemExit('target exists; nothing is overwritten')
pf = json.load(open(os.path.join(PARENT, 'FROZEN.json')))
for f, h in pf['files'].items():                                     # the parent must match its own seal before anything is copied
    if GEN.sha256(os.path.join(PARENT, f)) != h: raise SystemExit(f'parent does not match its seal: {f}')
os.makedirs(os.path.join(TARGET, 'neural'))
for f in ('literal.sqlite', 'associative.sqlite'):
    shutil.copyfile(os.path.join(PARENT, f), os.path.join(TARGET, f))
    if GEN.sha256(os.path.join(TARGET, f)) != pf['files'][f]: raise SystemExit(f'copy differs from parent: {f}')
maps_src = os.path.join(PARENT, 'neural', os.path.basename(ISTEM) + '.maps.json')
def place(stem, sha=None):
    name = os.path.basename(stem); dst = os.path.join(TARGET, 'neural', name)
    shutil.copyfile(stem + '.safetensors', dst + '.safetensors'); shutil.copyfile(stem + '.json', dst + '.json')
    if sha and GEN.sha256(dst + '.safetensors') != sha: raise SystemExit(f'checkpoint differs from its seal: {name}')
    shutil.copyfile(maps_src, dst + '.maps.json')                       # both models were trained on the same stream and maps
    return dst
ins = place(ISTEM, pf['files'].get('neural/' + os.path.basename(ISTEM) + '.safetensors'))
gen = place(GSTEM, GSHA)
shutil.copyfile(os.path.join(PARENT, 'neural', os.path.basename(ISTEM) + '.probe.json'), ins + '.probe.json')
from seqmodel import FrozenModel                                      # probe: the parent's fixed probe tokens, scored by the generator
ref = json.load(open(ins + '.probe.json')); sc = FrozenModel(gen).score(ref['flat'], [tuple(z) for z in ref['st']])
json.dump(dict(text=ref['text'], flat=ref['flat'], st=ref['st'], per_token=sc['per_token'], symbol_bits=sc['symbol_bits'], probe_tokens_from=os.path.basename(ins) + '.probe.json'),
          open(gen + '.probe.json', 'w'), ensure_ascii=False)
rec = dict(generation=NAME, parent=dict(generation=os.path.basename(os.path.abspath(PARENT)), internal_generation=pf.get('generation'), frozen_at=pf.get('frozen_at'),
                                        seal_sha256=GEN.sha256(os.path.join(PARENT, 'FROZEN.json'))),
           created=time.strftime('%Y-%m-%dT%H:%M:%S%z'),
           conserved_stores={f: dict(sha256=pf['files'][f], identical_to_parent=True) for f in ('literal.sqlite', 'associative.sqlite')},
           operational_generator=dict(path='neural/' + os.path.basename(GSTEM), sha256=GSHA, architecture='sym'),
           comparison_instruments=[dict(path='neural/' + os.path.basename(ISTEM), sha256=pf['files']['neural/' + os.path.basename(ISTEM) + '.safetensors'], architecture='spr')],
           note=('The stores are the parent\'s, byte for byte; their internal metadata (generation education-v1, inherited_model) records the '
                 'parent\'s history and is not rewritten. This record designates the operational generator. Activation of the full reciprocal '
                 'system (resolver, acquisition, lift) is not part of this generation.'))
json.dump(rec, open(os.path.join(TARGET, 'GENERATION.json'), 'w'), indent=1)
v = X.verify(TARGET)
if not v['ok']: raise SystemExit('verification failed: ' + json.dumps(v)[:500])
files = {os.path.relpath(f, TARGET): GEN.sha256(f) for f in sorted(glob.glob(TARGET + '/**', recursive=True)) if os.path.isfile(f) and not f.endswith(('-wal', '-shm', 'FROZEN.json'))}
json.dump(dict(generation=NAME, frozen_at=rec['created'], files=files, verification=dict(certificates=v['units'], passages=v['passages'], postings_equal_recount=v['postings_equal'])),
          open(os.path.join(TARGET, 'FROZEN.json'), 'w'), indent=1)
for f in glob.glob(TARGET + '/**', recursive=True):
    if os.path.isfile(f): os.chmod(f, 0o444)
print(json.dumps(dict(generation=NAME, files=len(files), verification=v.get('units'), probe_symbol_bits=round(sc['symbol_bits'], 4))))
