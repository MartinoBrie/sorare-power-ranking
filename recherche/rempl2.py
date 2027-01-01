"""Présence dans le groupe : aide-t-elle à désigner le remplaçant ?"""
import sys,warnings,time,pickle;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
from modele import titu
T0=time.time();d,r,prix,passe=pickle.load(open("src/etat.pkl","rb"));X=titu.tableau(d).reset_index(drop=True)
# présence dans le groupe aux 8 derniers matchs DE L'ÉQUIPE (un joueur absent de la feuille compte comme absent)
D=d[d.club&d.prim&(d.comp!="friendlies")].copy();D["b"]=D.banc.astype(bool);eqm={e:t.drop_duplicates("gid").sort_values("date")[["date","gid"]].values for e,t in D.groupby("eq")};IN=set(zip(D.slug[D.b],D["eq"][D.b],D.gid[D.b].astype(str)))
def pres(s,e,t,k=8):
    c=eqm.get(e);i=np.searchsorted(c[:,0],t) if c is not None else 0;L=c[max(0,i-k):i,1] if i else [];return np.mean([(s,e,str(g)) in IN for g in L]) if len(L) else np.nan
X["grp"]=[pres(s,e,t) for s,e,t in zip(X.slug,X["eq"],X.date)];X["grp3"]=[pres(s,e,t,3) for s,e,t in zip(X.slug,X["eq"],X.date)]
X["mois"]=X.date.dt.strftime("%Y-%m");X["out"]=(~X.banc.astype(bool))&(X.f4>=.35);X=titu.places(X,X.out).reset_index(drop=True);a=[X.gid.astype(str),X["eq"].astype(str),X.pos.astype(str)];X["rgrp"]=X.grp.where(~X.out).groupby(a).rank(ascending=False,method="min").fillna(9);X["chance"]=np.nan
print("RES lignes",len(X),round(time.time()-T0),"s",flush=True);R=[];co=list(titu.COL);V=dict(site=co,v_grp=co+["grp","grp3"],v_rang=co+["grp","grp3","rgrp"])
for m in[m for m in sorted(X.mois.unique()) if m>="2026-01"]:
    a,b=X[(X.mois<m)&~X.out],X[X.mois==m].reset_index(drop=True)
    if len(b)<300:continue
    h=b.out.values
    for n,c in V.items():
        titu.COL=c;M=titu.apprend(a,4);p0=titu.proba(M,titu.places(b,np.zeros(len(b),bool)));p=np.where(h,.01,titu.proba(M,b));b[n]=titu.equilibre(b,p,p0,h)
        if n=="site":
            gk=(b.pos=="Goalkeeper").values;mx=b.grp.where(~h).groupby([b.gid.astype(str),b["eq"].astype(str),b.pos.astype(str)]).transform("max").values
            for nom,fa in(("regle3",.33),("regle10",.1)):
                q=p.copy();w=gk&~h&(b.grp.values<=.13)&(mx>=.6);q[w]=(p[w]/(1-p[w])*fa)/(1+p[w]/(1-p[w])*fa);b[nom]=titu.equilibre(b,q,p0,h)
    R.append(b);print("RES mois",m,round(time.time()-T0),"s",flush=True)
E=pd.concat(R).reset_index(drop=True);E=E[~E.out];C=["site","regle3","regle10","v_grp","v_rang"];G=E.pos=="Goalkeeper"
def dit(n,t):print("RES",n,len(t),"| débute",round(float(t.st.mean()),3),{c:(round(float(t[c].mean()),3),round(1000*float(((t[c]-t.st)**2).mean()),1)) for c in C})
dit("TOUT",E);dit("champ",E[~G]);dit("gardiens",E[G]);u=E[G&(E.libre>=.5)];dit("gardiens, titulaire absent",u)
for c in C:
    k=u.loc[u.groupby(["gid","eq"])[c].idxmax()];print("RES favori désigné par",c,len(k),"annoncé",round(float(k[c].mean()),3),"débute",round(float(k.st.mean()),3),[(round(float(x[c].mean()),2),round(float(x.st.mean()),2)) for _,x in k.groupby(pd.qcut(k[c].rank(method="first"),4,labels=False))])
    j=u[(u.grp<=.13)];print("RES   jamais dans le groupe",c,len(j),"annoncé",round(float(j[c].mean()),3),"débute",round(float(j.st.mean()),3))
for c in C[1:]:
    for nom,t in(("tout",E),("gardiens",E[G]),("champ",E[~G])):
        q=((t.site-t.st)**2-(t[c]-t.st)**2);z=q.groupby([t.gid.astype(str),t["eq"].astype(str)]).sum();print("RES gain",c,nom,"%+.2f ±%.2f"%(1000*z.sum()/len(t),2000*((z-z.mean())**2).sum()**.5/len(t)),"mois",int((q.groupby(t.mois).mean()>0).sum()),"/",t.mois.nunique())
w=E[(E["eq"]=="real-madrid-madrid")&G];print("RES Real",[(str(x.date)[:10],x.slug,round(x.f12,2),round(x.grp,2),x.st) for x in w.tail(6).itertuples()])
