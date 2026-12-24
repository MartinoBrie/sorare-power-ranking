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
D=dict(D);S_=D["scén"];ms=S_[:,1:].sum(1);pp=P.p.values;oa,sa=publie(D["actuel"],0);oh,sh=publie(S_,1);o9,s9=publie(S_,0)
r_=oh.std(1);p0=P.pred.values;rc=lambda a,k,b=0,k2=60:p0+a*np.clip(p0-k,0,None)+b*np.clip(p0-k2,0,None)
VAR={"base":(oa,sa,rc(.15,52)),"scén":(oh,r_,rc(.15,52)+ms-p0)}
UE=norm.cdf(E0);IE=np.clip((UE*2001-.5).astype(int),0,1999)
def page(L,c,bo,v,T):
    o,sd_,m_=VAR[v];f=np.array([bo[L[i]]+(.5 if i==c else 0) for i in range(5)]);s=sum(f[i]*o[L[i]][IE[:,i]] for i in range(5));M,V=bl(L,c,bo,m_,sd_,gid,eq,kp,CT,CA);V0=((f*sd_[L])**2).sum();e=max(.5,1+(V-V0)/max(1,s.var()))**.5;return float((M+(s-s.mean())*e>=T).mean())
mu=pp;B=[]
PAL={"premier-league-gb-eng":(400,430,450,550),"ligue-1-fr":(410,440,460,550),"laliga-es":(420,440,470,550),"bundesliga-de":(420,440,470,550)}

from math import erfc,log
st=pickle.load(open("banque/st.pkl","rb"))[0].drop_duplicates(["slug","gid"]).set_index(["slug","gid"]).s;s_=st.reindex(pd.MultiIndex.from_arrays([P.slug,P.gid])).values;print("RES titularisation connue",np.isfinite(s_).mean().round(3),"moyenne",np.nanmean(s_).round(3));s_=np.nan_to_num(s_,nan=.8).clip(.03,.99);ls=np.log(s_)
@njit
def val(L,c,T,g,bo,mu,sd,ls,gid,eq,kp,CT,CA):
    m,v=bl(L,c,bo,mu,sd,gid,eq,kp,CT,CA);x=log(max(1e-12,.5*erfc((T-.5-m)/v**.5/1.41421356)))
    for i in range(5):x+=g*ls[L[i]]
    return x
@njit
def opt2(T,g,L,c,can,ncan,bo,mu,sd,ls,gid,eq,kp,sl,CT,CA):
    b=val(L,c,T,g,bo,mu,sd,ls,gid,eq,kp,CT,CA)
    for tour in range(12):
        ok=False
        for q in range(5):
            for y in can[q][:ncan[q]]:
                old=L[q];dup=False
                for j in range(5):
                    if j!=q and sl[L[j]]==sl[y]:dup=True
                if dup or y==old:continue
                L[q]=y;best=-1
                for k in range(5):
                    e=val(L,k,T,g,bo,mu,sd,ls,gid,eq,kp,CT,CA)
                    if e>b+1e-9:b=e;best=k
                if best>=0:c=best;ok=True
                else:L[q]=old
        if not ok:break
    return L,c

SC=np.sort(pickle.load(open("banque/st.pkl","rb"))[1]);NR=4096;U6=qmc.Sobol(15,seed=5).random(NR);IE2=np.clip((U6[:,:5]*2001-.5).astype(np.int64),0,1999);US=U6[:,5:10].copy();BE=SC[(U6[:,10:]*len(SC)).astype(int)].copy()
o_,sd_,m_=VAR["base"];o64=o_.astype(np.float32);mo_=o64.mean(1)

BQ=np.quantile(SC,(np.arange(200)+.5)/200)
@njit
def pose(d,x,w):
    k=int(x);a=x-k;d[k]+=w*(1-a);d[k+1]+=w*a
@njit
def complet(L,c,T,reel,bo,o,mo,m_,sd,s,y,force,BQ,gid,eq,kp,CT,CA):
    "calcul exact : chaque joueur débute (sa loi) ou non (loi des remplaçants), puis toutes les sommes ; arrondi au point"
    M,V=bl(L,c,bo,m_,sd,gid,eq,kp,CT,CA);V0=0.;f=np.zeros(5)
    for i in range(5):f[i]=bo[L[i]]+(.5 if i==c else 0.);V0+=(f[i]*sd[L[i]])**2
    e=max(.5,V/V0)**.5;z=np.zeros(1200);z[0]=1.;hz=1
    for i in range(5):
        q=L[i];p=1-force*(1-s[q]);d=np.zeros(260);hd=0
        if reel:pose(d,y[q]*f[i],p);hd=int(y[q]*f[i])+2
        else:
            for r in range(0,2000,5):x=min(255.,max(0.,(m_[q]+(o[q,r]-mo[q])*e)*f[i]));pose(d,x,p/400);hd=max(hd,int(x)+2)
        for r in range(200):x=BQ[r]*f[i];pose(d,x,(1-p)/200);hd=max(hd,int(x)+2)
        n=np.zeros(1200)
        for a in range(hd):
            if d[a]>0:
                for b in range(hz):n[a+b]+=d[a]*z[b]
        z=n;hz=hz+hd
    k=int(np.ceil(T-.5));return z[k:].sum()
s_=np.minimum(s_,.97);ls=np.log(s_);yf=y.astype(float)
cp=lambda L,c,T,reel,bo,fo=1.:complet(L,c,float(T),reel,bo,o64,mo_,m_,sd_,s_,yf,fo,BQ,gid,eq,kp,CT,CA)

