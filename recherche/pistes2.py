import sys,warnings,pickle,time;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
import lightgbm as lgb
from sklearn.ensemble import ExtraTreesRegressor as ET
T0=time.time();P=pickle.load(open("banque/pistes2.pkl","rb")).reset_index(drop=True);P["mois"]=P.date.dt.strftime("%Y-%m");P["sem"]=P.date.dt.strftime("%G-%V");rg=np.random.default_rng(1)
F0="2026-09";MO=[m for m in sorted(P.mois.unique()) if m>="2026-02"];OK=P.pred.notna()&P.comp.isin(GRANDS);CH=P.pos!="Goalkeeper"
def ligne(n,p,u0=CH):
    O=[]
    for nom,u in(("choix",(P.mois>="2026-02")&(P.mois<F0)),("CONTRÔLE",P.mois>=F0)):
        t=P[u&u0&OK&p.notna()];e=p[t.index].values;r=t.r.values;y=t.score.values;g=pd.DataFrame({"s":t["sem"].values,"d":r**2-(y-e)**2}).groupby("s").d.agg(["sum","size"]);bo=[(lambda z:z["sum"].sum()/z["size"].sum())(g.iloc[rg.integers(0,len(g),len(g))]) for _ in range(300)]
        O.append(f"{nom} n={len(t)} gain {g['sum'].sum()/g['size'].sum():+.2f} [{np.quantile(bo,.05):+.2f};{np.quantile(bo,.95):+.2f}] corr {np.corrcoef(t.pred,y)[0,1]:.4f}>{np.corrcoef(e,y)[0,1]:.4f}")
    print("RES",n.ljust(40)," | ".join(O),f"{time.time()-T0:.0f}s",flush=True)
# cible sans la chance : le niveau décisif attendu d'après les xG et xA du match, pas les buts réels
LV=np.array([35,60,70,80,90,100.]);xm=(P.xg.where(P.xg.notna(),P.xgs).fillna(0)+P.xa.where(P.xa.notna(),P.xas).fillna(0)).clip(0,4).values;ex=sum(poisson.pmf(k,xm)*LV[k] for k in range(5))+poisson.sf(4,xm)*100
P["net"]=P.score-P.dec+ex;P.loc[~CH,"net"]=P.score;P["net"]+=(P.score-P.net).groupby(P.pos).transform("mean");P["mi"]=.5*P.score+.5*P.net
print("RES bruit : écart-type score",P.score[CH].std().round(2),"cible sans chance",P.net[CH].std().round(2),"corr entre elles",round(np.corrcoef(P.net[CH],P.score[CH])[0,1],3))
Q=[c for c in P if c.startswith(("q8_","q25_"))];TE=[c for c in P if c.startswith("t_")];BA=["b6","b20","b45","txg","txa","tpen","tsot","tshot","f_mv","f_part","f_part3","f_env","f_opp","f_min_s","f_n","f_ici","f_repos","f_l5","f_l15","lf","la","dom","note","ch5","ch10","ch30"]
JO=Q+BA;TT=JO+TE
f=lambda t,c:np.column_stack([t[c].astype(float),t.pos.map({x:i for i,x in enumerate(PO)}).astype(float),t.comp.map({x:i for i,x in enumerate(GRANDS)}).fillna(9)])
def gbm(c,cible,nt=250,pds=None,**k):
    o=pd.Series(np.nan,P.index);pr={**dict(objective="l2",learning_rate=.03,num_leaves=15,min_child_samples=200,feature_fraction=.3,bagging_fraction=.7,bagging_freq=1,lambda_l2=50,verbose=-1,num_threads=4),**k}
    for m in MO:
        a,b=P[(P.mois<m)&CH],P[(P.mois==m)&CH];z=0
        for s in range(3):z=z+lgb.train({**pr,"seed":s},lgb.Dataset(f(a,c),a[cible]),nt).predict(f(b,c))/3
        o[b.index]=z
    return o
def lin(c,cible,l=1500):
    o=pd.Series(np.nan,P.index);S=lambda t,r:((t[c]-r[c].mean())/(r[c].std()+1e-9)).fillna(0).clip(-4,4).values
    for m in MO:
        for q in PO[1:]:
            a,b=P[(P.mois<m)&(P.pos==q)],P[(P.mois==m)&(P.pos==q)]
            if len(b):o[b.index]=ridge(S(a,a),a[cible],None,l)(S(b,a))
    return o
def et(c,cible):
    o=pd.Series(np.nan,P.index)
    for m in MO:a,b=P[(P.mois<m)&CH],P[(P.mois==m)&CH];md=np.nanmedian(f(a,c),0);z=lambda t:(lambda x:np.where(np.isnan(x),md,x))(f(t,c));o[b.index]=ET(300,min_samples_leaf=25,max_features=.3,n_jobs=4,random_state=0).fit(z(a),a[cible]).predict(z(b))
    return o
R={}
for n,v in{"arbres score":lambda:gbm(TT,"score"),"arbres net":lambda:gbm(TT,"net"),"arbres mi":lambda:gbm(TT,"mi"),"arbres net sans équipes":lambda:gbm(JO,"net"),"arbres net fins":lambda:gbm(TT,"net",500,learning_rate=.015,num_leaves=8),"linéaire net":lambda:lin(JO,"net"),"linéaire score":lambda:lin(JO,"score"),"linéaire net + équipes":lambda:lin(TT,"net",4000),"forêt net":lambda:et(TT,"net")}.items():
    R[n]=v();ligne(n+", seul",R[n]);[ligne(n+f", part {w}",(1-w)*P.pred+w*R[n]) for w in(.3,.5)]
K=(R["arbres net"]+R["linéaire net"]+R["forêt net"])/3
for w in(.3,.4,.5,.6,.7,1):ligne(f"TROIS ENSEMBLE, part {w}",(1-w)*P.pred+w*K)
R["trois"]=K;pickle.dump(R,open("banque/R2.pkl","wb"))
