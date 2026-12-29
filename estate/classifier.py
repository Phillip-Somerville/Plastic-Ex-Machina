"""Symbolic classifier: Phase I rules (VSSM, frozen 27 Dec 2026) generalised as schema v1.

A symbol is (semantic class, syntactic class). Configuration:
  archaic   Phase I archaic normalisation for the tagger and -eth/-est verb classes (KJV); off for v1 prose
  v1        schema v1 additions for contemporary prose (all listed in V1_CHANGES); off reproduces Phase I
  sense     'first' (Phase I: first WordNet synset) or 'majority' (v1: largest SemCor lemma count)
Two classification modes are produced from one tagging pass:
  occurrence   each token's own tag decides its symbol (schema v1 stores this per occurrence)
  type         each word type takes its majority training tag (the Phase I convention)
The literal word never changes; normalisation is only what the tagger and WordNet see.
"""
import re, json, collections, os
from nltk.corpus import wordnet as wn
from nltk.tag.perceptron import PerceptronTagger

V1_CHANGES = [
    'contractions split into host + clitic (do + n\'t, it + \'s, I + \'m, we + \'re, they + \'ve, you + \'ll, he + \'d)',
    'clitics classed as function words: n\'t (neg), \'m \'re and pronoun \'s (be), \'ve (have), \'ll \'d (modal), let\'s \'s (person)',
    'function-word table extended: indefinite pronouns (fn.indef), discourse interjections, quantifiers, spatial and linking words, wh-ever forms, its',
    'names subdivided: person, location, organisation (WordNet instance class or title cue), other',
    'placeholders <URL> <FORMULA> <CODE> and numerals given their own symbols',
    'sense choice by largest WordNet (SemCor) lemma count where counts exist, else first synset',
]
P = set(',;:.?!')
PH = {'<URL>': ('ph.url', 'PH'), '<FORMULA>': ('ph.formula', 'PH'), '<CODE>': ('ph.code', 'PH')}
IRR = {'hath':'has','doth':'does','saith':'says','hast':'have','hadst':'had','didst':'did','dost':'do','wast':'was','wert':'were','wilt':'will','shalt':'shall','canst':'can','mayest':'may','mightest':'might','couldest':'could','wouldest':'would','shouldest':'should','thou':'you','thee':'you','ye':'you','thy':'your','thine':'your','thyself':'yourself','unto':'to','spake':'spoke','begat':'fathered','art':'are','sayest':'say','seest':'see','bare':'bore','brake':'broke','sware':'swore','builded':'built','shew':'show','shewed':'showed','shewn':'shown','LORD':'Lord','gat':'got','holpen':'helped','drave':'drove','clave':'clung','wherefore':'why','thither':'there','hither':'here','whither':'where','yea':'yes','nay':'no'}
PRON = {'1sg.nom':'i','1sg.acc':'me','1sg.gen':'my mine','1pl.nom':'we','1pl.acc':'us','1pl.gen':'our ours','2sg.nom':'thou','2sg.acc':'thee','2sg.gen':'thy thine','2pl.nom':'ye','2pl.acc':'you','2pl.gen':'your yours','3sg.nom':'he she','3sg.acc':'him','3sg.gen':'his her hers','3sg.n':'it','3pl.nom':'they','3pl.acc':'them','3pl.gen':'their theirs'}
FN = [('fn.person', None), ('fn.det','the a an this that these those such same'),
      ('fn.link','and but or nor for because if though although lest than as so therefore wherefore neither either whether yet also moreover howbeit nevertheless notwithstanding until till while whiles whilst except'),
      ('fn.space','in on upon at by from into out over under above below beneath before behind between among amongst within without through throughout toward against beside besides about around round after off up down along nigh near here there hither thither hence thence'),
      ('fn.role','of to unto with concerning according'),
      ('fn.modal','shall shalt will wilt may mayest might mightest can canst could couldest would wouldest should shouldest must let ought'),
      ('fn.be','be is are am was were been being art wast wert'), ('fn.have','have hath hast had hadst having'),
      ('fn.do','do doth dost did didst doeth done'), ('fn.neg','not no none never nothing nought neither nay cannot'),
      ('fn.wh','who whom whose which what when where why how whosoever whatsoever whoso wherein whereof whereby whither whence wheresoever whithersoever'),
      ('fn.time','then now when again ever still already once always'),
      ('fn.quant','all any every each many much more most some few both other another one two three four five six seven eight nine ten eleven twelve twenty thirty forty fifty sixty seventy eighty ninety hundred thousand first second third fourth fifth sixth seventh eighth ninth tenth'),
      ('fn.interj','o behold lo yea amen woe alas verily ah selah')]
