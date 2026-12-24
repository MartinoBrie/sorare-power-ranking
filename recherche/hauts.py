import pickle,sys,time,warnings;warnings.filterwarnings("ignore");sys.path.insert(0,".")
import numpy as np,pandas as pd,lightgbm as lgb
from scipy.stats import poisson,binom,norm
from modele.modele import NIV
from modele import risque as RQ
NV=np.array([NIV[i] for i in range(-2,6)],float)
t0=time.time();O=pickle.load(open("banque/foot.pkl","rb"));PO=("Goalkeeper","Defender","Midfielder","Forward");G=np.arange(0,101);C0=(0,)+RQ.Q+(1,)
def feat(D):
    X=pd.DataFrame({"p":D.p,"pdec":D.pdec,"lf":D.lf,"la":D.la,"dom":D.dom.astype(float)});
    for c in("k_att","k_aut","k_negp","k_ea","k_lp","k_base","k_mv","k_r_sot","k_r_shot","k_r_pen","k_f_n","k_f_min_s"):X[c]=D[c].astype(float) if c in D else np.nan
    for q in PO:X["p"+q[0]]=(D.pos==q)*1.
    X["vol"]=D.vol;return X.reset_index(drop=True)
def sf_q(D,sh):
    q=D[["q%d"%i for i in range(9)]].values+sh[:,None];o=np.empty((len(D),101))
    for i,z in enumerate(q):
        a,b=max(0.,z[0]-.9*(z[2]-z[0])),min(100.,z[8]+.9*(z[8]-z[6]));x=np.maximum.accumulate(np.concatenate([[a],np.clip(z,0,100),[b]])+np.arange(11)*1e-6);o[i]=1-np.interp(G-.0,x,C0,left=0,right=1)
    return o
def pile(X,s):return np.concatenate([np.repeat(X.values,len(s),0),np.tile(s,len(X))[:,None]],1)
def lo(p):p=np.clip(p,1e-4,1-1e-4);return np.log(p/(1-p))
def simul(D,sd,c):
    "répartition du score par les scénarios du match : buts pour, contre, action décisive, faute"
    n=len(D);g=(D.pos=="Goalkeeper").values;lf,la=np.clip(D.lf.values,.2,4),np.clip(D.la.values,.2,4);att=np.nan_to_num(D.k_att.values,nan=.1);aut=np.nan_to_num(D.k_aut.values,nan=.02);neg=np.nan_to_num(D.k_negp.values,nan=.03);m=np.nan_to_num(D.k_ea.values,nan=12.);H=np.zeros((n,101));part=np.clip(att/lf,0,.85);pcs=np.exp(-la);md=np.minimum(att,3);po,pn=1-np.exp(-aut),1-np.exp(-neg)
    for a in range(7):
        pa=poisson.pmf(a,lf) if a<6 else poisson.sf(5,lf)
        for b in range(6):
            pb=poisson.pmf(b,la) if b<5 else poisson.sf(4,la)
            for k in range(min(a,4)+1):
                pk=binom.pmf(k,a,part) if k<4 else binom.sf(3,a,part)
                for o_,qo in((0,1-po),(1,po)):
                    for e,qe in((0,1-pn),(1,pn)):
                        lev=k+o_-e+(g&(b==0));L=NV[np.clip(lev,-2,5).astype(int)+2];q=pa*pb*pk*qo*qe
                        if q.max()<2e-5:continue
                        mu=m+c[:,0]*(a-lf)+c[:,1]*(b-la)+c[:,2]*((b==0)-pcs)+c[:,3]*(min(k,3)-md);H+=q[:,None]*norm.sf((G[None]-.5-(L+np.where(L>=60,np.maximum(mu,2),mu))[:,None])/sd[:,None])
    H[:,0]=1;return np.clip(H,0,1)
