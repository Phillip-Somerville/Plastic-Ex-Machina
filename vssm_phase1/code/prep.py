import re,collections,random,pickle,json,sys,os
import nltk
D=os.path.expanduser('~/nltk_data/corpora/');T=os.path.expanduser('~/nltk_data/taggers/')
raw=open(D+'gutenberg/bible-kjv.txt').read()
raw=raw[raw.index('1:1 In the beginning'):]
parts=re.split(r'(?<!\S)(\d+):(\d+)\s',raw)
verses=[];book=-1;pc=0
for i in range(1,len(parts),3):
    c,v,t=int(parts[i]),int(parts[i+1]),parts[i+2]
    if c==1 and v==1: book+=1
    # book title trails the last verse after a blank line run
    t=re.split(r'\n\s*\n\s*\n',t)[0] if '\n\n\n' in t else t
    t=t.strip().split('\n\n')[0]
    verses.append((book,c,v,' '.join(t.split())))
print('books',book+1,'verses',len(verses))
rx=re.compile(r"[A-Za-z]+(?:'[a-z]+|')?|[,;:.?!]")
P=set(',;:.?!')
toks=[]   # (surface)
for b,c,v,t in verses: toks.append(rx.findall(t))
def fold(w): return 'LORD' if w=='LORD' else w.lower()
W=collections.Counter(); low=collections.Counter(); mid=collections.Counter()
for ts in toks:
    prev=None
    for w in ts:
        if w not in P:
            f=fold(w);W[f]+=1
            if w[0].islower(): low[f]+=1
            elif prev and prev not in P: mid[f]+=1
        prev=w
print('word tokens',sum(W.values()),'types',len(W),'hapax',sum(1 for x in W.values() if x==1))
from nltk.corpus import wordnet as wn
name={w for w in W if low[w]<.05*W[w] and (mid[w]>0 or (low[w]==0 and not wn.synsets(w)))}|{'LORD'}
name-={'i','o','i\''}
print('names',len(name))
# ---------- archaic normalisation (for tools only; literal word never changes)
irr={'hath':'has','doth':'does','saith':'says','hast':'have','hadst':'had','didst':'did','dost':'do','wast':'was','wert':'were','wilt':'will','shalt':'shall','canst':'can','mayest':'may','mightest':'might','couldest':'could','wouldest':'would','shouldest':'should','thou':'you','thee':'you','ye':'you','thy':'your','thine':'your','thyself':'yourself','unto':'to','spake':'spoke','begat':'fathered','art':'are','sayest':'say','seest':'see','bare':'bore','brake':'broke','sware':'swore','builded':'built','shew':'show','shewed':'showed','shewn':'shown','LORD':'Lord','gat':'got','holpen':'helped','drave':'drove','clave':'clung','wherefore':'why','thither':'there','hither':'here','whither':'where','yea':'yes','nay':'no'}
from nltk.corpus import wordnet as wn
def base(w):
    if w in irr: return irr[w]
    if w in name: return w
    for suf in ('eth','est'):
        if w.endswith(suf) and len(w)>5 or w in('goeth','doeth'):
            r=w[:-3]
            for c in (r,r+'e',r[:-1] if len(r)>2 and r[-1]==r[-2] else r, r[:-1]+'y' if r.endswith('i') else r):
                if wn.synsets(c,'v'): return c
    return w
B={w:base(w) for w in W}
def s3(v):
    if v[-1] in 'sxz' or v[-2:] in('sh','ch') or v[-1]=='o': return v+'es'
    if v[-1]=='y' and v[-2] not in 'aeiou': return v[:-1]+'ies'
    return v+'s'
from nltk.tag.perceptron import PerceptronTagger
tg=PerceptronTagger(load=False)
d=T+'averaged_perceptron_tagger_eng/averaged_perceptron_tagger_eng.'
tg.model.weights=json.load(open(d+'weights.json'));tg.tagdict=json.load(open(d+'tagdict.json'));tg.classes=set(json.load(open(d+'classes.json')));tg.model.classes=tg.classes
def mod(w,f):
    if w in P: return w
    if f in irr: r=irr[f]
    elif f.endswith('eth') and B[f]!=f: r=s3(B[f])
    elif f.endswith('est') and B[f]!=f: r=B[f]
    else: r=w if f in name else w.lower()
    return r
