import pickle,warnings;warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
P,AL=pickle.load(open("banque/dist2.pkl","rb"));y=P.score.values
for k in("actuel","scén","scén recalé"):
    mu=AL[k][:,1:].sum(1)
    for lo,hi in((52,57),(57,62),(62,100)):
        w=(mu>=lo)&(mu<hi);d=pd.Series((y-mu)[w]);print("RES biais",k,lo,hi,int(w.sum()),"%+.2f±%.2f"%(d.mean(),d.std()/len(d)**.5),"par mois",d.groupby(P.mois.values[w]).mean().round(1).to_dict())
B=pickle.load(open("banque/B.pkl","rb"));lo=lambda p:np.log(p/(1-p));sg=lambda x:1/(1+np.exp(-x))
B["pal"]=B["T"];B.loc[B["mode"]=="pro","pal"]=B[B["mode"]=="pro"].groupby("cl")["T"].transform(lambda x:x.rank(method="dense"))
B["wk"]=B.cl.str[:7];B=B[B["T"]<550];S=sorted(B["wk"].unique())
print("RES par quadrimestre",B.groupby([B["mode"],pd.cut(B["wk"].map(S.index),[-1,8,17,99],labels=["1er tiers","2e","3e"])])[["y","actuel+liens","scén+liens","scén*+liens"]].mean().mul(100).round(1).to_dict("index"))
def fit(l,Y,w,r):
    b=np.zeros(2)
    for _ in range(30):
        p=sg(l+b[0]+b[1]*(l+1.5));X=np.column_stack([np.ones(len(l)),l+1.5]);g=X.T@(w*(p-Y))+r*b;H=(X*(w*p*(1-p))[:,None]).T@X+r*np.eye(2);b-=np.linalg.solve(H,g)
    return b
for k in("actuel+liens","scén+liens","scén*+liens"):
    l=lo(B[k].clip(1e-4,.999)).values;Y=B.y.values.astype(float);o=np.full(len(B),np.nan);si=B["wk"].map(S.index).values;w=1/B.groupby(["wk","mode"])["y"].transform("size").values
    for i in range(8,len(S)):
        h=si<i;b=fit(l[h],Y[h],w[h]*6,8.);t=si==i;o[t]=sg(l[t]+b[0]+b[1]*(l[t]+1.5))
    ok=np.isfinite(o);p0=B[k].clip(1e-4,.999).values;L=lambda p,q:-(Y[q]*np.log(p[q])+(1-Y[q])*np.log(1-p[q]))
    for m in("arcade","pro"):
        q=ok&(B["mode"]==m).values;d=pd.Series(L(p0,q)-L(o,q)).groupby(B["wk"].values[q]).mean();print("RES recalage équipe",k,m,"réel %.1f brut %.1f recalé %.1f"%(100*Y[q].mean(),100*p0[q].mean(),100*o[q].mean()),"ll %.4f -> %.4f gain/semaine %+.4f±%.4f"%(L(p0,q).mean(),L(o,q).mean(),d.mean(),d.std()/len(d)**.5),"dernier",b.round(2).tolist())
