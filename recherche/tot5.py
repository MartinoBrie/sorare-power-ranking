"""Équipes dont les cinq joueurs ont débuté : la chance affichée est-elle juste, surtout aux gros paliers ? Et liens entre joueurs d'un même match"""
import sys;sys.path.insert(0,"recherche");sys.argv=["x","1","0.06"]
src=open("recherche/tot2.py").read();src=src[:src.index("def une(a)")];exec(src)
F=E[E.gameStarted==1].copy();F["sd"]=(F.q6-F.q2)/1.683;F["z"]=(F.score-F.pred)/F.sd;print("RES z moyenne",F.z.mean().round(3),"écart-type",F.z.std().round(3))
# liens
import collections
S=collections.defaultdict(list);A=collections.defaultdict(list)
for g,t in F.groupby("gid"):
    z,k,q=t.z.values,t.k.values,t["eq"].values
    for i in range(len(t)):
        for j in range(i):(S if q[i]==q[j] else A)[tuple(sorted((k[i],k[j])))].append(z[i]*z[j])
for n,D,M in(("coéquipiers",S,MEME),("adversaires",A,FACE)):print("RES",n,{f"{PO[a][:3]}-{PO[b][:3]}":(round(float(np.mean(v)),3),"site",float(M[a][b]),len(v)) for (a,b),v in sorted(D.items())})
rg=np.random.default_rng(4);R=[];t0=time.time()
for s in SEM:
    t=F[F["sem"]==s].drop_duplicates("slug")
    if len(t)<120:continue
    for _ in range(30):
        I=rg.choice(t.index.values,min(len(t),int(rg.integers(60,320))),replace=False);bo=rg.choice([1.,1.05,1.1,1.15,1.2,1.3],len(I),p=[.3,.3,.2,.1,.07,.03]);d=E.loc[I];q=QS[I];sd=(q[:,6]-q[:,2])/1.683;n=np.arange(len(I));k=d.k.values;v=d.pred.values;sc=d.score.values
        G_=Gal(k,n,d.e_.values,d.a_.values,n*0+1,n*0,q,bo);D1=departs(k,v,sd,bo,n,n*0+1,True)
        if D1 is None:continue
        for T in(300,360,400,440,480,520):
            p,L,c=G_.best(*D1,T);mu=sum(v[i]*(bo[i]+.5*(j==c)) for j,i in enumerate(L));to=sum(sc[i]*(bo[i]+.5*(j==c)) for j,i in enumerate(L));R.append((s,T,p,to>=T,to-mu,(to-mu)/(sum((sd[i]*(bo[i]+.5*(j==c)))**2 for j,i in enumerate(L)))**.5,len({d.e_.values[i] for i in L})))
B=pd.DataFrame(R,columns=["s","T","p","y","e","z","clubs"]);print("RES équipes",len(B),round(time.time()-t0),"s")
def bil(t):
    w=t.assign(d=t.y-t.p).groupby("s").d.agg(["sum","size"]);m=w["sum"].sum()/w["size"].sum();return "annoncé %.1f réel %.1f écart %+.1f ± %.1f (n %d)"%(100*t.p.mean(),100*t.y.mean(),100*m,196*(((w["sum"]-m*w["size"])**2).sum())**.5/w["size"].sum(),len(t))
for T,t in B.groupby("T"):print("RES palier",T,bil(t),"total réel moins projeté %+.1f, écart-type réduit %.2f, clubs %.1f"%(t.e.mean(),t.z.std(),t.clubs.mean()))
for k,t in B.groupby(pd.cut(B.p,[0,.02,.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,1])):print("RES tranche",k,bil(t))
