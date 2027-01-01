import sys,time,warnings,pickle;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import nba2,cinq
t0=time.time();X,K,S,Y=pickle.load(open("banqueN/piste.pkl","rb"));X=X.reset_index(drop=True);K=K.reset_index(drop=True);K["tit"]=Y.o_tit.values;nt=K.groupby(["gp","t"]).tit.transform("sum");K.loc[nt!=5,"tit"]=np.nan;print("RES cinq connu",round(float(K.tit.notna().mean()),3))
F=pd.read_pickle("banqueN/pistes_tout.pkl");j0=lambda z:(pd.Timestamp(z)-pd.Timestamp("2000-01-01")).days
# prévisions à l'aveugle par blocs de dates : apprentissage de la correction sur le passé seulement
A=[("2024-12-20","2025-02-15"),("2025-02-15","2025-07-01"),("2025-10-15","2025-12-15"),("2025-12-15","2026-02-15"),("2026-02-15","2026-07-01"),("2026-10-15","2026-12-01"),("2026-12-01","2027-01-15")];O=[];R_=[]
for a,b in A:
    R=nba2.apprend(X,K,S,j0(a));i=(K.d>=j0(a))&(K.d<j0(b))&(X.n>=3)&(K.so==1);k=K[i].reset_index(drop=True);s=S.reindex(pd.MultiIndex.from_arrays([k.g,k.j]));k["v"],k["mi"]=nba2.prevoit(R,X[i],k,s);k["per"]=a;k["oks"]=s.so.notna().values;T=cinq.traits(X[i],(k.gp+"|"+k.t.astype(str)).values,k.tit,k.v,k.mi);W=pd.concat([k,T.add_prefix("z_")],axis=1);z=[c for c in W if c.startswith("z_")]
    O.append(W);print("RES bloc",a,len(k),round(time.time()-t0),"s",flush=True)
pd.concat(O).reset_index(drop=True).to_pickle("banqueN/cinq_base.pkl")
