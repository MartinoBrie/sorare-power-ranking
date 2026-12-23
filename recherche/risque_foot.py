import sys,warnings,time,pickle,os;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
from modele import risque as RQ
T0=time.time();d=pickle.load(open("cache/etat.pkl","rb"))[0];MO0="2026-01";print("RES lignes",len(d),d.date.min(),d.date.max())
def garde(V):V=V[V.prim&V.comp.isin(GRANDS)&(V.gameStarted==1)&(V.date>"2025-08-01")&V.lf.notna()].sort_values("date").copy();V["mois"]=V.date.dt.strftime("%Y-%m");return V.set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"])
def marche(V,f):return pd.concat([f(V[V.mois<x],V[V.mois==x]) for x in sorted(V.mois.unique()) if x>=MO0])
REF=marche(garde(variables(d,ajuste=True)),lambda a,b:mecanique(a,b,**CFG));dc=d[d.club&(d.comp!="friendlies")];eff=effets(contexte(dc),pd.Timestamp("2026-01-01",tz="UTC"))
K=marche(garde(voisins(etats(dc,eff,**REG),**REG)),lambda a,b:predit(a,b,**REG));F=melange(REF,K);F=F[~F.index.duplicated()];K=K[~K.index.duplicated()]
for c in("att","aut","negp","ea","lp","tend","base","r_sot","r_shot","r_pen","f_aa20_e","f_n","mv","f_min_s","f_part","su"):F["k_"+c]=K[c].reindex(F.index) if c in K else np.nan
F=F.sort_values("date",kind="stable");F["r"]=F.score-F.pred;print("RES prévisions",len(F),round(np.corrcoef(F.pred,F.score)[0,1],3),round(time.time()-T0),"s")
for l in F.groupby("pos").apply(lambda t:pd.Series(dict(n=len(t),p=t.pred.mean(),s=t.score.mean(),sd=t.r.std(),q20=t.r.quantile(.2),q80=t.r.quantile(.8),q95=t.r.quantile(.95),h80=(t.score>=80).mean(),b40=(t.score<40).mean()))).round(2).to_string().split("\n"):print("RES",l)
v0=np.polyfit(F.pred,F.r**2,2);F["z"]=F.r/np.sqrt(np.polyval(v0,F.pred.clip(35,75)).clip(30));F["vol"],_=RQ.volatilite(F.slug.values,F.z.values)
c=F.groupby("slug").cumcount();n=F.groupby("slug").z.transform("size");h=F[n>=20].assign(h=c%2).groupby(["slug","h"]).z.std().unstack();print("RES constance, matchs pairs/impairs",len(h),round(h.corr().iloc[0,1],3))
F["dj"]=(F.pdec*(F.pos!="Goalkeeper"));
for q in PO:F["p_"+q[:3]]=(F.pos==q)*1.
C=["pred","pdec","lf","la","dom","vol"]+[c for c in F if c.startswith(("k_","p_"))];X=F[C].astype(float)
a=(F.date<"2026-08-01").values;b=~a;y=F.score.values;p=F.pred.values;print("RES appris",a.sum(),"jugé",b.sum())
pin=lambda q,v:np.where(y[b]>=v,q*(y[b]-v),(1-q)*(v-y[b])).mean()
def ecrit(n,V):V=np.asarray(V);print(f"RES {n:24s}"," ".join(f"{pin(q,V[:,i]):.3f}" for i,q in enumerate(RQ.Q)),"total %.4f"%np.mean([pin(q,V[:,i]) for i,q in enumerate(RQ.Q)]),"sous",[round(float((y[b]<V[:,i]).mean()),3) for i in range(9)],flush=True)
ecrit("même écart pour tous",[[u+q for q in np.quantile((y-p)[a],RQ.Q)] for u in p[b]])
tp={q:np.quantile((y-p)[a&(F.pos==q).values],RQ.Q) for q in PO};ecrit("par poste",np.array([tp[q] for q in F.pos[b]])+p[b][:,None])
s15=F.groupby("slug").score.transform(lambda x:x.shift().rolling(15,min_periods=5).std()).fillna(14).values;zz=np.quantile(((y-p)/s15)[a],RQ.Q);ecrit("écart-type 15 derniers",p[b][:,None]+s15[b][:,None]*zz)
B={}
for nom,(n,f,m) in dict(petit=(120,5,300),moyen=(250,6,250),fort=(400,8,150)).items():
    g=RQ.Risque(X[a],p[a],y[a],0,100,n,f,m);B[nom]=g.quantiles(X[b],p[b]);ecrit("appris "+nom,B[nom])
