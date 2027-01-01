"""une variante à l'aveugle sur cinq périodes"""
import sys,time,warnings,pickle;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import nba2
V=sys.argv[1];t0=time.time();X,K,S,Y=pickle.load(open("banqueN/styl.pkl","rb"));j0=lambda z:(pd.Timestamp(z)-pd.Timestamp("2000-01-01")).days;O=[]
if V=="faux":  # témoin : les mêmes traits, mais ceux d'un autre match du même joueur
    r=np.random.RandomState(0);ix=np.arange(len(K))
    for _,g in K.groupby("j").indices.items():ix[g]=r.permutation(g)
    Y=Y.iloc[ix].reset_index(drop=True)
if V!="base":X=pd.concat([X.reset_index(drop=True),Y],axis=1)
for a,b in(("2025-10-15","2025-12-15"),("2025-12-15","2026-02-15"),("2026-02-15","2026-07-01"),("2026-10-15","2026-12-01"),("2026-12-01","2027-01-15")):
    A,B_=j0(a),j0(b);R=nba2.apprend(X,K,S,A);i=(K.d>=A)&(K.d<B_)&(X.n>=3)&(K.so==1);k=K[i].reset_index(drop=True);s=S.reindex(pd.MultiIndex.from_arrays([k.g,k.j]))
    k["v"]=nba2.prevoit(R,X[i],k,s)[0];k["pub"]=nba2.prevoit(R,X[i],k,s*np.nan)[0];k["sor"]=s.so.values;k["per"]=a
    if V=="base":k=pd.concat([k,Y[i].reset_index(drop=True),X[i][["pos","adv","advp","base"]].reset_index(drop=True)],axis=1)
    if V=="vrai":print("RES importance",sorted(((round(float(x)),c) for c,x in zip(R["F1"],R["A"][0].feature_importance("gain")/R["A"][0].feature_importance("gain").sum()*1000) if c.startswith("y_")),reverse=True)[:8])
    O.append(k);print("RES bloc",V,a,len(k),round(time.time()-t0),"s",flush=True)
pd.concat(O).reset_index(drop=True).to_pickle("banqueN/styl_%s.pkl"%V)
