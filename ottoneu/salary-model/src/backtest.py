import pandas as pd, numpy as np, xgboost as xgb, warnings; warnings.filterwarnings('ignore')
from sklearn.model_selection import KFold
from feats import *
hist=pd.read_pickle('hist.pkl')
def match(snap, Y):
    h=hist[hist.snapshot_date==snap].copy(); h['nn']=h.player_name.map(norm)
    pr=proj[(proj.sys=='s')&(proj.year.isin([Y,Y-1]))][['pid','Name']].drop_duplicates('pid')
    names=pd.concat([pr.assign(nn=pr.Name.map(norm))[['pid','nn']], uni.assign(nn=uni.Name.map(norm),pid=uni.fg.where(uni.fg!='nan',uni.fgm))[['pid','nn']]]).drop_duplicates()
    cnt=names.groupby('nn').pid.nunique(); names=names[names.nn.map(cnt)==1].drop_duplicates('nn')
    h=h.merge(names,on='nn',how='left'); h=h[(h.duplicate_name_in_snapshot==0)&h.pid.notna()]
    h=h[h.player_name!='Shohei Ohtani']
    return h
def realized(Y, h):
    a=act[act.Season==Y].set_index('pid')
    d=h[['pid','average_salary']].copy(); d['pts']=d.pid.map(a.PTS).fillna(0)
    ip=d.pid.map(a.IP).fillna(0); pa=d.pid.map(a.PA).fillna(0); gs=d.pid.map(a.GS).fillna(0)
    d['grp']=np.where((ip>pa/4)&(ip>0), np.where(gs>=5,'SP','RP'),'H')
    # replacement = Nth best within group among ALL players that season (not just priced)
    allp=act[act.Season==Y].copy(); allp['grp']=np.where((allp.IP>allp.PA/4)&(allp.IP>0),np.where(allp.GS>=5,'SP','RP'),'H')
    N={'H':168,'SP':84,'RP':72}; rep={g:allp[allp.grp==g].PTS.nlargest(N[g]).min() for g in N}
    d['par']=d.pts-d.grp.map(rep)
    prices=np.sort(d.average_salary.values)[::-1]
    order=d.par.rank(ascending=False,method='first').astype(int)-1
    d['value']=prices[order.values]
    return d.value.values, rep
def fund_oof(X,y,seeds=(0,1,2)):
    P=np.zeros((len(seeds),len(y)))
    for i,s in enumerate(seeds):
        for tr,te in KFold(5,shuffle=True,random_state=s).split(X):
            m=xgb.XGBRegressor(n_estimators=500,learning_rate=0.03,max_depth=4,subsample=0.8,colsample_bytree=0.6,min_child_weight=3,random_state=s)
            m.fit(X.iloc[tr],np.sqrt(y[tr])); P[i,te]=np.clip(m.predict(X.iloc[te]),0.5,None)**2
    return P.mean(0)
res=[]; rows=[]
for snap,Y in [('2023-02-01',2023),('2024-11-07',2025),('2026-01-05',2026)]:
    h=match(snap,Y).reset_index(drop=True); y=h.average_salary.values
    F=features(Y,h.pid); X=F.reindex(h.pid).reset_index(drop=True).drop(columns=['adp','h_p90','h_spread','p_p90','p_spread'])
    X['age']=h.pid.map(uni.set_index(uni.fg.where(uni.fg!='nan',uni.fgm)).bd.groupby(level=0).first()).pipe(lambda s:(pd.Timestamp(f'{Y}-04-01')-pd.to_datetime(s)).dt.days/365.25).values
    pred=fund_oof(X,y); val,rep=realized(Y,h)
    r2=lambda p:1-((val-p)**2).sum()/((val-val.mean())**2).sum()
    gap=pred-y; sur=val-y
    beta=np.polyfit(gap,sur,1)[0]
    # optimal blend weight on model vs price
    ws=np.linspace(0,1,21); best=max(ws,key=lambda w:r2(w*pred+(1-w)*y))
    print(f'{snap}->{Y} n={len(y)} R2 fund_vs_price {1-((y-pred)**2).sum()/((y-y.mean())**2).sum():.3f} | realized value R2: price {r2(y):.3f} model {r2(pred):.3f} best blend w_model={best:.2f} {r2(best*pred+(1-best)*y):.3f} | slope surplus~gap {beta:.2f} repl {rep}')
    d=h[['player_name','pid']].assign(Y=Y,price=y,pred=pred,value=val,gap=gap,sur=sur)
    rows.append(d)
B=pd.concat(rows); B.to_pickle('bt.pkl')
B['gapb']=pd.cut(B.gap,[-99,-5,-2,2,5,99],labels=['model ≥$5 below price','$2–5 below','within $2','$2–5 above','model ≥$5 above'])
print(B.groupby(['gapb']).agg(n=('sur','size'),price=('price','mean'),value=('value','mean'),surplus=('sur','mean'),hit=('sur',lambda s:(s>0).mean())).round(2))
print(B.groupby(['Y','gapb']).sur.mean().unstack().round(2))
st=B[B.price>=25]; st['b']=pd.cut(st.gap,[-99,-5,0,99]); print('stars $25+:'); print(st.groupby('b').agg(n=('sur','size'),price=('price','mean'),value=('value','mean'),sur=('sur','mean')).round(2))
print(st.groupby(['Y','b']).sur.agg(['size','mean']).round(1))
