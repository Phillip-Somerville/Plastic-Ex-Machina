import json,glob,collections,statistics as st
D=11686  # dictionary: one (word -> tuple, count) entry per type seen in training
pts=collections.defaultdict(list)
for f in glob.glob('out/*.json'):
    for k,v in json.load(open(f)).items():
        if '.' in k or 'cad' in k: continue
        for o,ru in v['runs'].items():
            if k=='LIT': pts[(k,o,'-')].append((ru['2'],ru['pred_entries'],ru['pred_entries']))
            else:
                for r in (0,1,2):
                    rent=v['res'][f'entries_{r}']; rent=D if r==0 else rent+D
                    pts[(k,o,r)].append((ru['2']+v['res'][f'2_{r}'],ru['pred_entries'],ru['pred_entries']+rent))
rows=sorted(((st.mean(b for b,_,_ in v),st.mean(p for _,p,_ in v),st.mean(t for _,_,t in v),k) for k,v in pts.items()),key=lambda r:r[2])
best=9;print('%-16s %8s %10s %10s %s'%('model','bits','learned','total','pareto'))
for b,p,t,k in rows:
    fr=b<best; best=min(best,b)
    print('%-16s %8.3f %10d %10d %s'%(' '.join(map(str,k)),b,p,t,'*' if fr else ''))
