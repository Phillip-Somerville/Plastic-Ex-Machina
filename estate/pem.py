"""Plastic Ex Machina, Version 0.1 command line (stage B). The browser interface (stage C) calls the same functions.

  pem.py create-personal PERSONAL                     new personal estate on the education estate
  pem.py ingest PERSONAL FILE [--title T] [--protect] ingest a passage (no weight changes); prints the ingestion report
  pem.py lookup WORD | passages WORD | passage ID     interrogate the literal library and associations
  pem.py resolve "L1,L2|Z|R1,R2" [--mechanism M]      retrospective resolution; symbols as sem/syn
  pem.py repair "text with ___"                       retrospective repair of one masked word
  pem.py capacity                                     bytes by layer and table against budgets, ingestion record
  pem.py verify ESTATE                                exact checks: certificates, literals, counts
  pem.py export ESTATE OUT [--passphrase P]           versioned export (encrypted .pex with a passphrase)
  pem.py restore BUNDLE TARGET [--passphrase P]       exact restoration
  pem.py anticipate "context" [--cursor EVENT]       stage 5 anticipation (read-only; abstains unless activated)
Environment: PEM_EDUCATION (education estate), PEM_PERSONAL (personal estate), PEM_NLTK (NLTK data), PEM_MODEL (model stem, or 'operational' for the generation's designated generator).
"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def machine(personal=None):
    from ingest import Machine
    model = None
    if os.environ.get('PEM_EDUCATION') == 'operational':   # the append-only operational designation names the generation
        import generation; os.environ['PEM_EDUCATION'] = generation.designated()[0]; os.environ.setdefault('PEM_MODEL', 'operational')
    if os.environ.get('PEM_MODEL') == 'operational':   # the education generation's designated generator (checksum-verified)
        import generation; model, _ = generation.load_operational(os.environ['PEM_EDUCATION'])
    elif os.environ.get('PEM_MODEL'):
        from seqmodel import FrozenModel; model = FrozenModel(os.environ['PEM_MODEL'])
    m = Machine(os.environ['PEM_EDUCATION'], personal or os.environ['PEM_PERSONAL'], os.environ['PEM_NLTK'], model=model)
    if m.experimental: sys.exit('refused: this is a designated experimental estate (validation only), not an operational personal estate')
    return m
def sym(s): sem, syn = s.split('/'); return (sem, syn)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd'); ap.add_argument('args', nargs='*'); ap.add_argument('--title'); ap.add_argument('--protect', action='store_true')
    ap.add_argument('--mechanism', default='composed triples'); ap.add_argument('--mode', default='type'); ap.add_argument('--passphrase')
    ap.add_argument('--cursor', type=int)
    a = ap.parse_args(); out = None
    if a.cmd == 'anticipate':
        import anticipate as AN
        _on, _e = AN.active()
        if _e and _e.get('anticipation') == 'substrate': import anticipate_substrate as AN
        out = AN.anticipate(machine(), ' '.join(a.args), cursor=a.cursor)
    elif a.cmd == 'create-personal':
        from ingest import Machine; Machine.create_personal(a.args[0], os.environ['PEM_EDUCATION']); out = dict(created=a.args[0])
    elif a.cmd == 'ingest':
        m = machine(a.args[0]); r = m.ingest(open(a.args[1], encoding='utf-8').read(), title=a.title or os.path.basename(a.args[1]), protected=a.protect)
        if r.get('surprise'): r['surprise'].pop('per_token', None)
        out = r
    elif a.cmd in ('lookup', 'passages', 'passage', 'resolve', 'repair', 'capacity'):
        from query import Query; q = Query(machine())
        if a.cmd == 'lookup': out = q.lookup(a.args[0])
        elif a.cmd == 'passages': out = q.passages_with(a.args[0])
        elif a.cmd == 'passage': out = q.passage(a.args[0])
        elif a.cmd == 'resolve':
            l, z, r = a.args[0].split('|'); out = q.resolve([sym(x) for x in l.split(',') if x], sym(z), [sym(x) for x in r.split(',') if x], a.mechanism, a.mode)
        elif a.cmd == 'repair': out = q.repair(a.args[0], mode=a.mode)
        else: out = q.capacity()
    elif a.cmd == 'verify':
        import estate_io as X; out = X.verify(a.args[0])
    elif a.cmd == 'export':
        import estate_io as X; r = X.export(a.args[0], a.args[1], passphrase=a.passphrase); out = dict(file=r['file'], bytes=r['bytes'], sha256=r['sha256'])
    elif a.cmd == 'restore':
        import estate_io as X; m = X.restore(a.args[0], a.args[1], passphrase=a.passphrase); out = dict(restored=a.args[1], generation=m.get('generation'))
    else: ap.error('unknown command ' + a.cmd)
    print(json.dumps(out, indent=1, ensure_ascii=False, default=str))
if __name__ == '__main__': main()
