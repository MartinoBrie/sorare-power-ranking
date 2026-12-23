"""Les chances annoncées sont-elles vraies ? Toute l'année 2026, foot : chaque mois prévu par le passé seul."""
import sys,warnings,time,pickle;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
from modele import risque as RQ
T0=time.time();d=pickle.load(open("cache/etat.pkl","rb"))[0]
def garde(V):V=V[V.prim&V.comp.isin(GRANDS)&(V.gameStarted==1)&(V.date>"2025-08-01")&V.lf.notna()].sort_values("date").copy();V["mois"]=V.date.dt.strftime("%Y-%m");return V.set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"]).pipe(lambda t:t[~t.index.duplicated()])
dc=d[d.club&(d.comp!="friendlies")];V=garde(variables(d,ajuste=True));W=garde(voisins(etats(dc,effets(contexte(dc),pd.Timestamp("2026-01-01",tz="UTC")),**REG),**REG))
f1=lambda a,b:mecanique(a,b,**CFG);f2=lambda a,b:predit(a,b,**REG);O=[]
for m in sorted(V.mois.unique()):
    if m<"2026-02":continue
    P=melange(f1(V[V.mois<m],V[V.mois==m]),f2(W[W.mois<m],W[W.mois==m]));P=P[P.pred.notna()]
    if len(P)<60:continue
    A=V[V.mois<m].reset_index(drop=True);AW=W[W.mois<m].reset_index(drop=True);r=RQ.foot(A,AW,f1,f2,melange)
    # recalage appris sur les prévisions déjà faites les mois d'avant
    k=0.;b=(0.,1.)
    if O:
        H=pd.concat(O);x=np.clip(H.pred-52,0,None);k=float((x*(H.score-H.pred)).sum()/((x**2).sum()+3000));l=np.polyfit(H.pred,H.score,1);w=len(H)/(len(H)+4000);b=(w*l[1],1+w*(l[0]-1))
    print("RES recalage",m,"coude",round(k,3),"droite",np.round(b,3).tolist())
    for nom,v in(("brut",P.pred),("coude",P.pred+k*np.clip(P.pred-52,0,None)),("droite",b[0]+b[1]*P.pred)):
        q=r(v.values,P.pdec.values,P.slug.values,P.pos.values);P["p_"+nom]=v
        for i in range(9):P["q%d_%s"%(i,nom)]=q[:,i]
    O.append(P)
