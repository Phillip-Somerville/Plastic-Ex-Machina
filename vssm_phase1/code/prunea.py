import json
d=json.load(open('out4/prune.json'));P=d['pts']
print('vocab strings (common to all models) %d bytes; word->tuple map %d bytes'%(d['vocab_bytes'],d['dict_map_bytes']))
def front(pts):
    pts=sorted(pts,key=lambda p:p['bytes']);f=[];b=99
    for p in pts:
        if p['bits']<b: f.append(p);b=p['bits']
    return f
groups={}
for p in P:
    g=p['m'].split(' r')[0]; groups.setdefault(g,[]).append(p)
F={g:front(v) for g,v in groups.items()}
budgets=[0.1e6,0.25e6,0.5e6,1e6,2e6,5e6,10e6,20e6,40e6]
print('%-12s'%'MB'+''.join('%8.2f'%(b/1e6) for b in budgets))
for g,f in F.items():
    row=[]
    for B in budgets:
        ok=[p['bits'] for p in f if p['bytes']<=B]; row.append('%8.3f'%min(ok) if ok else '%8s'%'—')
    print('%-12s'%g+''.join(row))
