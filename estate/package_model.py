"""Package a trained stage A model into an estate's neural/ directory: safetensors, its training record (JSON),
the vocabulary and symbol maps it was trained with, and a fixed probe with reference scores (for reload tests).
Usage: python3 package_model.py RUN_STEM DATA_META_JSON ESTATE_DIR NLTK_DIR"""
import sys, os, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
STEM, META, ROOT, NL = sys.argv[1:5]
import nltk; nltk.data.path.insert(0, NL)
name = os.path.basename(STEM); dst = os.path.join(ROOT, 'neural', name); os.makedirs(os.path.join(ROOT, 'neural'), exist_ok=True)
shutil.copy(STEM + '.safetensors', dst + '.safetensors'); shutil.copy(STEM + '.json', dst + '.json')
meta = json.load(open(META)); json.dump(dict(vocab=meta['vocab'], symbols=meta['symbols']), open(dst + '.maps.json', 'w'), ensure_ascii=False)
if name.startswith('spr'):
    from ingest import Machine
    from seqmodel import FrozenModel
    tmp = ROOT + '-probe-personal'
    if not os.path.exists(tmp): Machine.create_personal(tmp, ROOT)
    m = Machine(ROOT, tmp, NL)
    probe = ("The machine conserves what it is given and composes what it has conserved. A word is stored once; its "
             "associations are many. Context governs selection, usage informs retention, and error directs learning.")
    flat, so, st, _ = m.classify(m.tokens(probe))
    sc = FrozenModel(dst).score(flat, st)
    json.dump(dict(text=probe, flat=flat, st=[list(z) for z in st], per_token=sc['per_token'], symbol_bits=sc['symbol_bits']), open(dst + '.probe.json', 'w'), ensure_ascii=False)
    print('probe symbol bits', round(sc['symbol_bits'], 4), 'tokens', len(flat))
print('packaged', name, os.path.getsize(dst + '.safetensors'))
