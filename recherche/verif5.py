import sys,warnings,pickle;warnings.filterwarnings("ignore");sys.path.insert(0,".")
import numpy as np,pandas as pd
from modele import risque as RQ
P=pickle.load(open("banque/verif3.pkl","rb")).reset_index(drop=True);P["sem"]=P.date.dt.strftime("%G-%V");TT=(280,320,360,400,430,450)
G={s:t for s,t in P.groupby("sem") if len(t)>150};K=list(G);print("RES semaines",len(K))
def tirage(pr,seed,n=5000):
    rg=np.random.default_rng(seed);o=[]
    for _ in range(n):
        s=K[rg.integers(len(K))];t=G[s];t=t.iloc[rg.choice(len(t),min(len(t),90),replace=False)];r=[];cl=set()
        for ps in("Goalkeeper","Defender","Midfielder","Forward",None):
            c=t[(t.pos==ps) if ps else (t.pos!="Goalkeeper")];c=c[~c["eq"].isin(cl)].nlargest(1,pr)
            if c.empty:break
            r.append(c.iloc[0]);cl.add(c["eq"].iloc[0])
        if len(r)<5:continue
        r.sort(key=lambda x:-x[pr]);l=[s,sum((1.5 if i==0 else 1)*x.score for i,x in enumerate(r))]
        for v in "om":
            d=np.array([1.])
            for i,x in enumerate(r):d=np.convolve(d,RQ.pmf(x[[v+str(j) for j in range(9)]].values.astype(float),1.5 if i==0 else 1.))
            S=1-np.cumsum(d);l+=[S[T-1] for T in TT]
        o.append(l)
    return pd.DataFrame(o,columns=["s","y"]+["o%d"%T for T in TT]+["m%d"%T for T in TT])
R=[]
for n,pr in(("choisies par l'ancien","old"),("choisies par le nouveau","m")):
    E=tirage(pr,7);R.append(E)
    for v,w in(("o","chances anciennes "),("m","chances nouvelles ")):
        b=np.mean([(E[f"{v}{T}"]-(E.y>=T))**2 for T in TT]);print("RES équipes",n,"|",w,"Brier %.4f |"%b," ".join(f"{T}: {100*E[f'{v}{T}'].mean():.1f}/{100*(E.y>=T).mean():.1f}" for T in TT))
    d=sum((E[f"o{T}"]-(E.y>=T))**2-(E[f"m{T}"]-(E.y>=T))**2 for T in TT)/6;w=d.groupby(E.s).mean();print("RES    gain de fiabilité %+.5f ±%.5f (par semaine)"%(w.mean(),1.96*w.std()/np.sqrt(len(w))))
a,b=(E.groupby("s").y.mean() for E in R);d=(b-a).dropna();print("RES points réels par équipe, nouveau moins ancien, par semaine : %+.2f ±%.2f, semaines gagnées %d sur %d"%(d.mean(),1.96*d.std()/np.sqrt(len(d)),(d>0).sum(),len(d)))
