import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
from star import run, X, y, cols
from feats import proj
av=pd.read_pickle('av.pkl'); av=av[av.Name!='Shohei Ohtani'].reset_index(drop=True)
ros=pd.read_pickle('ros.pkl'); ros['oid']=ros.oid.astype(float)
fund,r2f=run(X[cols],seeds=(0,1,2,3,4))
mkt,r2m=run(X[cols+['adp']],calib='lin',seeds=(0,1,2))
print('fund',r2f,'mkt',r2m)
S=av[['OttoneuID','Name','Position(s)','MLB Org','Avg Salary','Last 10','Roster%']].copy()
S['age']=X.age.round(1).values; S['fund_value']=fund.round(1); S['mkt_model']=mkt.round(1)
S['steamer27_pts']=(X.sY_tot).round(0).values; S['adp']=X.adp.values
S=S.merge(ros[['oid','team1762','$']].rename(columns={'$':'salary_1762'}),left_on='OttoneuID',right_on='oid',how='left').drop(columns='oid')
S['reacquire']=S[['Avg Salary','Last 10']].max(axis=1)
S['gap_vs_avg']=(S.fund_value-S['Avg Salary']).round(1)
S.to_pickle('sheet.pkl'); S.to_csv('sheet_all.csv',index=False)
me=S[S.team1762=='Even Baked'].copy(); me['surplus']=(me.fund_value-me.salary_1762).round(1)
print(me.sort_values('surplus')[['Name','Position(s)','age','salary_1762','fund_value','Avg Salary','Last 10','mkt_model','surplus']].to_string())
