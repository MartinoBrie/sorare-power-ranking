"""NBA : table des prévisions à l'aveugle, saison 2025-26 et début 2026-27"""
import json,sys,time,warnings,os,pickle;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import nba2,risque as RQ
t0=time.time();B=json.load(open("cache/nba.json"));AN=range(2021,2028);nba2.telecharge("cache/pub",AN);H,noms=nba2.publics("cache/pub",AN);T,P,tard=nba2.fusion(B,H,noms);S=nba2.projections(B,P,tard);M,X,K=nba2.rejoue(H)
os.makedirs("banqueN",exist_ok=True);pickle.dump((X,K,S),open("banqueN/xks.pkl","wb"));print("RES lignes",X.shape,round(time.time()-t0),"s",flush=True)
j0=lambda z:(pd.Timestamp(z)-pd.Timestamp("2000-01-01")).days;O=[]
K["l10"]=K[K.m>0].groupby("j").sc.transform(lambda x:x.shift().rolling(10,min_periods=1).mean());K["l10"]=K.groupby("j").l10.ffill()
for a,b in(("2025-10-15","2025-12-15"),("2025-12-15","2026-02-15"),("2026-02-15","2026-07-01"),("2026-10-15","2026-12-01"),("2026-12-01","2027-01-15")):
    a,b=j0(a),j0(b);R=nba2.apprend(X,K.drop(columns="l10"),S,a);i=(K.d>=a)&(K.d<b)&(X.n>=3)&(K.so==1);k=K[i].reset_index(drop=True);s=S.reindex(pd.MultiIndex.from_arrays([k.g,k.j]));v,mi=nba2.prevoit(R,X[i],k,s);q=nba2.dispersion(R,X[i],k.j.values,v);k["pred"]=v;k["mi"]=mi;k["sor"]=s.so.values
    for z in range(9):k["q%d"%z]=q[:,z]
    O.append(k);print("RES bloc",len(k),round(time.time()-t0),"s",flush=True)
E=pd.concat(O).reset_index(drop=True);E.to_pickle("banqueN/E.pkl");J=E[E.m>0]
print("RES erreur",len(J),"MAE",(J.pred-J.sc).abs().mean().round(3),"RMSE",round(float(((J.pred-J.sc)**2).mean()**.5),3),"Sorare",(J.sor-J.sc).abs().mean().round(3),round(float(((J.sor-J.sc)**2).mean()**.5),3),"biais",(J.sc-J.pred).mean().round(2),"| tous (absents compris)",(E.sc-E.pred).mean().round(2),"non entrés",(E.m==0).mean().round(3))
for a,b in((0,10),(10,20),(20,30),(30,40),(40,50),(50,90)):
    t=J[(J.pred>=a)&(J.pred<b)];u=E[(E.pred>=a)&(E.pred<b)];print("RES projeté",a,b,len(t),"annoncé %.1f réel %.1f"%(t.pred.mean(),t.sc.mean()),"pas entrés %.3f"%(u.m==0).mean(),"sous q5..q95",[round(float((t.sc<t["q%d"%i]).mean()),3) for i in(0,2,4,6,8)])
# liens entre joueurs d'un même match
J=J.assign(z=(J.sc-J.pred)/((J.q6-J.q2)/1.683));J=J[J.pred>=15]
for nom,cle in(("coéquipiers",["g","t"]),("match entier",["g"])):
    g=J.groupby(cle).z;n=g.transform("size");s=g.agg(["sum","size",lambda x:(x**2).sum()]);s.columns=["s","n","q"];s=s[s.n>1];print("RES corrélation",nom,round(float((s.s**2-s.q).sum()/(s.n*(s.n-1)).sum()),4))
