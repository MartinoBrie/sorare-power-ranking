"""NBA : correction des minutes, puis du score, quand le cinq de départ d'une équipe est confirmé.

Ne joue que sur ce que le modèle ignorait : un remplaçant qui débute, un titulaire laissé sur le banc, et leur effet sur les autres."""
import numpy as np
C=["tit","sur","st1","st3","st12","base","m3","m12","pos","n","p","mi","ppm","entre","sort","ecart"]
P=dict(objective="l2",learning_rate=.03,num_leaves=8,min_child_samples=120,feature_fraction=.6,bagging_fraction=.8,bagging_freq=1,lambda_l2=20,verbose=-1,num_threads=4)
def traits(X,g,tit,p,mi):
    "g : équipe et match de chaque ligne ; tit : 1 s'il débute, 0 sinon ; p, mi : projection et minutes avant correction"
    import pandas as pd
    Y=X[["st1","st3","st12","base","m3","m12","pos","n"]].astype(float).reset_index(drop=True);Y["tit"]=np.asarray(tit,float);Y["sur"]=Y.tit-Y.st3.fillna(0);Y["p"]=np.asarray(p,float);Y["mi"]=np.asarray(mi,float);Y["ppm"]=Y.p/Y.mi.clip(lower=6)
    g=np.asarray(g,object);h=Y.pos.fillna(1).astype(int).values;e=Y.sur.clip(lower=0);s=(-Y.sur).clip(lower=0)
    Y["entre"]=e.groupby([g,h]).transform("sum")-e;Y["sort"]=s.groupby([g,h]).transform("sum")-s;Y["ecart"]=Y.sur.abs().groupby(g).transform("sum")-Y.sur.abs();return Y[C]
def apprend(Y,dm,dp,graines=3):
    "dm, dp : ce qu'il manquait à des minutes et à un score prévus à l'aveugle"
    import lightgbm as lgb
    f=lambda A,y,n,q:lgb.train({**P,"seed":q},lgb.Dataset(A,y),n);M=[f(Y,dm,200,q) for q in range(graines)];return dict(M=M,S=[f(Y,dp,200,q) for q in range(graines)])
def corrige(R,Y):
    "minutes et points à ajouter"
    return sum(m.predict(Y) for m in R["M"])/len(R["M"]),sum(m.predict(Y) for m in R["S"])/len(R["S"])
