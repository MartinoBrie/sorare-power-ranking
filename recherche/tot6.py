"""Reste-t-il quelque chose à apprendre des erreurs du site ? Correction apprise sur les mois passés seulement"""
import pandas as pd,numpy as np,lightgbm as lgb
from sklearn.linear_model import Ridge
E=pd.read_pickle("banque/tot.pkl");g=E.groupby(["gid","eq"]);E["xi"]=(E.pred*E.ps).groupby([E.gid,E["eq"]]).transform("sum");E["nabs"]=g.ps.transform("sum");E["dif"]=E.pred-E.groupby(["gid","eq","pos"]).pred.transform("mean")
E=E[(E.gameStarted==1)&E.ps.notna()].sort_values("date").copy();E["r"]=E.score-E.pred;E["larg"]=E.q6-E.q2;E["asy"]=E.q4-E.pred;E["d12"]=E.pred-E.base2
for c in("pos","comp"):E["c_"+c]=pd.factorize(E[c],sort=True)[0]
E["jo"]=E.date.dt.dayofweek;E["he"]=E.date.dt.hour;E["forme"]=E.groupby("slug").r.transform(lambda x:x.shift().ewm(halflife=6).mean()).fillna(0)
t=E.sort_values("date").groupby(["eq","gid"],sort=False).agg(d=("date","first"),r=("r","mean")).reset_index();t["fe"]=t.groupby("eq").r.transform(lambda x:x.shift().ewm(halflife=5).mean());E=E.merge(t[["eq","gid","fe"]],on=["eq","gid"],how="left");E["fe"]=E.fe.fillna(0)
C=["pred","ps","pdec","lf","la","dom","f_n","xi","nabs","dif","larg","asy","d12","c_pos","c_comp","jo","he","forme","fe"];O=[]
for m in sorted(E.mois.unique()):
    if m<"2026-04":continue
    a,b=E[E.mois<m],E[E.mois==m].copy();b["gb"]=np.mean([lgb.train(dict(objective="l2",learning_rate=.02,num_leaves=8,min_child_samples=300,feature_fraction=.5,bagging_fraction=.7,bagging_freq=1,lambda_l2=100,verbose=-1,seed=s),lgb.Dataset(a[C],a.r),120).predict(b[C]) for s in range(4)],0)
    mu,sd=a[C].mean(),a[C].std()+1e-9;b["li"]=Ridge(3000).fit(((a[C]-mu)/sd).fillna(0).clip(-4,4),a.r).predict(((b[C]-mu)/sd).fillna(0).clip(-4,4));b["bi"]=a.r.mean();O.append(b)
O=pd.concat(O);O["sem"]=O.date.dt.strftime("%G-%V");print("RES lignes",len(O),"RMSE site",round(float((O.r**2).mean()**.5),4))
for n,x in(("arbres",O.gb),("linéaire",O.li),("moyenne des deux",(O.gb+O.li)/2),("moitié",(O.gb+O.li)/4),("biais",O.bi)):
    d=O.r**2-(O.r-x)**2;w=d.groupby(O["sem"]).agg(["sum","size"]);k=w["sum"].sum()/w["size"].sum();e=(((w["sum"]-k*w["size"])**2).sum())**.5/w["size"].sum();print("RES",n,"gain MSE %+.3f ± %.3f"%(k,1.96*e),"RMSE",round(float(((O.r-x)**2).mean()**.5),4),"mois gagnés",int((d.groupby(O.mois).mean()>0).sum()),"/",O.mois.nunique())
print("RES lien avec l'erreur",{c:round(float(np.corrcoef(E[c].fillna(E[c].median()).astype(float),E.r)[0,1]),3) for c in C})
