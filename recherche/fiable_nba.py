import json,sys,time,warnings;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import nba2,risque as RQ
t0=time.time();B=json.load(open("cache/nba.json"));AN=range(2021,2028);nba2.telecharge("cache/pub",AN);H,noms=nba2.publics("cache/pub",AN);T,P,tard=nba2.fusion(B,H,noms);S=nba2.projections(B,P,tard);M,X,K=nba2.rejoue(H);j0=lambda z:(pd.Timestamp(z)-pd.Timestamp("2000-01-01")).days;O=[]
K["l10"]=K[K.m>0].groupby("j").sc.transform(lambda x:x.shift().rolling(10,min_periods=1).mean());K["l10"]=K.groupby("j").l10.ffill()
for a,b in(("2025-10-15","2026-01-15"),("2026-01-15","2026-07-01"),("2026-10-15","2027-01-01")):
    a,b=j0(a),j0(b);R=nba2.apprend(X,K.drop(columns="l10"),S,a);i=(K.d>=a)&(K.d<b)&(X.n>=3)&(K.so==1);k=K[i].reset_index(drop=True);v,mi=nba2.prevoit(R,X[i],k,S.reindex(pd.MultiIndex.from_arrays([k.g,k.j])));q=nba2.dispersion(R,X[i],k.j.values,v);k["pred"]=v
    for z in range(9):k["q%d"%z]=q[:,z]
    O.append(k);print("RES bloc",len(k),round(time.time()-t0),"s",flush=True)
E=pd.concat(O).dropna(subset=["l10"]).reset_index(drop=True);E["jr"]=E.d
for a,b in((0,10),(10,20),(20,30),(30,40),(40,50),(50,90)):
    t=E[(E.pred>=a)&(E.pred<b)];w=t.assign(e=t.sc-t.pred).groupby("jr").e.agg(["sum","size"]);m=w["sum"].sum()/w["size"].sum();print("RES projeté",a,b,len(t),"annoncé",round(t.pred.mean(),1),"écart réel %+.2f +-%.2f"%(m,(((w["sum"]-m*w["size"])**2).sum())**.5/w["size"].sum()),"| sous q5,q20,q50,q80,q95",[round(float((t.sc<t["q%d"%i]).mean()),3) for i in(0,2,4,6,8)])
print("RES pente",np.polyfit(E.pred,E.sc,1).round(3).tolist())
pr,sc=E.pred.values,E.sc.values;et=np.clip(np.floor(np.round(E.l10.values)/5),2,10).astype(int);qs=E[["q%d"%i for i in range(9)]].values;rng=np.random.default_rng(1);L_=[]
def sac(v,w,cap=32):
    b=[{0:(0.,())}]+[{} for _ in range(5)]
    for i in np.argsort(-v)[:60]:
        if v[i]<=0:break
        for k in range(4,-1,-1):
            for c,(s,l) in list(b[k].items()):
                if c+w[i]<=cap and s+v[i]>b[k+1].get(c+w[i],(-1,))[0]:b[k+1][c+w[i]]=(s+v[i],l+(i,))
    return max(b[5].values(),default=(0,()))[1]
for d,t in E.groupby("jr"):
    if len(t)<50:continue
    I=t.index.values
    for _ in range(14):
        ix=rng.choice(I,min(len(I),int(rng.integers(25,160))),replace=False);bo=rng.choice([1.,1.05,1.1,1.15,1.2,1.3],len(ix),p=[.3,.3,.2,.1,.07,.03]);l=sac(pr[ix]*bo,et[ix])
        if len(l)<5:continue
        z=np.ones(1)
        for i in l:z=np.convolve(z,RQ.pmf(qs[ix[i]],bo[i],170,110.))
        u=z[::-1].cumsum()[::-1];tot=sum(sc[ix[i]]*bo[i] for i in l);m=sum(pr[ix[i]]*bo[i] for i in l);g=np.arange(len(z));mu=(g*z).sum();sd=((g-mu)**2*z).sum()**.5
        for T_ in(150,180,210,230,260,290):L_.append((d,T_,u[T_],tot>=T_,tot-m,(tot-mu)/sd,mu-m))
B=pd.DataFrame(L_,columns=["jr","T","p","y","e","z","mm"])
def bil(t):
    w=t.assign(e=t.y-t.p).groupby("jr").e.agg(["sum","size"]);m=w["sum"].sum()/w["size"].sum();return "annoncé %.1f %% réel %.1f %% écart %+.1f +-%.1f n=%d"%(100*t.p.mean(),100*t.y.mean(),100*m,100*(((w["sum"]-m*w["size"])**2).sum())**.5/w["size"].sum(),len(t))
print("RES soirs",B.jr.nunique(),"équipes",len(B)//6)
for T_,t in B.groupby("T"):print("RES palier",T_,bil(t))
for k,t in B.groupby(pd.cut(B.p,[0,.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,1])):print("RES tranche",k,bil(t))
t=B[B["T"]==150];w=t.groupby("jr").e.mean();print("RES total réel moins annoncé",round(w.mean(),2),"+-",round(w.std()/len(w)**.5,2),"écart-type réduit",round(t.z.std(),3),"moyenne de la loi moins projection",round(t.mm.mean(),2))
