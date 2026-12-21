import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
from feats import norm
b=pd.read_csv('data27/bullpen.csv'); b['nn']=b.player_name.map(norm)
print(b.groupby(['snapshot_date','snapshot_type']).size().tail(12))
B=pd.read_pickle('bt.pkl'); B['nn']=B.player_name.map(norm)
snaps={2023:'2023-02-01',2025:'2024-11-07',2026:'2026-01-05'}
out=[]
for Y,sd in snaps.items():
    av=b[b.available_from_date<=sd]; last=av.snapshot_date.max(); s=av[av.snapshot_date==last]
    role=s.drop_duplicates('nn').set_index('nn').role
    x=B[B.Y==Y].copy(); x['role']=x.nn.map(role); x['snap']=last; out.append(x)
    print(Y,'role snapshot',last,'closers matched',(x.role=='primary_closer').sum())
R=pd.concat(out); r=R[R.role.notna()]
r['grp']=np.where(r.role=='primary_closer','Closer',np.where(r.role.isin(['next_in_line','second_in_line']),'Next in line','Other bullpen'))
print(r.groupby('grp').agg(n=('sur','size'),price=('price','mean'),model=('pred','mean'),value=('value','mean'),surplus=('sur','mean'),gap=('gap','mean')).round(2))
print(r.groupby(['Y','grp']).sur.mean().unstack().round(2))
# controlling for model gap: residual surplus
A=np.c_[np.ones(len(r)),r.gap,(r.grp=='Closer').astype(float),r.price]
c=np.linalg.lstsq(A,r.sur,rcond=None)[0]; res=r.sur-A@c; s2=(res**2).sum()/(len(r)-4); se=np.sqrt(np.diag(s2*np.linalg.inv(A.T@A)))
print('closer coef (surplus, after model gap & price): %.2f se %.2f'%(c[2],se[2]))
# does market price closers above the model?
print('price - model by grp'); print(r.groupby(['Y','grp']).apply(lambda d:(d.price-d.pred).mean()).unstack().round(2))
