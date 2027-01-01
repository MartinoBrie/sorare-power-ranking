"""Qui prend la place d'un titulaire absent ? Chance d'être titulaire, mois par mois à l'aveugle en 2026."""
import sys,warnings,time,pickle;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
from modele import titu
T0=time.time();d,r,prix,passe=pickle.load(open("src/etat.pkl","rb"));X=titu.tableau(d).reset_index(drop=True);
for c in("gid","eq","pos","slug","comp"):X[c]=X[c].astype(str).astype(object)
print("RES tableau",len(X),round(time.time()-T0),"s",flush=True);X["mois"]=X.date.dt.strftime("%Y-%m");X["b"]=X.banc.astype(bool)
X["out"]=(~X.b)&(X.f4>=.35)   # absent habituel, supposé connu avant le match comme le sont les blessés et suspendus
X["libre"]=((X.f4*X.out).groupby([X.gid,X["eq"],X.pos]).transform("sum")-X.f4*X.out);X["dr"]=X.f12.where(~X.out);X["rg"]=X.groupby(["gid","eq","pos"]).dr.rank(ascending=False).fillna(9);X["tl"]=(X.f4*X.out).groupby([X.gid,X["eq"]]).transform("sum")-X.f4*X.out
a=X.f12.where(~X.out).fillna(0);X["part"]=X.f12/(a.groupby([X.gid,X["eq"],X.pos]).transform("sum")+.05)
print("RES lignes",len(X),"absents habituels",round(float(X.out.mean()),3),round(time.time()-T0),"s",flush=True)
sg=lambda z:1/(1+np.exp(-z));lo=lambda p:np.log(np.clip(p,.002,.998)/(1-np.clip(p,.002,.998)))
def cale(l,b):
    u,v=-6.,8.
    for _ in range(32):
        z=(u+v)/2
        if sg(l+z).sum()<b:u=z
        else:v=z
    return z
def equi(X,p0,p,lam,gard=True,champ=True):
    """lam : part de la place d'un absent qui va à un joueur du même poste ; le reste va à toute l'équipe"""
    q=p.copy();out=X.out.values;po=X.pos.values
    for _,ix in X.reset_index(drop=True).groupby(["gid","eq"]).indices.items():
        for gk,but in((True,1.),(False,10.)):
            u=ix[(po[ix]=="Goalkeeper")==gk]
            if not len(u) or p0[u].sum()<.55*but:continue
            if not gk:
                but=float(X.st.values[u].sum())-.01*out[u].sum()
                if but<6:continue
            v=u[~out[u]]
            if not len(v) or len(v)<=but:
                if len(v) and gk and out[u].any() and len(v)==1:q[v]=np.maximum(q[v],.9)
                continue
            l=lo(p[v])
            if not gk and lam>0:
                for s in set(po[v]):
                    m=po[v]==s;perdu=p0[u][(po[u]==s)&out[u]].sum()
                    if perdu>.1 and m.sum()>1:
                        t=min(p[v][m].sum()+lam*perdu,m.sum()-.3)
                        if t>p[v][m].sum():l[m]+=cale(l[m],t)
            q[v]=sg(l+cale(l,min(but-.0*out[u].sum(),len(v)-.5)))
    q[out]=.01;return q
PLUS=["libre","rg","tl","part"];R=[]
for m in[m for m in sorted(X.mois.unique()) if m>="2026-01"]:
    a,b=X[(X.mois<m)],X[X.mois==m].reset_index(drop=True)
    if len(b)<300:continue
    b=b.copy();p0=titu.proba(titu.apprend(a,3),b);p=np.where(b.out,np.minimum(p0,.01),p0)
    ap=a[~a.out];co=titu.COL;titu.COL=co+PLUS;p1=titu.proba(titu.apprend(ap,3),b);titu.COL=co;p1=np.where(b.out,.01,p1)
    b["site"]=np.where(b.out,.01,titu.equilibre(b,p));b["brut"]=p;gk=(b.pos=="Goalkeeper").values;z=equi(b,p,p,0.);b["site"]=np.where(gk,b.site,z)
    for l in(0.,.25,.5):b["reg%d"%(l*100)]=equi(b,p0,p,l)
    for l in(0.,):b["app%d"%(l*100)]=equi(b,p0,p1,l)
    b["appx"]=p1;b["mel"]=(b.reg0+b.app0)/2;R.append(b);print("RES mois",m,len(b),round(time.time()-T0),"s",flush=True)
E=pd.concat(R).reset_index(drop=True);E=E[~E.out];C=["site","brut","reg0","reg25","reg50","appx","app0","mel"]
br=lambda t,c:float(((t[c]-t.st)**2).mean())
def dit(n,t):
    print("RES",n,len(t),"| débute",round(float(t.st.mean()),3),"| annoncé",{c:round(float(t[c].mean()),3) for c in C},"| erreur",{c:round(br(t,c)*1000,1) for c in C})
G=E.pos=="Goalkeeper"
mx=E.groupby(["gid","eq","pos"]).f12.transform("max");un=G&(E.libre>=.5)
dit("TOUT",E);dit("gardiens",E[G]);dit("gardiens, titulaire absent",E[un]);dit("  dont le premier remplaçant",E[un&(E.f12==mx)]);dit("joueurs de champ",E[~G]);dit("champ, un titulaire du même poste absent",E[~G&(E.libre>=.5)]);dit("champ, deux absents ou plus au poste",E[~G&(E.libre>=1.3)]);dit("champ, remplaçants habituels, absent au poste",E[~G&(E.libre>=.5)&(E.f4<.35)]);dit("champ, personne d'absent au poste",E[~G&(E.libre<.2)])
for c in C[1:]:
    q=((E.site-E.st)**2-(E[c]-E.st)**2);z=q.groupby([E.gid,E["eq"]]).sum();s=z.sum()/len(E);print("RES gain",c,"%+.2f ±%.2f pour mille"%(1000*s,2000*((z-z.mean())**2).sum()**.5/len(E)),"mois gagnés",int((q.groupby(E.mois).mean()>0).sum()),"/",E.mois.nunique())
t=E[un&(E.f12==mx)];print("RES calibrage premier remplaçant gardien",[(round(float(x.app0.mean()),2),round(float(x.reg0.mean()),2),round(float(x.st.mean()),2),len(x)) for _,x in t.groupby(pd.qcut(t.reg0.rank(method="first"),4,labels=False))])
L=E[(E["eq"]=="real-madrid-madrid")&G];print("RES Real, gardiens",L[["date","f12","libre","site","reg0","app0","st"]].tail(8).round(2).astype(str).values.tolist())
