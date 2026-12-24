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
gid=pd.factorize(P.gid)[0];eq=pd.factorize(P["eq"])[0];sl=pd.factorize(P.slug)[0];mu,sd=moments(D["scén*"]);muA,sdA=moments(D["actuel"]);pr=P.p.values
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
TB={k:table(A) for k,A in D.items()};print("RES tables",round(time.time()-t0),"s",flush=True)
def chances(L,c,bo,k,copule,Ts,CT=CT,CA=CA):
    C=np.eye(5)
    if copule:
        for i in range(5):
            for j in range(i):
                if gid[L[i]]==gid[L[j]]:C[i,j]=C[j,i]=(CT if eq[L[i]]==eq[L[j]] else (CA if copule==2 else CA*0))[kp[L[i]],kp[L[j]]]
        try:X=E0@np.linalg.cholesky(C).T
        except np.linalg.LinAlgError:X=E0
        U=norm.cdf(X)
    else:U=norm.cdf(E0)
    ii=np.clip((U*2001-.5).astype(int),0,1999);s=sum((bo[L[i]]+(.5 if i==c else 0))*TB[k][L[i]][ii[:,i]] for i in range(5));return [(s>=T).mean() for T in Ts]
PAL={"premier-league-gb-eng":(400,430,450,550),"ligue-1-fr":(410,440,460,550),"laliga-es":(420,440,470,550),"bundesliga-de":(420,440,470,550)};CAL=[("actuel+liens","actuel",1),("scén+liens","scén",2),("scén*+liens","scén*",2),("moy*+liens","moy*",2),("scén* sans","scén*",0)];B=[];CH=[]
def tirage(I,Ts,mode,cl,n,pw,pp,tailles):
    for _ in range(n):
        x=rng.choice(I,min(len(I),int(rng.integers(*tailles))),replace=False);bo=np.zeros(len(P));bo[x]=rng.choice(pw,len(x),p=pp);v=mu*bo;o=[x[kp[x]==k][np.argsort(-v[x[kp[x]==k]])] for k in range(4)]
        if min(map(len,o))<2:continue
        ex=np.concatenate(o[1:]);ex=ex[np.argsort(-v[ex])];can=np.zeros((5,30),np.int64);nc=np.zeros(5,np.int64)
        for q in range(5):t=(o[q] if q<4 else ex)[:30 if q==4 else 16];can[q,:len(t)]=t;nc[q]=len(t)
        L0=np.array([o[0][0],o[1][0],o[2][0],o[3][0],next(e for e in ex if e not in(o[1][0],o[2][0],o[3][0]))])
        for T in Ts:
            L,c=opt(float(T),L0.copy(),int(np.argmax(mu[L0])),can,nc,bo,mu,sd,gid,eq,kp,sl,CT,CA);tot=sum((bo[L[i]]+(.5 if i==c else 0))*y[L[i]] for i in range(5));r=[mode,cl,T,tot>=T,tot,5-len(set(gid[L]))]
            for n_,k,cp in CAL:r.append(chances(L,c,bo,k,cp,[T])[0])
            B.append(r)
            La,ca=opt(float(T),L0.copy(),int(np.argmax(mu[L0])),can,nc,bo,muA,sdA,gid,eq,kp,sl,CT,CA*0);Lm,cm=opt(0.,L0.copy(),int(np.argmax(mu[L0])),can,nc,bo,mu,sd,gid,eq,kp,sl,CT,CA)
            f=lambda L,c:sum((bo[L[i]]+(.5 if i==c else 0))*y[L[i]] for i in range(5))
            CH.append((mode,cl,T,tot>=T,f(La,ca)>=T,f(Lm,cm)>=T,tot,f(La,ca),f(Lm,cm)))
for (sem,co),t in P.groupby(["sem","comp"]):
    if len(t)>=60:tirage(t.index.values,PAL[co],"pro",sem+co[:3],30,[1.,1.05,1.07,1.1,1.12],[.1,.3,.25,.25,.1],(40,161))
for sem,t in P.groupby("sem"):
    if len(t)>=150:tirage(t.index.values,(440,480),"arcade",sem,150,[1.,1.05,1.1,1.15,1.2,1.3],[.3,.3,.2,.1,.07,.03],(80,500))
B=pd.DataFrame(B,columns=["mode","cl","T","y","tot","liés"]+[n for n,*_ in CAL]);pickle.dump(B,open("banque/B.pkl","wb"));print("RES équipes",len(B),round(time.time()-t0),"s")
def se(t,n):
    w=(t.y-t[n]).groupby(t.cl).agg(["sum","size"]);m=w["sum"].sum()/w["size"].sum();return 100*m,100*(((w["sum"]-m*w["size"])**2).sum())**.5/w["size"].sum()
for mode,b in B.groupby("mode"):
    b=b.copy();b["pal"]=b["T"] if mode=="arcade" else 4+b.groupby("cl")["T"].transform(lambda x:x.rank(method="dense")).astype(int)-1
    for T,t in b.groupby("pal"):
        print("RES",mode,"palier",T,"n",len(t),"groupes",t.cl.nunique(),"liés",round(t["liés"].mean(),2),"réel %.2f %%"%(100*t.y.mean())," | ".join("%s %.2f (%+.2f±%.2f) ll %.4f"%((n,100*t[n].mean())+se(t,n)+(-np.mean(t.y*np.log(t[n].clip(1e-4,1))+(1-t.y)*np.log((1-t[n]).clip(1e-4,1))),)) for n,*_ in CAL))
    for n in("actuel+liens","scén*+liens"):
        for k,t in b.groupby(pd.cut(b[n],[0,.01,.02,.04,.07,.1,.15,.2,.3,.45,.7,1])):
            if len(t)>60:print("RES  ",mode,n,k,len(t),"annoncé %.1f réel %.1f (%+.1f±%.1f)"%((100*t[n].mean(),100*t.y.mean())+se(t,n)))
CH=pd.DataFrame(CH,columns="mode cl T neuf actuel moyenne tn ta tm".split());CH["pal"]=CH.groupby(["mode","cl"])["T"].transform(lambda x:x.rank(method="dense"))
for k,t in CH.groupby(["mode","pal"]):
    d=lambda a,b:(lambda w:(100*w["sum"].sum()/w["size"].sum(),100*(((w["sum"]-w["sum"].sum()/w["size"].sum()*w["size"])**2).sum())**.5/w["size"].sum()))((t[a].astype(float)-t[b]).groupby(t.cl).agg(["sum","size"]))
    print("RES choix",k,"réussite : neuf %.2f actuel %.2f meilleure moyenne %.2f"%(100*t.neuf.mean(),100*t.actuel.mean(),100*t.moyenne.mean()),"| neuf-actuel %+.2f±%.2f neuf-moyenne %+.2f±%.2f"%(d("neuf","actuel")+d("neuf","moyenne")),"totaux",t[["tn","ta","tm"]].mean().round(1).tolist())
print("RES fin",round(time.time()-t0),"s")
