import pickle
src=open("recherche/pistes2.py").read();src=src[:src.index("R={}\nfor n,v in")];exec(src)
R=pickle.load(open("banque/R2.pkl","rb"));K=R["trois"];brut=P.pred-.15*(P.pred-59.8*0-52).clip(lower=0)/1.15   # prévision du site avant l'étirement des meilleurs
def fin(w=.6,cap=None,c=.15,s=52,stats=True):
    d=(w*(K-P.pred)).where(CH)
    if stats:d=d*(P.q25_m/(P.q25_m+3)).fillna(0)   # peu de statistiques : on reste sur l'ancien modèle
    if cap:d=cap*np.tanh(d/cap)
    x=brut+d+0;return x+c*(x-s).clip(lower=0)
u0=(P.mois>="2026-02")&OK&CH;A=u0&(P.mois<F0);Z=u0&(P.mois>=F0)
print("RES écarts bruts : part au-delà de 2 / 3 / 4 points",[(round(float(((.6*(K-P.pred))[u0].abs()>s).mean()),4)) for s in(2,3,4)])
e=(.6*(K-P.pred))
for lo,hi in((0,.5),(.5,1),(1,2),(2,3),(3,4),(4,99)):
    t=P[u0&(e.abs()>=lo)&(e.abs()<hi)];x=e[t.index];print(f"RES écart {lo}-{hi}: n={len(t)} gain {(t.r**2-(t.r-x)**2).mean():+.2f} pente {np.sum(x*t.r)/np.sum(x*x):+.2f} | hausse pente {np.sum((x*t.r)[x>0])/max(1,np.sum((x*x)[x>0])):+.2f} baisse {np.sum((x*t.r)[x<0])/max(1,np.sum((x*x)[x<0])):+.2f}")
for w in(.5,.6,.8):
    for cap in(None,4,3,2):ligne(f"part {w} plafond {cap}",fin(w,cap))
for c in(.15,.25,.35,.45):
    for s in(52,56,60):
        x=fin(.6,3,c,s);g=[((P.r**2)-(P.score-x)**2)[u].mean() for u in(A,Z)];h=lambda u,k,a:(k[u&(k>=a)].mean(),P.score[u&(k>=a)].mean(),int((u&(k>=a)).sum()));print(f"RES étirement {c} dès {s}: gain {g[0]:+.2f} / {g[1]:+.2f}","| plus de 60 prévu %.1f réel %.1f (%d)"%h(A,x,60),"contrôle %.1f %.1f (%d)"%h(Z,x,60),"| plus de 65 prévu %.1f réel %.1f (%d)"%h(A,x,65),"contrôle %.1f %.1f (%d)"%h(Z,x,65))
h=lambda u,k,a:(round(k[u&(k>=a)].mean(),1),round(P.score[u&(k>=a)].mean(),1),int((u&(k>=a)).sum()));print("RES site actuel, plus de 60 / 65 :",h(A,P.pred,60),h(Z,P.pred,60),h(A,P.pred,65),h(Z,P.pred,65))
# recherche des cas perdants : gain moyen par groupe, sur toute l'année
FI=fin(.6,3);P["g"]=P.r**2-(P.score-FI)**2;t=P[u0].copy();t["dl"]=FI[t.index]-t.pred
GR={"poste":t.pos.str[:4],"ligue":t.comp.str[:10],"poste+ligue":t.pos.str[:4]+" "+t.comp.str[:6],"lieu":t.dom.map({1:"dom",0:"ext"}),"mois":t.mois,"niveau prévu":pd.cut(t.pred,[0,42,46,50,55,60,99]).astype(str),"historique":pd.cut(t.f_n,[-1,3,8,15,30,999]).astype(str),"cotes":pd.cut(t.lf-t.la,[-9,-1,-.3,.3,1,9]).astype(str),"valeur":pd.qcut(t.b_market_value_eur.astype(float).fillna(0).rank(method="first"),5,labels=["v1","v2","v3","v4","v5"]).astype(str),"sens":pd.cut(t.dl,[-9,-1.5,-.5,.5,1.5,9]).astype(str)}
nb=0
for n,k in GR.items():
    o=[]
    for v,g in t.groupby(k.values):
        if len(g)<150:continue
        w=g.groupby("sem").g.agg(["sum","size"]);b=[(lambda y:y["sum"].sum()/y["size"].sum())(w.iloc[rg.integers(0,len(w),len(w))]) for _ in range(200)];lo,hi=np.quantile(b,(.05,.95));o.append(f"{v} {g.g.mean():+.1f}[{lo:+.1f};{hi:+.1f}]"+("!!" if hi<0 else "?" if g.g.mean()<0 else ""))
    print("RES GROUPE",n,"|"," ".join(o))
j=t.groupby("slug").g.agg(["sum","size","mean"]);j=j[j["size"]>=10];z=t.groupby("slug").g.apply(lambda x:x.mean()/(x.std()/np.sqrt(len(x))+1e-9));z=z[j.index];print("RES joueurs avec 10 matchs ou plus :",len(j),"mieux prévus %.0f %%"%(100*(j["mean"]>0).mean()),"nettement pires (z<-2)",int((z<-2).sum()),"nettement meilleurs",int((z>2).sum()),"hasard attendu",round(.025*len(j)))
