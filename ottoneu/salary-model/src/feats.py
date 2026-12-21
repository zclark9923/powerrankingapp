import pandas as pd, numpy as np, unicodedata, re
proj=pd.read_pickle('proj.pkl'); act=pd.read_pickle('act.pkl'); uni=pd.read_pickle('uni.pkl'); board=pd.read_pickle('board.pkl')
uni['fg']=uni['FG ID'].astype(str).str.replace(r'\.0$','',regex=True)
uni['fgm']=uni['FG Minor ID'].astype(str)
def norm(s):
    s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower()
    s=re.sub(r'[^a-z ]','',s); s=re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s); return ' '.join(s.split())
def P(sys,y,cols):
    x=proj[(proj.sys==sys)&(proj.year==y)].set_index('pid')[cols]
    return x.add_prefix(f'{sys}{y-0}_')
def features(Y, pids):
    """features for pricing ahead of season Y; pids: Series of FG ids (major or 'sa')"""
    F=pd.DataFrame(index=pd.Index(pids.unique(),name='pid'))
    base=['hPTS','pPTS','PA','IP','GS','SV','HLD','hWAR','pWAR','Kbb']
    for sys,yy in [('s',Y),('s',Y-1),('z',Y),('z',Y-1)]:
        if ((proj.sys==sys)&(proj.year==yy)).any():
            x=P(sys,yy,base); F=F.join(x)
            F[f'{sys}{yy}_tot']=F[f'{sys}{yy}_hPTS'].fillna(0)+F[f'{sys}{yy}_pPTS'].fillna(0)
    # rename to relative names
    F.columns=[c.replace(f's{Y}_','sY_').replace(f's{Y-1}_','sY1_').replace(f'z{Y}_','zY_').replace(f'z{Y-1}_','zY1_') for c in F.columns]
    # latest zips: for Y=2027 there is no z2027 -> zY missing; use zY1 as zips
    if 'zY_tot' not in F: 
        for c in [c for c in F if c.startswith('zY1_')]: F[c.replace('zY1_','zL_')]=F[c]
    else:
        for c in [c for c in F if c.startswith('zY_')]: F[c.replace('zY_','zL_')]=F[c]
    F['sY_ppa']=F.sY_hPTS/F.sY_PA.clip(lower=20); F['sY_pip']=F.sY_pPTS/F.sY_IP.clip(lower=5)
    # actuals before Y
    a=act[act.Season<Y]; w={Y-1:5,Y-2:4,Y-3:3}
    for k,(yy,wt) in enumerate(w.items()):
        x=a[a.Season==yy].set_index('pid'); F[f'a{k+1}_PTS']=x.PTS; F[f'a{k+1}_PA']=x.PA; F[f'a{k+1}_IP']=x.IP
    num=sum(F[f'a{k+1}_PTS'].fillna(0)*wt for k,wt in enumerate(w.values())); 
    den=sum(((F[f'a{k+1}_PTS'].notna())*wt) for k,wt in enumerate(w.values()))
    F['a_wtd']=num/den.replace(0,np.nan); F['a_n']=den
    F['a_max']=F[[f'a{k}_PTS' for k in (1,2,3)]].max(axis=1)
    # board
    b=board[board.year<=Y]; bb=b.groupby('pid').agg(fv_max=('fvn','max'),t100=('Top 100','min'))
    lb=b[b.year==b.year.max()].set_index('pid')
    F=F.join(bb); F['fv_last']=lb.fvn.groupby(level=0).max()
    F['t100']=F.t100.fillna(150)
    # ceiling (wOBA/ERA percentiles), only where present
    sy=proj[(proj.sys=='s')&(proj.year==Y)].set_index('pid')
    F['h_p90']=sy.wP90; F['h_spread']=sy.wP90-sy.wP50; F['p_p90']=sy.eP90; F['p_spread']=sy.eP50-sy.eP90
    F['adp']=sy[['hADP','pADP']].min(axis=1)
    return F
