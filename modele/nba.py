"""NBA : minutes prévues puis score Sorare, match par match.

On rejoue l'histoire dans l'ordre. Avant chaque match on ne regarde que le passé et les absences connues,
puis on met à jour l'état des joueurs. Les matchs à venir passent dans la même fonction : ce qui est testé est ce qui est servi.
"""
import collections,datetime as D,math
ST=("pts","reb","ast","stl","blk","tov","tpm")
W=dict(pts=1,reb=1.2,ast=1.5,stl=3,blk=3,tov=-2,tpm=1)
PO={"basketball_guard":0,"basketball_forward":1,"basketball_center":2}
# colonnes d'une ligne de feuille : slug, équipe, poste, score, proj Sorare, statut, a joué, sur la feuille, min, 7 stats, 9 projections
MIN,S0,P0=8,9,16
jour=lambda s:D.datetime.fromisoformat(s.replace("Z","+00:00"))
def saison(d):return d.year if d.month>=9 else d.year-1

class Joueur:
    __slots__=("h","n","pos","out","sm","sn","sai","eq","vu")
    def __init__(s):s.h=collections.deque(maxlen=60);s.pos=0;s.out={};s.sm=[0.,0.];s.sai=None;s.eq=None;s.vu=collections.deque(maxlen=12);s.n=0
def ew(h,f,dv):
    a=b=0.;p=1.;k=.5**(1/dv)
    for x in reversed(h):a+=p*f(x);b+=p;p*=k
    return a/b if b else 0.
def ewm(h,i,dv,prior,pm):
    "production par minute, matchs récents plus lourds, tirée vers une valeur moyenne"
    a=prior*pm;b=pm;p=1.;k=.5**(1/dv)
    for x in reversed(h):a+=p*x["s"][i];b+=p*x["m"];p*=k
    return a/b

