"""une piste à l'aveugle sur cinq périodes"""
import sys,time,warnings,pickle;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import nba2
V=sys.argv[1];t0=time.time();X,K,S,Y=pickle.load(open("banqueN/piste.pkl","rb"));j0=lambda z:(pd.Timestamp(z)-pd.Timestamp("2000-01-01")).days;O=[]
G=dict(tirs="t",minutes="m",sans="a",biais="b",cote="c",voyage="v",histo="h",tout="tmabcvh",faux="tmabcvh",fort="mabc",titu="o");P=G.get(V,"");C=[c for c in Y if c[0] in P and c!="o_min"]
if V=="vraiesmin":C=["o_min"]
if V=="faux":
    r=np.random.RandomState(0);ix=np.arange(len(K))
    for _,g in K.groupby("j").indices.items():ix[g]=r.permutation(g)
    Y=Y.iloc[ix].reset_index(drop=True)
if C:X=pd.concat([X.reset_index(drop=True),Y[C]],axis=1)
for a,b in(("2025-10-15","2025-12-15"),("2025-12-15","2026-02-15"),("2026-02-15","2026-07-01"),("2026-10-15","2026-12-01"),("2026-12-01","2027-01-15")):
    A,B_=j0(a),j0(b);R=nba2.apprend(X,K,S,A);i=(K.d>=A)&(K.d<B_)&(X.n>=3)&(K.so==1);k=K[i].reset_index(drop=True);s=S.reindex(pd.MultiIndex.from_arrays([k.g,k.j]))
    k["v"],k["mi"]=nba2.prevoit(R,X[i],k,s);k["pub"]=nba2.prevoit(R,X[i],k,s*np.nan)[0];k["sor"]=s.so.values;k["per"]=a;O.append(k);print("RES bloc",V,a,len(k),round(time.time()-t0),"s",flush=True)
pd.concat(O).reset_index(drop=True).to_pickle("banqueN/p_%s.pkl"%V)
