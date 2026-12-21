import pandas as pd, numpy as np, xgboost as xgb, warnings; warnings.filterwarnings('ignore')
from star import cols, y
from feats import act
X2=pd.read_pickle('curX2.pkl'); names=pd.read_pickle('cur_preds.pkl').Name.values
av=pd.read_pickle('av.pkl'); av=av[av.Name!='Shohei Ohtani'].reset_index(drop=True)
noz=[c for c in cols if not c.startswith('zL_') and not c.startswith('zY1_')]+['oo_tot','dc_tot','ens_tot']
X=X2[noz].copy()
a=act.copy(); a['q']=(a.PA>=200)|(a.IP>=50); nq=a[a.Season<2027].groupby('pid').q.sum()
X2['nq']=av.pid.map(nq).fillna(0).values
elig=(X2.nq<=2)&(X2.ens_tot>=650)&(X2.age<=27)
print('eligible',elig.sum()); 
# as-if established: replace history with projection-consistent values
Xa=X.copy(); e=elig.values
ens=X2.ens_tot
for c in ['a1_PTS','a2_PTS','a3_PTS','a_wtd','a_max']: Xa.loc[e,c]=ens[e]
Xa.loc[e,'a_n']=12; Xa.loc[e,'sY1_tot']=ens[e]
ishit=X2.sY_hPTS.fillna(0)>=X2.sY_pPTS.fillna(0)
for c,src in [('sY1_hPTS','sY_hPTS'),('sY1_pPTS','sY_pPTS'),('sY1_PA','sY_PA'),('sY1_IP','sY_IP'),('sY1_GS','sY_GS'),('sY1_hWAR','sY_hWAR'),('sY1_pWAR','sY_pWAR'),('sY1_Kbb','sY_Kbb')]:
    if c in Xa: Xa.loc[e,c]=X2.loc[e,src]
for c,src in [('a1_PA','sY_PA'),('a2_PA','sY_PA'),('a3_PA','sY_PA'),('a1_IP','sY_IP'),('a2_IP','sY_IP'),('a3_IP','sY_IP')]:
    if c in Xa: Xa.loc[e,c]=X2.loc[e,src]
P=np.zeros(len(X))
for s in range(5):
    m=xgb.XGBRegressor(n_estimators=600,learning_rate=0.03,max_depth=4,subsample=0.8,colsample_bytree=0.6,min_child_weight=3,random_state=s).fit(X,np.sqrt(y))
    P+=m.predict(Xa)**2/5
ens_p=pd.read_pickle('ens.pkl'); base=ens_p.new.values
asif=np.where(e,P,base)
r=pd.DataFrame({'name':names,'model':base,'asif':asif,'proj':X2.ens_tot,'age':X2.age,'nq':X2.nq})[e]
r['gap']=r.asif-r.model
print(r.sort_values('proj',ascending=False).round(1).to_string()); print('mean gap',r.gap.mean().round(2),'median',r.gap.median().round(2))
pd.DataFrame({'name':names,'asif':asif,'elig':e}).to_pickle('asif.pkl')
