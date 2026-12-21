import pandas as pd, numpy as np, xgboost as xgb
from sklearn.model_selection import KFold
from sklearn.isotonic import IsotonicRegression
X=pd.read_pickle('curX.pkl').drop(columns=['OttoneuID']); cp=pd.read_pickle('cur_preds.pkl'); y=cp.y.values
cols=[c for c in X if c not in ('h_p90','h_spread','p_p90','p_spread','adp')]
def mk(s,**k): 
    d=dict(n_estimators=600,learning_rate=0.03,max_depth=4,subsample=0.8,colsample_bytree=0.6,min_child_weight=3,random_state=s); d.update(k); return xgb.XGBRegressor(**d)
def run(Xc, pw=0.5, calib=None, seeds=(0,1,2), **k):
    P=np.zeros((len(seeds),len(y)))
    for i,s in enumerate(seeds):
        for tr,te in KFold(5,shuffle=True,random_state=s).split(Xc):
            m=mk(s,**k).fit(Xc.iloc[tr],y[tr]**pw); pte=np.clip(m.predict(Xc.iloc[te]),0.5,None)**(1/pw)
            if calib:
                # inner OOF on train to fit calibration
                inner=np.zeros(len(tr))
                for a,b in KFold(4,shuffle=True,random_state=s+9).split(tr):
                    mi=mk(s,**k).fit(Xc.iloc[tr[a]],y[tr[a]]**pw); inner[b]=np.clip(mi.predict(Xc.iloc[tr[b]]),0.5,None)**(1/pw)
                if calib=='iso':
                    ir=IsotonicRegression(out_of_bounds='clip').fit(inner,y[tr]); pte=ir.predict(pte)
                else:  # piecewise linear stretch above knot
                    kn=15; A=np.c_[inner,np.clip(inner-kn,0,None)]; coef=np.linalg.lstsq(np.c_[np.ones(len(A)),A],y[tr],rcond=None)[0]
                    pte=coef[0]+coef[1]*pte+coef[2]*np.clip(pte-kn,0,None)
            P[i,te]=pte
    p=P.mean(0); r2=1-((y-p)**2).sum()/((y-y.mean())**2).sum()
    return p, r2
for nm,kw in [('sqrt',{}),('raw',dict(pw=1.0)),('pow.75',dict(pw=0.75)),('sqrt deeper',dict(max_depth=6,n_estimators=900)),
              ('sqrt+iso',dict(calib='iso')),('sqrt+stretch',dict(calib='lin')),('raw+stretch',dict(pw=1.0,calib='lin'))]:
    for feat,cc in [('noADP',cols),('ADP',cols+['adp'])]:
        p,r2=run(X[cc],**kw); st=y>=30
        print(f'{nm:14s} {feat:6s} R2$ {r2:.3f} MAE {np.abs(y-p).mean():.2f} star {(y-p)[st].mean():+.2f} starMAE {np.abs(y-p)[st].mean():.2f} 10-30 {(y-p)[(y>=10)&(y<30)].mean():+.2f}',flush=True)