class Monde:
    def __init__(s):
        s.J=collections.defaultdict(Joueur);s.E={};s.ros=collections.defaultdict(dict)
        s.pm=[[.42,.12,.13,.035,.012,.06,.06],[.43,.18,.08,.033,.018,.05,.06],[.42,.29,.08,.03,.04,.06,.02]]
        s.lg=dict(pts=114.,fp=235.,pos=[78.,92.,65.])
    def eq(s,t):return s.E.setdefault(t,dict(pour=114.,contre=114.,fp=235.,pos=[1.,1.,1.],sc=[1.]*7,marge=0.,der=None,n=0))
    def normal(s,j):
        "minutes habituelles d'un joueur quand il joue"
        h=s.J[j].h;return ew(h,lambda x:x["m"],10) if h else 0.
    def effectif(s,t,d):
        "joueurs vus avec l'équipe dans les 45 derniers jours et toujours là"
        return [j for j,v in s.ros[t].items() if (d-v).days<=45 and s.J[j].eq==t]
    def avant(s,d,t,opp,dom,lignes,dehors):
        """lignes : [(slug, poste)] à prévoir ; dehors : {slug: probabilité d'absence}"""
        T,O=s.eq(t),s.eq(opp);sa=saison(d);R=[]
        off={j:p for j,p in dehors.items() if p>0}
        N={j:s.normal(j) for j in off};nm=sum(N[j]*p for j,p in off.items())
        npos=[0.,0.,0.];nst=[0.]*7
        for j,p in off.items():
            q=s.J[j];npos[q.pos]+=N[j]*p
            if q.h:
                for i in range(7):nst[i]+=p*N[j]*ewm(q.h,i,20,s.pm[q.pos][i],60)
        rt=(d-T["der"]).total_seconds()/86400 if T["der"] else 5;ro=(d-O["der"]).total_seconds()/86400 if O["der"] else 5
        for slug,pos in lignes:
            q=s.J[slug];h=q.h;pos=PO.get(pos,q.pos) if isinstance(pos,str) else pos
            m=lambda x:x["m"];hs=[x for x in h if x["sa"]==sa]
            ra=[ewm(h,i,18,s.pm[pos][i],80) for i in range(7)];rl=[ewm(h,i,45,s.pm[pos][i],80) for i in range(7)]
            fpm=sum(ra[i]*W[k] for i,k in enumerate(ST));fpl=sum(rl[i]*W[k] for i,k in enumerate(ST))
            u=lambda f,dv=5:ew(h,f,dv)
            # effet propre de chaque coéquipier absent, par rapport à ce que reflètent déjà les derniers matchs
            em=es=0.;tot=max(1,len(h));bm=ew(h,m,30);bs=ew(h,lambda x:x["sc"],30)
            rec=list(h)[-6:]
            cand=set(off)|{j for x in rec for j in x["off"]}
            for j in cand:
                if j==slug:continue
                o=q.out.get(j)
                if not o or o[0]<1 :continue
                n=o[0];k=n/(n+6.)
                de=(off.get(j,0)-(sum(j in x["off"] for x in rec)/len(rec) if rec else 0))
                em+=k*(o[1]/n)*de;es+=k*(o[2]/n)*de
            f=dict(m2=u(m,1.5),m5=u(m,4),m10=u(m,9),m30=u(m,25),ml=h[-1]["m"] if h else 0,ml2=h[-2]["m"] if len(h)>1 else 0,mmax=max((x["m"] for x in rec),default=0),mmin=min((x["m"] for x in rec),default=0),
              ms=sum(x["m"] for x in hs)/len(hs) if hs else 0,ns=len(hs),nh=len(h),
              s5=u(lambda x:x["sc"],4),s10=u(lambda x:x["sc"],9),s30=u(lambda x:x["sc"],25),fpm=fpm,fpl=fpl,
              rep=min(60,(d-h[-1]["d"]).total_seconds()/86400) if h else 60,vu5=sum(list(q.vu)[-5:])/max(1,min(5,len(q.vu))),vu12=sum(q.vu)/max(1,len(q.vu)),der=q.vu[-1] if q.vu else 0,
              nm=nm-off.get(slug,0)*N.get(slug,0),dnm=nm-u(lambda x:x["nm"]),dnp=npos[pos]-u(lambda x:x["np"][pos]),dnv=(npos[max(0,pos-1)]+npos[min(2,pos+1)])/2-u(lambda x:(x["np"][max(0,pos-1)]+x["np"][min(2,pos+1)])/2),
              dpts=nst[0]-u(lambda x:x["ns"][0]),dreb=nst[1]-u(lambda x:x["ns"][1]),dast=nst[2]-u(lambda x:x["ns"][2]),em=em,es=es,
              dom=int(dom),rt=min(6,rt),b2b=int(rt<1.4),b2bo=int(ro<1.4),
              opts=O["contre"]-s.lg["pts"],ofp=O["fp"]/s.lg["fp"],opos=O["pos"][pos],tpts=T["pour"]-s.lg["pts"],tot=T["pour"]+O["contre"]+O["pour"]+T["contre"],
              ec=T["marge"]-O["marge"]+(2.2 if dom else -2.2),pos=pos,nj=T["n"],
              bas=u(m,5)*fpm)
            f["aec"]=abs(f["ec"])
            f.update({"r_"+k:ra[i] for i,k in enumerate(ST)})
            f["adv"]=sum(ra[i]*W[k]*(O["sc"][i]-1) for i,k in enumerate(ST))
            R.append(f)
        return R,dict(nm=nm,np=npos,ns=nst,off={j for j,p in off.items() if p>=.5})
    def apres(s,d,t,opp,L,ctx,ptst,ptso):
        "L : lignes de feuille de l'équipe"
        sa=saison(d);T=s.eq(t)
        for x in L:
            q=s.J[x[0]];q.pos=PO.get(x[2],q.pos);q.eq=t;s.ros[t][x[0]]=d
            jo=bool(x[6]) and (x[MIN] or 0)>0
            q.vu.append(int(jo))
            if not jo:continue
            st=[float(x[S0+i] or 0) for i in range(7)];m=float(x[MIN]);sc=float(x[3] or 0)
            if q.h:
                bm=ew(q.h,lambda y:y["m"],12);bs=ew(q.h,lambda y:y["sc"],12)
                for j in ctx["off"]:
                    o=q.out.setdefault(j,[0,0.,0.]);o[0]+=1;o[1]+=max(-15,min(15,m-bm));o[2]+=max(-25,min(25,sc-bs))
            q.h.append(dict(m=m,s=st,sc=sc,d=d,sa=sa,nm=ctx["nm"],np=ctx["np"],ns=ctx["ns"],off=ctx["off"]))
        T["der"]=d;T["n"]+=1
        # ce que l'adversaire a laissé faire
        O=s.eq(opp);a=.06;lg=s.lg
        fp=sum(float(x[3] or 0) for x in L);pp=[sum(float(x[3] or 0) for x in L if PO.get(x[2],0)==p) for p in range(3)];st=[sum(float(x[S0+i] or 0) for x in L) for i in range(7)]
        if fp<80:return
        lg["fp"]+=.004*(fp-lg["fp"]);lg.setdefault("st",[s_ or 1 for s_ in st])
        for i in range(7):lg["st"][i]+=.004*(st[i]-lg["st"][i]);O["sc"][i]+=a*(st[i]/max(1,lg["st"][i])-O["sc"][i])
        for p in range(3):lg["pos"][p]+=.004*(pp[p]-lg["pos"][p]);O["pos"][p]+=a*(pp[p]/max(1,lg["pos"][p])-O["pos"][p])
        O["fp"]+=a*(fp-O["fp"])
        if ptst:
            T["pour"]+=a*(ptst-T["pour"]);T["contre"]+=a*(ptso-T["contre"]);T["marge"]+=a*(ptst-ptso-T["marge"]);lg["pts"]+=.004*(ptst-lg["pts"])

