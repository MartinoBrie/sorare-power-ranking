import sys,pickle,time,warnings;warnings.filterwarnings("ignore");sys.path.insert(0,".")
import numpy as np,pandas as pd
from modele.titu import *
t0=time.time();d=pickle.load(open("src/etat.pkl","rb"))[0];X=tableau(d);X["mois"]=X.date.dt.strftime("%Y-%m");O=[]
for m in sorted(X.mois.unique()):
    if m<"2026-01":continue
    a,b=X[X.mois<m],X[X.mois==m];p=equilibre(b,proba(apprend(a,2),b));O.append(b[["slug","gid","date","pos","comp","st"]].assign(s=p))
O=pd.concat(O);G=O[O.comp.isin(GRANDS)];print("RES titularisations",len(G),round(time.time()-t0),"s")
for k,t in G.groupby(pd.cut(G.s,[0,.1,.3,.5,.6,.7,.8,.9,.95,1])):print("RES annoncé",k,len(t),"%.3f réel %.3f"%(t.s.mean(),t.st.mean()))
# ce que rapporte un joueur prévu titulaire qui ne débute pas
Z=G[(G.s>=.5)&(G.st==0)].merge(d[["slug","gid","pos","score","minsPlayed"]],on=["slug","gid","pos"],how="left").drop_duplicates(["slug","gid"]);sc=Z.score.where(Z.minsPlayed>0,0).fillna(0);print("RES remplaçants",len(Z),"entrés %.2f"%(Z.minsPlayed>0).mean(),"score moyen",round(sc.mean(),1),"quantiles",sc.quantile([.1,.25,.5,.75,.9,.95]).tolist())
# indépendance : deux coéquipiers prévus titulaires manquent-ils ensemble ?
G=G.assign(r=G.st-G.s);u=G[G.s>=.6].groupby(["gid","comp"]).r.agg(["sum","size"]);v=G[G.s>=.6].r.var();print("RES lien entre titularisations d'un même match",round(float((u["sum"]**2-u["size"]*v).sum()/(u["size"]*(u["size"]-1)).sum()/v),4))
pickle.dump((G[["slug","gid","s","st"]],sc.values),open("banque/st.pkl","wb"))
