import sys,warnings,time,pickle,json,os;warnings.filterwarnings("ignore");sys.path.insert(0,".")
import numpy as np,pandas as pd
from modele import risque as RQ
def juge(n,q,p,y):
    print("RES",n,len(y),"sous chaque seuil",[round(float((y<q[:,i]).mean()),3) for i in range(9)],"| attendu",RQ.Q);e=q[:,6]-p;b=np.digitize(e,np.quantile(e,(.2,.8)))
    for k,t in((0,"constants"),(1,"moyens"),(2,"explosifs")):print("RES   ",t,"proj",round(p[b==k].mean(),1),"réel",round(y[b==k].mean(),1),"seuil 20 %",round(q[b==k,6].mean(),1),"dépassé",round((y[b==k]>q[b==k,6]).mean(),3),"seuil 80 %",round(q[b==k,2].mean(),1),"dépassé",round((y[b==k]>q[b==k,2]).mean(),3))
if sys.argv[1]=="foot":
    from modele.score import *
    d=pickle.load(open("cache/etat.pkl","rb"))[0];g=lambda V:V[V.prim&V.comp.isin(GRANDS)&(V.gameStarted==1)&(V.date>"2025-08-01")&V.lf.notna()].reset_index(drop=True)
    dc=d[d.club&(d.comp!="friendlies")];A=g(variables(d,ajuste=True));W=g(voisins(etats(dc,effets(contexte(dc),pd.Timestamp("2026-10-15",tz="UTC")),**REG),**REG));c="2026-10-15";t0=time.time()
    a,b=A[A.date<c],A[A.date>=c].set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"]);wa,wb=W[W.date<c],W[W.date>=c].set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"])
    f=RQ.foot(a,wa,lambda x,y:mecanique(x,y,**CFG),lambda x,y:predit(x,y,**REG),melange);P=melange(mecanique(a.set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"]),b,**CFG),predit(wa.set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"]),wb,**REG));P=P[P.pred.notna()];print("RES appris",f.n,round(time.time()-t0),"s");juge("foot",f(P.pred.values,P.pdec.values,P.slug.values,P.pos.values),P.pred.values,P.score.values)
else:
    from modele import nba2
    B=json.load(open("cache/nba.json"));AN=range(2021,2028);nba2.telecharge("cache/pub",AN);H,noms=nba2.publics("cache/pub",AN);T,P,tard=nba2.fusion(B,H,noms);S=nba2.projections(B,P,tard);M,X,K=nba2.rejoue(H);a=(pd.Timestamp("2026-10-15")-pd.Timestamp("2000-01-01")).days
    R=nba2.apprend(X,K,S,a);i=(K.d>=a)&(X.n>=3)&(K.so==1);k=K[i].reset_index(drop=True);v,mi=nba2.prevoit(R,X[i],k,S.reindex(pd.MultiIndex.from_arrays([k.g,k.j])));pickle.dumps(R);juge("nba",nba2.dispersion(R,X[i],k.j.values,v),v,k.sc.values)
