import sys,warnings,pickle;warnings.filterwarnings("ignore");sys.path.insert(0,".")
import numpy as np,pandas as pd
from modele import risque as RQ
P=pickle.load(open("banque/verif3.pkl","rb")).reset_index(drop=True);rg=np.random.default_rng(1);P["sem"]=P.date.dt.strftime("%G-%V");CH=P.pos!="Goalkeeper"
P0=P;NOM={"n":"étirement .25","m":"étirement .30","l":"étirement .35"}
for V in 'nml':
    print('RES =====',NOM[V]);P=P0.assign(new=P0[V],**{});NEW=V
    def L(n,t):
        d=(t.score-t.old)**2-(t.score-t.new)**2;g=pd.DataFrame({"s":t["sem"],"d":d}).groupby("s").d.agg(["sum","size"]);b=[(lambda y:y["sum"].sum()/y["size"].sum())(g.iloc[rg.integers(0,len(g),len(g))]) for _ in range(300)];print("RES",n.ljust(16),len(t),"gain %+.2f [%+.2f;%+.2f] corr %.4f>%.4f"%(d.mean(),*np.quantile(b,(.05,.95)),np.corrcoef(t.old,t.score)[0,1],np.corrcoef(t.new,t.score)[0,1]))
    L("champ, fév-août",P[CH&(P.mois<"2026-09")]);L("champ, contrôle",P[CH&(P.mois>="2026-09")]);L("gardiens",P[~CH])
    for q in P.pos.unique():L(q[:10],P[P.pos==q])
    for l in P.comp.unique():L(l[:12],P[CH&(P.comp==l)])
    for a,b in((0,42),(42,50),(50,58),(58,64),(64,99)):L(f"site {a}-{b}",P[CH&(P.old>=a)&(P.old<b)]);t=P[CH&(P.new>=a)&(P.new<b)];u=P[CH&(P.old>=a)&(P.old<b)];print("RES    prévu/réel ancien %.1f/%.1f nouveau %.1f/%.1f"%(u.old.mean(),u.score.mean(),t.new.mean(),t.score.mean()))
    e=(P.new-P.old)[CH].abs();print("RES écart moyen %.2f, 95%% %.2f, 99%% %.2f, max %.2f"%(e.mean(),e.quantile(.95),e.quantile(.99),e.max()))
    Q=np.array(RQ.Q)
    for v in "o"+NEW:
        q=P[[v+str(i) for i in range(9)]].values;y=P.score.values;pin=np.mean(np.maximum(Q*(y[:,None]-q),(Q-1)*(y[:,None]-q)),0);h=P[("old" if v=="o" else "new")].values>=60
        print("RES quantiles","ancien " if v=="o" else "nouveau","perte %.4f"%pin.mean(),"| part sous chaque seuil",(y[:,None]<q).mean(0).round(3),"| au-dessus de 60",(y[:,None]<q)[h].mean(0).round(3),int(h.sum()))
    # équipes : meilleurs joueurs de la semaine, choisis par l'un ou l'autre, chances annoncées contre réalité (seuils identiques)
    def eq(v,n=6000,g_=3):
        rg=np.random.default_rng(7)
        o=[];pr=("old" if v=="o" else "new");G={s:t for s,t in P.groupby("sem") if len(t)>150};K=list(G)
        for _ in range(n):
            t=G[K[rg.integers(len(K))]];t=t.iloc[rg.choice(len(t),min(len(t),90),replace=False)];r=[];cl=set()
            for ps in("Goalkeeper","Defender","Midfielder","Forward",None):
                c=t[(t.pos==ps) if ps else (t.pos!="Goalkeeper")];c=c[~c["eq"].isin(cl)].nlargest(1,pr)
                if c.empty:break
                r.append(c.iloc[0]);cl.add(c["eq"].iloc[0])
            if len(r)<5:continue
            r.sort(key=lambda x:-x[pr]);d=np.array([1.]);tot=0
            for i,x in enumerate(r):m=1.5 if i==0 else 1.;d=np.convolve(d,RQ.pmf(x[[v+str(j) for j in range(9)]].values.astype(float),m));tot+=m*x.score
            S=1-np.cumsum(d);o.append([tot]+[S[T-1] for T in(280,320,360,400,430,450)]+[sum((1.5 if i==0 else 1)*x[pr] for i,x in enumerate(r))])
        return np.array(o)
    for v,n in(("o","ancien "),(NEW,"nouveau")):
        E=eq(v);print("RES équipes",n,len(E),"prévu %.1f réel %.1f |"%(E[:,-1].mean(),E[:,0].mean())," ".join(f"{T}: annoncé {100*E[:,i+1].mean():.1f}% réel {100*(E[:,0]>=T).mean():.1f}%" for i,T in enumerate((280,320,360,400,430,450))),"| Brier","%.4f"%np.mean([(E[:,i+1]-(E[:,0]>=T))**2 for i,T in enumerate((280,320,360,400,430,450))]))
    