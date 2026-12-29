"""KJV regression for the classifier: Phase I settings must reproduce the frozen split labels exactly;
schema v1 settings (archaic on) are then compared label by label.
Usage: python3 kjv_regression.py NLTK_DIR PHASE1_DATA_DIR SPLIT OUT_PKL_FOR_V1"""
import sys, os, re, pickle, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
NL, DATA, SP, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
import nltk; nltk.data.path.insert(0, NL)
from classifier import Classifier, P
raw = open(os.path.join(NL, 'corpora/gutenberg/bible-kjv.txt')).read(); raw = raw[raw.index('1:1 In the beginning'):]
parts = re.split(r'(?<!\S)(\d+):(\d+)\s', raw); verses = []
for i in range(1, len(parts), 3):
    t = parts[i + 2]; t = re.split(r'\n\s*\n\s*\n', t)[0] if '\n\n\n' in t else t
    verses.append(' '.join(t.strip().split('\n\n')[0].split()))
rx = re.compile(r"[A-Za-z]+(?:'[a-z]+|')?|[,;:.?!]"); toks = [rx.findall(t) for t in verses]
st = [tuple(map(int, l.split())) for l in open(f'{DATA}/{SP}/stream.txt')]
vf = []; i = 0
for ts in toks: vf.append(st[i][1]); i += len(ts) + 1
assert i == len(st)
C = pickle.load(open(f'{DATA}/common.pkl', 'rb')); vocab = C['vocab']
frozen = pickle.load(open(f'{DATA}/{SP}/p.pkl', 'rb'))['lab']
def labels(clf):
    clf.fit_names(toks)
    occ = collections.defaultdict(collections.Counter)
    for ts, f in zip(toks, vf):
        tags = clf.tag(ts)
        if f != 0: continue
        for w, t in zip(ts, tags):
            if w not in P: occ[clf.fold(w)][t] += 1
    out = []
    for w in vocab[7:]:
        t = occ[w].most_common(1)[0][0] if occ[w] else clf.suffix_tag(w)
        out.append((w,) + clf.symbol(w, t))
    return out
p1 = labels(Classifier(NL, archaic=True, v1=False, sense='first'))
same = sum(a[:3] == b[:3] for a, b in zip(p1, frozen))
print(f'Phase I settings: {same}/{len(frozen)} labels identical to the frozen split-{SP} labels')
bad = [(a, b) for a, b in zip(p1, frozen) if a[:3] != b[:3]][:10]
for a, b in bad: print('  differs', a, b[:3])
v1 = labels(Classifier(NL, archaic=True, v1=True))
ch = collections.Counter(); W = C['W']
for a, b in zip(v1, frozen):
    if a[1] != b[1]: ch['semantic'] += W[a[0]]
    if a[2] != b[2]: ch['syntactic'] += W[a[0]]
tot = sum(W[w] for w in vocab[7:])
print('schema v1 (archaic on): token share with a changed semantic class %.4f, syntactic %.4f; symbols %d' % (ch['semantic'] / tot, ch['syntactic'] / tot, len({a[1:] for a in v1})))
pickle.dump(dict(lab=[(w, s, y, '0.0') for w, s, y in v1]), open(OUT, 'wb'))
