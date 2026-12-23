import json,sys,time,collections,os;sys.path.insert(0,".")
import numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as H, ExtraTreesRegressor as ET
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from modele import nba
from modele.nba import ST,W
B=json.load(open("cache/nba.json"));t=time.time()
M,X,K=nba.rejoue(B);X=pd.DataFrame(X);K=pd.DataFrame(K);print("RES lignes",len(X),round(time.time()-t),"s")
K["mois"]=K.d.dt.strftime("%Y-%m")
u=(K.pr==1)&(K.deh==0)&(X.nh>=3);print("RES projetés qui ne jouent pas",round(1-K[u].jo.mean(),3),"n",int(u.sum()))
SO=["so"]+["so_"+k for k in ST]
X["so"]=K.so;X["som"]=K.so/X.fpm.clip(.3);X["sod"]=K.so-X.s10;g=[K.g,K.t];X["sot"]=K.so.where(u).groupby(g).transform("sum");X["sor"]=K.so.where(u).groupby(g).rank(ascending=False);X["sorp"]=K.so.where(u).groupby([K.g,K.t,X.pos]).rank(ascending=False)
for k in ST:X["so_"+k]=K["so_"+k]
NS=[c for c in X.columns if not c.startswith("so")];
P=dict(max_iter=300,learning_rate=.035,max_leaf_nodes=15,min_samples_leaf=120,l2_regularization=10,max_features=.4)
mois=sorted(K.mois.unique())
def suite(cols,y,base=None,mask=u,deb=None,gr=(0,1)):
    "prévision hors échantillon mois par mois"
    o=pd.Series(np.nan,index=X.index)
    for m in mois[2:]:
        a=mask&(K.mois<m);b=mask&(K.mois==m)
        if base is not None:a&=base.notna()
        if a.sum()<2500 or b.sum()<1:continue
        yy=y if base is None else y-base
        q=sum(H(random_state=r,**P).fit(X.loc[a,cols],yy[a]).predict(X.loc[b,cols]) for r in gr)/len(gr)
        o[b]=q if base is None else q+base[b]
    return o
def lin(cols,y,mask=u):
    o=pd.Series(np.nan,index=X.index);Z=X[cols].fillna(0)
    for m in mois[2:]:
        a=mask&(K.mois<m);b=mask&(K.mois==m)
        for c in cols:a&=X[c].notna()
        if a.sum()<2500 or b.sum()<1:continue
        o[b]=make_pipeline(StandardScaler(),Ridge(30)).fit(Z[a],y[a]).predict(Z[b])
    return o
T=lambda n:print("RES étape",n,round(time.time()-t),flush=True)
X["mp0"]=suite(NS,K.m);T("minutes sans Sorare")
X["mp"]=suite([c for c in X.columns if c!="mp0"],K.m)
for c in("mp0","mp"):s=X[c].groupby(g).transform("sum");X[c+"n"]=X[c]*(240/s.clip(200,280))
X["bp0"]=X.mp0n*X.fpm;X["bp"]=X.mpn*X.fpm;X["bpl"]=X.mpn*X.fpl;T("minutes")
R=K.copy();R["l10"]=X.s10
R["moi"]=suite(NS+["mp0","mp0n","bp0"],K.sc);T("moi")
full=[c for c in X.columns if c not in("mp0","mp0n","bp0")]
R["mix"]=suite(full,K.sc)
bs=.5*K.so+.5*X.bp;R["res"]=suite(full,K.sc,base=bs);T("mix")
R["lin"]=lin(["so","bp","bpl","s5","s10","s30","mp","mpn","fpm","es","em","adv","dom","b2b","ec","dnm","dpts","sod","som","dreb","dast","dnp","rt","dom","ofp"],K.sc)
R["moy"]=(R.mix+R.res+R.lin)/3;R["moy2"]=.4*R.res+.3*R.lin+.2*R.moi+.1*K.so
E_=R[u&(K.mois>="2025-10")&R.lin.notna()&R.moi.notna()].copy()
E_['l10b']=X.s10[E_.index]
R["moy3"]=.25*R.mix+.25*R.res+.2*R.lin+.2*R.moi+.1*K.so
C=["l10","so","moi","mix","res","lin","moy2","moy3"]
def bilan(r,n):
    o=[f"RES {n} n={len(r)}"];jr=r.d.dt.strftime("%Y-%m-%d")
    for c in C:
        e=r[c]-r.sc;rk=r.groupby(jr)[c].rank(ascending=False);o.append(f"{c} {e.abs().mean():.3f} {np.sqrt((e**2).mean()):.3f} {np.corrcoef(r[c],r.sc)[0,1]:.4f} t10 {r[rk<=10].sc.mean():.2f} biais {-e.mean():+.2f}")
    print(" | ".join(o))