tags=[]
for ts in toks: tags.append([t for _,t in tg.tag([mod(w,fold(w)) for w in ts])])
# ---------- syntactic
pron={}
for g,ws in {'1sg.nom':'i','1sg.acc':'me','1sg.gen':'my mine','1pl.nom':'we','1pl.acc':'us','1pl.gen':'our ours','2sg.nom':'thou','2sg.acc':'thee','2sg.gen':'thy thine','2pl.nom':'ye','2pl.acc':'you','2pl.gen':'your yours','3sg.nom':'he she','3sg.acc':'him','3sg.gen':'his her hers','3sg.n':'it','3pl.nom':'they','3pl.acc':'them','3pl.gen':'their theirs'}.items():
    for w in ws.split(): pron[w]='PRP.'+g
for w in W:
    if w.endswith('self') or w.endswith('selves'): pron[w]='PRP.refl'
def syn_attr(w,t):
    if w in pron: return pron[w]
    if w in name: return 'NNP.gen' if "'" in w else 'NNP'
    if "'" in w: return 'NN.gen'
    if w in('hath','doth','saith') or(w.endswith('eth') and B[w]!=w): return 'V.3sg.eth'
    if w in('hast','hadst','didst','dost','wast','wert','wilt','shalt','canst','mayest','art') or (w.endswith('est') and B[w]!=w and not t.startswith('JJ')): return 'V.2sg.est'
    if t in('VB','VBP'): return 'VB'
    if t in('NNP','NN','FW','SYM','LS','$',"''",'``','POS','#'): return 'NN'
    if t in('NNS','NNPS'): return 'NNS'
    if t in P or t in('.',',',':'): return 'NN'
    return t
occ=collections.defaultdict(list)
for vi,(ts,tt) in enumerate(zip(toks,tags)):
    for w,t in zip(ts,tt):
        if w not in P: occ[fold(w)].append((vi,t))
iso={w:tg.tag([mod(w,w)])[0][1] for w in W}
def suffix(w):
    if w.endswith('ing'):return 'VBG'
    if w.endswith('ed'):return 'VBD'
    if w.endswith('ly'):return 'RB'
    if w.endswith('s') and not w.endswith('ss'):return 'NNS'
    return iso[w]
# ---------- semantic
fn={}
for g,ws in {'fn.person':' '.join(pron),'fn.det':'the a an this that these those such same','fn.link':'and but or nor for because if though although lest than as so therefore wherefore neither either whether yet also moreover howbeit nevertheless notwithstanding until till while whiles whilst except','fn.space':'in on upon at by from into out over under above below beneath before behind between among amongst within without through throughout toward against beside besides about around round after off up down along nigh near here there hither thither hence thence','fn.role':'of to unto with concerning according','fn.modal':'shall shalt will wilt may mayest might mightest can canst could couldest would wouldest should shouldest must let ought','fn.be':'be is are am was were been being art wast wert','fn.have':'have hath hast had hadst having','fn.do':'do doth dost did didst doeth done','fn.neg':'not no none never nothing nought neither nay cannot','fn.wh':'who whom whose which what when where why how whosoever whatsoever whoso wherein whereof whereby whither whence wheresoever whithersoever','fn.time':'then now when again ever still already once always','fn.quant':'all any every each many much more most some few both other another one two three four five six seven eight nine ten eleven twelve twenty thirty forty fifty sixty seventy eighty ninety hundred thousand first second third fourth fifth sixth seventh eighth ninth tenth','fn.interj':'o behold lo yea amen woe alas verily ah selah'}.items():
    for w in ws.split(): fn.setdefault(w,g)
def lex(w,pos):
    b=B[w].rstrip("'"); b=re.sub(r"'s$",'',b)
    order={'V':'v','N':'n','J':'as','R':'r'}.get(pos[0],'')
    for p in list(order)+list('nvar'):
        s=wn.synsets(b,p)
        if s: return s[0].lexname()
    return 'unknown'
def sem(w,t):
    if w in fn: return fn[w]
    if w in('god','LORD','lord','jesus','christ',"god's","LORD's","lord's"): return 'name.divine'
    if w in name:
        for s in wn.synsets(re.sub(r"'s?$",'',w)):
            if s.instance_hypernyms():
                l=s.lexname()
                if l in('noun.person','noun.location'): return 'name.'+l[5:]
        if w in('god','LORD','lord','jesus','christ'): return 'name.divine'
        return 'name.other'
    return lex(w,t)
# ---------- prosodic
cmu={}
for l in open(D+'cmudict/cmudict'):
    a=l.split()
    if a[0].lower() not in cmu: cmu[a[0].lower()]=[x[-1] for x in a[2:] if x[-1].isdigit()]
def heur(w):
    x=re.sub(r"'",'',w.lower()); x=re.sub(r'(?<=[^aeiouyl])e$|(?<=[^aeiouytd])ed$','',x)
    return max(1,len(re.findall(r'[aeiouy]+',x)))
