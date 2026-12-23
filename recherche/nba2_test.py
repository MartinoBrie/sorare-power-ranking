"""Nouveau moteur NBA contre le modèle en place et contre Sorare, mêmes matchs, même information d'avant-match."""
import os,sys,json,time,warnings;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd,lightgbm as lgb,collections
from modele import nba,nba2
from modele.nba import ST
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor
t0=time.time();T=lambda n:print("RES ..",n,round(time.time()-t0),"s",flush=True)
B=json.load(open("cache/nba.json"));AN=range(2021,2028);nba2.telecharge("cache/pub",AN);R,noms=nba2.publics("cache/pub",AN);T("lu %d"%len(R))
TARD=os.environ.get("TARD")
if TARD: # absences de dernière minute connues : comme sur le site juste avant un match
    TE,PJ,MM=nba2.apparie(B,R,noms);nt=0;TM=set()
    for g,r in MM.items():
        pr={}
        for x in B["feuilles"][g]:pr[x[1]]=pr.get(x[1],0)+((x[4] or 0)>0)
        for x in B["feuilles"][g]:
            if (x[4] or 0)>0 and pr[x[1]]>=7 and x[1] in TE:
                l=r["L"].get(TE[x[1]])
                if l is not None and PJ.get(x[0]) and PJ[x[0]] not in {z[0] for z in l}:
                    nt+=1
                    if x[4]>=20:TM.add((g,x[1]))
                    x[4]=0.
    print("RES forfaits de dernière minute",nt,"équipes touchées",len(TM))
TE,PJ=nba2.fusion(B,R,noms);S=collections.Counter(x[0] for L in B["feuilles"].values() for x in L)
so=[r for r in R if "so" in r];print("RES équipes",len(TE),"joueurs recollés",len(PJ),"sur",len(S),"matchs",len(so),"dont ajoutés",sum(r["src"]=="so" for r in R),"non recollés avec +30 feuilles",[s for s,n in S.most_common() if s not in PJ and n>30][:12])
M,X,K=nba2.rejoue(R);T("rejoué %d"%len(X))
# ---- étage A : statistiques publiques seules, toujours apprises sur le passé
jr=lambda s:(pd.Timestamp(s)-pd.Timestamp("2000-01-01")).days
CO=[jr(x) for x in("2023-10-01","2024-10-01","2025-02-01","2025-10-01","2025-12-15","2026-03-01","2026-10-01","2026-12-01","2028-01-01")]
F=list(X.columns);N=X.n>=3;P=dict(objective="l2",learning_rate=.03,num_leaves=20,min_child_samples=200,feature_fraction=.3,bagging_fraction=.8,bagging_freq=1,lambda_l2=10,verbose=-1,num_threads=4)
def av(cols,y,deb=0,m=N,n=400,mod="gb"):
    o=pd.Series(np.nan,X.index)
    for a,b in list(zip(CO,CO[1:]))[deb:]:
        tr=m&(K.d<a);te=N&(K.d>=a)&(K.d<b)
        if not te.any():continue
        if mod=="gb":o[te]=lgb.train(P,lgb.Dataset(X.loc[tr,cols],y[tr]),n).predict(X.loc[te,cols]);continue
        s=StandardScaler().fit(X.loc[tr,cols]);A=np.clip(s.transform(X.loc[tr,cols]),-4,4);C=np.clip(s.transform(X.loc[te,cols]),-4,4);yy=(y[tr]-18)/12
        if mod=="lin":q=Ridge(300).fit(A,yy).predict(C)
        else:q=sum(MLPRegressor(hidden_layer_sizes=(96,48),alpha=1.,learning_rate_init=7e-4,batch_size=512,max_iter=9,random_state=r).fit(A,yy).predict(C) for r in range(3))/3
        o[te]=q*12+18
    return o
g=[K.g,K.t];X["mp"]=av(F,K.m);s=X.mp.groupby(g).transform("sum");X["mpn"]=X.mp*240/s.clip(200,280)
for k in("fp0","fp1","fp2","fpx"):X["b"+k]=X.mp*X[k]
X["mrg"]=X.mp.groupby(g).rank(ascending=False);T("minutes")
F2=list(X.columns);V=N&X.mp.notna()
pub=(av(F,K.sc,1)+av(F2,K.sc,1,V)+av(F2,K.sc,1,V,mod="lin")+av(F2,K.sc,1,V,mod="nn"))/4;X["pub"]=pub;T("étage A")
# ---- modèle en place, lignes par lignes
Mo,Xo,Ko=nba.rejoue(B);Xo=pd.DataFrame(Xo);Ko=pd.DataFrame(Ko);Xo,u=nba.traits(Xo,Ko);mo=Ko.d.dt.strftime("%Y-%m");ms=sorted(mo.unique())
def suite(cols,y,mask,base=None,lin=False):
    o=pd.Series(np.nan,Xo.index)
    for m in ms[2:]:
        a=mask&(mo<m);b=u&(mo==m)
        if a.sum()<2500 or not b.any():continue
        if lin:
            c=a&Xo[cols].notna().all(axis=1);s=StandardScaler().fit(Xo.loc[c,cols]);o[b]=Ridge(30).fit(s.transform(Xo.loc[c,cols]),y[c]).predict(s.transform(Xo.loc[b,cols].fillna(0)));continue
        yy=y if base is None else y-base;o[b]=nba._p(nba._gb(Xo.loc[a,cols],yy[a]),Xo.loc[b,cols])+(0 if base is None else base[b])
    return o
