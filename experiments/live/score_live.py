"""Live-ingestion validation: scoring (read-only; once; sealed machinery; Arm A seed 0).

Modes:
  --gate-harness OUT     conserved threads through this harness reproduce the sealed Arm A per-target arrays exactly
  --check OUT DRY_DIR    every code path on the dry-run estates; values suppressed (structure only)
  OUT RUN_DIR            the registered scoring of Part I and Part II
Cursor snapshots: the scoring uses each passage's thread as logged at its ingestion (the assignments available at that
time); the final estate threads are compared with those snapshots and every change is reported.
"""
import os, sys, json, time, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import live_common as LC
X_, G = LC.X_, LC.G
SEALED_A = '/home/claude/armA/results/bits_armA_s0.npz'; SEALED_SPR = '/home/claude/extract/results/bits_spr0_intact.npz'
MODE = sys.argv[1]; OUT = sys.argv[2] if MODE.startswith('--') else sys.argv[1]; os.makedirs(OUT, exist_ok=True)

def log_passages(jsonl):
    L = [json.loads(l) for l in open(jsonl)]; bad = [x for x in L if x['status'] != 'ingested']
    if bad: raise SystemExit(f'{jsonl}: {len(bad)} passages not ingested')
    return [(x['tag'], x['lex'], [tuple(z) for z in x['st']], LC.par_starts(x['lex'])) for x in L], L
def snapshot_check(root, logrows):
    """Final estate threads against the cursor snapshots; and type-symbol changes of a lexeme across passages."""
    est = LC.estate_passages(root); byp = {e[2]: e for e in est}; changed = []; sym_of = {}; drift = collections.Counter()
    for x in logrows:
        e = byp[x['passage']]
        if e[3] != x['lex'] or [list(z) for z in e[4]] != x['st']: changed.append(x['tag'])
        for w, z in zip(x['lex'], x['st']):
            z = tuple(z)
            if w in sym_of and sym_of[w] != z: drift[w] += 1
            sym_of.setdefault(w, z)
    order_ok = [e[0] for e in est] == sorted(e[0] for e in est) and [e[2] for e in est] == [x['passage'] for x in logrows]
    return dict(passages=len(logrows), threads_changed_after_ingestion=changed, lexemes_with_type_symbol_change_across_passages=len(drift),
                examples=drift.most_common(5), event_order_equals_ingestion_order=order_ok,
                distinct_seconds=len({x['at'] for x in logrows}) == len(logrows), events_increasing=all(a['event'] < b['event'] for a, b in zip(logrows, logrows[1:])),
                availability_checked=sum(len(x['availability']) for x in logrows), availability_all_exact=all(a['occurrences'] == a['explorer_windows'] for x in logrows for a in x['availability']),
                literal_exact_all=all(x.get('literal_exact') is True for x in logrows))

def components(res, sym_key):
    so = lambda k: res['symc'][k] if k in res['symc'] else res['symb']
    return {k: dict(symbol=so(k), literal=res['conds'][k] - so(k), total=res['conds'][k]) for k in res['conds']}

# ------------------------------------------------------------ gate: conserved threads reproduce the sealed arrays
def gate_harness():
    t0 = time.time(); base = LC.train_index(); model = G.Model(LC.ARMA, kind='spr')
    rel = [(i, X_.LEX[i], X_.SYM[i], X_.PAR[i]) for i in range(len(X_.SPLIT)) if X_.SPLIT[i] == 'test']
    tsrc = {X_.SOURCE[i] for i, *_ in rel}; un = [(i, X_.LEX[i], X_.SYM[i], X_.PAR[i]) for i in range(len(X_.SPLIT)) if X_.SPLIT[i] == 'validation' and X_.SOURCE[i] not in tsrc]
    z = np.array([LC.canon(s) for p in rel for s in p[2]]); assert (z == G.ZT[G.FOLD_IX[2]]).all(), 'stream differs from the Stage A test fold'
    tg = LC.targets_for(len(z)); assert tg == X_.stagea_targets(2)
    res = LC.score_stream(rel, un, LC.generator_logp(model, z, tg), base, want_c4=True); s = np.load(SEALED_A)
    d = {k: float(np.abs(res['conds'][k] - s[k]).max()) for k in res['conds']}
    d.update({'sym_' + k: float(np.abs(res['symc'][k] - s['sym_' + k]).max()) for k in res['symc']}); d['symbol_bits'] = float(np.abs(res['symb'] - s['symbol_bits']).max())
    d['vol_ratio'] = float(np.abs(res['vol_ratio'] - s['vol_ratio']).max())
    sp = np.load(SEALED_SPR); acq = sp['acquired']; acq_saving = float((s['C2'] - s['C1'])[acq].mean())
    out = dict(max_abs_difference=d, exact=all(v == 0 for v in d.values()), unrelated_pool=len(un), L6_population=int(acq.sum()), L6_sealed_saving_armA=acq_saving,
               train_passages=len(base.passages), heldout_in_training_index=sum(1 for i in base.passages if X_.SPLIT[i] != 'train'), seconds=round(time.time() - t0, 1))
    json.dump(out, open(os.path.join(OUT, 'gate_harness.json'), 'w'), indent=1); print(json.dumps(out, indent=1))