def rejoue(B,garde=lambda g,v:True):
    """toutes les lignes avant-match de l'historique + l'état final"""
    M=Monde();X=[];K=[];nbm=collections.Counter(t for v in B["liste"].values() for t in v[2:4])
    for g,v in sorted(B["liste"].items(),key=lambda x:x[1][0]):
        L=B["feuilles"].get(g)
        if not L or v[1]!="nba" or nbm[v[2]]<20 or nbm[v[3]]<20:continue  # sans le All-Star Game
        d=jour(v[0]);C={};pr_={}
        for t,o,dom in((v[2],v[3],1),(v[3],v[2],0)):
            l=[x for x in L if x[1]==t]
            # absence connue avant le match : Sorare avait mis la projection à zéro, ou joueur pas sur la feuille
            pr=sum((x[4] or 0)>0 for x in l)>=7  # Sorare avait publié ses projections pour cette équipe
            deh={x[0]:1. for x in l if (not (x[4] or 0)>0 if pr else not x[6])}
            C[t]=(l,o,deh);pr_[t]=pr
            f,ctx=M.avant(d,t,o,dom,[(x[0],x[2]) for x in l],deh);C[t]+=(ctx,)
            for x,y in zip(l,f):
                X.append(y);K.append(dict(g=g,d=d,t=t,o=o,p=x[0],sc=float(x[3] or 0),m=float(x[MIN] or 0) if x[6] else 0.,jo=int(bool(x[6]) and (x[MIN] or 0)>0),pr=int(pr_[t]),deh=int(x[0] in deh),so=float(x[4] or 0),st=x[5],**{"so_"+k:x[P0+i] for i,k in enumerate(ST)}))
        for i,(t,(l,o,deh,ctx)) in enumerate(C.items()):
            a,b=(v[4],v[5]) if t==v[2] else (v[5],v[4]);M.apres(d,t,o,l,ctx,a,b)
    return M,X,K

# ---- Apprentissage et prévision
P=dict(max_iter=300,learning_rate=.035,max_leaf_nodes=15,min_samples_leaf=120,l2_regularization=10,max_features=.4)
LIN=["so","bp","bpl","s5","s10","s30","mp","mpn","fpm","es","em","adv","dom","b2b","ec","dnm","dpts","sod","som","dreb","dast","dnp","rt","ofp"]
def traits(X,K):
    """ajoute ce que dit la projection de Sorare ; u = joueurs attendus sur le terrain"""
    X=X.copy();u=(K.pr==1)&(K.deh==0)&(X.nh>=3);g=[K.g,K.t]
    X["so"]=K.so.where(K.pr==1);X["som"]=X.so/X.fpm.clip(.3);X["sod"]=X.so-X.s10
    X["sot"]=X.so.where(u).groupby(g).transform("sum");X["sor"]=X.so.where(u).groupby(g).rank(ascending=False);X["sorp"]=X.so.where(u).groupby([K.g,K.t,X.pos]).rank(ascending=False)
    for k in ST:X["so_"+k]=K["so_"+k].astype(float)
    return X,u
