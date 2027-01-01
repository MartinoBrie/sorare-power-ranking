import pandas as pd,numpy as np
b,v,f=[pd.read_pickle("banqueN/styl_%s.pkl"%x) for x in("base","vrai","faux")];assert (b.j.values==v.j.values).all() and (b.gp.values==f.gp.values).all()
E=b.copy();E["vrai"]=v.v;E["vraip"]=v["pub"];E["faux"]=f.v;E["fauxp"]=f["pub"];E["mel"]=(E.v+E.vrai)/2;E=E[E.m>0]
def cmp(t,r,c):
    g=((t[r]-t.sc)**2-(t[c]-t.sc)**2).groupby(t.d).agg(["sum","size"]);m=g["sum"].sum()/g["size"].sum();e=((g["sum"]-m*g["size"])**2).sum()**.5/g["size"].sum();return f"{c} {((t[c]-t.sc)**2).mean()**.5:.3f} gain {m:+.2f}±{2*e:.2f}"
ty=E.y_type
for n,t in(("TOUT",E),*[("depuis "+p,x) for p,x in E.groupby("per")],("projeté 20+",E[E.v>=20]),("projeté 35+",E[E.v>=35]),("slasheurs",E[ty==0]),("shooteurs",E[ty==1]),("intérieurs écartés",E[ty==2]),("intérieurs",E[ty==3])):
    r=lambda c:((t[c]-t.sc)**2).mean()**.5
    print("RES",n,len(t),f"| site {r('v'):.3f}",cmp(t,"v","vrai"),cmp(t,"v","faux"),cmp(t,"v","mel"),f"| sans Sorare {r('pub'):.3f}",cmp(t,"pub","vraip"),cmp(t,"pub","fauxp"))
# la question posée : le modèle se trompe-t-il contre certains styles ?
E["e"]=E.sc-E.v;E["es"]=E.sc-E.sor;E["em"]=E.sc-E["pub"]
J=E[E.v>=15]
for nom,t,c in(("intérieurs, raquette ouverte",J[J.y_type==3],"y_d_raq"),("intérieurs, rebonds laissés",J[J.y_type==3],"y_rr"),("intérieurs, total laissé au profil",J[J.y_type==3],"y_rt"),("shooteurs, tirs à 3 laissés",J[J.y_type==1],"y_d_tpa"),("shooteurs, total laissé au profil",J[J.y_type==1],"y_rt"),("slasheurs, total laissé",J[J.y_type==0],"y_rt"),("tous, calcul stat par stat",J,"y_dv1"),("rebonds, adversaire qui tire à 3",J[J.y_type>=2],"y_o_tpa"),("intérieurs, grand d'en face absent",J[J.y_type>=2],"y_dabb"),("tous, présents d'en face au rebond",J[J.y_type>=2],"y_qd")):
    q=pd.qcut(t[c].rank(method="first"),5,labels=False);g=t.groupby(q);s=t.e.std()/np.sqrt(len(t)/5)
    print("RES",nom,len(t),"| score moyen",g.sc.mean().round(1).tolist(),"prévu",g.v.mean().round(1).tolist(),"| erreur site",g.e.mean().round(2).tolist(),"Sorare",g.es.mean().round(2).tolist(),f"±{2*s:.2f}","corr",round(float(t[c].corr(t.e,method='spearman')),3))
