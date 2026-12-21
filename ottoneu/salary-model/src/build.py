import pandas as pd, numpy as np, re, glob
D='data/'
def rd(f): 
    d=pd.read_csv(glob.glob(D+f+'*')[0],encoding='utf-8-sig',low_memory=False)
    return d.loc[:,~d.columns.duplicated()]
STH={2022:'bd7628f8',2023:'26d05fa7',2024:'149bbc80',2025:'807cd190',2026:'eac50bff',2027:'e4b7ae70'}
STP={2022:'54d82115',2023:'60dfb20a',2024:'f9c7dd8c',2025:'b9804acf',2026:'9cd3c438',2027:'b9aaa361'}
ZH={2022:'a497a912',2023:'63e884e6',2024:'07f8b3d5',2025:'635befd9',2026:'6ae33785'}
ZP={2022:'d8338123',2023:'67829c24',2024:'0bca5665',2025:'41ecc02f',2026:'1948c57d'}
def pid(s): return s.astype(str).str.replace(r'\.0$','',regex=True)
rows=[]
for sys,H,P in [('s',STH,STP),('z',ZH,ZP)]:
    for y in H:
        h=rd(H[y]); h['pid']=pid(h.PlayerId)
        h=h.groupby('pid').agg(hPTS=('SPTS','sum'),PA=('PA','sum'),G=('G','sum'),hWAR=('WAR','sum'),
            wP50=('P50','max'),wP90=('P90','max'),hADP=('ADP','min'),Name=('Name','first')).reset_index()
        p=rd(P[y]); p['pid']=pid(p.PlayerId)
        p=p.groupby('pid').agg(pPTS=('SPTS','sum'),IP=('IP','sum'),GS=('GS','sum'),SV=('SV','sum'),HLD=('HLD','sum'),pWAR=('WAR','sum'),
            Kbb=('K-BB%','max'),eP50=('P50','max'),eP90=('P90','max'),pADP=('ADP','min'),pName=('Name','first')).reset_index()
        m=h.merge(p,on='pid',how='outer'); m['Name']=m.Name.fillna(m.pName); m['sys']=sys; m['year']=y
        rows.append(m)
proj=pd.concat(rows); proj.to_pickle('proj.pkl')
# actual SABR points
hs=rd('c8a6ab13'); ps=rd('ad063f5e')
hs['pid']=pid(hs.PlayerId); ps['pid']=pid(ps.PlayerId)
f=lambda c: hs[c].fillna(0)
hs['PTS']=-1*f('AB')+5.6*f('H')+2.9*f('2B')+5.7*f('3B')+9.4*f('HR')+3*f('BB')+3*f('HBP')+1.9*f('SB')-2.8*f('CS')
ip=ps.IP.fillna(0); ps['IPd']=np.floor(ip)+(ip-np.floor(ip))*10/3
g=lambda c: ps[c].fillna(0)
ps['PTS']=5*ps.IPd+2*g('SO')-3*g('BB')-3*g('HBP')-13*g('HR')+5*g('SV')+4*g('HLD')
act=pd.concat([hs[['pid','Season','PTS','PA','G']].assign(kind='h'),
               ps[['pid','Season','PTS','IPd','GS','SV','HLD','G']].assign(kind='p')])
act=act.groupby(['pid','Season']).agg(PTS=('PTS','sum'),PA=('PA','sum'),IP=('IPd','sum'),GS=('GS','sum'),SV=('SV','sum'),HLD=('HLD','sum')).reset_index()
act.to_pickle('act.pkl')
# league rosters 1762
for d,k in [(hs,'h'),(ps,'p')]:
    d['team1762']=d.Fantasy.str.extract(r'>([^<]+)<')[0]; d['oid']=d.Fantasy.str.extract(r'id=(\d+)')[0]
ros=pd.concat([hs[['pid','oid','Name','team1762','$','Season']],ps[['pid','oid','Name','team1762','$','Season']]]).sort_values('Season').groupby('oid').last().reset_index()
ros.to_pickle('ros.pkl')
# current AV + universe
av=rd('db1a1195')
for c in ['Avg Salary','Median Salary','Min Salary','Max Salary','Last 10']: av[c]=av[c].astype(str).str.replace('$','').astype(float)
uni=rd('190aa373'); uni['bd']=pd.to_datetime(uni.Birthday,errors='coerce')
av=av.merge(uni[['Ottoneu ID','bd','MLBAM ID']],left_on='OttoneuID',right_on='Ottoneu ID',how='left')
av['pid']=pid(av['FG MajorLeagueID']).where(av['FG MajorLeagueID'].notna(), av['FG MinorLeagueID'].astype(str))
av['pid_min']=av['FG MinorLeagueID'].astype(str)
av.to_pickle('av.pkl'); uni.to_pickle('uni.pkl')
# boards
bs=[]
for f,y in [('5648009f',2021),('ad68abd6',2024),('ac7ff74d',2025),('8351f6f2',2026),('3616a715',2027)]:
    b=rd(f); b['pid']=pid(b.PlayerId); b['year']=y
    b['fvn']=b.FV.astype(str).str.extract(r'(\d+)')[0].astype(float)+b.FV.astype(str).str.contains(r'\+')*2.5
    bs.append(b[['pid','Name','year','Top 100','fvn']])
pd.concat(bs).to_pickle('board.pkl')
# historical salaries
hist=rd('4a93ca76'); hist.to_pickle('hist.pkl')
print(proj.groupby(['sys','year']).size(), act.groupby('Season').size(), len(av), av.pid.isna().sum())
print(ros.team1762.value_counts())
