import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
from star import run, X, y, cols
cp=pd.read_pickle('cur_preds.pkl')
noz=[c for c in cols if not c.startswith('zL_') and not c.startswith('zY1_')]
p0,r0=run(X[cols],seeds=(0,1,2,3,4)); p1,r1=run(X[noz],seeds=(0,1,2,3,4))
print('with ZiPS26',round(r0,3),'without',round(r1,3))
d=pd.DataFrame({'Name':cp.Name,'avg':y,'with':p0.round(1),'without':p1.round(1)}); d['chg']=d.without-d['with']
print(d[d.Name.isin(['Blake Snell','Tyler Glasnow','Bryan Woo','Chris Sale','Shea Langeliers','Vladimir Guerrero Jr.','Gunnar Henderson','José Ramírez','Ronald Acuña Jr.','Yandy Diaz','Michael Busch','Sonny Gray'])].to_string())
print('mean abs change',d.chg.abs().mean().round(2)); print(d.reindex(d.chg.abs().sort_values(ascending=False).index).head(12).to_string())
d.to_pickle('noz.pkl')
