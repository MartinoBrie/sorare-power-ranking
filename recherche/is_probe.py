import json,sys,os,datetime as D;sys.path.insert(0,".")
import numpy as np,pandas as pd
from modele import cinq,nba2
P=json.load(open("soir/suivi2_nba.json"))["P"];B=json.load(open("cache/nba.json"));AN=range(2025,2028);nba2.telecharge("cache/pub",AN);H,noms=nba2.publics("cache/pub",AN);T,PP,_=nba2.fusion(B,H,noms);M,X,K=nba2.rejoue(H)
r={}
for g,L in B["feuilles"].items():
    if g in B["liste"] and B["liste"][g][0][:10]>="2027-01-01":
        for x in L:
            if x[6]:r[(x[0],B["liste"][g][0][:10])]=float(x[3])
k=K.copy();k["st3"]=X.st3.values;jm=int((pd.Timestamp("2027-01-01")-pd.Timestamp("2000-01-01")).days);print("RES derniers jours publics",sorted(k.d.unique())[-3:],"jour voulu",jm)
inv={v:s for s,v in PP.items()};k=k[k.d>=jm-1];k["s"]=k.j.map(lambda j:inv.get(j,j))
t0=D.datetime(2027,1,1,20,tzinfo=D.timezone.utc).timestamp();Q=[]
for c,v in P.items():
    s,_,j=c.split("|")
    if t0<v[4]<t0+8*3600 and (s,j) in r:Q.append((s,v[0],r[(s,j)],v[4]))
Q=pd.DataFrame(Q,columns="s e reel h".split());print("RES joueurs comparés",len(Q),"projeté",round(Q.e.mean(),1),"réel",round(Q.reel.mean(),1),"erreur",round(float(((Q.e-Q.reel)**2).mean()**.5),2))
Z=Q.merge(k[["s","tit","st3","m","d"]].sort_values("d").drop_duplicates("s",keep="last"),on="s",how="left")
for n,w in(("débutent par surprise",(Z.tit==1)&(Z.st3<.5)),("banc par surprise",(Z.tit==0)&(Z.st3>=.5))):
    q=Z[w];print("RES",n,len(q),"projeté après correction",round(q.e.mean(),1),"réel",round(q.reel.mean(),1),[(a.s,a.e,a.reel,a.m) for a in q.itertuples()])