FN_V1 = [('fn.indef','someone somebody anyone anybody everyone everybody something anything everything nobody'),
         ('fn.interj','oh okay ok yes hello hey please thanks hi wow'),
         ('fn.quant','several various enough less least fewer half dozen million billion zero others'),
         ('fn.link','unless whereas however thus'),
         ('fn.space','onto across beyond towards inside outside underneath via per'),
         ('fn.wh','whoever whatever whenever wherever whichever'),
         ('fn.neg',"n't"), ('fn.be',"'m 're"), ('fn.have',"'ve"), ('fn.modal',"'ll 'd")]
TITLES = set('mr mrs ms miss dr sir lord lady king queen president professor prof saint st general captain colonel senator governor judge rev father mother uncle aunt prince princess duke'.split())
CLITIC_HOSTS = set("it he she that there what who here where how this let i you we they".split())

class Classifier:
    def __init__(self, nltk_dir, archaic=False, v1=True, sense=None):
        self.archaic, self.v1 = archaic, v1
        self.sense = sense or ('majority' if v1 else 'first')
        d = os.path.join(nltk_dir, 'taggers/averaged_perceptron_tagger_eng/averaged_perceptron_tagger_eng.')
        tg = PerceptronTagger(load=False)
        tg.model.weights = json.load(open(d + 'weights.json')); tg.tagdict = json.load(open(d + 'tagdict.json'))
        tg.classes = set(json.load(open(d + 'classes.json'))); tg.model.classes = tg.classes
        self.tg = tg; self._lex = {}
        self.fn = {}; self.pron = {}
        for g, ws in PRON.items():
            for w in ws.split(): self.pron[w] = 'PRP.' + g
        if v1: self.pron['its'] = 'PRP.3sg.n.gen'
        for g, ws in FN:
            for w in (ws.split() if ws else self.pron): self.fn.setdefault(w, g)
        if v1:
            for g, ws in FN_V1:
                for w in ws.split(): self.fn.setdefault(w, g)
        self.name = set(); self.name_kind = {}

    # ---------- tokenisation of derived text (schema v1); Phase I streams arrive pre-tokenised
    def tokenize(self, text):
        out = []
        for m in re.finditer(r"<URL>|<FORMULA>|<CODE>|\d+(?:[.,]\d+)*|[^\W\d_]+(?:'[^\W\d_]+)*'?|[,;:.?!]", text):
            w = m.group(0)
            if self.v1 and "'" in w:
                lw = w.lower()
                n = re.fullmatch(r"(.+?)(n't)", lw)
                if n:
                    host = {'ca': 'can', 'wo': 'will', 'sha': 'shall', 'ai': 'am'}.get(n.group(1), n.group(1))
                    out += [w[:len(n.group(1))] if host == n.group(1) else host, "n't"]; continue
                c = re.fullmatch(r"(.+?)('m|'re|'ve|'ll|'d|'s)", lw)
                if c and (c.group(2) != "'s" or c.group(1) in CLITIC_HOSTS):
                    out += [w[:len(c.group(1))], c.group(2)]; continue
            out.append(w)
        return out

    def fold(self, w):
        if w in P or w in PH: return w
        if self.archaic and w == 'LORD': return 'LORD'
        return w.lower()

    # ---------- names: Phase I rule (capitalisation statistics over the fitting text)
    def fit_names(self, paragraphs):
        W = collections.Counter(); low = collections.Counter(); mid = collections.Counter(); title = collections.Counter()
        for ts in paragraphs:
            prev = None
            for w in ts:
                if w in P or w in PH or w[:1].isdigit(): prev = w; continue
                f = self.fold(w); W[f] += 1
                if w[0].islower(): low[f] += 1
                elif prev and prev not in P: mid[f] += 1
                if prev and prev.lower().rstrip('.') in TITLES and w[0].isupper(): title[f] += 1
                prev = w
        self.W = W
        name = {w for w in W if low[w] < .05 * W[w] and (mid[w] > 0 or (low[w] == 0 and not wn.synsets(w)))}
        if self.archaic: name |= {'LORD'}
        name -= {'i', 'o', "i'"}
        if self.v1: name -= set(self.fn) | set(self.pron) | {"n't", "'m", "'re", "'ve", "'ll", "'d", "'s"}
        self.name = name
        for w in name:
            kind = 'other'
            for s in wn.synsets(re.sub(r"'s?$", '', w)):
                if s.instance_hypernyms():
                    l = s.lexname()
                    if l in ('noun.person', 'noun.location') or (self.v1 and l == 'noun.group'):
                        kind = {'noun.person': 'person', 'noun.location': 'location', 'noun.group': 'organisation'}[l]; break
            if self.v1 and kind == 'other' and title[w] >= 1: kind = 'person'
            self.name_kind[w] = kind
        return name

    # ---------- archaic base forms (Phase I)
    def base(self, w):
        if not self.archaic: return w
        if w in IRR: return IRR[w]
        if w in self.name: return w
        for suf in ('eth', 'est'):
            if w.endswith(suf) and len(w) > 5 or w in ('goeth', 'doeth'):
                r = w[:-3]
                for c in (r, r + 'e', r[:-1] if len(r) > 2 and r[-1] == r[-2] else r, r[:-1] + 'y' if r.endswith('i') else r):
                    if wn.synsets(c, 'v'): return c
        return w
    def _s3(self, v):
        if v[-1] in 'sxz' or v[-2:] in ('sh', 'ch') or v[-1] == 'o': return v + 'es'
        if v[-1] == 'y' and v[-2] not in 'aeiou': return v[:-1] + 'ies'
        return v + 's'
    def mod(self, w):
        if w in P or w in PH: return w
        f = self.fold(w)
        if self.archaic:
            b = self.base(f)
            if f in IRR: return IRR[f]
            if f.endswith('eth') and b != f: return self._s3(b)
            if f.endswith('est') and b != f: return b
        return w if f in self.name else w.lower()

    def tag(self, tokens):
        return [t for _, t in self.tg.tag([self.mod(w) for w in tokens])]

    # ---------- classes
    def syn(self, w, t):
        if w in PH: return 'PH'
        if w[:1].isdigit(): return 'CD'
        if w in self.pron: return self.pron[w]
        if w.endswith('self') or w.endswith('selves'): return 'PRP.refl'
        if w in self.name: return 'NNP.gen' if "'" in w else 'NNP'
        if self.v1 and w in ("n't", "'m", "'re", "'ve", "'ll", "'d", "'s"): return {"n't": 'RB', "'s": 'VBZ'}.get(w, t if t not in P else 'VB')
        if "'" in w: return 'NN.gen'
        b = self.base(w)
        if self.archaic:
            if w in ('hath', 'doth', 'saith') or (w.endswith('eth') and b != w): return 'V.3sg.eth'
            if w in ('hast', 'hadst', 'didst', 'dost', 'wast', 'wert', 'wilt', 'shalt', 'canst', 'mayest', 'art') or (w.endswith('est') and b != w and not t.startswith('JJ')): return 'V.2sg.est'
        if t in ('VB', 'VBP'): return 'VB'
        if t in ('NNP', 'NN', 'FW', 'SYM', 'LS', '$', "''", '``', 'POS', '#'): return 'NN'
        if t in ('NNS', 'NNPS'): return 'NNS'
        if t in P or t in ('.', ',', ':'): return 'NN'
        return t
    def lex(self, w, pos):
        b = self.base(w).rstrip("'"); b = re.sub(r"'s$", '', b)
        key = (b, pos[:1])
        if key in self._lex: return self._lex[key]
        order = {'V': 'v', 'N': 'n', 'J': 'as', 'R': 'r'}.get(pos[:1], '')
        out = 'unknown'
        for p in list(order) + list('nvar'):
            s = wn.synsets(b, p)
            if not s: continue
            if self.sense == 'majority':
                c = collections.Counter()
                for x in s:
                    for l in x.lemmas():
                        if l.name().lower() == b.lower(): c[x.lexname()] += l.count()
                out = c.most_common(1)[0][0] if c and c.most_common(1)[0][1] > 0 else s[0].lexname()
            else: out = s[0].lexname()
            break
        self._lex[key] = out; return out
    def sem(self, w, t):
        if w in PH: return PH[w][0]
        if w[:1].isdigit(): return 'num'
        if self.v1 and w == "'s": return 'fn.be'
        if w in self.fn: return self.fn[w]
        if w.endswith('self') or w.endswith('selves'): return 'fn.person'
        if self.archaic and w in ('god', 'LORD', 'lord', 'jesus', 'christ', "god's", "LORD's", "lord's"): return 'name.divine'
        if w in self.name:
            if self.v1: return 'name.' + self.name_kind.get(w, 'other')
            for s in wn.synsets(re.sub(r"'s?$", '', w)):
                if s.instance_hypernyms():
                    l = s.lexname()
                    if l in ('noun.person', 'noun.location'): return 'name.' + l[5:]
            return 'name.other'
        return self.lex(w, t)
    def symbol(self, w, t): return (self.sem(w, t), self.syn(w, t))

    def suffix_tag(self, w):
        if w.endswith('ing'): return 'VBG'
        if w.endswith('ed'): return 'VBD'
        if w.endswith('ly'): return 'RB'
        if w.endswith('s') and not w.endswith('ss'): return 'NNS'
        return self.tg.tag([self.mod(w)])[0][1]
