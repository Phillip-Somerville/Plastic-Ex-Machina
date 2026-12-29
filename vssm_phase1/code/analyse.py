import json,glob,statistics as st,collections
R=collections.defaultdict(dict)
for f in glob.glob('out/*.json'):
    sp=int(f.split('/')[1].split('_')[0])
    for k,v in json.load(open(f)).items(): R[k][sp]=v
V=12845
def best(v):
    o=min(v['runs'],key=lambda o:v['runs'][o]['1']); return o
rows={}
for k,d in R.items():
    xs=[]
    for sp,v in d.items():
        o=best(v); ru=v['runs'][o]
        x=dict(o=int(o),sym=ru['2'],pred=ru['pred_entries'],K=v['amb']['K'],amb=v['amb'])
        if v['res']:
            for r in (0,1,2): x[f'res{r}']=v['res'][f'2_{r}']; x[f'rent{r}']=v['res'][f'entries_{r}']
        xs.append(x)
    rows[k]=xs
def m(k,f): 
    a=[x[f] for x in rows[k]]; return st.mean(a),(st.stdev(a) if len(a)>1 else 0),len(a)
print('%-12s %4s %6s %7s %13s %13s %13s %13s %8s'%('scheme','K','ord','sym','tot(dict)','tot(rank1)','tot(rank2)','res0','predEnt'))
for k in sorted(rows,key=lambda k:(k.split('.')[0],k)):
    s=m(k,'sym');o=st.mean(x['o'] for x in rows[k])
    if 'res0' in rows[k][0]:
        t=[m2 for m2 in [[x['sym']+x[f'res{r}'] for x in rows[k]] for r in (0,1,2)]]
        f=lambda a:'%.3f±%.3f'%(st.mean(a),st.stdev(a) if len(a)>1 else 0)
        print('%-12s %4d %6.1f %7.3f %13s %13s %13s %13s %8d n=%d'%(k,rows[k][0]['K'],o,s[0],f(t[0]),f(t[1]),f(t[2]),f([x['res0'] for x in rows[k]]),st.mean(x['pred'] for x in rows[k]),s[2]))
    else: print('%-12s %4d %6.1f %7.3f±%.3f %43s %8d n=%d'%(k,V,o,s[0],s[1],'',st.mean(x['pred'] for x in rows[k]),s[2]))
print()
for k in ('S','Y','P','SY','SYP','S.brown','SY.brown','SYP.brown'):
    if k in rows: a=rows[k][0]['amb']; print(k,{q:round(w,3) for q,w in a.items()}, 'resent',rows[k][0].get('rent0'),rows[k][0].get('rent1'),rows[k][0].get('rent2'))
json.dump(rows,open('summary.json','w'))