nc=0
def pros(w):
    global nc
    l=w.lower(); st=None
    if l in cmu: st=cmu[l]
    elif l.rstrip("'") in cmu: st=cmu[l.rstrip("'")]
    elif w.endswith(('eth','est')) and B[w] in cmu and B[w]!=w: st=cmu[B[w]]+['0']
    if st: 
        nc+=1
        n=len(st); p=st.index('1')+1 if '1' in st else 0
        if n==1 and w in fn: p=0
        return min(n,5),str(p)
    return min(heur(w),5),'?'
PR={w:pros(w) for w in W}
print('stress known: types %.3f tokens %.3f'%(sum(PR[w][1]!='?' for w in W)/len(W),sum(W[w] for w in W if PR[w][1]!='?')/sum(W.values())))
# ---------- ids, stream
vocab=[*',;:.?!','</v>']+sorted(W,key=lambda w:(-W[w],w)); vid={w:i for i,w in enumerate(vocab)}
chap=[];cid={}
stream=[];ch=[]
for (b,c,v,t),ts in zip(verses,toks):
    k=cid.setdefault((b,c),len(cid))
    for w in ts+['</v>']:
        stream.append(vid[w if w in P or w=='</v>' else fold(w)]);ch.append(k)
    chap.append(k)
nch=len(cid)
# ---------- parallels: chapters sharing long verbatim runs
G=collections.defaultdict(set)
bych=collections.defaultdict(list)
for x,k in zip(stream,ch):
    if x>6: bych[k].append(x)
N=10
for k,s in bych.items():
    for i in range(len(s)-N+1): G[tuple(s[i:i+N])].add(k)
sh=collections.Counter()
for g,ks in G.items():
    if 1<len(ks)<=4:
        ks=sorted(ks)
        for i in range(len(ks)):
            for j in range(i): sh[(ks[j],ks[i])]+=1
links=collections.defaultdict(set);nl=0
for (a,b),n in sh.items():
    if n>=15: links[a].add(b);links[b].add(a);nl+=1
inv={v:k for k,v in cid.items()}
print('parallel links',nl,'e.g.',[(inv[a],inv[b],n) for (a,b),n in sh.most_common(6)])
size=collections.Counter(ch);tot=len(ch)
def comp(ks):
    S=set(ks);Q=list(ks)
    while Q:
        for y in links[Q.pop()]:
            if y not in S:S.add(y);Q.append(y)
    return S
for sp in range(3):
    r=random.Random(100+sp); fl={}
    for nm in(2,1):
        n=0
        while n<.1*tot:
            a=r.randrange(nch-5); blk=comp([k for k in range(a,a+5) if inv[k][0]==inv[a][0]])
            if any(k in fl for k in blk): continue
            for k in blk: fl[k]=nm;n+=size[k]
    F=[fl.get(k,0) for k in ch]
    tr=set()
    for g,ks in G.items():
        if any(fl.get(k,0)==0 for k in ks): tr.add(g)
    te=[tuple(s[i:i+N]) for k,s in bych.items() if fl.get(k,0)==2 for i in range(len(s)-N+1)]
    trainv={vi for vi,k in enumerate(chap) if fl.get(k,0)==0}
    lab=[]
    for w in vocab[7:]:
        ts=collections.Counter(t for vi,t in occ[w] if vi in trainv)
        t=ts.most_common(1)[0][0] if ts else suffix(w)
        lab.append((w,sem(w,t),syn_attr(w,t),'%d.%s'%PR[w]))
    cnt=collections.Counter(F)
    print('split',sp,dict(cnt),'10-gram overlap of test with train %.4f'%(sum(g in tr for g in te)/len(te)))
    os.makedirs(f'data/{sp}',exist_ok=True)
    pickle.dump(dict(lab=lab,F=F),open(f'data/{sp}/p.pkl','wb'))
    with open(f'data/{sp}/stream.txt','w') as f:
        for x,y in zip(stream,F): f.write(f'{x} {y}\n')
    with open(f'data/{sp}/brown.in','w') as f:
        cur=[]
        for x,y in zip(stream,F):
            if y: 
                continue
            if x==6: f.write(' '.join(cur+['</v>'])+'\n');cur=[]
            else: cur.append(vocab[x])
syl=[0]*7+[PR[w][0] for w in vocab[7:]]
pickle.dump(dict(vocab=vocab,W=W,name=name,syl=syl,inv=inv),open('data/common.pkl','wb'))
for i in(1,2,3): 
    c=collections.Counter(l[i] for l in lab);print(len(c),c.most_common(60))
print([l for l in lab if l[0] in('god','israel','LORD','david','jerusalem','moses','oshea','hath','begat','saith','goeth','ark')])
r=random.Random(7)
print(r.sample(lab,40))
