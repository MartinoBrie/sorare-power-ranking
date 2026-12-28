"""Vrais résultats : combien de paliers passe chaque façon de choisir l'équipe ?"""
import sys,time;sys.path.insert(0,"recherche")
import pandas as pd,numpy as np
from plib import *
COR=float(sys.argv[2]) if len(sys.argv)>2 else 0.
import multiprocessing as mp,time;Pool=mp.get_context("fork").Pool
PO=("Goalkeeper","Defender","Midfielder","Forward");E=pd.read_pickle("banque/tot.pkl");E=E[E.ps.notna()&(E.mois>="2026-02")].sort_values("date").reset_index(drop=True)
E["dif"]=E.pred-E.groupby(["gid","eq","pos"]).pred.transform("mean");l_=np.clip(E.ps,.004,.996);E["ps"]=1/(1+np.exp(-(np.log(l_/(1-l_))+COR*E.dif.clip(-15,15))))
E["k"]=[PO.index(q) for q in E.pos];E["e_"]=pd.factorize(pd.concat([E["eq"].astype(str)+E["sem"],E.adv.astype(str)+E["sem"]]))[0][:len(E)];E["a_"]=pd.factorize(pd.concat([E["eq"].astype(str)+E["sem"],E.adv.astype(str)+E["sem"]]))[0][len(E):]
u=E[(E.ps>=.5)&(E.gameStarted!=1)&E.banc.astype(bool)];BA=[]
for q in range(4):
    t=u[u.k==q];en=t[t.minsPlayed>0].score.values;r=len(en)/len(t);v=np.percentile(en,np.arange(5,100,10)) if len(en)>30 else np.array([40.]);BA.append((np.concatenate([[0.],v]),np.concatenate([[1-r],np.full(len(v),r/len(v))])));print("RES remplaçant dans le groupe",PO[q],"entre",round(r,3),"moyenne s'il entre",round(float(v.mean()),1))
SEM=[s for s,t in E.groupby("sem") if len(t)>400];QS=E[["q%d"%i for i in range(9)]].values
def une(a):
    s,mode=a;t=E[E["sem"]==s].drop_duplicates("slug");t=t[(t.ps>=.25)&((t.banc.astype(bool)) if UN else True)];I0=t.index.values;rg=np.random.default_rng(int(s.replace("-","")));R=[]
    for _ in range(NG):
        I=I0
        if mode=="pro":lg=rg.choice(E.comp[I].unique());I=I[(E.comp[I]==lg).values]
        I=rg.choice(I,min(len(I),int(rg.integers(60,320) if mode=="arcade" else rg.integers(25,110))),replace=False);bo=rg.choice([1.,1.05,1.1,1.15,1.2,1.3],len(I),p=[.3,.3,.2,.1,.07,.03]);inn=(rg.random(len(I))>.12)*1
        d=E.loc[I];ps=d.ps.values.clip(.01,.985);v=d.pred.values;q=QS[I];sd=(q[:,6]-q[:,2])/1.683;st=(d.gameStarted==1).values;sc=np.where(d.minsPlayed>0,d.score,0.).astype(float)
        def fait(w,av):
            z=lambda a:a[w];return Gal(z(d.k.values),z(np.arange(len(I))),z(d.e_.values),z(d.a_.values),z(inn),z(inn*0),q[w],bo[w],int(mode=="arcade"),ps=ps[w] if av else None,banc=BA)
        for mini in(.6,.4):
            w=np.where(ps>=mini)[0]
            if min(np.bincount(d.k.values[w],minlength=4))<2:continue
            sr=fait(w,False);vr=fait(w,True);D1=departs(d.k.values[w],v[w],sd[w],bo[w],w,inn[w],mode=="arcade");D2=departs(d.k.values[w],v[w]*ps[w]+(1-ps[w])*18,sd[w],bo[w],w,inn[w],mode=="arcade")
            if D1 is None or D2 is None:continue
            dep=(D1[0]+D2[0],D1[1]+D2[1])
            for T in((260,300,360,400,440,480) if mode=="arcade" else(320,360,400,430,450)):
                o=lambda L,k:(sum(sc[w[i]]*(bo[w[i]]+.5*(j==k)) for j,i in enumerate(L)),sum(st[w[i]] for i in L))
                pa,La,ka=sr.best(*dep,T);pb,Lb,kb=vr.best(*dep,T);pc,Lc,kc=vr.best([La],[ka],T,sr,pa-.02)
                R.append((s,mode,mini,T,pa,vr.ev(La,ka,T),*o(La,ka),pb,sr.ev(Lb,kb,T),*o(Lb,kb),pc,sr.ev(Lc,kc,T),*o(Lc,kc)))
    return R
def bil(B,nom):
    w=B.groupby("s")[["d"]].agg(["sum","size"]).d;m=w["sum"].sum()/w["size"].sum();e=(((w["sum"]-m*w["size"])**2).sum())**.5/w["size"].sum()
    print("RES",nom,"n",len(B),"| SITE affiché %.1f vrai calculé %.1f RÉEL %.1f (débutent %.2f) | RISQUE calculé %.1f affiché %.1f RÉEL %.1f (débutent %.2f) | gain réel %+.2f ± %.2f | variante 2 pts réel %.1f"%(*[100*B[c].mean() for c in("pa","va")],100*B.ya.mean(),B.na.mean(),100*B.pb.mean(),100*B.sb.mean(),100*B.yb.mean(),B.nb.mean(),100*m,100*1.96*e,100*B.yc.mean()),flush=True)
if __name__=="__main__":
    t0=time.time()
    for UN in(0,1):
        for mode in("arcade","pro"):
            NG=int(sys.argv[1]) if len(sys.argv)>1 else 40
            with Pool(4) as p:B=pd.DataFrame([x for r in p.imap_unordered(une,[(s,mode) for s in SEM]) for x in r],columns=["s","mode","mini","T","pa","va","ta","na","pb","sb","tb","nb","pc","sc_","tc","nc"])
            for c in "abc":B["y"+c]=(B["t"+c]>=B["T"])*1.
            B["d"]=B.yb-B.ya;print("RES =====",mode,"joueurs dans le groupe" if UN else "tous les joueurs","semaines",B.s.nunique(),round(time.time()-t0),"s")
            for mi in(.6,.4):
                b=B[B.mini==mi]
                for T,t in b.groupby("T"):bil(t,f"mini {mi} palier {T}")
                bil(b,f"mini {mi} TOTAL")
            z=B[B.mini==.6]
            for k,t in z.groupby(pd.cut(z.pb,[0,.05,.1,.2,.3,.4,.5,.6,.7,.8,1])):print("RES   tranche calculée",k,len(t),"annoncé %.1f réel %.1f"%(100*t.pb.mean(),100*t.yb.mean()))