NS=lambda X:[c for c in X.columns if not c.startswith("so") and c not in("mp0","mp","mp0n","mpn","bp0","bp","bpl")]
def minutes(X,K,o0,o1):
    g=[K.g,K.t];X["mp0"]=o0;X["mp"]=o1
    for c in("mp0","mp"):t=X[c].groupby(g).transform("sum");X[c+"n"]=X[c]*(240/t.clip(200,280))
    X["bp0"]=X.mp0n*X.fpm;X["bp"]=X.mpn*X.fpm;X["bpl"]=X.mpn*X.fpl;return X
def _gb(X,y):
    from sklearn.ensemble import HistGradientBoostingRegressor as H
    return [H(random_state=r,**P).fit(X,y) for r in(0,1)]
_p=lambda m,X:sum(q.predict(X) for q in m)/len(m)
def entraine(X,K):
    """minutes prévues mois par mois sans regarder l'avenir, puis score ; renvoie les modèles à servir"""
    import numpy as np,pandas as pd
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    X,u=traits(X,K);mo=K.d.dt.strftime("%Y-%m");M=sorted(mo.unique());ns=NS(X);ts=ns+[c for c in X if c.startswith("so")]
    o0=pd.Series(np.nan,index=X.index);o1=o0.copy()
    for m in M[2:]:
        a=u&(mo<m);b=u&(mo==m)
        if a.sum()<2500 or not b.any():continue
        o0[b]=_p(_gb(X.loc[a,ns],K.m[a]),X.loc[b,ns]);o1[b]=_p(_gb(X.loc[a,ts],K.m[a]),X.loc[b,ts])
    R=dict(ns=ns,ts=ts,m0=_gb(X.loc[u,ns],K.m[u]),m1=_gb(X.loc[u,ts],K.m[u]))
    X=minutes(X,K,o0,o1);a=u&X.mp.notna();R["s0c"]=ns+["mp0","mp0n","bp0"];R["s1c"]=ts+["mp","mpn","bp","bpl"];y=K.sc
    R["moi"]=_gb(X.loc[a,R["s0c"]],y[a]);R["mix"]=_gb(X.loc[a,R["s1c"]],y[a]);bs=.5*X.so+.5*X.bp;R["res"]=_gb(X.loc[a,R["s1c"]],(y-bs)[a])
    l=a&X[LIN].notna().all(axis=1);R["lin"]=make_pipeline(StandardScaler(),Ridge(30)).fit(X.loc[l,LIN],y[l]);R["n"]=int(a.sum());return R
def predit(R,X,K):
    "minutes et score prévus (0 pour un absent)"
    import numpy as np
    X,u=traits(X,K);u=(K.deh==0)&(X.nh>=3);z=lambda m,c:np.where(u,_p(m,X[c]),0.) if len(X) else []
    import pandas as pd
    X=minutes(X,K,pd.Series(np.clip(z(R["m0"],R["ns"]),0,42),index=X.index),pd.Series(np.clip(z(R["m1"],R["ts"]),0,42),index=X.index))
    moi=_p(R["moi"],X[R["s0c"]]);ok=X[LIN].notna().all(axis=1)&(K.pr==1);bs=.5*X.so.fillna(0)+.5*X.bp
    v=.25*_p(R["mix"],X[R["s1c"]])+.25*(_p(R["res"],X[R["s1c"]])+bs)+.2*R["lin"].predict(X[LIN].fillna(0))+.2*moi+.1*X.so.fillna(0)
    v=np.where(ok,v,moi);v=np.where(u,v,np.where(K.deh==1,0,X.so.fillna(X.s10)));return X,np.where(ok,X.mpn,X.mp0n),v
