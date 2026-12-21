import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
from feats import proj, act
B=pd.read_pickle('bt.pkl')
pr=proj[proj.sys=='s'].set_index(['pid','year'])
B['ptot']=[ (pr.hPTS.get((p,y),0) if not pd.isna(pr.hPTS.get((p,y),0)) else 0)+(pr.pPTS.get((p,y),0) if not pd.isna(pr.pPTS.get((p,y),0)) else 0) if (p,y) in pr.index else np.nan for p,y in zip(B.pid,B.Y)]
a=act.copy(); a['q']=(a.PA>=200)|(a.IP>=50)
def nq(p,Y): x=a[(a.pid==p)&(a.Season<Y)]; return int(x.q.sum())
B=B[B.Y.isin([2025,2026])].copy(); B['nq']=[nq(p,Y) for p,Y in zip(B.pid,B.Y)]
B['short']=B.nq<=1
B['strong']=B.ptot>=650
for nm,g in [('short + strong proj',B[B.short&B.strong]),('established + strong proj',B[~B.short&B.strong]),('short, weaker proj',B[B.short&~B.strong&(B.ptot>=400)])]:
    print(nm,'n',len(g),'price %.1f model %.1f value %.1f | value-price %+.2f value-model %+.2f'%(g.price.mean(),g.pred.mean(),g.value.mean(),(g.value-g.price).mean(),(g.value-g.pred).mean()))
    for yy in [2025,2026]:
        d=g[g.Y==yy]; print('   %d: n=%d v-p %+.1f v-m %+.1f hit(v>p) %.0f%%'%(yy,len(d),(d.value-d.price).mean(),(d.value-d.pred).mean(),100*(d.value>d.price).mean()))
s=B[B.short&B.strong].sort_values('ptot',ascending=False)
print(s[['player_name','Y','nq','ptot','price','pred','value']].round(1).head(25).to_string())
B.to_pickle('bt_brk.pkl')
