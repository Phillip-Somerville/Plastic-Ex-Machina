"""The Jabberwocky Test: shared construction (pre-registration sha256 43b8819c...). Read-only on every estate.

Implements sections 3.1 to 3.7 of the pre-registration: targets, lemma families and the held-out split, masking,
the re-derived primary dictionary, chains, the four code assignments, and open-loop digestion by the frozen
canonical/verify.py forward map. Nothing here scores the confirmatory set.
"""
import os, sys, json, hashlib, zipfile, collections, random, re, functools
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'estate')); sys.dont_write_bytecode = True
NL = os.environ.get('NLTK_DATA', '/home/claude/stageA/nltk_data')
import nltk; nltk.data.path.insert(0, NL)
from nltk.corpus import wordnet as wn
from nltk.stem import PorterStemmer
import store, classifier as C, iterator as IT
V = IT.V                                                     # frozen canonical verify.py (sha checked by iterator.py)
GEN2 = os.environ.get('PEM_GEN2', '/home/claude/estates/education-gen2')
CORPUS = os.path.join(ROOT, 'archives', 'education-corpus-v1.zip')
PHASE1 = os.path.join(ROOT, 'benchmarks', 'stagecplus', 'fresh', 'fresh_phase1.jsonl')
OPEN = ('NN', 'NNS', 'NNP', 'NNPS', 'VB', 'VBD', 'VBG', 'VBN', 'VBP', 'VBZ', 'JJ', 'JJR', 'JJS', 'RB', 'RBR', 'RBS')
PLACEHOLDER = 'qzxv'                                        # fixed non-word replacing held-out tokens before tagging
SPLIT_SEED = 'jabberwocky-2027'
BITS = 10
_ps = PorterStemmer()

def sha(b): return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()

def classifier():
    E = store.Estate(GEN2)                                     # frozen estate: opened without writing
    rules = json.loads(E.asc.execute("SELECT rules FROM schema WHERE version='v1'").fetchone()[0])
    clf = C.Classifier(NL, archaic=False, v1=True); clf.name = set(rules['names']); clf.name_kind = dict(rules['name_kinds'])
    return E, clf

def corpus_records(E):
    """Education passages with their derived text, from the corpus archive, joined to the estate by literal sha256."""
    have = {h: (pid, role) for pid, h, role in E.lit.execute('SELECT id, literal_sha256, role FROM passage')}
    out, missing = [], 0
    with zipfile.ZipFile(CORPUS) as z, z.open('education-corpus-v1/corpus_v1.jsonl') as f:
        for line in f:
            r = json.loads(line); h = sha(r['literal'])
            if h in have: out.append(dict(id=have[h][0], role=have[h][1], derived=r['derived'], source=r['source']))
            else: missing += 1
    return out, missing

def phase1_records():
    return [dict(id=r['id'], role='fresh-phase1', derived=r['derived'], source=r['source']) for r in map(json.loads, open(PHASE1))]

def paragraphs(clf, derived):
    return [t for t in (clf.tokenize(p) for p in derived.split('\n\n')) if t]

def is_word(w): return w not in C.P and w not in C.PH

@functools.lru_cache(maxsize=None)
def family(f):
    """Lemma family: the lexeme with its regular plural, possessive and verb inflections."""
    g = re.sub(r"('s|s'|')$", '', f) or f
    for pos in (wn.NOUN, wn.VERB, wn.ADJ, wn.ADV):
        m = wn.morphy(g, pos)
        if m: return m
    return re.sub(r'(ies|es|s|ed|ing)$', '', g) if len(g) > 4 else g

@functools.lru_cache(maxsize=None)
def stem(f): return _ps.stem(f)