# ------------------------------------------------------------ Part I
def part_I(rel_log, unrel_log, rel_root, unrel_root, check=False):
    base = LC.train_index(); model = G.Model(LC.ARMA, kind='spr'); live, rows = log_passages(rel_log); liveu, rowsu = log_passages(unrel_log)
    pid2i = {X_.PASS[i][0]: i for i in range(len(X_.PASS))}
    src = [pid2i[r['education_duplicate_exception']['education_duplicate_of']] for r in rows]
    if not check: assert src == [i for i in range(len(X_.SPLIT)) if X_.SPLIT[i] == 'test'], 'live passages are not the registered test passages in order'
    # L2: alignment and type-symbol agreement; L3: per-passage evidential contributions
    al, l2, l3 = [], dict(passages_identical=0, unmatched_conserved=0, unmatched_live=0, opcodes=[]), dict(passages_identical_contributions=0, differing=[])
    tok_same = tok_all = 0; lx_ix = LC.LiveIndex()
    for k, (tag, lx, st, ps) in enumerate(live):
        i = src[k]; m, ops = LC.align(X_.LEX[i], lx); al.append(m)
        l2['passages_identical'] += int(not ops); l2['unmatched_conserved'] += len(X_.LEX[i]) - len(m); l2['unmatched_live'] += len(lx) - len(m)
        for op in ops: l2['opcodes'].append(dict(passage=tag, op=op[0], conserved=X_.LEX[i][op[1]:op[2]][:12], live=lx[op[3]:op[4]][:12]))
        for a, b in m.items():
            tok_all += 1; tok_same += int(tuple(X_.SYM[i][a]) == tuple(st[b]))
        c_live, s_live = lx_ix.contributions(lx, st, ps); c_con, s_con = lx_ix.contributions(X_.LEX[i], X_.SYM[i], X_.PAR[i])
        if c_live == c_con and s_live == s_con: l3['passages_identical_contributions'] += 1
        else: l3['differing'].append(dict(passage=tag, key_filler_mass_difference=sum(((c_live - c_con) + (c_con - c_live)).values()), symbol_assignment_differences=sum(1 for w in set(s_live) | set(s_con) if s_live.get(w) != s_con.get(w))))
    l2['type_symbol_agreement'] = tok_same / max(tok_all, 1); l2['opcodes_total'] = len(l2['opcodes'])   # every difference is kept
    z = np.array([LC.canon(s) for p in live for s in p[2]]); tg = LC.targets_for(len(z))
    res = LC.score_stream(live, liveu, LC.generator_logp(model, z, tg), base, want_c4=False)
    out = dict(L2=l2, L3=l3, snapshots=dict(relevant=snapshot_check(rel_root, rows), unrelated=snapshot_check(unrel_root, rowsu)), n_live_targets=len(tg))
    if check: return out, res
    # map sealed target rows to live rows through the alignment (comparison population: matched positions)
    s = np.load(SEALED_A); sp = np.load(SEALED_SPR); sealed_tg = X_.stagea_targets(2); fix = G.FOLD_IX[2]
    test_idx = [i for i in range(len(X_.SPLIT)) if X_.SPLIT[i] == 'test']; k_of = {i: k for k, i in enumerate(test_idx)}
    jrow = {j: r for r, (j, _, _) in enumerate(res['targets'])}; mapping = np.full(len(sealed_tg), -1)
    for r, (j, s0, t) in enumerate(sealed_tg):
        i, o = X_.locate(int(fix[j])); k = k_of[i]; b = al[k].get(o)
        if b is not None: mapping[r] = jrow.get(int(res['offs'][k] + b), -1)
    mt = mapping >= 0; L = mapping[mt]; P = s['passage'][mt]; acq = sp['acquired'][mt]
    comp_live = components(res, 'C'); cl = lambda v, msk=None: LC.cluster(v if msk is None else v[msk], P if msk is None else P[msk])
    sealed_comp = {k: dict(symbol=(s['sym_C3'] if k == 'C3' else s['symbol_bits']), total=s[k]) for k in ('C1', 'C2', 'C2s', 'C3')}
    for k in sealed_comp: sealed_comp[k]['literal'] = sealed_comp[k]['total'] - sealed_comp[k]['symbol']
    diff = {k: {c: comp_live[k][c][L] - sealed_comp[k][c][mt] for c in ('symbol', 'literal', 'total')} for k in ('C1', 'C2', 'C2s', 'C3')}
    e = dict(L4=cl(diff['C2']['total']), L5=cl(diff['C3']['total']))
    sav_live = (res['conds']['C2'] - res['conds']['C1'])[L]; sav_sealed = (s['C2'] - s['C1'])[mt]
    e['L6'] = cl(sav_live - sav_sealed, acq); e['L6_live_saving'] = cl(sav_live, acq); e['L6_sealed_saving'] = cl(sav_sealed, acq)
    a = res['conds']; e['L7a'] = LC.cluster(a['C2'] - a['C1'], res['passage']); e['L7b'] = LC.cluster(a['C2'] - a['C2s'], res['passage']); e['L7c'] = LC.cluster(a['C3'] - a['C2'], res['passage'])
    keep = res['vol_ratio'] >= 0.95; e['L7b_robustness'] = LC.cluster((a['C2'] - a['C2s'])[keep], res['passage'][keep])
    met = dict(L1=None, L4=LC.equiv(e['L4'], 0.01), L5=LC.equiv(e['L5'], 0.01), L6=LC.equiv(e['L6'], 1.0), L7a=LC.ok(e['L7a'], -0.02), L7b=LC.ok(e['L7b'], -0.02), L7c=LC.ok(e['L7c'], -0.02),
               L7b_robustness_supports=bool(e['L7b_robustness'][2] < 0 and e['L7b_robustness'][0] <= -0.02))
    out.update(population=dict(sealed_targets=len(sealed_tg), matched=int(mt.sum()), unmatched=int((~mt).sum()), acquired_literal_tokens_matched=int(acq.sum()), acquired_literal_population=int(sp['acquired'].sum())),
               endpoints=e, met=met, decomposition_live_minus_admitted={k: {c: cl(v) for c, v in d_.items()} for k, d_ in diff.items()},
               invocab={k: cl(diff[k]['total'], sp['invocab'][mt]) for k in ('C2', 'C3')},
               live_means={k: {c: float(v.mean()) for c, v in comp_live[k].items()} for k in comp_live}, sealed_means={k: {c: float(v.mean()) for c, v in sealed_comp[k].items()} for k in sealed_comp})
    np.savez_compressed(os.path.join(OUT, 'bits_partI_live.npz'), mapping=mapping, passage=res['passage'], vol_ratio=res['vol_ratio'], symbol_bits=res['symb'], **res['conds'], **{'sym_' + k: v for k, v in res['symc'].items()})
    return out, res

