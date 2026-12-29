# Cadence as its own channel: bits on boundary tokens vs word tokens, low-order models, split 0
import math, json
from lm import *
L=open('data/0/stream.txt').read().split(); stream=list(map(int,L[0::2])); F=list(map(int,L[1::2]))
syl=list(map(int,open('data/0/syl.txt').read().split())); nV=len(syl)
S={l.split()[0]:list(map(int,l.split()[1:])) for l in open('data/0/schemes.txt').read().split('\n')[1:] if l}
# boundary-only channel: is the next token a boundary (punct or verse end) or a word?
S['B']=[0,1,2,3,4,5,6]+[7]*(nV-7)
out={}
for name in ('B','P','SY'):
    cls=S[name]; K=len(set(cls))
    for o in (1,2,3):
        for cad in (False,True):
            tr=build(stream,F,cls,syl,o,cad,0); ev=build(stream,F,cls,syl,o,cad,2)
            km=KN([a for a,_,_,_ in tr],[b for _,b,_,_ in tr],K)
            lp=[-math.log2(km.p(a,b)) for a,b,_,_ in ev]
            bd=[l for l,(a,b,x,h) in zip(lp,ev) if x<7]; wd=[l for l,(a,b,x,h) in zip(lp,ev) if x>=7]
            out[f'{name} o{o} cad={cad}']=(sum(lp)/len(lp),sum(bd)/len(bd),sum(wd)/len(wd))
            print(name,o,cad,['%.4f'%v for v in out[f'{name} o{o} cad={cad}']],flush=True)
json.dump(out,open('cad.json','w'))
