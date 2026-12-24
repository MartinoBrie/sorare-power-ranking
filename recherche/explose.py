"""Pour un gros palier, un joueur vaut par E[exp(θ·score)] : on mesure directement qui prévoit le mieux cette quantité."""
import pickle,sys,time,warnings;warnings.filterwarnings("ignore");sys.path.insert(0,"recherche")
import numpy as np,pandas as pd,lightgbm as lgb
from lib_haut import *
from scipy.special import logsumexp
t0=time.time();O=pickle.load(open("banque/foot.pkl","rb"));P,AL=pickle.load(open("banque/dist2.pkl","rb"));TH=(.02,.035,.05);C0=(0,.05,.1,.2,.35,.5,.65,.8,.9,.95,1)
def lw(A,t):
    p=np.clip(A-np.concatenate([A[:,1:],np.zeros((len(A),1))],1),1e-12,1);return logsumexp(np.log(p)+t*(np.arange(101)-50)[None],axis=1)
Kc=[c for c in P if c.startswith("k_")];FE=["pred","pdec","lf","la","dom"]+Kc
R={}
for t in TH:
    R[t]={"actuel":lw(AL["actuel"],t)+t*.05*np.clip(P.pred.values-52,0,None),"scén":lw(AL["scén"],t),"moy":lw(AL["moy"],t)+t*.025*np.clip(P.pred.values-52,0,None),"moyenne seule":t*(P.pred.values+.15*np.clip(P.pred.values-52,0,None)-50)}
MO=sorted(P.mois.unique());X=lambda D:D[FE].astype(float).assign(**{q[:1]:(D.pos==q)*1. for q in PO});ap={t:{k:np.full(len(P),np.nan) for k in("forêt","forêt prudente","réglage")} for t in TH}
for m in MO:
    F,_=O[m];F=F[F.pred.notna()].reset_index(drop=True);Rf=structure(F);S=lois(F,Rf);ix=(P.mois==m).values;B=P[ix];Xa,Xb=X(F),X(B)
    for t in TH:
        b=lw(S,t);w=np.exp(t*(F.score.values-50));bb=R[t]["scén"][ix]
        for nom,nl,mi,lr,n in(("forêt",12,250,.03,220),("forêt prudente",5,600,.02,150)):
            g=lgb.train(dict(objective="poisson",learning_rate=lr,num_leaves=nl,min_child_samples=mi,feature_fraction=.5,bagging_fraction=.8,bagging_freq=1,lambda_l2=30,verbose=-1,seed=1),lgb.Dataset(Xa,w,init_score=b),n);ap[t][nom][ix]=bb+g.predict(Xb,raw_score=True)
        # réglage simple : quelques critères, fortement retenus
        Z=lambda D,l:np.column_stack([np.ones(len(D)),l,t*np.clip(D.pred-52,0,None),t*(D.pred-50),t*D.k_f_part.fillna(D.k_f_part.mean()),t*D.k_ea.fillna(12)/5]+[t*(D.pos==q) for q in PO]);A=Z(F,b);mu,sd=A.mean(0),A.std(0)+1e-9;mu[0],sd[0]=0,1;A=(A-mu)/sd;u=np.zeros(A.shape[1])
        for _ in range(30):
            e=np.exp(np.clip(b+A@u,-9,9));u-=np.linalg.solve(A.T@(e[:,None]*A)+np.diag([0]+[40]*(A.shape[1]-1)),A.T@(e-w)+np.array([0]+[40]*(A.shape[1]-1))*u)
        ap[t]["réglage"][ix]=bb+(Z(B,bb)-mu)/sd@u
    print("RES",m,len(F),round(time.time()-t0),"s",flush=True)
y=P.score.values;wk=P.date.dt.strftime("%G-%V").values
for t in TH:
    R[t].update(ap[t]);R[t]["ensemble"]=(R[t]["actuel"]+R[t]["scén"]+R[t]["forêt prudente"])/3;w=np.exp(t*(y-50))
    for sel,nom in((np.ones(len(P),bool),"tous"),(P.pred.values>=52,"meilleurs")):
        dv=lambda l:2*(w*np.log(w)-w-(w*l-np.exp(l)))[sel];l0=R[t]["actuel"];c0=np.log(w[sel].mean()/np.exp(l0[sel]).mean());ref=dv(l0+c0)
        for k,l in R[t].items():
            c=np.log(w[sel].mean()/np.exp(l[sel]).mean());d=ref-dv(l+c);g=pd.Series(d).groupby(wk[sel]).sum();r=np.exp(l[sel]);q=np.argsort(-r)[:len(r)//5]
            print("RES θ",t,nom,"%-15s"%k,"déviance %.4f gain/1000 %+.2f (t=%+.1f)"%(dv(l+c).mean(),1000*d.mean(),g.sum()/((g-g.mean())**2).sum()**.5 if d.std()>1e-12 else 0),"calage %+.3f"%c,"valeur du 1er cinquième %.4f"%(w[sel][q].mean()/w[sel].mean()),"corr %.4f"%np.corrcoef(r,w[sel])[0,1])
pickle.dump({t:{k:v for k,v in R[t].items()} for t in TH},open("banque/expl.pkl","wb"));print("RES fin",round(time.time()-t0),"s")