ns=nba.NS(Xo);tt=ns+[c for c in Xo if c.startswith("so")];Xo=nba.minutes(Xo,Ko,suite(ns,Ko.m,u),suite(tt,Ko.m,u));T("ancien, minutes")
w=u&Xo.mp.notna();s1=tt+["mp","mpn","bp","bpl"];y=Ko.sc;bs=.5*Xo.so+.5*Xo.bp
moi=suite(ns+["mp0","mp0n","bp0"],y,w);Ko["anc"]=.25*suite(s1,y,w)+.25*suite(s1,y,w,bs)+.2*suite(nba.LIN,y,w,lin=True)+.2*moi+.1*Xo.so;Ko["moi"]=moi;Ko["am"]=Xo.mpn;Ko["l10"]=Xo.s10;T("ancien")
# ---- étage B : on ajoute ce que dit Sorare
Ko["j"]=[PJ.get(p,p) for p in Ko.p];Z=X.copy();Z["g"]=K.g;Z["j"]=K.j;Z=Z.drop_duplicates(["g","j"]).set_index(["g","j"]);Y=Z.reindex(pd.MultiIndex.from_arrays([Ko.g,Ko.j]));Y.index=Ko.index
print("RES lignes ancien",int(u.sum()),"retrouvées",int((u&Y["pub"].notna()).sum()))
AS=["so","som","sod","sot","sor","sorp"]+["so_"+k for k in ST];Q=Y.astype(float).copy()
for c in AS:Q[c]=Xo[c].astype(float)
Q["mo"]=Xo.mpn;Q["dso"]=Q.so-Q["pub"];Q["mso"]=Q.so/Q.fp1.clip(.3);Q["dm"]=Q.mso-Q.mp;Q["sosh"]=Q.so/Q.sot.clip(50);Q["pubsh"]=Q["pub"]/Q["pub"].where(u).groupby([Ko.g,Ko.t]).transform("sum").clip(50)
v=u&Q["pub"].notna();cb=[c for c in Q if c!="mo"];cl=["pub","so","mp","mpn","mso","dm","sor","sorp","sot","sosh","pubsh","s3","s6","s12","s30","cs","cm","fp0","fp1","fp2","fpx","bfpx","bfp0","bfp1","bfp2","part","att","dabs","dabp","dusg","rep","pj","dom","b2b","ml","m1","st1"]+["so_"+k for k in ST]
PB={**P,"num_leaves":10,"min_child_samples":150,"learning_rate":.02,"feature_fraction":.25,"num_threads":4}
def etB(cols,base=None,mod="gb",yy=None,n=250):
    o=pd.Series(np.nan,Q.index);yy=y if yy is None else yy
    for m in ms:
        if m<"2025-04":continue
        a=v&(mo<m);b=v&(mo==m)
        if not b.any():continue
        z=yy if base is None else yy-base
        if mod=="gb":o[b]=sum(lgb.train({**PB,"seed":r},lgb.Dataset(Q.loc[a,cols],z[a]),n).predict(Q.loc[b,cols]) for r in(1,2))/2
        else:
            s=StandardScaler().fit(Q.loc[a,cols].fillna(0));A=np.clip(s.transform(Q.loc[a,cols].fillna(0)),-4,4);C=np.clip(s.transform(Q.loc[b,cols].fillna(0)),-4,4)
            o[b]=Ridge(200).fit(A,z[a]).predict(C) if mod=="lin" else sum(MLPRegressor(hidden_layer_sizes=(48,24),alpha=5.,learning_rate_init=7e-4,batch_size=256,max_iter=10,random_state=r).fit(A,(z[a]-18)/12).predict(C) for r in range(4))/4*12+18
        if base is not None:o[b]+=base[b]
    return o
R_=pd.DataFrame(dict(sc=y,m=Ko.m,jo=Ko.jo,l10=Ko.l10,so=Xo.so,anc=Ko.anc,moi=Ko.moi,pub=Q["pub"]));bb=.5*Q["pub"]+.5*Q.so
R_["moit"]=bb;R_["Blin"]=etB(cl,mod="lin");R_["Bres"]=etB(cb,bb);R_["Bgb"]=etB(cb);R_["Bnn"]=etB(cl,mod="nn");R_["neuf"]=R_[["Blin","Bres","Bnn"]].mean(axis=1);R_["neuf2"]=.9*R_.neuf+.1*R_.anc;T("étage B")
R_["n4"]=R_[["Blin","Bres","Bgb","Bnn"]].mean(axis=1)
E=R_[v&(mo>="2025-10")].dropna(subset=["anc","neuf"]).copy();E["mois"]=mo[E.index];E["jr"]=Ko.d[E.index].dt.strftime("%Y-%m-%d")
E["mel"]=.5*E.anc+.5*E.neuf;E["mel3"]=.4*E.anc+.2*E.Bres+.2*E.Bgb+.2*E.Blin
from scipy.optimize import nnls
cc=["anc","Blin","Bres","Bgb","Bnn","pub","so","moi"];A=R_[v].dropna(subset=cc+["sc"]);am=mo[A.index];E["opt"]=np.nan
for m in sorted(E.mois.unique()):
    a=A[am<m]
    if len(a)<3000:E.loc[E.mois==m,"opt"]=E.mel[E.mois==m];continue
    w_=nnls(a[cc].values,a.sc.values)[0];E.loc[E.mois==m,"opt"]=E.loc[E.mois==m,cc].values@w_
