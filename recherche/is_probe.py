import json,sys,pickle;sys.path.insert(0,".")
import numpy as np,pandas as pd,collections
from modele import nba2,style_nba
B=json.load(open("cache/nba.json"));AN=range(2021,2028);nba2.telecharge("cache/pub",AN);H,noms=nba2.publics("cache/pub",AN);T,P,_=nba2.fusion(B,H,noms);inv={v:k for k,v in T.items()}
RA=style_nba.raquettes("cache/pub",[2025,2026,2027]);Y=style_nba.Style([r for r in H if r["sa"]>=2025],RA,set(T.values()))
for k,n in((0,"raquette"),(1,"trois")):
    L=sorted(Y.rg[k],key=Y.rg[k].get);print("RES",n,len(L),"ouvert",[inv[t] for t in L[:6]],"fermé",[inv[t] for t in L[-6:]])
c=collections.defaultdict(list);d=max(r["d"] for r in H)
for j,m in Y.M.items():
    if m[0]/m[1]>=24 and d-m[2]<8:c[Y.profil(j,m[3])].append(noms.get(j))
for y in c:print("RES profil",y,len(c[y]),c[y][:22])
# l'indication aurait-elle été juste ? saison 2025-26 et début 2026-27, rangs connus avant chaque match (toutes les deux semaines)
b=pd.read_pickle("banqueN/styl_base.pkl");b=b[(b.m>0)&(b.v>=15)];R=[]
ds=sorted(b.d.unique())
for a in range(int(ds[0]),int(ds[-1])+1,14):
    q=b[(b.d>=a)&(b.d<a+14)]
    if q.empty:continue
    S=style_nba.Style([r for r in H if 2024<=r["sa"] and r["d"]<a],RA,set(T.values()))
    for x in q.itertuples():
        for t in S.dit(x.j,1,x.o,[]):R.append((t[0],x.sc,x.v,x.sor,x.sc-x.v))
R=pd.DataFrame(R,columns="c sc v so e".split())
for k,g in R.groupby("c"):print("RES",k,len(g),"réel %.1f prévu %.1f Sorare %.1f | écart au site %+.2f ±%.2f"%(g.sc.mean(),g.v.mean(),g.so.mean(),g.e.mean(),2*g.e.std()/len(g)**.5))
