import pickle,random,math,collections,glob,sys
C=pickle.load(open('data/common.pkl','rb'));V=C['vocab'];n=len(V)
stage=sys.argv[1]
for sp in range(3):
    p=pickle.load(open(f'data/{sp}/p.pkl','rb'));L=p['lab']
    st=[l.split() for l in open(f'data/{sp}/stream.txt')]
    tc=collections.Counter(int(a) for a,b in st if b=='0')
    pr={'S':(1,),'Y':(2,),'P':(3,),'SY':(1,2),'SYP':(1,2,3)}
    out={}
    for k,ix in pr.items():
        d={};out[k]=[d.setdefault(tuple(l[i] for i in ix),len(d)) for l in L]
    if stage=='k': print(sp,*[len(set(out[k])) for k in('S','SY','SYP')]);continue
    for k in('S','SY','SYP'):
        K=len(set(out[k]))
        for seed in range(3):
            r=random.Random(seed*10+sp);x=out[k][:];r.shuffle(x);out[f'{k}.shuf{seed}']=x
            bins=collections.defaultdict(list)
            for i in range(len(L)): bins[int(math.log2(tc[i+7]+1)*2)].append(i)
            y=out[k][:]
            for b in bins.values():
                q=[y[i] for i in b];r.shuffle(q)
                for i,a in zip(b,q):y[i]=a
            out[f'{k}.strat{seed}']=y
        f=glob.glob(f'data/{sp}/br{k}/paths');d={};m={}
        if not f: continue
        for l in open(f[0]):
            a,w,c=l.rstrip('\n').split('\t');m[w]=d.setdefault(a,len(d))
        r=random.Random(sp);ks=sorted(set(m[w] for w in m if w in set(V[7:])))
        rm={c:i for i,c in enumerate(ks)}
        out[f"{k}.brown"]=[rm[m[w]] if w in m else len(ks) for w in V[7:]]
    with open(f'data/{sp}/schemes.txt','w') as f:
        f.write(f'{len(out)} {n}\n')
        for k,x in out.items():
            f.write(k+' '+' '.join(map(str,list(range(7))+[a+7 for a in x]))+'\n')
    open(f'data/{sp}/syl.txt','w').write(' '.join(map(str,C['syl'])))
