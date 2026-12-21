import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
from feats import norm
a=pd.read_csv('data27/acq.csv'); a['d']=pd.to_datetime(a.transaction_date)
print(a.groupby('transaction_date').size().sort_values(ascending=False).head(6))
h=pd.read_pickle('hist.pkl'); h=h[h.duplicate_name_in_snapshot==0]; h['nn']=h.player_name.map(norm)
a['nn']=a.player_name.map(norm)
# pick snapshot before each transaction
snaps=sorted(h.snapshot_date.unique())
def snap_for(d):
    s=[x for x in snaps if pd.Timestamp(x)<=d]; return s[-1] if s else None
a['snap']=a.d.map(snap_for)
H=h.drop_duplicates(['snapshot_date','nn']).set_index(['snapshot_date','nn'])
a['avg']=[H.average_salary.get((s,n),np.nan) if s else np.nan for s,n in zip(a.snap,a.nn)]
a['l10']=[H.last_10_average_salary.get((s,n),np.nan) if s else np.nan for s,n in zip(a.snap,a.nn)]
a['draft']=a.d.dt.strftime('%m-%d').isin(['03-01','03-02','03-03','02-28']) 
a['avg']=pd.to_numeric(a.avg,errors='coerce'); a['l10']=pd.to_numeric(a.l10,errors='coerce')
x=a[a.avg.notna()&(a.confirmed_auction_price==1)]
print('matched',len(x),'of',len(a)); print(x.groupby(['calendar_year','snap']).size())
x['tier']=pd.cut(x.avg,[0,3,6,10,20,30,100])
print(x.groupby('tier').agg(n=('salary','size'),avg=('avg','mean'),l10=('l10','mean'),league=('salary','mean'),med_ratio=('salary',lambda s:(s/x.loc[s.index,'avg']).median())).round(2))
for yr in [2025,2026]:
    y=x[x.calendar_year==yr]; big=y[y.avg>=10]
    print(yr,'n',len(y),'sum league/sum avg',round(y.salary.sum()/y.avg.sum(),2),'$10+ :',round(big.salary.sum()/big.avg.sum(),2),'vs l10',round(big.salary.sum()/big.l10.sum(),2))
# log fit
z=x[(x.avg>=2)&(x.salary>=1)]
for col in ['avg','l10']:
    zz=z[z[col]>=1]; b=np.polyfit(np.log(zz[col]),np.log(zz.salary),1); r=np.corrcoef(np.log(zz[col]),np.log(zz.salary))[0,1]
    print(col,'log-log slope %.2f int %.2f r %.2f'%(b[0],b[1],r))
x.to_pickle('league_x.pkl')