def split_families(fam_freq, fam_major):
    """20% of eligible families held out, stratified by frequency band, by seeded hash. Eligible: families whose
    majority reference tag is open-class (the pre-registered targets are open-class occurrences)."""
    band = lambda n: 0 if n <= 1 else 1 if n <= 9 else 2 if n <= 99 else 3
    by = collections.defaultdict(list)
    for fam, n in fam_freq.items():
        if fam_major.get(fam) in OPEN: by[band(n)].append(fam)
    held = set()
    for b, fams in by.items():
        fams.sort(key=lambda x: sha(SPLIT_SEED + '|' + x))
        held.update(fams[i] for i in range(0, len(fams), 5))
    return held

def build_dictionary(clf, train_paras, held):
    """Primary dictionary (3.4): type classes re-derived from the training partition after every held-out-family token
    is replaced by a fixed placeholder before tagging. Also returns the re-tagged training paragraphs."""
    maj = collections.defaultdict(collections.Counter); tagged = []
    for ts in train_paras:
        masked = [PLACEHOLDER if (is_word(w) and family(clf.fold(w)) in held) else w for w in ts]
        tg = clf.tag(masked); tagged.append((ts, masked, tg))
        for w, m, t in zip(ts, masked, tg):
            if is_word(w) and m != PLACEHOLDER: maj[clf.fold(w)][t] += 1
    return {w: clf.symbol(w, c.most_common(1)[0][0]) for w, c in maj.items()}, tagged

def symbol_of(clf, w, dictionary):
    if w in C.P: return ('punct', w)
    if w in C.PH: return C.PH[w]
    return dictionary.get(clf.fold(w))              # None: unknown to the dictionary (held-out family or absent word)

class Codes:
    """Fixed 10-bit codes: E0 symbol-table order (estate symbol ids, then any new symbols sorted), UNKNOWN and BOUNDARY
    last; E1 to E3 seeded permutations (seeds 1, 2, 3) of the whole code set."""
    def __init__(self, E, symbols):
        order = [z for z, i in sorted(E._sym.items(), key=lambda kv: kv[1])]
        extra = sorted(set(symbols) - set(order))
        self.symbols = order + extra + ['UNKNOWN', 'BOUNDARY']
        assert len(self.symbols) <= 1 << BITS, len(self.symbols)
        base = list(range(len(self.symbols))); self.tables = {'E0': dict(zip(self.symbols, base))}
        for s in (1, 2, 3):
            p = base[:]; random.Random(s).shuffle(p); self.tables['E%d' % s] = dict(zip(self.symbols, p))
    def code(self, enc, z): return self.tables[enc][z if z is not None else 'UNKNOWN']

def chain(seq, i, n, side):
    """Symbols of the n nearest tokens on one side of position i (None = UNKNOWN), far end first; padded with BOUNDARY."""
    if side == 'L': xs = seq[max(0, i - n):i]; return ['BOUNDARY'] * (n - len(xs)) + xs
    xs = seq[i + 1:i + 1 + n][::-1]; return ['BOUNDARY'] * (n - len(xs)) + xs

def bits_of_codes(codes): return [(c >> (BITS - 1 - k)) & 1 for c in codes for k in range(BITS)]

_DIG = {}
def digest(codes):
    """Open-loop digestion: canonical seed, one control bit per step selects the branch (1 -> 1096, 0 -> 1094),
    no J feedback, the frozen forward map V.fwd unchanged. Returns the terminal lattice integer."""
    key = tuple(codes)
    if key in _DIG: return _DIG[key]
    h = V.SEED
    for b in bits_of_codes(codes): h = V.fwd(h, 1096 if b else 1094)
    _DIG[key] = h; return h

def scale(h): return (h - V.A) / (V.B - V.A)

def recover(h, L):
    """Canonical inverse (the decoder's own branch test and k_of): the last L control bits, most recent first."""
    out = []
    for _ in range(L):
        b = 1 if h > V.T else 0
        try: h = V.k_of(h)                           # the canonical inverse has no interval test of its own;
        except ValueError: break                     # recovery ends only where k_of has no preimage
        out.append(b)
    return out + [None] * (L - len(out))             # unrecovered bits
