import pandas as pd, numpy as np
S=pd.read_pickle('sheet.pkl')
nz=pd.read_pickle('ens.pkl'); assert (nz.Name.values==S.Name.values).all(); S['fund_value']=nz['new'].round(1).values
S['gap_vs_avg']=(S.fund_value-S['Avg Salary']).round(1)
g=S.fund_value-S['Avg Salary']
S['trust_value']=np.where(g<0,S.fund_value,S['Avg Salary']+0.4*g).round(1)
S['model_call']=np.select([g<=-5,g<=-2,g>=5,g>=2],['Overpriced (strong)','Overpriced','Underpriced (strong)','Underpriced'],'Fair')
me=S[S.team1762=='Even Baked'].copy()
me['surplus']=(me.trust_value-me.salary_1762).round(1)
me['sell_gap']=(me.reacquire-me.trust_value).round(1)
def act(r):
    if r.surplus<0 and 'C' in str(r['Position(s)']).split('/') and r.salary_1762>=10: return 'Borderline (catcher): cut only if you expect to re-buy him for about '+str(round(r.reacquire))+' dollars; free-agent catchers project about 170 points worse'
    if r.surplus<0 and r.sell_gap>3: return 'Trade (market pays more than he returns)'
    if r.surplus<-2 and (r.fund_value-r.salary_1762)<-1.5: return 'Cut'
    if r.surplus<0: return 'Borderline: cut if you need the spot'
    if r.sell_gap>5: return 'Keep, or trade if offered market price'
    return 'Keep'
me['action']=me.apply(act,axis=1)
fa=S[(S.team1762=='Free Agent')&(S.fund_value>=5)].copy()
fa['max_bid']=np.floor(fa.trust_value).astype(int)
lb=np.load('lg_b.npy'); base=fa['Last 10'].where(fa['Last 10']>=1, fa['Avg Salary']).fillna(fa['Avg Salary']).clip(lower=1)
fa['likely_cost']=np.round(lb[2]*np.exp(lb[1]+lb[0]*np.log(base)),0)
fa['edge']=(fa.max_bid-fa.likely_cost)
fa=fa.sort_values('trust_value',ascending=False)
others=S[S.team1762.notna()&~S.team1762.isin(['Free Agent','Even Baked'])].copy()
others['surplus']=(others.trust_value-others.salary_1762).round(1)
tgt=others.sort_values('surplus',ascending=False).head(40)
cols_me=['Name','Position(s)','age','salary_1762','trust_value','fund_value','Avg Salary','Last 10','reacquire','model_call','surplus','sell_gap','action']
cols_fa=['Name','Position(s)','MLB Org','age','fund_value','trust_value','Avg Salary','Last 10','model_call','max_bid','likely_cost','edge','adp']
with pd.ExcelWriter('ottoneu_keeper_auction_2027_v2.xlsx') as w:
    me.sort_values('surplus',ascending=False)[cols_me].to_excel(w,sheet_name='My roster',index=False)
    fa[cols_fa].to_excel(w,sheet_name='Free agents',index=False)
    tgt[['Name','team1762','Position(s)','age','salary_1762','trust_value','fund_value','Avg Salary','surplus']].to_excel(w,sheet_name='Trade targets',index=False)
    S.sort_values('fund_value',ascending=False)[['Name','Position(s)','MLB Org','age','team1762','salary_1762','Avg Salary','Last 10','fund_value','trust_value','mkt_model','model_call','steamer27_pts','adp']].to_excel(w,sheet_name='All players',index=False)
    pd.DataFrame({'Method':[
     'fund_value: fundamentals model (Steamer 2027, no stale ZiPS 2026, plus OOPSY and FanGraphs Depth Charts 2027 and their average with Steamer, Steamer/ZiPS history, actual 2024-26 SABR points, prospect boards, age, positions). No market inputs. XGBoost on sqrt(SABR H2H avg salary), out-of-fold. CV R2 $ 0.875. Ohtani held out.',
     'Backtest (2023, 2025, 2026 seasons, using only data available at each snapshot): the model predicted realized next-season value better than the market price every year (R2 0.17-0.36 vs 0.02-0.17). Best blend put 90-100% weight on the model.',
     'Asymmetry: when the model says a player is overpriced, about 65 cents of every $1 gap is real loss, every year. Underpriced calls are weaker (23-95 cents, unstable). So trust_value = fund_value when below average salary, and average salary + 40% of the gap when above.',
     'surplus = trust_value - your 2027 salary (the $ column in your export). sell_gap = reacquire price (max of avg salary and Last 10) - trust_value.',
     'Free agents: max_bid = trust_value rounded down. likely_cost = Last 10 (recent auction prices; average salary if missing). edge = max_bid - likely_cost; positive means he may go below his value, so bid up to max_bid; negative means let someone else pay, but bid if the room goes cheap.',
     'mkt_model: market-price model = fundamentals + NFBC ADP from the Steamer 2027 export + a top-end stretch. Use it to predict what a player costs, not what he is worth.',
     'Free agent flags come straight from the FanGraphs export (league 1762 Fantasy column). Vlad, Gunnar, J-Ram, Turner, Freeman, Seager, Glasnow, Snell, Yelich and Riley are all listed as Free Agent there; check the league page before bidding.']}).to_excel(w,sheet_name='Method',index=False)
print(me.sort_values('surplus',ascending=False)[cols_me].to_string())
print(fa[cols_fa].head(30).to_string())
print(tgt.head(15)[['Name','team1762','age','salary_1762','trust_value','surplus']].to_string())
print(S[S['Avg Salary']>=20].sort_values('gap_vs_avg')[['Name','Avg Salary','fund_value','model_call','team1762']].head(15).to_string())

fa.to_json('fa.json',orient='records')
S.to_pickle('sheet_final.pkl')
