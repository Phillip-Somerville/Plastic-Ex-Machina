import numpy as np, math, json, lzma, sys
from lm2 import *
sp=int(sys.argv[1]) if len(sys.argv)>1 else 0
L=open(f'data/{sp}/stream.txt').read().split(); stream=list(map(int,L[0::2])); F=list(map(int,L[1::2]))
syl=list(map(int,open(f'data/{sp}/syl.txt').read().split())); nV=len(syl)
S={l.split()[0]:list(map(int,l.split()[1:])) for l in open(f'data/{sp}/schemes.txt').read().split('\n')[1:] if l}
BOS=nV
out={}
for fold in (0,1,2):
    X=[];CAD=[];TGT=[];prevF=None;since=0
    for x,f in zip(stream,F):
        if f!=prevF:
            if f==fold: X.append(BOS);CAD.append(0);TGT.append(0)
            prevF=f;since=0
        if f==fold:
            X.append(x); since=0 if x<7 else since+syl[x]; CAD.append(cadbin(since)); TGT.append(1)
    # TGT[i]=1 means X[i] is a real token (predicted from X[:i]); BOS is never a target
    out[f'x{fold}']=np.array(X,np.int32); out[f'cad{fold}']=np.array(CAD,np.int8); out[f'tgt{fold}']=np.array(TGT,np.int8)
for name in ('SY','SY.brown'):
    cls=S[name]; out['cls_'+name]=np.array(cls,np.int32)
    tr=tokens(stream,F,cls,syl,0,nV)
    import time; t0=time.time(); rs=Resolver(cls,nV,[(t[0],t[3]) for t in tr],2); out['build_s_'+name]=np.array(time.time()-t0)
    for fold in (1,2):
        ev=tokens(stream,F,cls,syl,fold,nV)
        lp=np.array([math.log2(rs.p(t[0],t[3])) for t in ev])
        full=np.zeros(len(out[f'x{fold}'])); full[out[f'tgt{fold}']==1]=lp
        out[f'res_{name}_{fold}']=full
        print(name,fold,'resolver bits %.4f'%(-lp.mean()),flush=True)
    rr=rs.pack(); out['meta_'+name]=np.array([rs.packed_bytes(),len(lzma.compress(rr,preset=6))])
# order-6 literal count model: per-token word probabilities for the symmetric memory control
lit=list(range(nV)); tr=tokens(stream,F,lit,syl,0,nV)
t0=time.time(); km=KN([ctx(t,'L',6,False) for t in tr],[t[3] for t in tr],nV); out['build_s_kn6']=np.array(time.time()-t0)
out['kn6_entries']=np.array(km.n_entries()); out['kn6_bytes']=np.array(km.packed_bytes())
for fold in (1,2):
    ev=tokens(stream,F,lit,syl,fold,nV); full=np.zeros(len(out[f'x{fold}'])); full[out[f'tgt{fold}']==1]=[math.log2(km.p(ctx(t,'L',6,False),t[3])) for t in ev]
    out[f'kn6_{fold}']=full; print('kn6',fold,-full[out[f'tgt{fold}']==1].mean(),flush=True)
np.savez(f'nn/data{sp}.npz',**out)
print({k:v.shape for k,v in out.items()})
