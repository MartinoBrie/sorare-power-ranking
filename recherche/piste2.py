import pandas as pd,numpy as np,os
N=[f[2:-4] for f in sorted(os.listdir("banqueN")) if f.startswith("p_")];b=pd.read_pickle("banqueN/p_base.pkl");E=b.copy()
for n in N:
    v=pd.read_pickle("banqueN/p_%s.pkl"%n);assert (v.j.values==b.j.values).all();E["v_"+n]=v.v.values;E["p_"+n]=v["pub"].values;E["m_"+n]=v.mi.values
E=E[E.m>0]
def cmp(t,r,c):
    g=((t[r]-t.sc)**2-(t[c]-t.sc)**2).groupby(t.d).agg(["sum","size"]);m=g["sum"].sum()/g["size"].sum();e=((g["sum"]-m*g["size"])**2).sum()**.5/g["size"].sum();return ((t[c]-t.sc)**2).mean()**.5,m,2*e
print("RES base",len(E),"RMSE",round(float(((E.v-E.sc)**2).mean()**.5),3),"Sorare",round(float(((E.sor-E.sc)**2).mean()**.5),3),"variance totale",round(float(E.sc.std()),2))
for n in N:
    a,m,e=cmp(E,"v","v_"+n);p,q,f=cmp(E,"pub","p_"+n);P=[round(cmp(t,"v","v_"+n)[1],2) for _,t in E.groupby("per")];h=E[E.v>=25];x,y,z=cmp(h,"v","v_"+n);u=(E["m_"+n]-E.m).abs().mean()
    print("RES piste",n.ljust(9),f"RMSE {a:.3f} gain {m:+.2f}±{e:.2f} | par période {P} | projetés 25+ {y:+.2f}±{z:.2f} | sans Sorare {q:+.2f}±{f:.2f} | erreur minutes {u:.3f}")
E.to_pickle("banqueN/pistes_tout.pkl")
