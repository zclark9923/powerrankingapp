import pandas as pd, numpy as np, xgboost as xgb
from sklearn.model_selection import KFold
from feats import *
av=pd.read_pickle('av.pkl')
av=av[av.Name!='Shohei Ohtani'].copy()
# map minors: if no major id in proj, try minor id
F=features(2027, pd.concat([av.pid, av.pid_min]))
X=F.reindex(av.pid).reset_index(drop=True); Xm=F.reindex(av.pid_min).reset_index(drop=True)
X=X.where(X.notna(), Xm)
X['age']=((pd.Timestamp('2027-04-01')-pd.to_datetime(av.bd)).dt.days/365.25).values
pos=av['Position(s)'].fillna('')
for p in ['C','1B','2B','SS','3B','OF','SP','RP','Util']: X['pos_'+p]=pos.str.split('/').apply(lambda l:p in l).astype(int).values
y=av['Avg Salary'].values
def cv(X, y, seeds=(0,1,2), extra=None, params=None):
    pr=np.zeros((len(seeds),len(y)))
    for i,s in enumerate(seeds):
        for tr,te in KFold(5,shuffle=True,random_state=s).split(X):
            m=xgb.XGBRegressor(n_estimators=600,learning_rate=0.03,max_depth=4,subsample=0.8,colsample_bytree=0.6,min_child_weight=3,random_state=s,**(params or {}))
            m.fit(X.iloc[tr],np.sqrt(y[tr])); pr[i,te]=m.predict(X.iloc[te])**2
    p=pr.mean(0); r2=1-((y-p)**2).sum()/((y-y.mean())**2).sum()
    lr=1-((np.log(y)-np.log(np.clip(p,1,None)))**2).sum()/((np.log(y)-np.log(y).mean())**2).sum()
    return p, r2, lr
if __name__=='__main__':
    noA=[c for c in X if c not in ('adp',)]
    base=[c for c in noA if c not in ('h_p90','h_spread','p_p90','p_spread')]
    out={}
    for nm,cols in [('base',base),('+ceiling',noA),('+adp',base+['adp']),('+both',list(X.columns))]:
        p,r2,lr=cv(X[cols],y); out[nm]=p
        star=(y>=30); print(nm, len(cols), f'R2$ {r2:.3f} log {lr:.3f} MAE {np.abs(y-p).mean():.2f} star shortfall {(y-p)[star].mean():+.2f} 10-30 {(y-p)[(y>=10)&(y<30)].mean():+.2f}')
    pd.DataFrame(out).assign(Name=av.Name.values,y=y,OttoneuID=av.OttoneuID.values).to_pickle('cur_preds.pkl')
    X.assign(OttoneuID=av.OttoneuID.values).to_pickle('curX.pkl')
