import random, math
from lm2 import *
import lm
L=open('data/0/stream.txt').read().split(); stream=list(map(int,L[0::2])); F=list(map(int,L[1::2]))
syl=list(map(int,open('data/0/syl.txt').read().split())); nV=len(syl)
S={l.split()[0]:list(map(int,l.split()[1:])) for l in open('data/0/schemes.txt').read().split('\n')[1:] if l}
cls=S['SY']; K=len(set(cls))
tr=tokens(stream,F,cls,syl,0,nV); ev=tokens(stream,F,cls,syl,2,nV)
r=random.Random(0); smp=r.sample(ev,3)
for hist,target,cut,cad in [('L','S',1,True),('L','S',3,False),('S','L',1,True),('M','L',5,False),('L','L',4,True)]:
    nY=nV if target=='L' else K
    km=KN([ctx(t,hist,4,cad) for t in tr],[t[3] if target=='L' else t[4] for t in tr],nY,cut); km.index()
    rs=Resolver(cls,nV,[(t[0],t[3]) for t in tr],2,cut); rs.index()
    for t in smp:
        c=ctx(t,hist,4,cad)
        v,ops=km.dist(c)
        assert abs(v[t[3] if target=='L' else t[4]]-km.p(c,t[3] if target=='L' else t[4]))<1e-12
        if target=='S':
            tot=sum(v[g]*rs.p(t[0],w) for g in range(K) for w in rs.members[g])
            m,pv,_=rs.dist(t[0],t[4]); assert abs(pv[list(m).index(t[3])]-rs.p(t[0],t[3]))<1e-12
            print(hist,target,'cut',cut,'cad',cad,'sum P(tuple)=%.9f sum P(word)=%.9f members sum=%.9f'%(v.sum(),tot,pv.sum()))
        else: print(hist,target,'cut',cut,'cad',cad,'sum P(word)=%.9f'%v.sum())
# unpruned lm2 agrees with lm.py
o=lm.KN([ctx(t,'S',3,False) for t in tr],[t[4] for t in tr],K); n=KN([ctx(t,'S',3,False) for t in tr],[t[4] for t in tr],K)
print('max diff vs original', max(abs(o.p(ctx(t,'S',3,False),t[4])-n.p(ctx(t,'S',3,False),t[4])) for t in ev[:3000]))
print('M ctx example', ctx(ev[100],'M',4,True), 'L', ctx(ev[100],'L',4,False), 'S', ctx(ev[100],'S',4,False))
