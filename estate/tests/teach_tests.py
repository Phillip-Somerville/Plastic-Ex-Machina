"""Engineering tests for instructed acquisition (teach.py). Synthetic nonce 'blorvex', never in any registered set.
Usage: python3 teach_tests.py NLTK EDU WORK_ROOT"""
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
NL, EDU, ROOT = sys.argv[1:4]
from ingest import Machine
from seqmodel import FrozenModel
import teach as T, store, reinterpret as RI
from store import unpack_ints
import generation as GEN; FM, _G = GEN.load_operational(EDU); res = {}   # the generation's operational generator (gen1: SPR, as before)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
FM_PATH = _G['operational_generator'] + '.safetensors'; w0 = sha(FM_PATH); e0 = {f: sha(os.path.join(EDU, f)) for f in ('literal.sqlite', 'associative.sqlite')}
Machine.create_personal(ROOT, EDU); m = Machine(EDU, ROOT, NL, model=FM)
p1 = m.ingest('The blorvex stood by the river, and a second blorvex waited beyond it.')['passage']; a1 = T.after_ingest(m, p1)
qs = T.questions(m)
res['ask_one_question_with_addresses'] = len(qs) == 1 and qs[0]['form'] == 'blorvex' and len(qs[0]['addresses']) == 2
lit1 = m.per.literal(p1); th1 = bytes(m.per.lit.execute('SELECT thread FROM passage WHERE id=?', (p1,)).fetchone()[0])
ty1 = bytes(m.per.asc.execute('SELECT type_symbols FROM thread WHERE passage=?', (p1,)).fetchone()[0])
ev1 = m.per.lit.execute("SELECT details FROM event WHERE kind='ingest'").fetchone()[0]
# wrong instruction, then correction
r_w = T.teach(m, 'blorvex', definition='blorvex: a small pastry filled with jam', symbol='noun.food/NN', source='operator')
res['wrong_assimilated'] = r_w['assimilated']['applied'] == 'noun.food/NN' and r_w['linked'] == 2
r_c = T.teach(m, 'blorvex', definition='blorvex: a large wading bird with long legs', symbol='noun.animal/NN', source='operator', corrects=r_w['instruction'])
e = T.entry(m, 'blorvex')
res['correction_current'] = e['current'][:2] == ('noun.animal', 'NN')
res['both_instructions_conserved'] = [d['status'] for d in e['definitions']] == ['current', 'superseded'] and all(
    hashlib.sha256(d['text'].encode()).hexdigest() == m.per.lit.execute('SELECT literal_sha256 FROM passage WHERE id=?', (d['definition_passage'],)).fetchone()[0] for d in e['definitions'])
res['history_order'] = [c['basis'] for c in e['components']] == ['supplied', 'supplied'] and e['components'][0]['superseded_at'] is not None
res['instruction_count_moved'] = e['instruction_counts'] == {'noun.animal/NN': 1}
hist = [bytes(r[0]) for r in m.per.asc.execute('SELECT type_symbols FROM thread_history WHERE passage=? ORDER BY rowid', (p1,))]
res['thread_history_recovers_original'] = len(hist) == 2 and hist[0] == ty1
sr = {i: '%s/%s' % z for z, i in m.per._sym.items()}; lr = {i: f for f, i in m.per._lex.items()}
lx, st = m.per.asc.execute('SELECT lex, type_symbols FROM thread WHERE passage=?', (p1,)).fetchone()
res['thread_rederived_to_correction'] = all(sr[z] == 'noun.animal/NN' for l, z in zip(unpack_ints(lx), unpack_ints(st)) if lr[l] == 'blorvex')
res['literal_unchanged'] = m.per.literal(p1) == lit1 and bytes(m.per.lit.execute('SELECT thread FROM passage WHERE id=?', (p1,)).fetchone()[0]) == th1
res['prospective_record_unchanged'] = m.per.lit.execute("SELECT details FROM event WHERE kind='ingest'").fetchone()[0] == ev1
# later experience: new occurrences link, classify with the taught symbol, and the inference rule never overrides
p2 = m.ingest('Each blorvex fed in the shallows. A blorvex is patient.')['passage']; a2 = T.after_ingest(m, p2)
lx, st = m.per.asc.execute('SELECT lex, type_symbols FROM thread WHERE passage=?', (p2,)).fetchone()
res['later_occurrences_classified_as_taught'] = all(sr.get(z, '%s/%s' % {i: z_ for z_, i in m.per._sym.items()}[z]) == 'noun.animal/NN' for l, z in zip(unpack_ints(lx), unpack_ints(st)) if lr.get(l) == 'blorvex')
x = T.expand(m, p2); res['later_occurrences_linked_with_both_definitions'] = len(x['expansions']) == 2 and all(len(d['definitions']) == 2 for d in x['expansions'])
res['expansion_leaves_literal'] = x['literal_sha256'] == m.per.lit.execute('SELECT literal_sha256 FROM passage WHERE id=?', (p2,)).fetchone()[0]
rr = RI.reinterpret(m); res['inference_never_overrides_instruction'] = 'blorvex' not in rr.get('reinterpreted', {})
res['no_new_question_for_taught_word'] = len(T.questions(m)) == 0
r_s = T.teach(m, 'zintar', definition='zintar: a stipulated condition', symbol='noun.communication/NN')
sid = {z: i for z, i in m.per._sym.items()}; lid = m.per._lex.get('zintar')
cnt = m.per.get_posting(store.KIND['S'], store.ctx_key('S', [sid[('noun.communication', 'NN')]])).get(lid, 0) if lid else 0
res['short_definition_classified_and_counted'] = cnt == 1
res['weights_unchanged'] = sha(FM_PATH) == w0
res['education_estate_unchanged'] = {f: sha(os.path.join(EDU, f)) for f in ('literal.sqlite', 'associative.sqlite')} == e0
res['all_pass'] = all(res.values())
print(json.dumps(res, indent=1)); json.dump(res, open(os.path.join(HERE, 'results_teach.json'), 'w'), indent=1)
