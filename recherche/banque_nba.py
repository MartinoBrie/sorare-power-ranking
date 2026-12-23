import json,sys,time,warnings,pickle,os;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import nba2
t0=time.time();B=json.load(open("cache/nba.json"));AN=range(2021,2028);nba2.telecharge("cache/pub",AN);H,noms=nba2.publics("cache/pub",AN);T,P,tard=nba2.fusion(B,H,noms);S=nba2.projections(B,P,tard);M,X,K=nba2.rejoue(H);j0=lambda z:(pd.Timestamp(z)-pd.Timestamp("2000-01-01")).days;O=[]
K["l10"]=K[K.m>0].groupby("j").sc.transform(lambda x:x.shift().rolling(10,min_periods=1).mean());K["l10"]=K.groupby("j").l10.ffill()
for a,b in(("2025-10-15","2026-01-01"),("2026-01-01","2026-03-10"),("2026-03-10","2026-07-01"),("2026-10-15","2027-01-01")):
    a,b=j0(a),j0(b);R=nba2.apprend(X,K.drop(columns="l10"),S,a);i=(K.d>=a)&(K.d<b)&(X.n>=3)&(K.so==1);k=K[i].reset_index(drop=True);v,mi=nba2.prevoit(R,X[i],k,S.reindex(pd.MultiIndex.from_arrays([k.g,k.j])));q=nba2.dispersion(R,X[i],k.j.values,v);k["pred"]=v;k["mi"]=mi;k["so"]=S.so.reindex(pd.MultiIndex.from_arrays([k.g,k.j])).values
    for z in range(9):k["q%d"%z]=q[:,z]
    x=X[i][nba2.DISP].reset_index(drop=True);x.columns=["x_"+c for c in x];O.append(pd.concat([k,x],axis=1));print("RES bloc",len(k),round(time.time()-t0),"s",flush=True)
os.makedirs("banque",exist_ok=True);pickle.dump(pd.concat(O).reset_index(drop=True),open("banque/nba.pkl","wb"))
