# normalisation and decomposition checks on split 0
import random, math
from lm import *
L=open('data/0/stream.txt').read().split(); stream=list(map(int,L[0::2])); F=list(map(int,L[1::2]))
syl=list(map(int,open('data/0/syl.txt').read().split())); nV=len(syl)
S={l.split()[0]:list(map(int,l.split()[1:])) for l in open('data/0/schemes.txt').read().split('\n')[1:] if l}
cls=S['SY']; K=len(set(cls))
trn=build(stream,F,cls,syl,3,True,0); ev=build(stream,F,cls,syl,3,True,2)
km=KN([a for a,_,_,_ in trn],[b for _,b,_,_ in trn],K)
rs=Resolver(cls,range(nV),[(hw,w) for _,_,w,hw in trn],1)
lit=list(range(nV)); trl=build(stream,F,lit,syl,3,False,0); evl=build(stream,F,lit,syl,3,False,2)
kl=KN([a for a,_,_,_ in trl],[b for _,b,_,_ in trl],nV)
r=random.Random(0)
for i in r.sample(range(len(ev)),4):
    a,_,_,hw=ev[i]
    tot=sum(km.p(a,cls[w])*rs.p(hw,w) for w in range(nV))
    totc=sum(km.p(a,c) for c in range(K))
    totl=sum(kl.p(evl[i][0],w) for w in range(nV))
    print(f'sum P(word)={tot:.6f}  sum P(tuple)={totc:.6f}  literal sum={totl:.6f}')
# decomposition identity on a sample
d=[-math.log2(km.p(a,b)*rs.p(hw,w))-(-math.log2(km.p(a,b))-math.log2(rs.p(hw,w))) for a,b,w,hw in ev[:2000]]
print('max decomposition error',max(map(abs,d)))
