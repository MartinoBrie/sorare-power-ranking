import sys,time,warnings,pickle;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import nba2,cinq
t0=time.time();X,K,S,Y=pickle.load(open("banqueN/piste.pkl","rb"));X=X.reset_index(drop=True);K=K.reset_index(drop=True);K["tit"]=Y.o_tit.values;nt=K.groupby(["gp","t"]).tit.transform("sum");K.loc[nt!=5,"tit"]=np.nan;print("RES cinq connu",round(float(K.tit.notna().mean()),3))
F=pd.read_pickle("banqueN/pistes_tout.pkl");j0=lambda z:(pd.Timestamp(z)-pd.Timestamp("2000-01-01")).days
# prévisions à l'aveugle par blocs de dates : apprentissage de la correction sur le passé seulement
A=[("2024-12-20","2025-02-15"),("2025-02-15","2025-07-01"),("2025-10-15","2025-12-15"),("2025-12-15","2026-02-15"),("2026-02-15","2026-07-01"),("2026-10-15","2026-12-01"),("2026-12-01","2027-01-15")];O=[];R_=[]
for a,b in A:
    R=nba2.apprend(X,K,S,j0(a));i=(K.d>=j0(a))&(K.d<j0(b))&(X.n>=3)&(K.so==1);k=K[i].reset_index(drop=True);s=S.reindex(pd.MultiIndex.from_arrays([k.g,k.j]));k["v"],k["mi"]=nba2.prevoit(R,X[i],k,s);k["per"]=a;k["oks"]=s.so.notna().values;T=cinq.traits(X[i],(k.gp+"|"+k.t.astype(str)).values,k.tit,k.v,k.mi);W=pd.concat([k,T.add_prefix("z_")],axis=1);z=[c for c in W if c.startswith("z_")]
    if len(O)>=1:
        P=pd.concat(O);P=P[P.tit.notna()];M=cinq.apprend(P[z].rename(columns=lambda c:c[2:]),P.m-P.mi,P.sc-P.v);dm,dv=cinq.corrige(M,T);ok=k.tit.notna().values;W["v2"]=k.v+np.where(ok,dv,0);W["mi2"]=np.clip(k.mi+np.where(ok,dm,0),0,42);W["v3"]=k.v+np.where(ok,np.clip(k.v/k.mi.clip(lower=8),.3,1.6)*dm,0);R_.append(W)
    O.append(W);print("RES bloc",a,len(k),round(time.time()-t0),"s",flush=True)
E=pd.concat(R_);E=E[E.m>0].reset_index(drop=True);r=lambda x:float((x**2).mean()**.5)
G=E.merge(F[["gp","t","j","v_titu","m_titu"]],on=["gp","t","j"],how="left")
def dit(n,t):
    q=((t.v-t.sc)**2-(t.v2-t.sc)**2).groupby(t.d).agg(["sum","size"]);a=q["sum"].sum()/q["size"].sum()
    print("RES",n.ljust(32),len(t),f"| réel {t.sc.mean():.1f} avant {t.v.mean():.1f} après {t.v2.mean():.1f} | erreur {r(t.sc-t.v):.3f} -> {r(t.sc-t.v2):.3f} (par les minutes seules {r(t.sc-t.v3):.3f}) gain {a:+.2f} ±{2*((q['sum']-a*q['size'])**2).sum()**.5/q['size'].sum():.2f} | minutes réelles {t.m.mean():.1f} avant {t.mi.mean():.1f} après {t.mi2.mean():.1f} erreur {(t.m-t.mi).abs().mean():.2f} -> {(t.m-t.mi2).abs().mean():.2f}")
dit("TOUT",G);[dit("  depuis "+p,x) for p,x in G.groupby("per")];H=G[G.v_titu.notna()];print("RES modèle complet avec le cinq",round(r(H.sc-H.v_titu),3),"correction légère",round(r(H.sc-H.v2),3),"sans",round(r(H.sc-H.v),3))
dit("remplaçant qui débute",G[(G.z_st3<.3)&(G.tit==1)]);dit("titulaire sur le banc",G[(G.z_st3>.7)&(G.tit==0)]);dit("rôle habituel",G[(G.z_sur.abs()<.3)])
d=G.v2-G.v
for a,b in((3,99),(2,3),(1,2),(-1,1),(-2,-1),(-99,-2)):
    t=G[(d>=a)&(d<b)]
    if len(t):print("RES correction entre",a,"et",b,":",len(t),f"{100*len(t)/len(G):.1f} % | annoncée {d[t.index].mean():+.1f} vraie {(t.sc-t.v).mean():+.1f}")
p=G[(G.v2>=20)&(d>=3)];print("RES pépites (20+ et +3)",len(p),"par soirée",round(len(p)/G.d.nunique(),2),f"réel {p.sc.mean():.1f} avant {p.v.mean():.1f} après {p.v2.mean():.1f}")