k=["pred","pdec","vol","p_Goa","p_Def","p_Mid","p_For"];g=RQ.Risque(X.loc[a,k],p[a],y[a],0,100,150,6,250);B["simple"]=g.quantiles(X.loc[b,k],p[b]);ecrit("appris simple",B["simple"])
E=F[b].copy();M=min(B.values(),key=lambda V:sum(pin(q,V[:,i]) for i,q in enumerate(RQ.Q)))
for i,q in enumerate(RQ.Q):E["q%d"%i]=M[:,i]
for u,w in((48,52),(53,57),(58,62),(62,68)):
    t=E[E.pred.between(u,w)&(E.pos!="Goalkeeper")]
    if len(t)>200:
        e=t.q6-t.pred;hi=t[e>=e.quantile(.8)];lo=t[e<=e.quantile(.2)]
        for n,s in(("constants",lo),("explosifs",hi)):print("RES projetés",u,w,n,len(s),"proj",round(s.pred.mean(),1),"réel",round(s.score.mean(),1),"| 80 % annoncé",round(s.q2.mean(),1),"| 20 % annoncé",round(s.q6.mean(),1),"dépassé",round((s.score>s.q6).mean(),3),"| >=75 :",round((s.score>=75).mean(),3),"| >=90 :",round((s.score>=90).mean(),3),"| <45 :",round((s.score<45).mean(),3))
# corrélations entre joueurs
for n,cle in(("même équipe",["eq","gid"]),("même match",["gid"])):
    z=E.assign(u=(E.r/E.r.std())).groupby(cle).u.agg(["sum","size",lambda x:(x**2).sum()]);z.columns=["s","n","c"];CORR=0;print("RES corrélation",n,round(((z.s**2-z.c).sum())/((z.n*(z.n-1)).sum()),4))
u=d[d.club&(d.comp.isin(GRANDS))&(d.date>"2025-08-01")&d.prim];w=u[u.gameStarted!=1];print("RES non titulaires",len(w),"entrés",round((w.minsPlayed>0).mean(),3),"score si entré",w.score[w.minsPlayed>0].quantile([.05,.2,.5,.8,.95]).round(1).tolist(),round(w.score[w.minsPlayed>0].mean(),1),"titulaire",len(u)-len(w))
# ---- paliers réellement passés
E["sem"]=E.date.dt.strftime("%G-%V");rng=np.random.default_rng(1);TG=(320,360,400,440,480);RESU={};cal=[]
qs=E[["q%d"%i for i in range(9)]].values;pr=E.pred.values;sc=E.score.values;ps=E.pos.values;sl=E.slug.values;EQ=(E["eq"].astype(str)+E.gid.astype(str)).values;TH={};var=((qs[:,6]-qs[:,2])/1.683)**2;N0=0
def compos(ix,val,mu):
    "meilleure équipe selon val, capitaine = meilleur bonus de val"
    P4=[sorted(ix[ps[ix]==q],key=lambda i:-val(i,1.))[:6] for q in PO];ex=sorted(ix[ps[ix]!="Goalkeeper"],key=lambda i:-val(i,1.))[:10];best=None
    for g_ in P4[0][:3]:
        for d_ in P4[1]:
            for m_ in P4[2]:
                for f_ in P4[3]:
                    s0=val(g_,1.)+val(d_,1.)+val(m_,1.)+val(f_,1.)
                    for x_ in ex:
                        if x_ in(d_,m_,f_):continue
                        L=(g_,d_,m_,f_,x_);s=s0+val(x_,1.)+max(val(i,.5) for i in L)
                        if best is None or s>best[0]:best=(s,L,max(L,key=lambda i:val(i,.5)))
                        break
    return best[1],best[2]
