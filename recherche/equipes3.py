import pickle,sys,time,warnings;warnings.filterwarnings("ignore");sys.path.insert(0,".")
import numpy as np,pandas as pd
from numba import njit
from scipy.stats import norm,qmc
t0=time.time();P,AL=pickle.load(open("banque/dist2.pkl","rb"));PO=["Goalkeeper","Defender","Midfielder","Forward"]
y=P.score.values;kp=np.array([PO.index(q) for q in P.pos]);P["sem"]=P.date.dt.strftime("%G-%V");G=np.arange(101)
D={k.replace(" recalé","*"):v for k,v in AL.items()}
def moments(A):mu=A[:,1:].sum(1);return mu,np.sqrt((2*G[1:]-1)@A[:,1:].T-mu**2)
for k,A in D.items():
    I=(y[:,None]>=G[None]);e=(A-I)**2;top=(P.p>=57).values;print(f"RES {k:10s} CRPS {e.sum(1).mean():.4f} haut {e[:,70:].sum(1).mean():.4f} tops {e[top].sum(1).mean():.4f} haut {e[top][:,70:].sum(1).mean():.4f} | tops >=80 annoncé {100*A[top][:,80].mean():.1f} réel {100*I[top][:,80].mean():.1f} | >=99 {100*A[top][:,99].mean():.1f} réel {100*I[top][:,99].mean():.1f}")
# ---- liens entre joueurs : scores ramenés à une loi normale
A=D["scén*"];ix=np.clip(np.round(y).astype(int),0,100);hi=A[np.arange(len(P)),ix];lo=np.where(ix<100,A[np.arange(len(P)),np.minimum(ix+1,100)],0);rng=np.random.default_rng(0);u=1-(lo+(hi-lo)*rng.random(len(P)));z=norm.ppf(np.clip(u,.002,.998));P["z"]=z;print("RES PIT",np.histogram(u,10,(0,1))[0]/len(u))
def cor(P,meme):
    S=np.zeros((4,4));N=np.zeros((4,4));H=np.zeros((4,4));W={}
    for g,t in P.groupby("gid"):
        w=t.z.values;k=t.pos.map(PO.index).values;e=t["eq"].values
        for a in range(len(w)):
            for b in range(a):
                if (e[a]==e[b])!=meme:continue
                i,j=min(k[a],k[b]),max(k[a],k[b]);S[i,j]+=w[a]*w[b];N[i,j]+=1;H[i,j]+=(w[a]>.84)&(w[b]>.84)
    return S/np.maximum(N,1)/z.var(),N,H/np.maximum(N,1)
for n,m in(("coéquipiers",True),("adversaires",False)):
    C,N,H=cor(P,m);print("RES",n,C.round(3).tolist(),"paires",N.astype(int).tolist());print("RES   les deux au-dessus de leurs 20 % :",(100*H).round(1).tolist(),"(4,0 si indépendants)")
    h=P.mois<"2026-08";print("RES   printemps",cor(P[h],m)[0].round(3).tolist(),"automne",cor(P[~h],m)[0].round(3).tolist())
    if m:CT=C
    else:CA=C
sy=lambda C:np.triu(C)+np.triu(C,1).T
CT,CA=sy(CT),sy(CA);CT[0,0]=0
w=P.groupby("sem").z.agg(["sum","size"]);print("RES effet de la semaine (corrélation entre matchs différents)",round(float(((w["sum"]**2-w["size"]*z.var()).sum())/((w["size"]*(w["size"]-1)).sum())),5))
# ---- équipes : recherche de la meilleure pour un palier (somme + dispersion + liens), puis chance par plusieurs calculs
gid=pd.factorize(P.gid)[0];eq=pd.factorize(P["eq"])[0];sl=pd.factorize(P.slug)[0];pr=P.p.values
@njit
def bl(L,c,bo,mu,sd,gid,eq,kp,CT,CA):
    m=0.;v=0.;s=np.zeros(5)
    for i in range(5):
        f=bo[L[i]]+(.5 if i==c else 0.);m+=f*mu[L[i]];s[i]=f*sd[L[i]];v+=s[i]**2
        for j in range(i):
            if gid[L[i]]==gid[L[j]]:v+=2*(CT if eq[L[i]]==eq[L[j]] else CA)[kp[L[i]],kp[L[j]]]*s[i]*s[j]
    return m,v
@njit
def opt(T,L,c,can,ncan,bo,mu,sd,gid,eq,kp,sl,CT,CA):
    m,v=bl(L,c,bo,mu,sd,gid,eq,kp,CT,CA);b=(m-T)/v**.5 if T>0 else m
    for tour in range(10):
        ok=False
        for q in range(5):
            for y in can[q][:ncan[q]]:
                old=L[q];dup=False
                for j in range(5):
                    if j!=q and sl[L[j]]==sl[y]:dup=True
                if dup or y==old:continue
                L[q]=y;best=-1
                for k in range(5):
                    m,v=bl(L,k,bo,mu,sd,gid,eq,kp,CT,CA);e=(m-T)/v**.5 if T>0 else m
                    if e>b+1e-9:b=e;best=k
                if best>=0:c=best;ok=True
                else:L[q]=old
        if not ok:break
    return L,c