S=np.array([25,30,35,40,45,50,55,60,65,70,75,80,85,90,95]);R=[];hist=None
for m,(F,P) in O.items():
    F=F.sort_values("date").reset_index(drop=True);P=P.sort_values("date").reset_index(drop=True);F["p"]=F.pred;P["p"]=P.pred+.1*np.clip(P.pred-52,0,None)
    v0=np.polyfit(F.p,(F.score-F.p)**2,2);z=lambda D:((D.score-D.p)/np.sqrt(np.clip(np.polyval(v0,D.p.clip(35,75)),30,None))).values;F["vol"],fin=RQ.volatilite(F.slug.values,z(F));P["vol"]=[fin.get(s,1.) for s in P.slug]
    if m<"2026-03":continue
    XF,XP=feat(F),feat(P);N=len(F);M={"actuel":sf_q(P,(P.p-P.pred).values)}
    # structure simulée : effets du match appris sur le passé
    c=np.zeros((len(P),4));cF=np.zeros((N,4));sd=np.full(len(P),9.);sF=np.full(N,9.)
    for q in PO:
        a,b=(F.pos==q).values,(P.pos==q).values;t=F[a];Z=np.column_stack([(t.gf-t.lf).clip(-3,4),(t.ga-t.la).clip(-3,4),(t.ga==0)-np.exp(-t.la),np.minimum(t.goals+t.goalAssist,3)-np.minimum(t.k_att.fillna(.1),3)]).astype(float);y=(t.aa-t.k_ea.fillna(t.aa.mean())).values.astype(float);ok=np.isfinite(y)&np.isfinite(Z).all(1);w=np.linalg.solve(Z[ok].T@Z[ok]+50*np.eye(4),Z[ok].T@y[ok]);c[b]=w;cF[a]=w;s=np.std(y[ok]-Z[ok]@w);sd[b]=s;sF[a]=s
    M["scénarios"]=simul(P,sd,c);HF=simul(F,sF,cF)
    # répartition apprise d'un bloc : chance de dépasser s, s étant un trait (décroissante en s)
    Y=(F.score.values[:,None]>=S[None]).ravel().astype(float);nf=XF.shape[1];mono=[0]*nf+[-1];PG=dict(objective="binary",learning_rate=.05,num_leaves=12,min_child_samples=1500,feature_fraction=.6,bagging_fraction=.7,bagging_freq=1,lambda_l2=20,verbose=-1,num_threads=4,monotone_constraints=mono)
    g=lgb.train(PG,lgb.Dataset(pile(XF,S),Y),220);SP=np.arange(20,101,5);A=g.predict(pile(XP,SP)).reshape(len(P),-1)
    full=lambda A,SP:np.array([np.interp(G,np.concatenate([[0],SP]),np.concatenate([[1],np.minimum.accumulate(a)])) for a in A])
    M["appris"]=full(A,SP)
    # appris par-dessus les scénarios
    b0=lo(HF[:,S]).ravel();g2=lgb.train({**PG,"num_leaves":8},lgb.Dataset(pile(XF,S),Y,init_score=b0),150);z=g2.predict(pile(XP,SP),raw_score=True).reshape(len(P),-1)+lo(M["scénarios"][:,SP]);M["scén.+appris"]=full(1/(1+np.exp(-z)),SP)
    M["mélange"]=(M["actuel"]+M["appris"]+M["scén.+appris"])/3;M["mél. 2"]=(M["appris"]+M["scén.+appris"])/2
    R.append((P,M));print("RES",m,len(P),round(time.time()-t0),"s",flush=True)
P=pd.concat([a for a,_ in R]).reset_index(drop=True);y=P.score.values;I=(y[:,None]>=G[None]).astype(float);pickle.dump(R,open("banque/dist.pkl","wb"))
print("RES n",len(P));top=(P.p>=57).values;AL={k:np.concatenate([M[k] for _,M in R]) for k in R[0][1]};jr=P.date.dt.strftime("%G-%V").values
for k,A in AL.items():
    e=(A-I)**2;ll=lambda s,w:-np.mean((I[w,s]*np.log(np.clip(A[w,s],1e-3,1))+(1-I[w,s])*np.log(np.clip(1-A[w,s],1e-3,1))));u=np.ones(len(P),bool)
    print(f"RES {k:14s} CRPS {e.sum(1).mean():.4f} haut(70+) {e[:,70:].sum(1).mean():.4f} | tops CRPS {e[top].sum(1).mean():.4f} haut {e[top][:,70:].sum(1).mean():.4f} | logloss 60 {ll(60,u):.4f} 75 {ll(75,u):.4f} 85 {ll(85,u):.4f} 95 {ll(95,u):.4f} | tops 75 {ll(75,top):.4f} 85 {ll(85,top):.4f} 95 {ll(95,top):.4f}")
for k,A in AL.items():print("RES fiab",k,"tous",[(s,round(100*A[:,s].mean(),1),round(100*I[:,s].mean(),1)) for s in(40,60,70,80,90,99)],"tops",[(s,round(100*A[top][:,s].mean(),1),round(100*I[top][:,s].mean(),1)) for s in(40,60,70,80,90,99)])
# écart-type et moyenne annoncés contre réels chez les tops
for k,A in AL.items():
    mu=A[:,1:].sum(1);v=(2*G[1:]-1)@A[:,1:].T-mu**2;print("RES moments",k,"moyenne",round((y-mu)[top].mean(),2),"écart-type réduit tous",round(np.std((y-mu)/np.sqrt(v)),3),"tops",round(np.std(((y-mu)/np.sqrt(v))[top]),3),"corr",round(np.corrcoef(mu,y)[0,1],4),"proj",round(np.corrcoef(P.p,y)[0,1],4))
for a,b in(("mélange","actuel"),("mél. 2","actuel"),("scén.+appris","actuel"),("appris","actuel")):
    d_=pd.Series((((AL[b]-I)**2)-((AL[a]-I)**2)).sum(1)).groupby(jr).agg(["sum","size"]);x=d_["sum"].sum()/d_["size"].sum();print("RES gain CRPS",a,"contre",b,round(x,4),"+-",round((((d_["sum"]-x*d_["size"])**2).sum())**.5/d_["size"].sum(),4))
