"""Stage C+ Addendum A item 3: remove disclosure of the original target from the instructional definitions.
Every token of a definition (correct and wrong) is checked against the target it would disclose: the target, its
regular inflections and possessive, the lemma names of its WordNet sense, and the derivationally related forms of
those lemmas (WordNet 3.0). Each match is replaced by the nonce (plural nonce for a plural match). The audit lists
every replacement (in a wrong definition, its source nonce too) and every remaining token sharing the target's first five letters, for inspection.
Usage: python3 audit_definitions.py NLTK T_ITEMS_IN T_ITEMS_OUT AUDIT_JSON
"""
import sys, json, re
NL, IN, OUT, AUD = sys.argv[1:5]
import nltk; nltk.data.path.insert(0, NL)
from nltk.corpus import wordnet as wn
items = [json.loads(l) for l in open(IN)]; by = {it['target']: it for it in items}
def plural(w): return w + ('es' if re.search(r'(s|x|z|ch|sh)$', w) else 's')
def disclosing(it):
    s = wn.synset(it['synset']); forms = {it['target']}
    for l in s.lemmas():
        forms.add(l.name().lower().replace('_', ' '))
        for d in l.derivationally_related_forms(): forms.add(d.name().lower().replace('_', ' '))
    out = set()
    for f in forms: out |= {f, plural(f), f + "'s"}
    return out
audit = []
def clean(text, it, label, nonce, nonce_pl):
    head, body = text.split(': ', 1); bad = disclosing(it) | ({it['nonce'], it['plural']} - {nonce, nonce_pl}); rep = []
    def sub(m):
        w = m.group(0); lw = w.lower()
        if lw in bad and lw not in (nonce, nonce_pl):
            new = nonce_pl if lw == it['plural'] else nonce if lw == it['nonce'] else nonce_pl if (lw.endswith('s') and lw[:-1] in bad or lw.endswith('es') and lw[:-2] in bad) else nonce
            rep.append((w, new)); return new
        return w
    body2 = re.sub(r"[A-Za-z][A-Za-z']*", sub, body)
    near = sorted({w for w in re.findall(r'[A-Za-z]+', body2) if w.lower()[:5] == it['target'][:5] and w.lower() not in (nonce, nonce_pl)})
    audit.append(dict(target=it['target'], which=label, replaced=rep, remaining_same_prefix=near, before=body, after=body2))
    return head + ': ' + body2
for it in items:
    it['definition'] = clean(it['definition'], it, 'correct', it['nonce'], it['plural'])
    src = by[it['wrong']['from_target']]
    it['wrong']['definition'] = clean(it['wrong']['definition'], src, 'wrong (as ' + src['target'] + ')', it['nonce'], it['plural'])
    it['definition_audit'] = 'Addendum A item 3: disclosing forms replaced by the nonce'
with open(OUT, 'w') as f:
    for it in items: f.write(json.dumps(it, ensure_ascii=False) + '\n')
json.dump(dict(rule=__doc__.split('\n')[1:5], entries=audit, replacements=sum(len(a['replaced']) for a in audit),
               definitions_changed=sum(1 for a in audit if a['replaced'])), open(AUD, 'w'), indent=1, ensure_ascii=False)
print(json.dumps([a for a in audit if a['replaced'] or a['remaining_same_prefix']], indent=1, ensure_ascii=False))
