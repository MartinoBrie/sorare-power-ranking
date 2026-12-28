"""Le % titulaire peut-il apprendre de la projection du joueur ? Appris sur le passé, jugé sur les mois suivants."""
import pandas as pd,numpy as np
from sklearn.linear_model import LogisticRegression
E=pd.read_pickle("banque/tot.pkl");E=E[E.ps.notna()].copy();E["st"]=(E.gameStarted==1)*1;E["gr"]=E.banc.astype(bool);lo=lambda p:np.log(np.clip(p,.004,.996)/(1-np.clip(p,.004,.996)))
E["pz"]=E.pred-E.groupby(["mois","pos"]).pred.transform("mean");g=E.groupby(["gid","eq","pos"]);E["rg"]=g.pred.rank(ascending=False,pct=True)
E["dif"]=E.pred-g.pred.transform(lambda x:x.mean())
def X(t):l=lo(t.ps.values);return np.column_stack([l,np.clip(l,1,None),t.pz/10,t.dif/10,l*t.pz/10,(t.pos=="Goalkeeper")*1.,(t.pos=="Defender")*1.,(t.pos=="Forward")*1.])
O=[]
for m in sorted(E.mois.unique()):
    if m<"2026-04":continue
    a,b=E[E.mois<m],E[E.mois==m].copy()
    for nom,f in(("tous",slice(None)),("groupe",a.gr)):
        c=LogisticRegression(C=1.,max_iter=1000).fit(X(a[f] if nom!="tous" else a),(a[f] if nom!="tous" else a).st);b["n_"+nom]=c.predict_proba(X(b))[:,1]
    O.append(b)
O=pd.concat(O);print("RES coefficients",c.coef_.round(2).tolist())
def ll(p,y):p=np.clip(p,.005,.995);return -(y*np.log(p)+(1-y)*np.log(1-p)).mean()
for nom,t in(("tous",O),("groupe",O[O.gr]),("groupe, projeté 55+",O[O.gr&(O.pred>=55)]),("tous, projeté 55+",O[O.pred>=55])):
    print("RES",nom,len(t),"débutent",t.st.mean().round(3),*[f"| {c} {t[c].mean():.3f} perte {ll(t[c],t.st):.4f} Brier {((t[c]-t.st)**2).mean():.4f}" for c in("ps","n_tous","n_groupe")])
for c in("ps","n_tous","n_groupe"):
    for h in(0,1):
        t=O[O.gr&((O.pred>=54)==bool(h))];print("RES",c,"meilleurs" if h else "autres",[(f"{a:.2f}",len(z),round(float(z[c].mean()),3),round(float(z.st.mean()),3)) for a,b in((.4,.6),(.6,.7),(.7,.8),(.8,.9),(.9,.95),(.95,1.01)) for z in[t[(t[c]>=a)&(t[c]<b)]] if len(z)>40])
# par mois
print("RES par mois, gain de perte (groupe)",{m:round(ll(t.ps,t.st)-ll(t.n_groupe,t.st),4) for m,t in O[O.gr].groupby("mois")})
u=E[(E.ps>=.5)&(E.st==0)&E.gr];u=u.assign(en=u.minsPlayed>0,h=u.pred>=54);print("RES remplaçants",u.groupby(["pos","h"]).agg(n=("en","size"),entre=("en","mean")).round(3).reset_index().values.tolist());v=u[u.en];print("RES score des entrants",v.groupby(["pos","h"]).score.agg(["mean","std","size"]).round(1).reset_index().values.tolist())
iv=lambda x:1/(1+np.exp(-x))
for c in(.04,.06,.08,.1):
    for cl in(8,15):
        p=pd.Series(iv(lo(E.ps.values)+c*np.clip(E.dif,-cl,cl).values),E.index);R=[]
        for nom,f in(("tous",E.ps>0),("groupe",E.gr),("55+",E.pred>=55),("55+ groupe",E.gr&(E.pred>=55)),("annoncé 60+",E.ps>=.6)):
            g=E[f].groupby("mois").apply(lambda t:ll(t.ps,t.st)-ll(p[t.index],t.st));R.append(f"{nom} {ll(E.ps[f],E.st[f])-ll(p[f],E.st[f]):+.4f} mois gagnés {(g>0).sum()}/{len(g)}")
        print("RES correction",c,"borne",cl,"|"," | ".join(R))
