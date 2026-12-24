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
rng=np.random.default_rng(3);B=[];VO=[];o_,sd_,m_=VAR["base"];oS,sS,mS=VAR["scén"];tot=lambda L,c,bo:sum((bo[L[i]]+(.5 if i==c else 0))*y[L[i]] for i in range(5))
def tirage(I,Ts,mode,cl,n,pw,ppw,tailles):
    I=I[s_[I]>=.6];w1=1/s_[I];w1/=w1.sum()
    for g_ in range(n):
        x=rng.choice(I,min(len(I)*3//4,int(rng.integers(*tailles))),replace=False,p=w1);bo=np.zeros(len(P));bo[x]=rng.choice(pw,len(x),p=ppw)
        if min((kp[x]==k).sum() for k in range(4))<2:continue
        w=m_*bo;o=[x[kp[x]==k][np.argsort(-w[x[kp[x]==k]])] for k in range(4)];ex=np.concatenate(o[1:]);ex=ex[np.argsort(-w[ex])];can=np.zeros((5,40),np.int64);nc=np.zeros(5,np.int64)
        for q in range(5):t=(o[q] if q<4 else ex)[:40 if q==4 else 24];can[q,:len(t)]=t;nc[q]=len(t)
        L0=np.array([o[0][0],o[1][0],o[2][0],o[3][0],next(e for e in ex if e not in(o[1][0],o[2][0],o[3][0]))])
        for r,T in enumerate(Ts):
            row=[mode,cl,T,r+(3 if mode=="arcade" else 2)]
            for g in(0.,.5,1.,1.5):
                L,c=opt2(float(T),g,L0.copy(),int(np.argmax(m_[L0])),can,nc,bo,m_,sd_,ls,gid,eq,kp,sl,CT,CA);S1=np.exp(ls[L].sum());row+=[page(L,c,bo,"base",T),S1,float(tot(L,c,bo)>=T)*S1]
                if g==0:Lb,cb=L.copy(),c
            B.append(row)
            # voisines presque aussi bien notées : un joueur ou le capitaine change
            if g_%3==0:
                e0=val(Lb,cb,T,0.,bo,m_,sd_,ls,gid,eq,kp,CT,CA);id_=len(B);Vs=[(Lb,cb)]
                for q in range(5):
                    for z in can[q][:nc[q]]:
                        if sl[z] in sl[Lb]:continue
                        M=Lb.copy();M[q]=z;k=max(range(5),key=lambda k:val(M,k,T,0.,bo,m_,sd_,ls,gid,eq,kp,CT,CA));Vs.append((M,k))
                Vs+=[(Lb,k) for k in range(5) if k!=cb]
                for M,k in Vs:
                    e=val(M,k,T,0.,bo,m_,sd_,ls,gid,eq,kp,CT,CA)
                    if e<e0-.35:continue
                    a,v=bl(M,k,bo,m_,sd_,gid,eq,kp,CT,CA);eS=val(M,k,T,0.,bo,mS,sS,ls,gid,eq,kp,CT,CA);f=np.array([bo[M[i]]+(.5 if i==k else 0) for i in range(5)])
                    VO.append((id_,mode,cl[:7],T,row[3],e-e0,eS-e,a,v**.5,5-len(set(gid[M])),kp[M[k]],kp[M[4]],np.nanmean(ex_n[M]),np.nansum(f*tend[M]),np.nansum(f*pdq[M]),np.exp(ls[M].sum()),tot(M,k,bo)>=T,tot(M,k,bo)))
g=lambda c:P[c].astype(float).values if c in P else np.full(len(P),np.nan)
ex_n,tend,pdq=np.log1p(g("k_f_n")),g("k_tend"),g("pdec")
for (sem,co),t in P.groupby(["sem","comp"]):
    if len(t)>=60:tirage(t.index.values,PAL[co],"pro",sem+co[:3],45,[1.,1.05,1.07,1.1,1.12],[.1,.3,.25,.25,.1],(40,161))
for sem,t in P.groupby("sem"):
    if len(t)>=150:tirage(t.index.values,(440,480),"arcade",sem,200,[1.,1.05,1.1,1.15,1.2,1.3],[.3,.3,.2,.1,.07,.03],(80,500))


C="mode cl T pal".split()+[a+str(g) for g in(0,.5,1,1.5) for a in("p","s","r")];B=pd.DataFrame(B,columns=C)
def se(x,cl):
    w=x.groupby(cl).agg(["sum","size"]);m=w["sum"].sum()/w["size"].sum();return 100*m,100*(((w["sum"]-m*w["size"])**2).sum())**.5/w["size"].sum()
for (m,pl),t in B.groupby(["mode","pal"]):
    print("RES choix",m,"palier",pl,len(t)," || ".join("poids %s : affiché %.1f, tous titulaires %.0f %%, réussite réelle %.2f (gain %+.2f±%.2f)"%((g,100*t["p%s"%g].mean(),100*t["s%s"%g].mean(),100*t["r%s"%g].mean())+se(t["r%s"%g]-t.r0,t.cl)) for g in(0,.5,1,1.5)))
V=pd.DataFrame(VO,columns="id mode wk T pal de dS moy sd lies cap extra n tend pdec s y tot".split());V["y"]=V.y.astype(float);V["p"]=np.exp(V.de);V=V[V.groupby("id").y.transform("size")>1]
print("RES voisines",len(V),"tirages",V.id.nunique(),"voisines par équipe",round(len(V)/V.id.nunique(),1))
for lo,hi in((-1e-9,1),(-.02,0),(-.05,-.02),(-.1,-.05),(-.2,-.1),(-.35,-.2)):
    t=V[(V.de>=lo)&(V.de<(hi if hi<1 else 9))];b=V[V.de.abs()<1e-9].groupby("id").y.first();r=t.y-t.id.map(b);print("RES note relative",lo,hi,len(t),"réussite %.2f, écart avec la meilleure %+.2f±%.2f"%((100*t.y.mean(),)+se(r.dropna(),t.wk[r.notna()])),"attendu %+.2f"%(100*((np.exp(t.de)-1)*t.y.mean()).mean()))
V["cap_att"]=(V.cap==3)*1.;V["cap_g"]=(V.cap==0)*1.;V["cap_d"]=(V.cap==1)*1.;V["ex_att"]=(V.extra==3)*1.;V["ex_d"]=(V.extra==1)*1.
for c in("de","dS","moy","sd","lies","cap_att","cap_g","cap_d","ex_att","ex_d","n","tend","pdec"):
    dm=lambda z:(z-z.groupby(V.id).transform("mean")).fillna(0).values
    for nom,Y in(("réussite",V.y),("total",V.tot)):
        x=dm(V[c].fillna(V[c].mean()));z=dm(Y);h=dm(V.de if nom=="réussite" else V.moy)
        if c not in("de" if nom=="réussite" else "moy",):b=(x@h)/(h@h);x=x-b*h;z=z-(z@h)/(h@h)*h
        if x@x<1e-9:continue
        b=x@z/(x@x);u=pd.Series(x*(z-b*x)).groupby(V.wk.values).sum();e=(u**2).sum()**.5/(x@x);sd=x.std();print("RES critère %-8s sur %s : %+.3f par écart-type (t=%+.1f)"%(c,nom,b*sd*(100 if nom=="réussite" else 1),b/e))
# joueur par joueur : ce que la projection oublie chez les meilleurs
w=(m_>=52);R=(y-m_)[w]
for c in [c for c in P if c.startswith("k_")]+["pdec","lf","la","dom","s"]:
    x=(s_ if c=="s" else g(c))[w];o=np.isfinite(x)
    if o.sum()<2000 or np.nanstd(x)<1e-9:continue
    x=(x-np.nanmean(x))/np.nanstd(x);x=np.where(o,x,0);X=np.column_stack([np.ones(len(x)),(m_[w]-57)/4,x]);b,*_=np.linalg.lstsq(X,R,rcond=None);r=R-X@b;e=np.sqrt(np.diag(np.linalg.inv(X.T@X))*r.var());ha=((y[w]>=75)-0.);ph=1-norm.cdf((74.5-m_[w])/sd_[w]);t2=np.corrcoef(x,ha-ph)[0,1]*len(x)**.5;print("RES joueur %-9s %+.2f point (t=%+.1f), gros scores t=%+.1f"%(c,b[2],b[2]/e[2],t2))
print("RES fin",round(time.time()-t0),"s")