E0=norm.ppf(np.clip(qmc.Sobol(5,seed=1).random(8192),1e-6,1-1e-6));UG=np.linspace(0,1,2002)[1:-1]
def table(A):
    "score atteint pour chaque rang u"
    o=np.empty((len(A),2000),np.float32)
    for i,a in enumerate(A):
        F=1-np.concatenate([np.minimum.accumulate(a),[0]]);o[i]=np.interp(UG,F+np.arange(102)*1e-9,np.arange(102)-.5)
    return np.clip(o,0,100)

CT=np.array([[0,.31,.11,0],[.31,.22,.1,0],[.11,.1,.07,.05],[0,0,.05,.07]]);CA=-np.array([[0,.03,.1,.25],[.03,.05,.12,.17],[.1,.12,.09,.1],[.25,.17,.1,.02]])
QF=np.array([.05,.1,.2,.35,.5,.65,.8,.9,.95,.975,.99])
def publie(A,haut):
    "ce que la page recevra : quantiles arrondis, puis loi reconstruite"
    o=np.empty((len(A),2000),np.float32);k=11 if haut else 9;sd=np.empty(len(A))
    for i,a in enumerate(A):
        F=1-np.concatenate([a,[0]]);q=np.interp(QF[:k],F+np.arange(102)*1e-9,np.arange(102)-.5).clip(0,100);q=np.array([round(x,1) if j in(2,6) else round(x) for j,x in enumerate(q)]);lo_=max(0,q[0]-.9*(q[2]-q[0]));hi_=min(100,q[8]+.9*(q[8]-q[6]) if not haut else q[10]+.7*(q[10]-q[9]));X=np.maximum.accumulate(np.concatenate([[lo_],q,[hi_]])+np.arange(k+2)*1e-6);o[i]=np.interp(UG,np.concatenate([[0],QF[:k],[1]]),X);sd[i]=max(1,(q[6]-q[2])/1.683)
    return o,sd
S_=D["scén"];ms=S_[:,1:].sum(1);pp=P.p.values;oa,sa=publie(D["actuel"],0);oh,sh=publie(S_,1);o9,s9=publie(S_,0)
r_=oh.std(1);p0=P.pred.values;rc=lambda a,k,b=0,k2=60:p0+a*np.clip(p0-k,0,None)+b*np.clip(p0-k2,0,None)
VAR={"actuel":(oa,sa,pp),"nul":(oa,sa,p0),".15":(oa,sa,rc(.15,52)),".2":(oa,sa,rc(.2,52)),".25":(oa,sa,rc(.25,52)),".1+.2":(oa,sa,rc(.1,52,.2)),".1+.4":(oa,sa,rc(.1,52,.4))}
moi=P.mois.values
for a in(0,.05,.1,.15,.2,.25,.3,.4):
    w=p0>=52;print("RES pente",a,"mse tops %.2f"%np.mean((y-rc(a,52))[w]**2),"par mois",[round(float(np.mean((y-rc(a,52))[w&(moi==m)]**2-(y-pp)[w&(moi==m)]**2)),2) for m in sorted(set(moi))])
for lo_,hi_ in((52,54),(54,56),(56,58),(58,60),(60,63),(63,90)):
    w=(p0>=lo_)&(p0<hi_);d=(y-p0)[w];print("RES brut",lo_,hi_,w.sum(),"écart %+.2f±%.2f"%(d.mean(),d.std()/w.sum()**.5),"avant sept %+.2f après %+.2f"%((y-p0)[w&(moi<"2026-09")].mean(),(y-p0)[w&(moi>="2026-09")].mean()),{q[0]:round(float((y-p0)[w&(P.pos==q).values].mean()),1) for q in PO})
for k,(o,sd_,m_) in VAR.items():
    t=m_>=57;print("RES variante",k,"écart-type loi",o.std(1).mean().round(2),"sd",sd_.mean().round(2),"corr %.4f mse %.2f"%(np.corrcoef(m_,y)[0,1],np.mean((y-m_)**2)),"57+ biais %+.2f"%(y-m_)[t].mean(),"62+ %+.2f"%(y-m_)[m_>=62].mean(),"tops corr %.3f"%np.corrcoef(m_[pp>=52],y[pp>=52])[0,1])