bilan(E_,"tout");bilan(E_[E_.jo==1],"joué")
for m,r in E_.groupby("mois"):bilan(r,m)
j=E_.index[E_.jo==1];print("RES minutes habituelles",round((X.m10[j]-K.m[j]).abs().mean(),3),"moi",round((X.mp0n[j]-K.m[j]).abs().mean(),3),"avec Sorare",round((X.mpn[j]-K.m[j]).abs().mean(),3),round((X.mp[j]-K.m[j]).abs().mean(),3))
h=E_[(X.mpn[E_.index]-X.m10[E_.index]>5)];bilan(h,"minutes +5");bilan(E_[(X.mpn[E_.index]-X.m10[E_.index]<-4)],"minutes -4")

hist=collections.defaultdict(list);L10=pd.Series(0.,index=X.index)
for i,(p,jo,sc) in enumerate(zip(K.p,K.jo,K.sc)):
    h=hist[p];L10.iloc[i]=np.mean(h[-10:]) if h else 0
    if jo:h.append(sc)
et=np.clip(np.floor(np.round(L10)/5),2,10).astype(int)
def sac(v,w,cap=32):
    "meilleure équipe de 5 avec au plus 16 étoiles"
    b=[{0:(0.,())}]+[{} for _ in range(5)]
    for i in np.argsort(-v)[:45]:
        if v[i]<=0:break
        for k in range(4,-1,-1):
            for c,(s,l) in list(b[k].items()):
                c2=c+w[i]
                if c2<=cap and s+v[i]>b[k+1].get(c2,(-1,))[0]:b[k+1][c2]=(s+v[i],l+(i,))
    return max(b[5].values(),default=(0,()))[1]
rng=np.random.default_rng(0);G=collections.defaultdict(list);CC=["l10","so","moi","mix","moy2","moy3"]
for d,r in E_.groupby(E_.d.dt.strftime("%Y-%m-%d")):
    if len(r)<60:continue
    V=r.sc.values;Wt=et[r.index].values
    for _ in range(14):
        i=rng.choice(len(r),45,replace=False)
        for c in CC:G[c].append(V[i[list(sac(r[c].values[i],Wt[i]))]].sum())
a=np.array(G["so"])
print("RES compo 16 étoiles",{c:(round(np.mean(v),1),"+-",round(np.std(np.array(v)-a)/len(a)**.5,2),"gagne",round(np.mean(np.array(v)>a),3),"perd",round(np.mean(np.array(v)<a),3)) for c,v in G.items()},len(a))
# L10 affiché par Sorare : à quelle date est-il arrêté ?
import sorare_collecte as S
a=S.Api(os.environ["SORARE_API_KEY"].strip());act=[p for p in K[K.d>K.d.max()-pd.Timedelta(days=12)].p.unique()][:120]
A={}
for i in range(0,120,20):
    for p in a("query($s:[String!]){players(slugs:$s){slug l10:averageScore(type:LAST_TEN_PLAYED_SO5_AVERAGE_SCORE)}}",s=act[i:i+20])["players"]:A[p["slug"]]=p["l10"]
KJ=K[K.jo==1]
for c in pd.date_range("2026-12-14",periods=20,freq="12h",tz="UTC"):
    m={p:x.sc.values[-10:].mean() for p,x in KJ[(KJ.d<c)&KJ.p.isin(A)].groupby("p")};print("RES L10 arrêté au",c,round(np.mean([abs(round(m[p])-(v or 0))<.6 for p,v in A.items() if p in m]),3))
