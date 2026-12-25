import sys,warnings,pickle;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
P,Wt=pickle.load(open("banque/dom.pkl","rb"));P=P.reset_index(drop=True);P["o"]=P.pos!="Goalkeeper";rg=np.random.default_rng(1);P["eqs"]=P["eq"].astype(str);P["g"]=P.gid.astype(str)
P["mois"]=P.date.dt.strftime("%Y-%m")
M=P.groupby(["eqs","g"]).agg(r=("r","mean"),raa=("raa","mean"),dom=("dom","first"),comp=("comp","first"),date=("date","first"),gf=("gf","first"),ga=("ga","first"),lf=("lf","first"),la=("la","first"),n=("r","size")).reset_index();M=M[M.n>=5];M["sg"]=M.gf-M.lf;M["sc"]=M.ga-M.la
ic=lambda x:"%+.2f±%.2f"%(x.mean(),1.96*x.std()/np.sqrt(max(1,len(x))))
print("RES matchs-équipes",len(M))
for l in GRANDS:
    for s,u in(("25-26",M.date<"2026-07-01"),("26-27",M.date>="2026-07-01")):
        t=M[(M.comp==l)&u];h,a=t[t.dom==1],t[t.dom==0];print("RES",l[:12],s,"reste dom",ic(h.r),"ext",ic(a.r),"| AA dom",ic(h.raa),"ext",ic(a.raa),"| buts réels moins attendus dom",ic(h.sg),"ext",ic(a.sg))
for v in("r","raa","sg"):
    def D(t,dom):
        z=pd.DataFrame({"c":t.eqs.values,"d":dom,"v":t[v].values}).groupby(["c","d"]).v.agg(["mean","size"]).unstack();z=z[(z["size"].fillna(0)>=5).all(axis=1)];return z["mean"][1]-z["mean"][0],1/(1/z["size"][0]+1/z["size"][1])
    t=M.sort_values("date").copy();x,w=D(t,t.dom.values);ob=np.average((x-np.average(x,weights=w))**2,weights=w);N=[]
    for _ in range(300):a,b=D(t,t.groupby("eqs").dom.transform(lambda s:rg.permutation(s.values)).values);N.append(np.average((a-np.average(a,weights=b))**2,weights=b))
    k=t.groupby(["eqs","dom"]).cumcount()%2;z=t[v];A=t[k==0].groupby(["eqs","dom"])[v].mean().unstack();B=t[k==1].groupby(["eqs","dom"])[v].mean().unstack();q=pd.concat([A[1]-A[0],B[1]-B[0]],axis=1).dropna()
    s1,s2=(t[u].groupby(["eqs","dom"])[v].mean().unstack() for u in(t.date<"2026-07-01",t.date>="2026-07-01"));qs=pd.concat([s1[1]-s1[0],s2[1]-s2[0]],axis=1).dropna()
    print(f"RES équipe, par match, {v}: dispersion {np.sqrt(ob):.2f} hasard {np.sqrt(np.mean(N)):.2f} p={np.mean(np.array(N)>=ob):.2f} écart vrai ±{np.sqrt(max(0,ob-np.mean(N))):.2f} | deux moitiés {q.corr().iloc[0,1]:+.3f} ({len(q)}) | d'une saison à l'autre {qs.corr().iloc[0,1]:+.3f} ({len(qs)})")
# D. est-ce que ça améliore les prévisions ? tout est appris sur les mois précédents seulement
H=Wt[(Wt.gameStarted==1)&Wt.res.notna()][["slug","eq","adv","pos","dom","date","res"]].copy();H["eq"]=H["eq"].astype(str)
def passe(cle,val,src,k,demi=300):
    """écart domicile moins extérieur connu avant chaque mois, ramené vers zéro (k matchs fictifs), avec le bon signe"""
    o=np.zeros(len(P))
    for m in sorted(P.mois.unique()):
        t0=pd.Timestamp(m+"-01",tz="UTC");s=src[src.date<t0];
        if s.empty:continue
        w=.5**((t0-s.date).dt.days/demi);y=s[val]-np.average(s[val],weights=w);G=pd.DataFrame({"c":s[cle].values,"d":s.dom.values,"w":w.values,"wy":(w*y).values}).groupby(["c","d"]).sum().unstack(fill_value=0)
        if 0 not in G["w"] or 1 not in G["w"]:continue
        a=(G["wy"][1]/G["w"][1].clip(lower=.5)-G["wy"][0]/G["w"][0].clip(lower=.5));n=1/(1/G["w"][1].clip(lower=.01)+1/G["w"][0].clip(lower=.01));e=(a*n/(n+k));u=(P.mois==m).values;o[u]=P[u][cle].map(e).fillna(0).values*(P[u].dom.values-.5)
    return o
P["eq"]=P.eqs;P["ep"]=P["eq"]+"|"+P.pos;H["ep"]=H["eq"]+"|"+H.pos.astype(str);P["cp"]=P.comp;P["lp"]=P.comp+"|"+P.pos;P["un"]=1
Ps=P[["slug","eq","ep","cp","lp","pos","dom","date","r"]]
E={"joueur, all-around k=10":passe("slug","res",H,10),"joueur, all-around k=30":passe("slug","res",H,30),"joueur, score k=30":passe("slug","r",Ps,30),"équipe, all-around k=100":passe("eq","res",H,100),"équipe+poste, AA k=60":passe("ep","res",H,60),"équipe, score k=100":passe("eq","r",Ps,100),"équipe, score k=300":passe("eq","r",Ps,300),"championnat, score k=500":passe("cp","r",Ps,500),"poste, score k=500":passe("pos","r",Ps,500),"champ.+poste k=500":passe("lp","r",Ps,500)}
P["sem"]=P.date.dt.strftime("%G-%V")
for n,e in E.items():
    L=[]
    for nom,u in(("tout",P.mois>="2026-02"),("fin 25-26",(P.mois>="2026-02")&(P.mois<"2026-07")),("26-27",P.mois>="2026-07")):
        t=P[u];x=e[u.values];y=t.r.values-t.r.mean();g=pd.DataFrame({"s":t["sem"].values,"d":t.r.values**2-(t.r.values-x)**2}).groupby("s").d.agg(["sum","size"]);bo=[(lambda z:z["sum"].sum()/z["size"].sum())(g.iloc[rg.integers(0,len(g),len(g))]) for _ in range(400)]
        c=(x*y).sum()/(x@x) if x@x>0 else 0;L.append(f"{nom} gain {g['sum'].sum()/g['size'].sum():+.3f} [{np.quantile(bo,.05):+.3f};{np.quantile(bo,.95):+.3f}] pente {c:+.2f} corr {np.corrcoef(t.pred,t.score)[0,1]:.4f}>{np.corrcoef(t.pred+x,t.score)[0,1]:.4f}")
    print("RES D",n.ljust(26),"±%.2f |"%np.std(e)," | ".join(L),flush=True)
