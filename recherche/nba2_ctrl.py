"""Le code exact du site, appris jusqu'à une date puis jugé sur la suite."""
import json,sys,time,warnings;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import nba,nba2
t0=time.time();B=json.load(open("cache/nba.json"));AN=range(2021,2028);nba2.telecharge("cache/pub",AN);H,noms=nba2.publics("cache/pub",AN)
T,P,tard=nba2.fusion(B,H,noms);S=nba2.projections(B,P,tard);M,X,K=nba2.rejoue(H);print("RES prêt",len(X),len(S),len(tard),round(time.time()-t0))
for y in B["liste"].values():pass
Bo=json.loads(json.dumps(B))
for g,L in Bo["feuilles"].items():
    for x in L:
        if (g,x[0]) in tard:x[4]=0.
Mo,Xo,Ko=nba.rejoue(Bo);Xo=pd.DataFrame(Xo);Ko=pd.DataFrame(Ko);Ko["j"]=[P.get(p,p) for p in Ko.p];jd=((Ko.d.dt.tz_localize(None)-pd.Timestamp("2000-01-01")).dt.total_seconds()-5*3600)//86400
E=[]
for a,b in(("2025-10-15","2026-01-15"),("2026-01-15","2026-07-01"),("2026-10-15","2026-11-20"),("2026-11-20","2027-01-01")):
    a,b=[(pd.Timestamp(z)-pd.Timestamp("2000-01-01")).days for z in(a,b)];t1=time.time();R=nba2.apprend(X,K,S,a);t2=time.time()
    i=(K.d>=a)&(K.d<b)&(X.n>=3)&(K.so==1);k=K[i].reset_index(drop=True);v,mi=nba2.prevoit(R,X[i],k,S.reindex(pd.MultiIndex.from_arrays([k.g,k.j])));k["neuf"]=v;k["mn"]=mi;k["sor"]=S.so.reindex(pd.MultiIndex.from_arrays([k.g,k.j])).values
    q=(jd<a);Ro=nba.entraine(Xo[q].reset_index(drop=True),Ko[q].reset_index(drop=True));q=(jd>=a)&(jd<b);x_,mo,vo=nba.predit(Ro,Xo[q].reset_index(drop=True),Ko[q].reset_index(drop=True));o=Ko[q][["g","j"]].copy();o["anc"]=vo;o["ma"]=mo
    k=k.merge(o.drop_duplicates(["g","j"]),on=["g","j"],how="left");E.append(k);print("RES appris",R["n"],round(t2-t1),"s, ancien",round(time.time()-t2),"s")
E=pd.concat(E);n0=len(E);E=E.dropna(subset=["anc","sor"]);z=(E.neuf-E.anc).abs()>4;E["serv"]=np.where(z,(E.neuf+E.anc)/2,E.neuf);E["m8"]=.8*E.neuf+.2*E.anc;print("RES lignes",n0,len(E),"garde-fou",int(z.sum()))
for n,r in(("tout",E),("joué",E[E.m>0]),("Sorare 25+",E[E.sor>=25]),("saison 2026-27",E[E.sa==2027]),("désaccords",E[z])):
    print("RES",n,len(r),*[f"{c} {(r[c]-r.sc).abs().mean():.3f}/{((r[c]-r.sc)**2).mean()**.5:.3f}/{np.corrcoef(r[c],r.sc)[0,1]:.4f}/{(r[c]-r.sc).mean():+.2f}" for c in("sor","anc","neuf","serv","m8")],"min",round((r.ma-r.m).abs().mean(),3),round((r.mn-r.m).abs().mean(),3))
w=E.assign(d2=(E.anc-E.sc)**2-(E.serv-E.sc)**2).groupby("d").d2.mean();print("RES soirs gagnés",round((w>0).mean(),3),"écart",round(w.mean(),3),"+-",round(w.std()/len(w)**.5,3))
