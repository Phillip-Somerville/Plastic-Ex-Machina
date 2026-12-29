import json
from lm2 import *
L=open('data/0/stream.txt').read().split(); stream=list(map(int,L[0::2])); F=list(map(int,L[1::2]))
syl=list(map(int,open('data/0/syl.txt').read().split())); nV=len(syl)
S={l.split()[0]:list(map(int,l.split()[1:])) for l in open('data/0/schemes.txt').read().split('\n')[1:] if l}
for name,target in (('LIT','L'),('SY','S')):
    cls=S[name] if name!='LIT' else list(range(nV)); K=len(set(cls))
    tr=tokens(stream,F,cls,syl,0,nV); te=tokens(stream,F,cls,syl,2,nV); va=tokens(stream,F,cls,syl,1,nV)
    for o in (6,7):
        km=KN([ctx(t,'L',o,False) for t in tr],[t[3] if target=='L' else t[4] for t in tr],nV if target=='L' else K)
        print(name,o,[round(H([km.p(ctx(t,'L',o,False),t[3] if target=='L' else t[4]) for t in e]),4) for e in (va,te)],flush=True)