# ------------------------------------------------------------ Part II
def part_II(rel_log, unrel_log, rel_root, unrel_root, check=False):
    base = LC.train_index(); model = G.Model(LC.ARMA, kind='spr'); live, rows = log_passages(rel_log); liveu, rowsu = log_passages(unrel_log)
    z = np.array([LC.canon(s) for p in live for s in p[2]]); tg = LC.targets_for(len(z))
    res = LC.score_stream(live, liveu, LC.generator_logp(model, z, tg), base, want_c4=True)
    out = dict(snapshots=dict(relevant=snapshot_check(rel_root, rows), unrelated=snapshot_check(unrel_root, rowsu)), n_targets=len(tg),
               out_of_inventory_symbol_tokens=int(sum(1 for p in live for q in p[2] if tuple(q) not in X_.SYM_IX)))
    if check: return out, res
    a = res['conds']; P = res['passage']; work = np.array([live[k][0].split('/')[0] for k in P])
    words = [live[k][1][o] for k, o in zip(P, res['offset'])]
    first = {}
    for k, p in enumerate(live):
        for w in p[1]: first.setdefault(w, k)
    invocab = np.array([w in base.spell.seen for w in words]); acquired = np.array([(w not in base.spell.seen) and first[w] < k for w, k in zip(words, P)])
    stat = {'N1': a['C2'] - a['C1'], 'N2': a['C2'] - a['C2s'], 'N3': a['C3'] - a['C2'], 'N4': a['C3'] - a['C4b']}
    e = {k: LC.cluster(v, P) for k, v in stat.items()}; keep = res['vol_ratio'] >= 0.95; e['N2_robustness'] = LC.cluster(stat['N2'][keep], P[keep])
    met = dict(N1=LC.ok(e['N1'], -0.02), N2=LC.ok(e['N2'], -0.02), N3=LC.ok(e['N3'], -0.02), N4=LC.ok(e['N4'], -0.10))
    works = sorted(set(work)); per = {w: {k: float(v[work == w].mean()) for k, v in stat.items()} | dict(targets=int((work == w).sum())) for w in works}
    lowo = {w: {k: float(v[work != w].mean()) for k, v in stat.items()} for w in works}
    comp = components(res, 'C')
    out.update(endpoints=e, met=met, strata=dict(invocab={k: LC.cluster(v[invocab], P[invocab]) for k, v in stat.items()} | dict(n=int(invocab.sum())),
                                                 acquired={k: LC.cluster(v[acquired], P[acquired]) for k, v in stat.items()} | dict(n=int(acquired.sum()))),
               per_work=per, leave_one_work_out=lowo, components={k: {c: float(v.mean()) for c, v in d_.items()} for k, d_ in comp.items()},
               volume_ratio=dict(min=float(res['vol_ratio'].min()), share_ge_095=float(keep.mean())))
    np.savez_compressed(os.path.join(OUT, 'bits_partII_live.npz'), passage=P, work=work, invocab=invocab, acquired=acquired, vol_ratio=res['vol_ratio'], symbol_bits=res['symb'], **a, **{'sym_' + k: v for k, v in res['symc'].items()})
    return out, res

