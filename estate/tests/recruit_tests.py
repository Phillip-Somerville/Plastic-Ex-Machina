"""Engineering tests for contextual recruitment (recruit.py). Synthetic nonce 'quorvel', never in any registered set.
Usage: python3 recruit_tests.py NLTK EDU WORK_ROOT"""
import sys, os, json, hashlib, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
NL, EDU, ROOT = sys.argv[1:4]
import numpy as np
from ingest import Machine
import teach as T, recruit as R
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
WSHA = lambda: {f: sha(os.path.join(EDU, 'neural', f)) for f in sorted(os.listdir(os.path.join(EDU, 'neural'))) if f.endswith('.safetensors')}; w0 = WSHA(); e0 = {f: sha(os.path.join(EDU, f)) for f in ('literal.sqlite', 'associative.sqlite')}; res = {}; t0 = time.time()
Machine.create_personal(ROOT, EDU); m = Machine(EDU, ROOT, NL)
pids = [m.ingest(t)['passage'] for t in ('The quorvel waded slowly through the shallow water near the reeds.', 'At dawn a quorvel stood in the marsh, its long legs still.')]
for p in pids: T.after_ingest(m, p)
lit_before = {p: m.per.literal(p) for p in pids}
r = R.Recruiter(m); res['build_seconds'] = round(time.time() - t0, 1)
prof_l = r.profile('quorvel', (R.LIT,)); prof_s = r.profile('quorvel', (R.SYM,))
res['profile_counts_match_occurrences'] = sum(prof_l.values()) == 2 * 4 and sum(prof_s.values()) == 2 * 6
res['profile_keeps_literal_coordinates'] = prof_l.get('L-1:the') == 1 and prof_l.get('L-1:a') == 1 and prof_l.get('L+1:waded') == 1
d1 = r.digest(); res['recomputation_identical'] = R.Recruiter(m).digest() == d1 and r.refresh().digest() == d1
tot = r.counts(); parts = r.counts(kinds=('experience',)) + r.counts(kinds=('instruction',))
res['kinds_sum_to_total'] = (tot != parts).nnz == 0
# wrong instruction then correction: only the current definition counts as instruction
iw = T.teach(m, 'quorvel', definition='quorvel: a small pastry filled with sweet jam', symbol='noun.food/NN')['instruction']
T.teach(m, 'quorvel', definition='quorvel: a large wading bird with long legs and a long neck', symbol='noun.animal/NN', corrects=iw); r.refresh()
ins = r.profile('quorvel', (R.LIT,), kinds=('instruction',))
res['superseded_instruction_contributes_nothing'] = r.superseded_excluded == 1 and sum(ins.values()) == 4 and ins.get('L+1::') == 1 and ins.get('L+2:a') == 1 and not any('pastry' in k or 'small' in k for k in ins)
res['instruction_kept_apart'] = sum(r.profile('quorvel', (R.LIT,), kinds=('experience',)).values()) == 8
lit_ctx, sym_ctx = R.coords(['the', 'MASK', 'waded', 'in', 'the'], ['fn.det/DT', 'x/NN', 'verb.motion/VBD', 'fn.space/IN', 'fn.det/DT'], 1)
s = r.score_position(lit_ctx, sym_ctx); res['nonce_scored_by_recruitment'] = bool(np.isfinite(s[r.word_ix['quorvel']]))
sc = r.retrieve('quorvel'); res['retrieval_scores_paragraphs'] = len(sc) == len(r.edu_paras) and sc.max() > 0
res['storage'] = r.storage()
res['literals_unchanged'] = all(m.per.literal(p) == lit_before[p] for p in pids)
res['weights_unchanged'] = WSHA() == w0
res['education_estate_unchanged'] = {f: sha(os.path.join(EDU, f)) for f in ('literal.sqlite', 'associative.sqlite')} == e0
res['all_pass'] = all(v for k, v in res.items() if k not in ('storage', 'build_seconds'))
res = {k: (bool(v) if isinstance(v, (bool, np.bool_)) else v) for k, v in res.items()}
print(json.dumps(res, indent=1, default=float)); json.dump(res, open(os.path.join(HERE, 'results_recruit.json'), 'w'), indent=1, default=float)
