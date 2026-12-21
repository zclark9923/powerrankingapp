import pandas as pd, numpy as np
from feats import norm
h=pd.read_pickle('hist.pkl'); h=h[h.duplicate_name_in_snapshot==0]; h['nn']=h.player_name.map(norm)
for a,b in [('2022-12-26','2023-02-01'),('2023-02-01','2024-05-27'),('2024-11-07','2026-01-05'),('2026-01-05','2026-03-04')]:
    x=h[h.snapshot_date==a].set_index('nn'); z=h[h.snapshot_date==b].set_index('nn')
    j=x[['average_salary','last_10_average_salary']].join(z.average_salary.rename('next'),how='inner').dropna()
    j=j[j.average_salary>=3]
    r=lambda c:1-((j.next-j[c])**2).sum()/((j.next-j.next.mean())**2).sum()
    best=max(np.linspace(0,1,11),key=lambda w:-((j.next-(w*j.last_10_average_salary+(1-w)*j.average_salary))**2).sum())
    print(a,'->',b,len(j),'R2 avg',round(r('average_salary'),3),'last10',round(r('last_10_average_salary'),3),'best w on last10',best, 'MAE avg',round((j.next-j.average_salary).abs().mean(),2),'last10',round((j.next-j.last_10_average_salary).abs().mean(),2))