for sem,t in E.reset_index(drop=True).groupby("sem"):
    if len(t)<150:continue
    I=t.index.values
    for _ in range(160):
        ix=np.concatenate([rng.choice(I[ps[I]==q],k_,replace=False) for q,k_ in zip(PO,(4,10,12,10))]);bo=dict(zip(ix,rng.choice([1.05,1.1,1.2,1.3],len(ix))))
        # capitaine : +50 % du score brut
        mk=lambda f:(lambda i,w:f(i,bo[i]) if w==1. else f(i,bo[i]+.5)-f(i,bo[i]));CA={"moyenne":mk(lambda i,m:pr[i]*m),"q20":mk(lambda i,m:qs[i,6]*m),"q80":mk(lambda i,m:qs[i,2]*m)}
        LA=[-.04,-.02,-.01,0,.01,.02,.04];eq={}
        for l in LA:eq[l]=compos(ix,mk(lambda i,m,l=l:pr[i]*m+l*var[i]*m*m),None)
        eq["moyenne"]=eq[0];eq["q20"]=compos(ix,CA["q20"],None);eq["q80"]=compos(ix,CA["q80"],None);re={};D={}
        for n,(L,c) in eq.items():
            if (L,c) not in D:
                z=np.ones(1)
                for i in L:z=np.convolve(z,RQ.pmf(qs[i],bo[i]+.5*(i==c),200))
                g=np.arange(len(z));mu=(g*z).sum();va=((g-mu)**2*z).sum();sx=[(var[i]**.5*(bo[i]+.5*(i==c)),EQ[i]) for i in L];ex=sum(2*.107*sx[a][0]*sx[b_][0] for a in range(5) for b_ in range(a) if sx[a][1]==sx[b_][1])
                if ex:cu=np.interp(mu+(g+.5-mu)/(1+ex/va)**.5-.5,g,z.cumsum());z=np.diff(np.concatenate([[0],cu]))
                D[(L,c)]=(z[::-1].cumsum()[::-1],sum(sc[i]*(bo[i]+.5*(i==c)) for i in L))
        for T in TG:
            f=lambda n:D[eq[n]][0][T];o=max(LA,key=f);cal.append((f("moyenne"),D[eq["moyenne"]][1]>=T))
            for n,q in(("moyenne","moyenne"),("score à 20 %","q20"),("score à 80 %","q80"),("vise le palier",o)):RESU.setdefault((T,n),[]).append(D[eq[q]][1]>=T);TH.setdefault((T,n),[]).append(D[eq[q]][0][T])
        N0+=1
print("RES tirages",N0)
for T in TG:
    m=np.array(RESU[(T,"moyenne")],float);print("RES palier",T," | ".join(f"{n} {100*np.mean(RESU[(T,n)]):.1f}% ({100*np.mean(np.array(RESU[(T,n)],float)-m):+.1f} +-{100*np.std(np.array(RESU[(T,n)],float)-m)/len(m)**.5:.1f})" for n in("moyenne","score à 20 %","score à 80 %","vise le palier")))
    print("RES   attendu par le modèle"," | ".join(f"{n} {100*np.mean(TH[(T,n)]):.1f}%" for n in("moyenne","score à 20 %","score à 80 %","vise le palier")))
c=pd.DataFrame(cal,columns=["p","y"]).astype(float);print("RES chance annoncée/réelle",[(round(t.p.mean(),2),round(t.y.mean(),2),len(t)) for _,t in c.groupby(pd.cut(c.p,[0,.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,1]))],round(time.time()-T0),"s")