rb=rc(.15,52);AA_=np.empty_like(D["actuel"]);sh=.05*np.clip(p0-52,0,None)
for i_ in range(len(P)):AA_[i_]=np.interp(np.arange(101)-sh[i_],np.arange(101),D["actuel"][i_]) # décalage du recalage .10 -> .15
AA_[:,0]=1;MI=(AA_+S_)/2;om,sm=publie(MI,0);oM,sM=publie(MI,1);e2=(rb+ms)/2
import pickle as pk;EX=pk.load(open("banque/expl.pkl","rb"))
dec=(EX[.035]["forêt prudente"]-EX[.035]["scén"])/.035
VV={"base":(oa,sa,rb),"mél.":(om,sm,e2),"mél. 11":(oM,sM,e2),"mél.+forêt":(om,sm,e2+dec/3),"loi seule":(om,sm,rb),"moyenne seule":(oa,sa,e2)}
VV={k:(o.astype(np.float32),sd.astype(float),m.astype(float),o.astype(np.float32).mean(1)) for k,(o,sd,m) in VV.items()};un=np.ones(len(P))

o_,sd_,m_,mo_=VV["base"];rng=np.random.default_rng(9);B=[];slu=P.slug.values;lw_=P.sem.values
def meilleur(x,bo,T):
    w=m_*bo;o=[x[kp[x]==k][np.argsort(-w[x[kp[x]==k]])] for k in range(4)]
    if min(map(len,o))<1 or len(x)<6:return None
    ex=np.concatenate(o[1:]);ex=ex[np.argsort(-w[ex])];can=np.zeros((5,40),np.int64);nc=np.zeros(5,np.int64)
    for q in range(5):t=(o[q] if q<4 else ex)[:40 if q==4 else 24];can[q,:len(t)]=t;nc[q]=len(t)
    r=[e for e in ex if e not in(o[1][0],o[2][0],o[3][0])]
    if not r:return None
    L0=np.array([o[0][0],o[1][0],o[2][0],o[3][0],r[0]]);L,c=opt2(float(T),0.,L0,int(np.argmax(m_[L0])),can,nc,bo,m_,sd_,ls,gid,eq,kp,sl,CT,CA)
    return complet(L,c,float(T),False,bo,o_,mo_,m_,sd_,un,yf,0.,BQ,gid,eq,kp,CT,CA),float(sum((bo[L[i]]+(.5 if i==c else 0))*y[L[i]] for i in range(5))>=T-.5)
PAL={"premier-league-gb-eng":(400,430,450,550),"ligue-1-fr":(410,440,460,550),"laliga-es":(420,440,470,550),"bundesliga-de":(420,440,470,550)}
def joue(t,Ts,mode,nom,n,pw,ppw,tailles):
    J=t.groupby("slug").size();J=J[J>=6].index.values;bw={w:g.index.values for w,g in t.groupby("sem")};S=sorted(w for w,g in bw.items() if len(g)>=(60 if mode=="pro" else 200))
    for g_ in range(n):
        x=rng.choice(J,min(len(J)*3//4,int(rng.integers(*tailles))),replace=False);pp_=dict(zip(x,rng.choice(pw,len(x),p=ppw)))
        for r,T in enumerate(Ts):
            for iw,w in enumerate(S):
                I=bw[w];ok=np.array([slu[a] in pp_ for a in I]);z=I[ok];bo=np.zeros(len(P));bo[z]=[pp_[slu[a]] for a in z];a=meilleur(z,bo,T)
                if a:B.append((mode,nom+str(g_),T,r+(3 if mode=="arcade" else 2),iw,w,*a))
for co,t in P.groupby("comp"):joue(t,PAL[co][:3],"pro",co[:3],30,[1.,1.05,1.07,1.1,1.12],[.1,.3,.25,.25,.1],(60,161))
joue(P,(440,480),"arcade","a",60,[1.,1.05,1.1,1.15,1.2,1.3],[.3,.3,.2,.1,.07,.03],(120,500))
B=pd.DataFrame(B,columns="mode g T pal iw w p y".split())
for (m,pl),t in B.groupby(["mode","pal"]):
    W=t.pivot_table(index="g",columns="iw",values="p");Y=t.pivot_table(index="g",columns="iw",values="y");r=(W.max(1)/W.median(1)).median();mi=(W.min(1)/W.median(1)).median();out=[]
    for h in(0,1,2,3):   # envoie seulement si cette semaine est la meilleure des h suivantes
        a=np.zeros(W.shape,bool);V=W.values
        for i in range(V.shape[1]-3):a[:,i]=np.isfinite(V[:,i])&(V[:,i]>=np.nanmax(V[:,i:i+h+1],axis=1)-1e-12)
        out.append("fenêtre %d : %.0f %% des semaines, annoncé %.2f réel %.2f"%(h,100*a[:,:-3].mean(),100*V[a].mean(),100*Y.values[a].mean()))
    # seuil : plus haut que 1,15 fois la médiane passée
    print("RES MOMENT",m,"palier",pl,"meilleure semaine/médiane %.2f, pire %.2f"%(r,mi)," | ".join(out))
    q=t.assign(k=t.groupby("g").p.rank(pct=True));print("RES TIERS",m,pl," | ".join("%s : annoncé %.2f réel %.2f"%(n,100*z.p.mean(),100*z.y.mean()) for n,z in(("semaines faibles",q[q.k<=.34]),("moyennes",q[(q.k>.34)&(q.k<=.67)]),("fortes",q[q.k>.67]))))
print("RES fin",round(time.time()-t0),"s")
