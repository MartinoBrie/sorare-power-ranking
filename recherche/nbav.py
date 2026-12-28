"""NBA : variantes de l'étage final, à l'aveugle, cinq périodes"""
import sys,time,warnings,pickle;sys.path.insert(0,".");warnings.filterwarnings("ignore")
s=open("modele/nba2.py").read()
a='R["FB"]=list(Q.columns);';assert s.count(a)==1;s=s.replace(a,a+'R["_tr"]=(Q.reset_index(drop=True),k.reset_index(drop=True),b.reset_index(drop=True));')
a='b=.5*Q["pub"]+.5*Q.so.fillna(0);v=np.where';assert s.count(a)==1;s=s.replace(a,'R["_te"]=Q;'+a);open("modele/nba2.py","w").write(s)
import numpy as np,pandas as pd,lightgbm as lgb
from modele import nba2
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
t0=time.time();X,K,S=pickle.load(open("banqueN/xks.pkl","rb"));K=K.drop(columns="l10",errors="ignore");j0=lambda z:(pd.Timestamp(z)-pd.Timestamp("2000-01-01")).days;O=[]
for a,b in(("2025-10-15","2025-12-15"),("2025-12-15","2026-02-15"),("2026-02-15","2026-07-01"),("2026-10-15","2026-12-01"),("2026-12-01","2027-01-15")):
    A,B_=j0(a),j0(b);R=nba2.apprend(X,K,S,A);i=(K.d>=A)&(K.d<B_)&(X.n>=3)&(K.so==1);k=K[i].reset_index(drop=True);v,_=nba2.prevoit(R,X[i],k,S.reindex(pd.MultiIndex.from_arrays([k.g,k.j])));Q,kt,b0=R["_tr"];T=R["_te"].reset_index(drop=True);bt=(.5*T["pub"]+.5*T.so).values;y=kt.sc.values;c=R["FB"];k["site"]=v;k["sor"]=T.so.values;k["pub"]=T["pub"].values;k["bb"]=bt
    P=nba2.PB;f=lambda p,n,z,w=None,q=0:lgb.train({**P,**p,"seed":q},lgb.Dataset(Q[c],z,weight=w),n).predict(T[c]);r=y-b0.values
    k["g6"]=bt+np.mean([f({},250,r,None,q) for q in range(1,7)],0);k["lent"]=bt+np.mean([f({"learning_rate":.01,"feature_fraction":.15},500,r,None,q) for q in range(1,5)],0)
    age=(kt.d.max()-kt.d.values)/365.;k["recent"]=bt+np.mean([f({},250,r,.5**(age/.6),q) for q in range(1,5)],0);k["huber"]=bt+np.mean([f({"objective":"huber","alpha":12.},250,r,None,q) for q in range(1,3)],0)
    m=Q[c].median();Qa,Ta=Q[c].fillna(m).fillna(0).values,T[c].fillna(m).fillna(0).values;k["foret"]=bt+ExtraTreesRegressor(400,min_samples_leaf=30,max_features=.25,n_jobs=4,random_state=0).fit(Qa,r).predict(Ta)
    s_=StandardScaler().fit(Qa);z=lambda q:np.clip(s_.transform(q),-4,4);k["lin"]=Ridge(800).fit(z(Qa),y).predict(z(Ta));k["linr"]=bt+Ridge(3000).fit(z(Qa),r).predict(z(Ta))
    k["nn"]=np.mean([MLPRegressor(hidden_layer_sizes=(48,24),alpha=5.,learning_rate_init=7e-4,batch_size=256,max_iter=10,random_state=q).fit(z(Qa),(y-18)/12).predict(z(Ta)) for q in range(4)],0)*12+18
    k["per"]=a;O.append(k);print("RES bloc",a,len(k),"appris",len(Q),round(time.time()-t0),"s",flush=True)
E=pd.concat(O).reset_index(drop=True);E["m4"]=E[["g6","foret","linr","nn"]].mean(axis=1);E["m5"]=E[["g6","lent","foret","linr","nn"]].mean(axis=1);E["m3"]=E[["g6","foret","nn"]].mean(axis=1);E["ms"]=.5*E.site+.5*E.m4;E.to_pickle("banqueN/V.pkl")
C=["sor","pub","bb","site","g6","lent","recent","huber","foret","lin","linr","nn","m3","m4","m5","ms"]
for nom,t in(("TOUT",E),*[("depuis "+p,t) for p,t in E.groupby("per")],("projeté 25+",E[E.site>=25]),("projeté 35+",E[E.site>=35])):
    d=(t.site-t.sc)**2;o=[]
    for c in C:
        g=(d-(t[c]-t.sc)**2).groupby(t.d).agg(["sum","size"]);m=g["sum"].sum()/g["size"].sum();e=(((g["sum"]-m*g["size"])**2).sum())**.5/g["size"].sum();o.append(f"{c} {((t[c]-t.sc)**2).mean()**.5:.3f}({m:+.2f}±{2*e:.2f})")
    print("RES",nom,len(t)," ".join(o))
