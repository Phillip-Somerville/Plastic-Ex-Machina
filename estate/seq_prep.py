"""Token streams for the stage A sequence models (education corpus v1, schema v1).

Stream: derived-text tokens of each paragraph followed by the boundary </p>; folds 0/1/2 = train/validation/test
by passage split. Vocabulary: punctuation, </p>, <unk>, then training word types by frequency; words unseen in
training map to <unk> in the literal input. Two symbol streams per token (type majority, occurrence), plus the
count resolver's prospective bits for each word given its symbol and the two preceding words.

Usage: python3 seq_prep.py NLTK_DIR CORPUS_JSONL OUT_NPZ
"""
import sys, os, json, math, collections, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
NL, CORPUS, OUT = sys.argv[1:4]
import nltk; nltk.data.path.insert(0, NL)
from classifier import Classifier, P, PH

rs = [json.loads(l) for l in open(CORPUS, encoding='utf-8')]
clf = Classifier(NL, archaic=False, v1=True)
paras = []
for r in rs:
    f = {'train': 0, 'validation': 1, 'test': 2}[r['split']]
    for p in r['derived'].split('\n\n'):
        ts = clf.tokenize(p)
        if ts: paras.append((f, ts))
clf.fit_names([ts for f, ts in paras if f == 0])
tags = [clf.tag(ts) for _, ts in paras]
maj = collections.defaultdict(collections.Counter)
for (f, ts), tg in zip(paras, tags):
    if f: continue
    for w, t in zip(ts, tg):
        if w not in P and w not in PH: maj[clf.fold(w)][t] += 1
ttag = {w: c.most_common(1)[0][0] for w, c in maj.items()}
SPECIAL = [',', ';', ':', '.', '?', '!', '</p>', '<unk>', '<URL>', '<FORMULA>', '<CODE>']
cnt = collections.Counter(clf.fold(w) for (f, ts) in paras if f == 0 for w in ts if w not in P and w not in PH)
vocab = SPECIAL + [w for w, _ in sorted(cnt.items(), key=lambda x: (-x[1], x[0]))]
vid = {w: i for i, w in enumerate(vocab)}; UNK = vid['<unk>']
syms = {}
def sid(z): return syms.setdefault(z, len(syms))
X, F, ZT, ZO, NOV = [], [], [], [], []
for (f, ts), tg in zip(paras, tags):
    for w, t in zip(ts, tg):
        if w in P or w in PH: x = vid[w]; zt = zo = sid(('punct', w) if w in P else PH[w]); nov = 0
        else:
            fw = clf.fold(w); x = vid.get(fw, UNK); nov = int(fw not in vid)
            zt = sid(clf.symbol(fw, ttag.get(fw) or clf.suffix_tag(fw))); zo = sid(clf.symbol(fw, t))
        X.append(x); F.append(f); ZT.append(zt); ZO.append(zo); NOV.append(nov)
    X.append(vid['</p>']); F.append(f); b = sid(('punct', '</p>')); ZT.append(b); ZO.append(b); NOV.append(0)
X, F, ZT, ZO, NOV = map(np.array, (X, F, ZT, ZO, NOV))
# word membership of type-majority symbols (for the control's within-class softmax): one class per word
V = len(vocab); clsT = np.zeros(V, np.int64); seen = np.zeros(V, bool)
for x, z in zip(X[F == 0], ZT[F == 0]): clsT[x] = z; seen[x] = True
for i in range(V):
    if not seen[i]: clsT[i] = sid(('special', vocab[i]))
# prospective count resolver: P(w | z, w-1, w-2), interpolated absolute discount backoff, training counts only
def resolver_bits(Z, D=0.75):
    c3 = collections.defaultdict(collections.Counter); c2 = collections.defaultdict(collections.Counter); c1 = collections.defaultdict(collections.Counter)
    idx = np.nonzero(F == 0)[0]
    for i in idx:
        p1 = X[i - 1] if i > 0 else -1; p2 = X[i - 2] if i > 1 else -1
        c1[Z[i]][X[i]] += 1; c2[(Z[i], p1)][X[i]] += 1; c3[(Z[i], p1, p2)][X[i]] += 1
    tot = lambda c: sum(c.values())
    out = np.zeros(len(X))
    for i in range(len(X)):
        p1 = X[i - 1] if i > 0 else -1; p2 = X[i - 2] if i > 1 else -1; w = X[i]
        b = c1.get(Z[i])
        if not b: out[i] = math.log2(1e5); continue
        p = b.get(w, 0) / tot(b)
        for c in (c2.get((Z[i], p1)), c3.get((Z[i], p1, p2))):
            if c:
                T_ = tot(c); p = D * len(c) / T_ * p + max(c.get(w, 0) - D, 0) / T_
        out[i] = -math.log2(max(p, 1e-5))
    return out
RT = resolver_bits(ZT); RO = resolver_bits(ZO)
np.savez(OUT, x=X, fold=F, zt=ZT, zo=ZO, novel=NOV, clsT=clsT, resT=RT, resO=RO, V=V, K=len(syms), unk=UNK)
json.dump(dict(vocab=vocab, symbols=[list(z) for z in syms]), open(OUT.replace('.npz', '_meta.json'), 'w'))
print('tokens', len(X), 'by fold', np.bincount(F), 'vocab', V, 'symbols', len(syms), 'novel test words %.4f' % NOV[F == 2].mean(),
      'type symbols used', len(set(ZT)), 'occurrence symbols used', len(set(ZO)))