def keys_only(d, p=''):
    return [p + k for k, v in d.items()] + [x for k, v in d.items() if isinstance(v, dict) for x in keys_only(v, p + k + '.')]
if __name__ == '__main__':
    if MODE == '--gate-harness': gate_harness()
    elif MODE == '--check':   # dry estates: every path; engineering fields only (no endpoint values exist in check mode)
        D = sys.argv[3]
        o1, _ = part_I(f'{D}/I-rel.jsonl', f'{D}/II-unrel.jsonl', f'{D}/I-rel', f'{D}/II-unrel', check=True)
        o2, _ = part_II(f'{D}/II-rel.jsonl', f'{D}/II-unrel.jsonl', f'{D}/II-rel', f'{D}/II-unrel', check=True)
        json.dump(dict(partI=o1, partII=o2), open(os.path.join(OUT, 'check.json'), 'w'), indent=1, default=str)
        print(json.dumps(dict(partI=dict(L2={k: v for k, v in o1['L2'].items() if k != 'opcodes'}, L3=dict(identical=o1['L3']['passages_identical_contributions'], differing=len(o1['L3']['differing'])), snapshots=o1['snapshots']),
                              partII=dict(snapshots=o2['snapshots'], out_of_inventory=o2['out_of_inventory_symbol_tokens'], targets=o2['n_targets'])), indent=1, default=str))
    else:
        R = sys.argv[2]; t0 = time.time()
        o1, _ = part_I(f'{R}/I-rel.jsonl', f'{R}/I-unrel.jsonl', f'{R}/I-rel', f'{R}/I-unrel')
        o2, _ = part_II(f'{R}/II-rel.jsonl', f'{R}/II-unrel.jsonl', f'{R}/II-rel', f'{R}/II-unrel')
        json.dump(dict(partI=o1, partII=o2, seconds=round(time.time() - t0, 1)), open(os.path.join(OUT, 'live_scores.json'), 'w'), indent=1, default=float)
        print('scored')
