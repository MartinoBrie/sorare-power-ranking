import sys,warnings;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import cinq
W=pd.read_pickle("banqueN/cinq_base.pkl");z=[c for c in W if c.startswith("z_")];nz=lambda t:t[z].rename(columns=lambda c:c[2:]);per=sorted(W.per.unique());R=[]
for n,a in enumerate(per):
    if n==0:continue
    P=W[(W.per<a)&W.tit.notna()&(W.m>0)];T=W[W.per==a].copy();M=cinq.apprend(nz(P),P.m-P.mi,P.sc-P.v);dm,dv=cinq.corrige(M,nz(T));ok=T.tit.notna().values;T["dm"]=np.where(ok,dm,0);T["dv"]=np.where(ok,dv,0);R.append(T)
E=pd.concat(R);E=E[E.m>0].reset_index(drop=True);pp=(E.v/E.mi.clip(lower=8)).clip(.3,1.6);moi=E.z_sur.abs()>=.5;eq=(E.z_entre>=.5)|(E.z_sort>=.5);r=lambda x:float((x**2).mean()**.5)
V={"avant":0*E.dm,"points":E.dv,"minutes":pp*E.dm,"minutes, surprise perso":pp*E.dm*moi,"minutes, perso ou même poste":pp*E.dm*(moi|eq),"points, perso ou poste":E.dv*(moi|eq),"moitié-moitié, perso ou poste":(pp*E.dm+E.dv)/2*(moi|eq),"moitié, perso":(pp*E.dm+E.dv)/2*moi}
G=[("TOUT",E.m>0),("débute par surprise",(E.z_st3<.3)&(E.tit==1)),("banc par surprise",(E.z_st3>.7)&(E.tit==0)),("même poste qu'une surprise",eq&~moi),("sans surprise",~moi&~eq)]
for n,d in V.items():
    q=((E.v-E.sc)**2-(E.v+d-E.sc)**2).groupby(E.d).agg(["sum","size"]);a=q["sum"].sum()/len(E);m=((E.v-E.sc)**2-(E.v+d-E.sc)**2).groupby(E.per).mean()
    print("RES",n.ljust(30),f"gain {a:+.2f} ±{2*((q['sum']-a*q['size'])**2).sum()**.5/len(E):.2f}","périodes",m.round(2).tolist(),"|",{g:(round(r(E.sc[w]-E.v[w]-d[w]),2),"biais",round(float((E.sc[w]-E.v[w]-d[w]).mean()),2)) for g,w in G})
print("RES effectifs",{g:int(w.sum()) for g,w in G});d=V["minutes, perso ou même poste"]
print("RES pente vraie/annoncée",[(n,round(float((d[w]*(E.sc-E.v)[w]).sum()/(d[w]**2).sum()),2)) for n,w in(("hausses",d>1),("baisses",d<-1))])
for a,b in((5,99),(3,5),(1.5,3),(-3,-1.5),(-99,-3)):
    w=(d>=a)&(d<b);print("RES correction",a,b,int(w.sum()),f"annoncée {d[w].mean():+.1f} vraie {(E.sc-E.v)[w].mean():+.1f}")
for s in(18,20,25):
    w=(E.v+d>=s)&(d>=3)&(E.tit==1);print("RES pépites",s,int(w.sum()),"par soirée",round(w.sum()/E.d.nunique(),2),f"réel {E.sc[w].mean():.1f} avant {E.v[w].mean():.1f} après {(E.v+d)[w].mean():.1f}")
