import json,sys,time,collections;sys.path.insert(0,".")
import numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as H
from modele import nba
B=json.load(open("cache/nba.json"));t=time.time()
M,X,K=nba.rejoue(B);X=pd.DataFrame(X);K=pd.DataFrame(K);print("RES lignes",len(X),round(time.time()-t),"s")
K["mois"]=K.d.dt.strftime("%Y-%m")
print("RES couverture projection Sorare",K[K.jo==1].assign(a=lambda k:k.so>0).groupby("mois").a.mean().round(2).to_dict())
z=K[K.jo==0];print("RES non joués",len(z),"dont annoncés absents",round(z.deh.mean(),3),"| projetés à 0 mais ont joué",int(((K.jo==1)&(K.so==0)).sum()),"sur",int((K.jo==1).sum()))
from modele.nba import ST,W
ex=B["feuilles"][sorted(B["liste"],key=lambda g:B["liste"][g][0])[-60] ] if 0 else None
s=[];
for g,L in list(B["feuilles"].items())[:400]:
    for x in L:
        if x[6]:
            st=[x[9+i] or 0 for i in range(7)];s.append((x[3]-sum(st[i]*W[k] for i,k in enumerate(ST)),sum(q>=10 for q in st[:5])))
print("RES écart au barème",collections.Counter((round(a,1),b) for a,b in s).most_common(8))
# DNP possibles : on garde les joueurs non annoncés absents et vus récemment
u=(K.deh==0)&(X.nh>=3);print("RES joueurs non annoncés absents qui ne jouent pas",round(1-K[u].jo.mean(),3))
P=dict(max_iter=260,learning_rate=.04,max_leaf_nodes=20,min_samples_leaf=80,l2_regularization=5,random_state=0)
SO=["so"]+["so_"+k for k in ST];XS=X.join(K[SO]);XS["so_def"]=(K.so>0)*1
mois=sorted(m for m in K.mois.unique() if m>="2025-10");R=[]
F=list(X.columns)
pm=pd.Series(np.nan,index=X.index)
# minutes hors échantillon, mois par mois, pour servir d'entrée au second étage
for m in sorted(K.mois.unique())[1:]:
    a=u&(K.mois<m);b=K.mois==m
    if a.sum()<3000:continue
    pm[b]=H(**P).fit(X[a],K.m[a]).predict(X[b])
def norme(p):
    k=(K.deh==0);q=p.clip(0,42).where(k,0);s=q.groupby([K.g,K.t]).transform("sum");return q*(240/s.clip(150,330))**.5
X["mp"]=norme(pm);XS["mp"]=X["mp"];X["bp"]=X.mp*X.fpm;XS["bp"]=X["bp"]
for m in mois:
    a=u&(K.mois<m)&X.mp.notna();b=u&(K.mois==m)
    if a.sum()<4000 or b.sum()<300:continue
    r=K[b].copy();r["mp"]=X.mp[b];r["m10"]=X.m10[b];r["l10"]=X.s10[b]
    r["moi"]=H(**P).fit(X[a],K.sc[a]).predict(X[b])
    c=a&(K.so>0);r["mix"]=H(**P).fit(XS[c],K.sc[c]).predict(XS[b]);R.append(r)
R=pd.concat(R);R["moy"]=.5*R.mix+.25*R.moi+.25*R.so
def bilan(r,n):
    o=[f"RES {n} n={len(r)}"]
    for c in("l10","so","moi","mix","moy"):
        e=r[c]-r.sc;jr=r.d.dt.strftime("%Y-%m-%d");top=r[r.groupby(jr)[c].rank(ascending=False)<=10]
        o.append(f"{c}: EAM {e.abs().mean():.3f} EQM {np.sqrt((e**2).mean()):.3f} cor {np.corrcoef(r[c],r.sc)[0,1]:.4f} top10 {top.sc.mean():.2f}")
    print(" | ".join(o))
bilan(R,"tout");bilan(R[R.jo==1],"joué");bilan(R[(R.so>0)],"projeté par Sorare")
for m,r in R.groupby("mois"):bilan(r,m)
j=R[R.jo==1];print("RES minutes : habituelles 10 matchs",round((j.m10-j.m).abs().mean(),3),"prévues",round((j.mp-j.m).abs().mean(),3))
# cas demandé : titulaire absent, minutes prévues en forte hausse
c=j[(j.mp-j.m10>5)];bilan(c,"minutes en hausse de 5+");bilan(j[X.nm[j.index]>60],"grosses absences")
q=X.columns
