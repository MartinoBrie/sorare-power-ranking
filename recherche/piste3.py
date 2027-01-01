import pandas as pd,numpy as np,pickle
E=pd.read_pickle("banqueN/pistes_tout.pkl");X,K,S,Y=pickle.load(open("banqueN/piste.pkl","rb"));k=K[["gp","t","j"]].copy();k["tit"]=Y.o_tit.values;k["hab"]=X.st3.values;k["st1"]=X.st1.values;k["base"]=X.base.values;E=E.merge(k,on=["gp","t","j"],how="left")
E["e"]=E.sc-E.v;r=lambda x:(x**2).mean()**.5
for n,t in(("remplaçant habituel qui débute",E[(E.hab<.3)&(E.tit==1)]),("  dont projetés 15+",E[(E.hab<.3)&(E.tit==1)&(E.v>=15)]),("titulaire habituel sur le banc",E[(E.hab>.7)&(E.tit==0)]),("entre les deux, débute",E[E.hab.between(.3,.7)&(E.tit==1)]),("entre les deux, sur le banc",E[E.hab.between(.3,.7)&(E.tit==0)]),("rôle habituel",E[((E.hab>.7)&(E.tit==1))|((E.hab<.3)&(E.tit==0))])):
    print("RES",n,len(t),f"{100*len(t)/len(E):.1f} %","| réel %.1f site %.1f avec le cinq %.1f | écart site %+.2f ±%.2f, avec le cinq %+.2f | RMSE %.2f -> %.2f"%(t.sc.mean(),t.v.mean(),t.v_titu.mean(),t.e.mean(),2*t.e.std()/len(t)**.5,(t.sc-t.v_titu).mean(),r(t.e),r(t.sc-t.v_titu)))
g=E[(E.hab<.3)&(E.tit==1)|(E.hab>.7)&(E.tit==0)].groupby("gp").size();print("RES surprises par match",round(float(g.sum()/E.gp.nunique()),2))
d=(E.v_titu-E.v).abs();print("RES projection déplacée de 2 points ou plus",round(float((d>=2).mean()),3),"de 4",round(float((d>=4).mean()),3))
# moyenne de plusieurs modèles, témoin compris
for c in(["v","v_faux"],["v","v_minutes","v_cote","v_faux"],["v_minutes","v_cote"]):
    m=E[c].mean(axis=1);q=((E.v-E.sc)**2-(m-E.sc)**2).groupby(E.d).agg(["sum","size"]);a=q["sum"].sum()/q["size"].sum();print("RES mélange",c,round(r(E.sc-m),3),"gain %+.2f ±%.2f"%(a,2*((q["sum"]-a*q["size"])**2).sum()**.5/q["size"].sum()))
