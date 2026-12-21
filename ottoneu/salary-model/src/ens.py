import pandas as pd, numpy as np, glob, warnings; warnings.filterwarnings('ignore')
from star import run, X, y, cols
av=pd.read_pickle('av.pkl'); av=av[av.Name!='Shohei Ohtani'].reset_index(drop=True)
def ld(f,v):
    d=pd.read_csv(glob.glob('data27/'+f+'*')[0],encoding='utf-8-sig',low_memory=False)
    d['pid']=d.PlayerId.astype(str).str.replace(r'\.0$','',regex=True)
    return d.groupby('pid').agg(P=('SPTS','sum'),V=(v,'sum'))
oh,dh=ld('c3b2faac','PA'),ld('b7e3ba23','PA'); op,dp=ld('095f4b6f','IP'),ld('18bc5865','IP')
def tot(h,p,ids):
    a=h.P.reindex(ids).fillna(0).values+p.P.reindex(ids).fillna(0).values
    has=(h.P.reindex(ids).notna()|p.P.reindex(ids).notna()).values
    return np.where(has,a,np.nan)
ids=av.pid; idm=av.pid_min
oo=tot(oh,op,ids); oo=np.where(np.isnan(oo),tot(oh,op,idm),oo)
dc=tot(dh,dp,ids)
X2=X.copy(); X2['oo_tot']=oo; X2['dc_tot']=dc
X2['ens_tot']=np.nanmean(np.c_[X2.sY_tot,oo,dc],axis=1)
print('coverage oo',np.isfinite(oo).mean().round(3),'dc',np.isfinite(dc).mean().round(3))
noz=[c for c in cols if not c.startswith('zL_') and not c.startswith('zY1_')]
res={}
for nm,cc in [('noz (current)',noz),('+oopsy+dc+ens',noz+['oo_tot','dc_tot','ens_tot']),('ens instead of steamer tot',[c for c in noz if c!='sY_tot']+['ens_tot'])]:
    p,r=run(X2[cc],seeds=(0,1,2,3,4)); res[nm]=p
    print(nm,round(r,3),'MAE',round(np.abs(y-p).mean(),3),flush=True)
d=pd.DataFrame({'Name':av.Name,'old':res['noz (current)'],'new':res['+oopsy+dc+ens']}); d['chg']=d.new-d.old
X2.assign(OttoneuID=av.OttoneuID.values).to_pickle('curX2.pkl'); d.to_pickle('ens.pkl')
print(d[d.Name.isin(['Blake Snell','Tyler Glasnow','Vladimir Guerrero Jr.','Gunnar Henderson','Bryan Woo','Shea Langeliers','Chris Sale','Yandy Diaz','Ronald Acuña Jr.'])].round(1).to_string())
print(d.reindex(d.chg.abs().sort_values(ascending=False).index).head(10).round(1).to_string())