E=pd.concat(O).reset_index(drop=True);E["jr"]=E.date.dt.strftime("%G-%V");E.to_pickle("/tmp/E.pkl");print("RES prévisions",len(E),E.mois.value_counts().sort_index().to_dict(),round(time.time()-T0),"s")
BASE=E
for nom in("brut","coude","droite"):
    E=BASE[BASE.mois>="2026-05"].copy().reset_index(drop=True);E["pred"]=E["p_"+nom]
    for i in range(9):E["q%d"%i]=E["q%d_%s"%(i,nom)]
    print("RES =====",nom,"erreur",round((E.pred-E.score).abs().mean(),3),round((((E.pred-E.score)**2).mean())**.5,3))
    def gr(t,c):
        w=t.assign(e=t.score-t.pred).groupby("jr").e.agg(["sum","size"]);m=w["sum"].sum()/w["size"].sum();return m,(((w["sum"]-m*w["size"])**2).sum())**.5/w["size"].sum()
    for a,b in((0,40),(40,45),(45,50),(50,55),(55,60),(60,65),(65,100)):
        t=E[(E.pred>=a)&(E.pred<b)]
        if len(t)>30:m,s=gr(t,0);print("RES projeté",a,b,len(t),"annoncé",round(t.pred.mean(),1),"écart réel %+.2f +-%.2f"%(m,s),"| sous q5,q20,q50,q80,q95",[round(float((t.score<t["q%d"%i]).mean()),3) for i in(0,2,4,6,8)])
    for q in PO:
        t=E[E.pos==q];b=np.polyfit(t.pred,t.score,1);print("RES pente",q,len(t),b.round(3).tolist())
    b=np.polyfit(E.pred,E.score,1);print("RES pente tout",b.round(3).tolist());h=E.mois<"2026-08";print("RES pente 1re/2e partie",np.polyfit(E.pred[h],E.score[h],1).round(3).tolist(),np.polyfit(E.pred[~h],E.score[~h],1).round(3).tolist())
    # équipes : grandes galeries comme en vrai, meilleures équipes en moyenne et pour chaque palier
    kp=np.array([PO.index(q) for q in E.pos]);pr=E.pred.values;sc=E.score.values;qs=E[["q%d"%i for i in range(9)]].values;sd=(qs[:,6]-qs[:,2])/1.683;eg=pd.factorize(E["eq"].astype(str)+E.gid.astype(str))[0];CC=np.array([[0,.35,.12,0],[.35,.24,.12,.02],[.12,.12,.1,.07],[0,.02,.07,.07]]);rng=np.random.default_rng(5);B=[]
    def bloc(L,c,bo):
        m=np.array([bo[i]+.5*(i==c) for i in L]);s=m*sd[L];v=(s**2).sum();e=sum(2*CC[kp[L[a]],kp[L[b]]]*s[a]*s[b] for a in range(5) for b in range(a) if eg[L[a]]==eg[L[b]]);return (m*pr[L]).sum(),v+e,v
    def survie(L,c,bo):
        z=np.ones(1)
        for i in L:z=np.convolve(z,RQ.pmf(qs[i],bo[i]+.5*(i==c),200))
        g=np.arange(len(z));mu=(g*z).sum();va=((g-mu)**2*z).sum();_,v,v0=bloc(L,c,bo);f=max(.5,1+(v-v0)/va)**.5;cu=z.cumsum();return lambda T:1-np.interp(mu+(T-.5-mu)/f-.5,g,cu)
    for jr,t in E.groupby("jr"):
        if len(t)<120:continue
        I=t.index.values
        for _ in range(60):
            ix=rng.choice(I,min(len(I),int(rng.integers(40,200))),replace=False);bo=dict(zip(ix,rng.choice([1.,1.05,1.1,1.15,1.2,1.3],len(ix),p=[.3,.3,.2,.1,.07,.03])));o=[sorted(ix[kp[ix]==k],key=lambda i:-pr[i]*bo[i]) for k in range(4)]
            if min(map(len,o))<3:continue
            for rang in(0,1):   # première et deuxième équipe
                L=[o[k][rang] for k in range(4)];L.append(max((o[k][rang+1] for k in(1,2,3)),key=lambda i:pr[i]*bo[i]));c=max(L,key=lambda i:pr[i]);S=survie(L,c,bo);tot=sum(sc[i]*(bo[i]+.5*(i==c)) for i in L);m,v,_=bloc(L,c,bo)
                for T in(320,360,400,440,480):B.append((jr,T,S(T),tot>=T,tot-m,(tot-m)/v**.5))
    B=pd.DataFrame(B,columns=["jr","T","p","y","e","z"]);B.to_pickle("/tmp/B.pkl");print("RES équipes",len(B)//5,"semaines",B.jr.nunique())
    def bil(t):
        w=t.assign(e=t.y-t.p).groupby("jr").e.agg(["sum","size"]);m=w["sum"].sum()/w["size"].sum();return "annoncé %.1f %% réel %.1f %% écart %+.1f +-%.1f n=%d"%(100*t.p.mean(),100*t.y.mean(),100*m,100*(((w["sum"]-m*w["size"])**2).sum())**.5/w["size"].sum(),len(t))
    for T,t in B.groupby("T"):print("RES palier",T,bil(t))
    for k,t in B.groupby(pd.cut(B.p,[0,.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,1])):print("RES tranche",k,bil(t))
    t=B[B["T"]==320];w=t.groupby("jr").e.mean();print("RES total réel moins annoncé",round(w.mean(),2),"+-",round(w.std()/len(w)**.5,2),"écart-type réduit",round(t.z.std(),3),"+-",round(t.groupby("jr").z.std().std()/len(w)**.5,3))
    x=np.clip(E.pred-52,0,None);print("RES coude restant",round(float((x*(E.score-E.pred)).sum()/(x**2).sum()),3))

