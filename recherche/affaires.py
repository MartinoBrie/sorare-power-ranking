import json,sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele import affaires as A
from sklearn.ensemble import HistGradientBoostingRegressor as H
from sklearn.model_selection import KFold
D=json.load(open("site/sorare-data.json"));T=A.table(D);T=T[T.prix.notna()].reset_index(drop=True);y=np.log(T.prix.astype(float));print("RES",len(T),"mv connue",T.mv.notna().mean())
T["g"]=T.r+" "+T.k
def note(n,p):
    e=(p-y);print("RES",n.ljust(26),{g:"%.0f%% R2 %.2f"%(100*(np.exp(e[T.g==g].abs().median())-1),1-(e[T.g==g]**2).sum()/((y[T.g==g]-y[T.g==g].mean())**2).sum()) for g in sorted(T.g.unique())})
for k in(8,14,25):note("voisins %d"%k,np.log(A.voisins(T,k)[0].astype(float)))
for q in("mv","l15","start","e","dec"):note("sans "+q,np.log(A.voisins(T,14,{**A.POIDS,q:.01})[0].astype(float)))
note("valeur x2",np.log(A.voisins(T,14,{**A.POIDS,"mv":2.4})[0].astype(float)));note("ligue 1",np.log(A.voisins(T,14,A.POIDS,1.)[0].astype(float)))
F=pd.concat([T[["e","dec","l15","start","mv"]],pd.get_dummies(T[["pos","lg","r","k"]]).astype(float)],axis=1);p=pd.Series(0.,T.index)
# le prix de la même personne dans une autre sorte de carte aide beaucoup : repère de sa cote réelle
P=T.pivot_table(index="s",columns="g",values="prix").apply(np.log);F2=F.copy()
for g in P.columns:F2["p_"+g]=np.where(T.g==g,np.nan,T.s.map(P[g]))
for nom,X in(("arbres",F),("arbres + autres cartes",F2)):
    p=pd.Series(0.,T.index)
    for a,b in KFold(8,shuffle=True,random_state=0).split(X):
        for s in range(3):p.iloc[b]+=H(loss="absolute_error",max_iter=250,learning_rate=.05,max_leaf_nodes=16,min_samples_leaf=20,l2_regularization=5,random_state=s,max_features=.6).fit(X.iloc[a],y.iloc[a]).predict(X.iloc[b])/3
    note(nom,p);T["p_"+nom]=p
z=T[(T.start>=60)&~T["abs"]].copy();z["ec"]=np.exp(y-z["p_arbres + autres cartes"])-1;z["q"]=z.groupby(["pos"]).e.rank(pct=True)
for g,t in z[(z.q>=.55)].groupby("g"):
    print("RES ==",g,"sous -25 %:",(t.ec<-.25).sum(),"sous -35 %:",(t.ec<-.35).sum());[print("RES  ",a) for a in t.nsmallest(9,"ec")[["n","pos","prix","ec","e","l15","start"]].round(2).values.tolist()]