UE=norm.cdf(E0);IE=np.clip((UE*2001-.5).astype(int),0,1999)
def page(L,c,bo,v,T):
    o,sd_,m_=VAR[v];f=np.array([bo[L[i]]+(.5 if i==c else 0) for i in range(5)]);s=sum(f[i]*o[L[i]][IE[:,i]] for i in range(5));M,V=bl(L,c,bo,m_,sd_,gid,eq,kp,CT,CA);V0=((f*sd_[L])**2).sum();e=max(.5,1+(V-V0)/max(1,s.var()))**.5;return float((M+(s-s.mean())*e>=T).mean())
mu=pp;B=[]
PAL={"premier-league-gb-eng":(400,430,450,550),"ligue-1-fr":(410,440,460,550),"laliga-es":(420,440,470,550),"bundesliga-de":(420,440,470,550)}
def tirage(I,Ts,mode,cl,n,pw,ppw,tailles):
    for g_ in range(n):
        x=rng.choice(I,min(len(I),int(rng.integers(*tailles))),replace=False);bo=np.zeros(len(P));bo[x]=rng.choice(pw,len(x),p=ppw)
        if min((kp[x]==k).sum() for k in range(4))<2:continue
        for v,(o_,sd_,m_) in VAR.items():
            w=m_*bo;o=[x[kp[x]==k][np.argsort(-w[x[kp[x]==k]])] for k in range(4)];ex=np.concatenate(o[1:]);ex=ex[np.argsort(-w[ex])];can=np.zeros((5,30),np.int64);nc=np.zeros(5,np.int64)
            for q in range(5):t=(o[q] if q<4 else ex)[:30 if q==4 else 16];can[q,:len(t)]=t;nc[q]=len(t)
            L0=np.array([o[0][0],o[1][0],o[2][0],o[3][0],next(e for e in ex if e not in(o[1][0],o[2][0],o[3][0]))])
            for r,T in enumerate(Ts):
                L,c=opt(float(T),L0.copy(),int(np.argmax(m_[L0])),can,nc,bo,m_,sd_,gid,eq,kp,sl,CT,CA);tot=sum((bo[L[i]]+(.5 if i==c else 0))*y[L[i]] for i in range(5));B.append((v,mode,cl,T,r+(5 if mode=="arcade" else 4),g_,tot>=T,tot,bl(L,c,bo,m_,sd_,gid,eq,kp,CT,CA)[0],page(L,c,bo,v,T)))
for (sem,co),t in P.groupby(["sem","comp"]):
    if len(t)>=60:tirage(t.index.values,PAL[co],"pro",sem+co[:3],40,[1.,1.05,1.07,1.1,1.12],[.1,.3,.25,.25,.1],(40,161))
for sem,t in P.groupby("sem"):
    if len(t)>=150:tirage(t.index.values,(440,480),"arcade",sem,200,[1.,1.05,1.1,1.15,1.2,1.3],[.3,.3,.2,.1,.07,.03],(80,500))

B=pd.DataFrame(B,columns="v mode cl T pal g y tot att p".split());pickle.dump(B,open("banque/B2.pkl","wb"))
def se(x,cl):
    w=x.groupby(cl).agg(["sum","size"]);m=w["sum"].sum()/w["size"].sum();return 100*m,100*(((w["sum"]-m*w["size"])**2).sum())**.5/w["size"].sum()
ll=lambda t:pd.Series(-np.log(np.where(t.y,t.p,1-t.p).clip(1e-4,1)))
for (m,pl),t in B.groupby(["mode","pal"]):
    ref=t[t.v=="actuel"].reset_index(drop=True);sm=lambda u:u.cl.str[:7]<"2026-33"
    for v in VAR:
        u=t[t.v==v].reset_index(drop=True);h=u.tot.std() if 0 else 0
        print("RES",m,"palier",pl,v,"annoncé %.1f réel %.1f écart %+.1f±%.1f"%((100*u.p.mean(),100*u.y.mean())+se(u.y-u.p,u.cl)),"| réussite en plus %+.2f±%.2f"%se(u.y.astype(float)-ref.y,u.cl),"| ll %.4f gain %+.2f±%.2f"%((ll(u).mean(),)+se(ll(ref)-ll(u),u.cl)),"| total-attendu %+.1f±%.1f"%tuple(x/100 for x in se(u.tot-u.att,u.cl)),"| printemps %+.1f automne %+.1f"%(100*(u.y-u.p)[sm(u)].mean(),100*(u.y-u.p)[~sm(u)].mean()))
for v in("actuel",".2",".1+.2"):
    for m in("arcade","pro"):
        t=B[(B.v==v)&(B["mode"]==m)]
        for k,u in t.groupby(pd.cut(t.p,[.01,.05,.1,.15,.2,.3,.45,.7,1])):
            if len(u)>60:print("RES tranche",v,m,k,len(u),"annoncé %.1f réel %.1f ±%.1f"%(100*u.p.mean(),100*u.y.mean(),se(u.y-u.p,u.cl)[1]))
print("RES fin",round(time.time()-t0),"s")
