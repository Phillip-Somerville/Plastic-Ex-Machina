"""Education generations and the operational generator (Arm A migration, stages 1-4).

A generation's identity and its designated operational generator are read from GENERATION.json, which sits beside
the conserved stores and outside them, so the stores of a successor generation can stay byte-identical to their
parent. Its sqlite metadata (written when the parent was frozen) is history and is never rewritten.

A generation without GENERATION.json (education-gen1) is read in legacy form: its identity and inherited model come
from its frozen sqlite metadata, unchanged.

Rollback is the choice of education generation. It changes the computational faculty only: no personal experience is
discarded and no historical score is rewritten.
"""
import os, json, hashlib

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def resolve(education_root):
    """{generation, parent, operational_generator (stem), generator_sha256, comparison_instruments, record}"""
    root = os.path.abspath(education_root); g = os.path.join(root, 'GENERATION.json')
    if os.path.exists(g):
        rec = json.load(open(g)); op = rec['operational_generator']
        return dict(generation=rec['generation'], parent=rec.get('parent'), directory=root,
                    operational_generator=os.path.join(root, op['path']), generator_sha256=op['sha256'],
                    comparison_instruments=rec.get('comparison_instruments', []), record='GENERATION.json')
    import sqlite3                                                   # legacy: the frozen metadata of the stores, read-only
    c = sqlite3.connect(f'file:{root}/literal.sqlite?mode=ro', uri=True); r = c.execute("SELECT value FROM meta WHERE key='estate'").fetchone(); c.close()
    est = json.loads(r[0]) if r else {}
    stem = est.get('inherited_model'); frozen = os.path.join(root, 'FROZEN.json'); files = json.load(open(frozen))['files'] if os.path.exists(frozen) else {}
    return dict(generation=os.path.basename(root), internal_generation=est.get('generation'), parent=None, directory=root,
                operational_generator=os.path.join(root, stem) if stem else None,
                generator_sha256=files.get(stem + '.safetensors') if stem else None, comparison_instruments=[], record='legacy sqlite metadata')

def load_operational(education_root, verify=True):
    """The generation's designated generator, its checkpoint verified against the recorded SHA-256."""
    from seqmodel import FrozenModel
    g = resolve(education_root)
    if not g['operational_generator']: return None, g
    m = FrozenModel(g['operational_generator'])
    if verify and g['generator_sha256'] and m.sha256 != g['generator_sha256']:
        raise RuntimeError(f"operational generator checksum mismatch: {m.sha256} != {g['generator_sha256']}")
    m.generation = g['generation']; return m, g

# ---------------------------------------------------------------- operational designation (append-only)
import paths as PATHS
DESIGNATION = PATHS.designation()      # PEM_DESIGNATION, else OPERATIONAL.json in the estates directory (paths.py)
def _record(path):
    path = path or PATHS.designation()
    if not path: PATHS._need('designation record')
    return path
def designated(path=None):
    """The education generation the operational machine runs on: the last entry of the append-only designation
    record. Its generator checksum must equal the generation's own record."""
    path = _record(path); rec = json.load(open(path)); cur = rec['designations'][-1]; root = os.path.join(os.path.dirname(os.path.abspath(path)), cur['education'])
    g = resolve(root)
    if cur.get('generator_sha256') and cur['generator_sha256'] != g['generator_sha256']: raise RuntimeError('designation and generation disagree on the generator')
    return root, cur
def designate(education, reason, path=None, reciprocal=None, anticipation=None):
    """Append a designation; earlier entries are never edited. Rollback is a new designation of an earlier generation.
    reciprocal: 'on' or 'off' for stage 5 anticipation (default: carried from the previous entry; absent means off).
    An absolute education path is kept as given (scratch drills); a name is resolved beside the record.
    anticipation: 'substrate' selects the adopted anticipation path; absent means Version 0.1. Not carried forward."""
    import time
    path = _record(path)
    rec = json.load(open(path)) if os.path.exists(path) else dict(note='Append-only record of the education generation the operational machine runs on. The last entry is current.', designations=[])
    root = os.path.join(os.path.dirname(os.path.abspath(path)), education); g = resolve(root)
    m_sha = sha256(g['operational_generator'] + '.safetensors')
    if g['generator_sha256'] and m_sha != g['generator_sha256']: raise RuntimeError('generator checkpoint does not match its record')
    rec['designations'].append(dict(at=time.strftime('%Y-%m-%dT%H:%M:%S%z'), education=education, generation=g['generation'], generation_record=g['record'],
                                    generator=os.path.basename(g['operational_generator']), generator_sha256=m_sha, reason=reason,
                                    reciprocal=reciprocal if reciprocal is not None else (rec['designations'][-1].get('reciprocal', 'off') if rec['designations'] else 'off'),
                                    **({'anticipation': anticipation} if anticipation else {})))
    tmp = path + '.tmp'; json.dump(rec, open(tmp, 'w'), indent=1); os.replace(tmp, path); return rec['designations'][-1]
