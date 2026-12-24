"""Lois de score par scénarios de match, recalage appris sur le passé, et chances d'équipe."""
import numpy as np
from scipy.stats import poisson,binom,norm
NV=np.array([5,15,35,60,70,80,90,100],float);G=np.arange(0,101);PO=("Goalkeeper","Defender","Midfielder","Forward")
KN=np.array([25.,45.,60.,80.,100.])
def lo(p):p=np.clip(p,1e-5,1-1e-5);return np.log(p/(1-p))
def simul(D,sd,c):
    n=len(D);g=(D.pos=="Goalkeeper").values;f=lambda k,v:np.nan_to_num(D[k].values.astype(float),nan=v);lf,la=np.clip(f("lf",1.4),.2,4),np.clip(f("la",1.4),.2,4);att,aut,neg,m=f("k_att",.1),f("k_aut",.02),f("k_negp",.03),f("k_ea",12.);H=np.zeros((n,101));part=np.clip(att/lf,0,.85);pcs=np.exp(-la);md=np.minimum(att,3);po,pn=1-np.exp(-aut),1-np.exp(-neg)
    for a in range(7):
        pa=poisson.pmf(a,lf) if a<6 else poisson.sf(5,lf)
        for b in range(6):
            pb=poisson.pmf(b,la) if b<5 else poisson.sf(4,la)
            for k in range(min(a,4)+1):
                pk=binom.pmf(k,a,part) if k<4 else binom.sf(3,a,part)
                for o_,qo in((0,1-po),(1,po)):
                    for e,qe in((0,1-pn),(1,pn)):
                        L=NV[np.clip(k+o_-e+(g&(b==0)),-2,5).astype(int)+2];q=pa*pb*pk*qo*qe
                        if q.max()<2e-5:continue
                        mu=m+c[:,0]*(a-lf)+c[:,1]*(b-la)+c[:,2]*((b==0)-pcs)+c[:,3]*(min(k,3)-md);H+=q[:,None]*norm.sf((G[None]-.5-(L+np.where(L>=60,np.maximum(mu,2),mu))[:,None])/sd[:,None])
    H[:,0]=1;return np.clip(H,0,1)
def structure(F):
    "effets du match sur l'all-around et bruit restant, par poste"
    R={}
    for q in PO:
        t=F[F.pos==q];Z=np.column_stack([(t.gf-t.lf).clip(-3,4),(t.ga-t.la).clip(-3,4),(t.ga==0)-np.exp(-t.la),np.minimum(t.goals+t.goalAssist,3)-np.minimum(t.k_att.fillna(.1),3)]).astype(float);y=(t.aa-t.k_ea.fillna(t.aa.mean())).values.astype(float);ok=np.isfinite(y)&np.isfinite(Z).all(1);w=np.linalg.solve(Z[ok].T@Z[ok]+50*np.eye(4),Z[ok].T@y[ok]);R[q]=(w,float(np.std(y[ok]-Z[ok]@w)))
    return R
def lois(D,R):return simul(D,np.array([R[q][1] for q in D.pos]),np.array([R[q][0] for q in D.pos]))
SR=np.array([25,30,35,40,45,50,55,60,65,70,75,80,85,90,95,99,100])
def _base(S):return np.array([np.interp(S,KN,np.eye(len(KN))[i]) for i in range(len(KN))])
def _X(A,p,S):
    B=_base(S);n=len(A);l=lo(A[:,S]);h=np.clip(p-52,0,None)[:,None]/10;m=(p[:,None]-50)/10
    return np.concatenate([np.stack([np.broadcast_to(b,(n,len(S))) for b in B],-1),np.stack([b*l for b in B],-1),np.stack([b*h for b in B],-1)],-1)
def apprend_recal(A,p,y,ridge=60.):
    X=_X(A,p,SR);k=X.shape[-1];w=np.zeros(k);w[5:10]=1;w0=w.copy();Y=(y[:,None]>=SR[None]).astype(float).ravel();X=X.reshape(-1,k)
    for _ in range(12):
        q=1/(1+np.exp(-X@w));g=X.T@(q-Y)/len(SR)+ridge*(w-w0);H=(X*(q*(1-q))[:,None]).T@X/len(SR)+ridge*np.eye(k);d=np.linalg.solve(H,g);w-=d
        if np.abs(d).max()<1e-6:break
    return w
def recale(A,p,w):
    o=np.empty_like(A);S=G[1:]
    for i in range(0,len(A),4000):o[i:i+4000,1:]=1/(1+np.exp(-_X(A[i:i+4000],p[i:i+4000],S)@w))
    o[:,0]=1;return np.minimum.accumulate(o,axis=1)
