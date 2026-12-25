import sys,warnings,pickle,time;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
import lightgbm as lgb
T0=time.time();P=pickle.load(open("banque/pistes.pkl","rb")).reset_index(drop=True);P["mois"]=P.date.dt.strftime("%Y-%m");P["sem"]=P.date.dt.strftime("%G-%V");rg=np.random.default_rng(1)
F0="2026-09";MO=[m for m in sorted(P.mois.unique()) if m>="2026-02"];CH=P.pos!="Goalkeeper"
def ligne(n,x,u0=CH):
    O=[]
    for nom,u in(("choix",(P.mois>="2026-02")&(P.mois<F0)),("CONTRÔLE",P.mois>=F0)):
        t=P[u&u0];e=x[t.index].values;r=t.r.values;g=pd.DataFrame({"s":t["sem"].values,"d":r**2-(r-e)**2}).groupby("s").d.agg(["sum","size"]);bo=[(lambda y:y["sum"].sum()/y["size"].sum())(g.iloc[rg.integers(0,len(g),len(g))]) for _ in range(300)]
        O.append(f"{nom} gain {g['sum'].sum()/g['size'].sum():+.2f} [{np.quantile(bo,.05):+.2f};{np.quantile(bo,.95):+.2f}] corr {np.corrcoef(t.pred,t.score)[0,1]:.4f}>{np.corrcoef(t.pred+e,t.score)[0,1]:.4f}")
    print("RES",n.ljust(34),"±%.2f |"%x[P.mois>="2026-02"].std()," | ".join(O),f"{time.time()-T0:.0f}s",flush=True)
Q8=[c for c in P if c.startswith("q8_") and c!="q8_m"];Q25=[c for c in P if c.startswith("q25_") and c!="q25_m"];TE=[c for c in P if c.startswith("t_")]
G={"passes":["q25_total_pass","q25_accurate_opposition_half_passes","q25_accurate_long_balls","q25_possession_lost"],"stats joueur":Q25,"stats joueur récentes":Q8+Q25,"style des équipes":TE,"note du match":["note"],"reste passé du joueur":["r_moy"],"fatigue":["ch5","ch10","ch30","k_f_repos"],"base":["k_base","k_tend","k_long","k_mv","k_f_part","k_f_env","k_f_opp","k_f_min_s","k_f_n","k_f_ici"],"cotes":["lf","la","dom"],"prévision seule":["pred","m1","m2","pdec","eaa"]}
P[["m2","eaa"]]=P[["m2","eaa"]].fillna(P[["m2","eaa"]].median())
def X(t,c,ref):return ((t[c]-ref[c].mean())/(ref[c].std()+1e-9)).fillna(0).clip(-4,4).values
def lin(c,l,poste=True):
    o=pd.Series(0.,P.index)
    for m in MO:
        for q in(PO[1:] if poste else [None]):
            a=P[(P.mois<m)&CH&((P.pos==q) if q else True)];b=P[(P.mois==m)&CH&((P.pos==q) if q else True)]
            if len(b):o[b.index]=ridge(X(a,c,a),a.r,None,l)(X(b,c,a))
    return o
for n,c in G.items():
    for l in((300,2000) if len(c)<12 else (1000,5000)):ligne(f"{n}, l={l}",lin(c,l))
tous=sorted(set(sum(G.values(),[])));ligne("tout, ridge 5000",lin(tous,5000));ligne("tout, ridge 20000",lin(tous,20000))
def gbm(c,cible="r",**k):
    o=pd.Series(0.,P.index);pr={**dict(objective="l2",learning_rate=.03,num_leaves=7,min_child_samples=200,feature_fraction=.3,bagging_fraction=.7,bagging_freq=1,lambda_l2=50,verbose=-1,num_threads=4),**k};nt=pr.pop("nt",150)
    for m in MO:
        a,b=P[(P.mois<m)&CH],P[(P.mois==m)&CH];f=lambda t:np.column_stack([t[c].astype(float),t.pos.map({x:i for i,x in enumerate(PO)})]);z=0
        for s in range(3):z=z+lgb.train({**pr,"seed":s},lgb.Dataset(f(a),a[cible]),nt).predict(f(b))/3
        o[b.index]=z
    return o
ligne("arbres, tout, sur le reste",gbm(tous));ligne("arbres, tout, légers",gbm(tous,nt=60));D=gbm(tous,"score",nt=250,num_leaves=15);pickle.dump(D,open("banque/gbm.pkl","wb"))
for w in(.15,.3,.5):ligne(f"arbres directs, mélange {w}",(w*(D-P.pred)).where(CH&(P.mois>="2026-02"),0.))
