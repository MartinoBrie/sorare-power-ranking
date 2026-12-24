import pickle,sys,time,warnings;warnings.filterwarnings("ignore");sys.path.insert(0,"recherche")
import numpy as np,pandas as pd
from lib_haut import *
t0=time.time();O=pickle.load(open("banque/foot.pkl","rb"));C0=(0,.05,.1,.2,.35,.5,.65,.8,.9,.95,1)
def sf_q(D,sh):
    q=D[["q%d"%i for i in range(9)]].values+sh[:,None];o=np.empty((len(D),101))
    for i,z in enumerate(q):
        a,b=max(0.,z[0]-.9*(z[2]-z[0])),min(100.,z[8]+.9*(z[8]-z[6]));o[i]=1-np.interp(G,np.maximum.accumulate(np.concatenate([[a],np.clip(z,0,100),[b]])+np.arange(11)*1e-6),C0,left=0,right=1)
    return o
PP=[];AA={}
for m,(F,P) in O.items():
    P=P.sort_values("date").reset_index(drop=True);P["p"]=P.pred+.1*np.clip(P.pred-52,0,None);R=structure(F);A={"actuel":sf_q(P,(P.p-P.pred).values),"scén":lois(P,R)};A["moy"]=(A["actuel"]+A["scén"])/2
    if PP:
        H=pd.concat(PP);y=H.score.values
        for k in("scén","moy"):A[k+" recalé"]=recale(A[k],P.pred.values,apprend_recal(np.concatenate([x for x in AA[k]]),H.pred.values,y))
    else:
        for k in("scén","moy"):A[k+" recalé"]=A[k]
    PP.append(P)
    for k,a in A.items():AA.setdefault(k,[]).append(a)
P=pd.concat(PP).reset_index(drop=True);AA={k:np.concatenate(v) for k,v in AA.items()};ok=(P.mois>="2026-03").values;P=P[ok].reset_index(drop=True);AA={k:a[ok] for k,a in AA.items()};y=P.score.values;I=y[:,None]>=G[None];top=(P.p>=57).values;ht=(P.p>=62).values
for k,A in AA.items():
    e=(A-I)**2;ll=lambda s,w:-np.mean(I[w,s]*np.log(np.clip(A[w,s],1e-4,1))+(1-I[w,s])*np.log(np.clip(1-A[w,s],1e-4,1)));u=np.ones(len(P),bool);mu=A[:,1:].sum(1)
    print(f"RES {k:12s} CRPS {e.sum(1).mean():.4f} haut {e[:,70:].sum(1).mean():.4f} tops {e[top].sum(1).mean():.4f} haut {e[top][:,70:].sum(1).mean():.4f} ll75 {ll(75,u):.4f} ll90 {ll(90,u):.4f} ll100 {ll(100,u):.4f} | tops",[(s,round(100*A[top][:,s].mean(),1),round(100*I[top][:,s].mean(),1)) for s in(40,60,80,90,100)],"62+",[(s,round(100*A[ht][:,s].mean(),1),round(100*I[ht][:,s].mean(),1)) for s in(40,60,80,100)],"moy tops %+.2f"%(y-mu)[top].mean(),"corr %.4f"%np.corrcoef(mu,y)[0,1])
pickle.dump((P,AA),open("banque/dist2.pkl","wb"));print("RES",round(time.time()-t0),"s")
