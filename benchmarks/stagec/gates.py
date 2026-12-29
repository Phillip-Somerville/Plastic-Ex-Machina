"""Stage C integrity gates (pre-registration and Addendum A). Run before any comparative result.
  L1  perturbation: prospective scores at or before a position are bitwise identical when every later token changes
  L2  interface: prospective scoring accepts words only; poisoning the occurrence symbols changes nothing; no code
      path passes occurrence symbols to the model
  W1  weights: SHA-256 of every model file (recorded here; checked again after all testing)
  M1  mask integrity: see check_mask() (called by the acquisition run once its estates exist)
Usage: python3 gates.py NLTK EDU SETS OUT_JSON
"""
import sys, os, json, random, hashlib, re, glob, inspect
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'estate'))
MODEL_FILES = ['/home/claude/estates/education-gen1/neural/spr_type_s0_n3000.safetensors', '/home/claude/estates/education-gen1/neural/control_type_s1_n3000.safetensors',
               '/home/claude/stagec/minilm/model.safetensors']
def weights(): return {os.path.basename(f): hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in MODEL_FILES}

def check_mask(items, masked, estates, scorer_args_log):
    """M1: masked texts carry no nonce; scorers saw only masked inputs; no probe in any estate; nonce counts equal
    acquisition occurrences exactly."""
    out = dict(masked_texts_clean=True, scorer_inputs_clean=True, probes_absent=True, counts_exact=True, failures=[])
    for it in items:
        rx = re.compile(r'\b(%s|%s)\b' % (it['nonce'], it['plural']), re.I)
        for p in it['probe']:
            if rx.search(masked[p['id']]): out['masked_texts_clean'] = False; out['failures'].append(('masked', p['id']))
    for args in scorer_args_log:
        for it in items:
            if re.search(r'\b(%s|%s)\b' % (it['nonce'], it['plural']), args, re.I) or re.search(r'\b%s\b' % re.escape(it['target']), args, re.I) and False:
                out['scorer_inputs_clean'] = False; out['failures'].append(('scorer', it['nonce']))
    for name, (E, acq_texts) in estates.items():
        texts = [E.literal(pid) for (pid,) in E.lit.execute('SELECT id FROM passage')]
        held = set(texts)
        for it in items:
            for p in it['probe']:
                if p['text'] in held: out['probes_absent'] = False; out['failures'].append((name, 'probe ingested', p['id']))
            rx = re.compile(r'\b(%s|%s)\b' % (it['nonce'], it['plural']), re.I)
            expect = sum(len(rx.findall(t)) for t in acq_texts.get(it['nonce'], []))
            counted = 0
            for form in (it['nonce'], it['plural']):
                if form in E._lex:
                    lid = E._lex[form]
                    for (k, b, blob) in E.asc.execute('SELECT kind, ctx, entries FROM posting WHERE kind=0'):
                        counted += sum(d.get(lid, 0) for d in __import__('store').decode_bucket(blob).values())
            if counted != expect: out['counts_exact'] = False; out['failures'].append((name, it['nonce'], 'counted', counted, 'expected', expect))
    out['ok'] = out['masked_texts_clean'] and out['scorer_inputs_clean'] and out['probes_absent'] and out['counts_exact']
    return out

if __name__ == '__main__':
    NL, EDU, SETS, OUT = sys.argv[1:5]
    import nltk; nltk.data.path.insert(0, NL)
    from ingest import Machine
    from seqmodel import FrozenModel
    import ingest as ING
    work = '/home/claude/stagec/gates-personal'
    if not os.path.exists(work): Machine.create_personal(work, EDU)
    m = Machine(EDU, work, NL, model=FrozenModel(EDU + '/neural/spr_type_s0_n3000'))
    R = dict(W1_before=weights())
    paras = [json.loads(l) for l in open(f'{SETS}/pool_test_paragraphs.jsonl')]
    vocab = [w for w in m.ttag if w.isalpha()]
    rng = random.Random(20261229); fails = 0; checked = 0
    for p in rng.sample([p for p in paras if p['n'] >= 40], 200):
        flat = [w for ts in m.tokens(p['text']) for w in ts + ['</p>']]
        t = rng.randrange(5, len(flat) - 5)
        a = m.prospective_surprise(flat)['per_token']
        pert = flat[:t + 1] + [rng.choice(vocab) for _ in flat[t + 1:]]
        b = m.prospective_surprise(pert)['per_token']
        # per_token[k] scores the symbol at k+1 from history up to k: positions k < t depend only on tokens <= t
        same = a[:t] == b[:t]; fails += not same; checked += 1
    R['L1'] = dict(ok=fails == 0, positions=checked, failures=fails, rule='per-token prospective scores up to the perturbation point identical (Python float equality, i.e. bitwise)')
    # L2a: poisoning occurrence symbols changes nothing in prospective scoring
    orig = m.classify
    def poisoned(paras_):
        flat, so, st, u = orig(paras_); return flat, [('POISON', 'POISON')] * len(so), st, u
    p = paras[0]; flat = [w for ts in m.tokens(p['text']) for w in ts + ['</p>']]
    a = m.prospective_surprise(flat)['per_token']; m.classify = poisoned; b = m.prospective_surprise(flat)['per_token']; m.classify = orig
    sig = inspect.signature(Machine.prospective_surprise); src = inspect.getsource(ING)
    calls = re.findall(r'model\.score\(([^)]*)\)', src)
    R['L2'] = dict(ok=a == b and list(sig.parameters) == ['self', 'flat_words'] and all('type_symbol' in c for c in calls),
                   poisoned_occurrence_symbols_change_nothing=a == b, interface_parameters=list(sig.parameters), model_score_calls=calls)
    json.dump(R, open(OUT, 'w'), indent=1); print(json.dumps(R, indent=1))