print("RES poids",dict(zip(cc,w_.round(2))))
C=["l10","so","anc","moi","pub","moit","Blin","Bres","Bgb","Bnn","neuf","n4","mel","mel3","opt"]
def bilan(r,n,C=C):
    print("RES",n,len(r))
    for c in C:
        e=r[c]-r.sc;rk=r.groupby("jr")[c].rank(ascending=False);print(f"RES   {c:6s} {e.abs().mean():.3f} {np.sqrt((e**2).mean()):.3f} r{np.corrcoef(r[c],r.sc)[0,1]:.4f} top10 {r[rk<=10].sc.mean():.2f} biais {e.mean():+.2f}")
bilan(E,"tout");bilan(E[E.jo==1],"joué");bilan(E[E.so>=25],"Sorare 25+")
if TARD:q=E[[(g,t) in TM for g,t in zip(Ko.g[E.index],Ko.t[E.index])]];bilan(q,"équipes avec un forfait de dernière minute",["so","anc","pub","neuf","mel"])
z=pd.DataFrame(dict(a=E.anc-E.sc,b=E.neuf-E.sc,j=E.jr)).assign(d=lambda z:z.a**2-z.b**2).groupby("j").d.mean();print("RES écart quadratique ancien-neuf par soir",round(z.mean(),3),"+-",round(z.std()/len(z)**.5,3))
D_=[(m,)+tuple(round((r[c]-r.sc).abs().mean(),3) for c in("so","anc","neuf"))+tuple(round((((r[c]-r.sc)**2).mean())**.5,3) for c in("so","anc","neuf")) for m,r in E.groupby("mois")]
for d in D_:print("RES mois",*d)
q=E[(E.anc-E.neuf).abs()>4];bilan(q,"gros désaccords ancien/neuf",["so","anc","neuf"]);q=E[(E.so-E.neuf).abs()>5];bilan(q,"gros désaccords Sorare/neuf",["so","anc","neuf"])
j=E.index[E.jo==1];print("RES minutes ancien",round((Ko.am[j]-Ko.m[j]).abs().mean(),3),"public",round((Q.mp[j]-Ko.m[j]).abs().mean(),3))
Q["mB"]=etB(cb,yy=Ko.m);Q["mL"]=etB(cl+["mo"],mod="lin",yy=Ko.m) if Q.mo.notna().all() else etB(cl,mod="lin",yy=Ko.m);print("RES minutes neuf",round((Q.mB[j]-Ko.m[j]).abs().mean(),3),round((Q.mL[j]-Ko.m[j]).abs().mean(),3),round(((Q.mL+Q.mB)[j]/2-Ko.m[j]).abs().mean(),3))
# ---- compositions sous 16 étoiles
h=collections.defaultdict(list);L10=pd.Series(0.,Ko.index)
for i,(p,jo,sc) in enumerate(zip(Ko.p,Ko.jo,Ko.sc)):
    z=h[p];L10.iloc[i]=np.mean(z[-10:]) if z else 0
    if jo:z.append(sc)
et=np.clip(np.floor(np.round(L10)/5),2,10).astype(int)
def sac(v,w,cap=32):
    b=[{0:(0.,())}]+[{} for _ in range(5)]
    for i in np.argsort(-v)[:45]:
        if v[i]<=0:break
        for k in range(4,-1,-1):
            for c,(s,l) in list(b[k].items()):
                c2=c+w[i]
                if c2<=cap and s+v[i]>b[k+1].get(c2,(-1,))[0]:b[k+1][c2]=(s+v[i],l+(i,))
    return max(b[5].values(),default=(0,()))[1]
rng=np.random.default_rng(0);G=collections.defaultdict(list);CC=["l10","so","anc","pub","neuf","mel","mel3","opt"]
for d,r in E.groupby("jr"):
    if len(r)<60:continue
    V_=r.sc.values;Wt=et[r.index].values
    for _ in range(25):
        i=rng.choice(len(r),45,replace=False);[G[c].append(V_[i[list(sac(r[c].values[i],Wt[i]))]].sum()) for c in CC]
a=np.array(G["anc"])
for c in CC:print("RES compo 16 étoiles",c,round(np.mean(G[c]),2),"écart avec l'ancien",round(np.mean(np.array(G[c])-a),2),"+-",round(np.std(np.array(G[c])-a)/len(a)**.5,2))
T("fin")
