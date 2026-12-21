import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
import star
from star import run, cols
X2=pd.read_pickle('curX2.pkl'); names=pd.read_pickle('cur_preds.pkl').Name.values
av=pd.read_pickle('av.pkl'); av=av[av.Name!='Shohei Ohtani'].reset_index(drop=True)
noz=[c for c in cols if not c.startswith('zL_') and not c.startswith('zY1_')]+['oo_tot','dc_tot','ens_tot']
l10=av['Last 10'].values; avg=av['Avg Salary'].values
m=np.isfinite(l10)&(l10>=1)
print('players with Last10',m.sum())
star.y=l10[m]  # run() uses module-level y
p,r=run(X2.loc[m,noz].reset_index(drop=True),seeds=(0,1,2,3,4))
print('R2 on Last10 target',round(r,3))
out=pd.DataFrame({'name':names[m],'avg':avg[m],'l10':l10[m],'l10_model':p})
ens=pd.read_pickle('ens.pkl').set_index('Name').new
out['avg_model']=pd.read_pickle('ens.pkl').new.values[m]
print(out[out.name.isin(['Jacob Misiorowski','Kevin McGonigle','Drake Baldwin','Cristopher Sanchez','Paul Skenes','Bryce Harper','Yandy Diaz','Ronald Acuña Jr.','Chris Sale','Bryan Woo'])].round(1).to_string())
out.to_pickle('l10model.pkl')
