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
E["w"]=(E.r-E.r.mean())/np.sqrt(np.clip(((E.q6-E.q2)/1.683)**2,60,None));PC=["Goalkeeper","Defender","Midfielder","Forward"];S_=np.zeros((4,4));N_=np.zeros((4,4))
for _,t in E.groupby(["eq","gid"]):
    w=t.w.values;k=[PC.index(q) for q in t.pos]
    for x in range(len(w)):
        for z in range(len(w)):
            if x!=z:S_[k[x],k[z]]+=w[x]*w[z];N_[k[x],k[z]]+=1
CO=S_/N_;print("RES corrélations G D M F",CO.round(3).tolist(),N_[0].tolist())
for m,t in E.groupby(E.date<"2026-10-20"):print("RES   stable ?",m,round((lambda z:((z["sum"]**2-z.c).sum())/((z["size"]*(z["size"]-1)).sum()))(t.assign(c=t.w**2).groupby(["eq","gid"]).agg(sum=("w","sum"),size=("w","size"),c=("c","sum"))),3))
from scipy.stats import norm
E["sem"]=E.date.dt.strftime("%G-%V");E=E.reset_index(drop=True);rng=np.random.default_rng(3);qs=E[["q%d"%i for i in range(9)]].values;pr=E.pred.values;sc=E.score.values;kp=np.array([PC.index(q) for q in E.pos]);sl=E.slug.values;sd=(qs[:,6]-qs[:,2])/1.683;eg=pd.factorize(E["eq"].astype(str)+E.gid.astype(str))[0];CC=np.clip(CO,0,.35);TG=(360,400,440,480,520);RE={};TH={};cal=[]
def ev(L,c,bo):
    m=np.array([bo[i]+.5*(i==c) for i in L]);s_=m*sd[L];v=(s_**2).sum()
    for x in range(5):
        for z in range(x):
            if eg[L[x]]==eg[L[z]]:v+=2*CC[kp[L[x]],kp[L[z]]]*s_[x]*s_[z]
    return (m*pr[L]).sum(),v
def moy(ix,bo):
    v=lambda i:pr[i]*bo[i];o=[sorted(ix[kp[ix]==k],key=lambda i:-v(i)) for k in range(4)];L=[o[k][0] for k in range(4)];x=max((o[k][1] for k in(1,2,3)),key=v);L.append(x);return L,max(L,key=lambda i:pr[i])
def cherche(T,L,c,ix,bo,can):
    p=lambda L,c:(lambda m,v:norm.sf((T-.5-m)/v**.5))(*ev(L,c,bo));b=p(L,c);ok=True
    while ok:
        ok=False
        for s_ in range(5):
            for i in (can[s_] if s_<4 else can[4]):
                if i in L:continue
                M=list(L);M[s_]=i
                for c2 in M:
                    q=p(M,c2)
                    if q>b+1e-6:b,L,c,ok=q,M,c2,True
    return L,c,b
def exact(L,c,bo):
    z=np.ones(1)
    for i in L:z=np.convolve(z,RQ.pmf(qs[i],bo[i]+.5*(i==c),200))
    g=np.arange(len(z));mu=(g*z).sum();va=((g-mu)**2*z).sum();m,v=ev(L,c,bo);ind=sum((bo[i]+.5*(i==c))**2*sd[i]**2 for i in L);f=(1+(v-ind)/va)**.5;cu=np.interp(mu+(g+.5-mu)/f-.5,g,z.cumsum());return 1-np.concatenate([[0],cu])
for sem,t in E.groupby("sem"):
    if len(t)<250:continue
    I=t.index.values
    for _ in range(40):
        eqs=rng.permutation(np.unique(eg[I]));ix=rng.choice(I,min(len(I),160),replace=False);bo=dict(zip(ix,rng.choice([1.05,1.1,1.2,1.3],len(ix),p=[.5,.3,.15,.05])))
        can=[sorted(ix[kp[ix]==k],key=lambda i:-pr[i]*bo[i])[:20] for k in range(4)];can.append(sorted(sum(can[1:],[]),key=lambda i:-pr[i]*bo[i])[:40])
        L,c=moy(ix,bo);R={"moyenne":(L,c)}
        for T in TG:
            A=[cherche(T,L,c,ix,bo,can)]
            # départ groupé : la meilleure équipe comptant des coéquipiers du même match
            M2,c2,b2=A[0];X=exact(M2,c2,bo);X0=exact(L,c,bo);g=lambda n,M,k,X:(RE.setdefault((T,n),[]).append(sum(sc[i]*(bo[i]+.5*(i==k)) for i in M)>=T),TH.setdefault((T,n),[]).append(X[T]))
            g("moyenne",L,c,X0);g("palier",M2,c2,X);cal.append((X[T],sum(sc[i]*(bo[i]+.5*(i==c2)) for i in M2)>=T));TH.setdefault((T,"coeq"),[]).append((5-len(set(eg[M2])),5-len(set(eg[L]))))
for T in TG:
    m,q=[np.array(RE[(T,n)],float) for n in("moyenne","palier")];print("RES palier",T,len(m),f"moyenne {100*m.mean():.1f}% (modèle {100*np.mean(TH[(T,'moyenne')]):.1f}) | palier {100*q.mean():.1f}% (modèle {100*np.mean(TH[(T,'palier')]):.1f}) gain {100*(q-m).mean():+.1f} +-{100*(q-m).std()/len(m)**.5:.1f} | coéquipiers en plus {np.mean(TH[(T,'coeq')],axis=0).round(2).tolist()}")
c=pd.DataFrame(cal,columns=["p","y"]).astype(float);print("RES chance annoncée/réelle",[(round(float(t.p.mean()),2),round(float(t.y.mean()),2),len(t)) for _,t in c.groupby(pd.cut(c.p,[0,.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,1]))],round(time.time()-T0),"s")
