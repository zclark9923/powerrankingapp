import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
from feats import *
B=pd.read_pickle('bt.pkl')
# closer tag: projected SV in Steamer Y
sv=proj[(proj.sys=='s')].set_index(['pid','year'])
B['pSV']=[sv.SV.get((p,y),np.nan) if (p,y) in sv.index else np.nan for p,y in zip(B.pid,B.Y)]
B['pIP']=[sv.IP.get((p,y),np.nan) if (p,y) in sv.index else np.nan for p,y in zip(B.pid,B.Y)]
B['pGS']=[sv.GS.get((p,y),np.nan) if (p,y) in sv.index else np.nan for p,y in zip(B.pid,B.Y)]
B['pPA']=[sv.PA.get((p,y),np.nan) if (p,y) in sv.index else np.nan for p,y in zip(B.pid,B.Y)]
pit=B.pIP.fillna(0)>B.pPA.fillna(0)/4
B['role']=np.where(~pit,'Hitter',np.where(B.pGS.fillna(0)>=8,'SP',np.where(B.pSV.fillna(0)>=15,'Closer (15+ proj SV)','Other RP')))
B3=B[B.price>=3]
print(B3.groupby('role').agg(n=('sur','size'),price=('price','mean'),pred=('pred','mean'),value=('value','mean'),surplus=('sur','mean'),gap=('gap','mean')).round(2))
print(B3.groupby(['Y','role']).sur.mean().unstack().round(2))
# within closers, does price above model predict loss?
c=B3[B3.role.str.startswith('Closer')]; print('closer slope',np.polyfit(c.gap,c.sur,1)[0].round(2), 'n',len(c))
# age
