import pandas as pd, numpy as np, xgboost as xgb, warnings; warnings.filterwarnings('ignore')
from sklearn.model_selection import KFold
from star import cols, y
X2=pd.read_pickle('curX2.pkl'); names=pd.read_pickle('cur_preds.pkl').Name.values
noz=[c for c in cols if not c.startswith('zL_') and not c.startswith('zY1_')]+['oo_tot','dc_tot','ens_tot']
X=X2[noz]
def oof_shap(i):
    C=[];P=[]
    for s in range(5):
        for tr,te in KFold(5,shuffle=True,random_state=s).split(X):
            if i in te:
                m=xgb.XGBRegressor(n_estimators=600,learning_rate=0.03,max_depth=4,subsample=0.8,colsample_bytree=0.6,min_child_weight=3,random_state=s).fit(X.iloc[tr],np.sqrt(y[tr]))
                C.append(m.get_booster().predict(xgb.DMatrix(X.iloc[[i]]),pred_contribs=True)[0])
    return np.mean(C,0)
for n in []:
    i=np.where(names==n)[0][0]; c=oof_shap(i); base=c[-1]; sq=base+c[:-1].sum()
    s=pd.Series(c[:-1],index=noz)
    # dollar attribution: sequential-free approx: share of (pred-base) in $ proportional to sqrt contribs
    tot=sq**2-base**2; d=s/ s.sum()*tot
    print(n,'avg',y[i],'OOF pred $',round(sq**2,1),'base $',round(base**2,1))
    print(pd.DataFrame({'$':d,'val':X.iloc[i]}).reindex(d.abs().sort_values(ascending=False).index).head(12).round(2).to_string())
# group check: young high-projection SPs
cp=pd.read_pickle('ens.pkl'); oof=cp.new.values
sp=(X2.pos_SP==1)&(X2.sY_tot>=800)
g=pd.DataFrame({'name':names,'avg':y,'oof':oof,'proj':X2.ens_tot,'age':X2.age,'n':X2.a_n})[sp]
g['gap']=g.oof-g.avg
#print(g.sort_values('proj',ascending=False).round(1).to_string())
#print( all SP>=800',g.gap.mean().round(2),' a_n<12 (short history):',g[g.n<12].gap.mean().round(2), 'n',(g.n<12).sum())
print('---compare')
grp={'2027 projections':['oo_tot','ens_tot','dc_tot','sY_tot','sY_pPTS','sY_IP','sY_GS','sY_pWAR','sY_Kbb','sY_pip','sY_hPTS','sY_PA','sY_hWAR','sY_ppa','sY_SV','sY_HLD'],
'Actual 2024-26 track record':['a1_PTS','a2_PTS','a3_PTS','a_wtd','a_max','a_n','a1_PA','a2_PA','a3_PA','a1_IP','a2_IP','a3_IP'],
'2026 projection':[c for c in noz if c.startswith('sY1_')],'Prospect pedigree':['fv_max','fv_last','t100'],'Age':['age']}
for n in ['Bryce Harper']:
    i=np.where(names==n)[0][0]; c=oof_shap(i); base=c[-1]; sq=base+c[:-1].sum(); s=pd.Series(c[:-1],index=noz); d=s/s.sum()*(sq**2-base**2)
    out={k:round(d[[x for x in v if x in d.index]].sum(),1) for k,v in grp.items()}; used=sum([v for v in grp.values()],[]); out['Other']=round(d[[x for x in d.index if x not in used]].sum(),1)
    print(n,'base',round(base**2,1),'->',round(sq**2,1),out)
