"""Domicile / extérieur : que reste-t-il une fois le modèle passé, par poste, par joueur, par équipe ? Prévisions à l'aveugle, mois par mois."""
import sys,warnings,time,pickle,os;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
T0=time.time();d=pickle.load(open("src/etat.pkl","rb"))[0]
print("RES lignes",len(d),d.date.min().date(),d.date.max().date(),"joueurs",d.slug.nunique())
def garde(V):V=V[V.prim&V.comp.isin(GRANDS)&(V.gameStarted==1)&(V.date>"2025-08-01")&V.lf.notna()].sort_values("date").copy();V["mois"]=V.date.dt.strftime("%Y-%m");return V.set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"]).pipe(lambda t:t[~t.index.duplicated()])
dc=d[d.club&(d.comp!="friendlies")];V=garde(variables(d,ajuste=True));Wt=voisins(etats(dc,effets(contexte(dc),pd.Timestamp("2026-01-01",tz="UTC")),**REG),**REG);W=garde(Wt)
O=[]
for m in sorted(V.mois.unique()):
    if m<"2025-12" or (V.mois==m).sum()<60:continue
    k=predit(W[W.mois<m],W[W.mois==m],**REG);k=k[~k.index.duplicated()];p=melange(mecanique(V[V.mois<m],V[V.mois==m],**CFG),k);O.append(p[p.pred.notna()])
P=pd.concat(O);P["pred"]=P.pred+.15*(P.pred-52).clip(lower=0);P["r"]=P.score-P.pred;P["raa"]=P.aa-P.eaa;P["h"]=P.dom-.5
os.makedirs("banque",exist_ok=True);pickle.dump((P,Wt),open("banque/dom.pkl","wb"))
print("RES prévisions à l'aveugle",len(P),P.date.min().date(),P.date.max().date(),"corr %.4f RMSE %.3f"%(np.corrcoef(P.pred,P.score)[0,1],P.r.std()),round(time.time()-T0),"s")
# A. brut : même joueur, domicile contre extérieur
G=d[d.prim&d.comp.isin(GRANDS)&(d.gameStarted==1)&d.lf.notna()].copy();G["pdc"]=(G.pos_dec>0)*1.
def ecart(t,c,X=()):
    t=t.dropna(subset=[c,*X]);g=t.groupby("slug");M=np.column_stack([t["dom"]]+[t[x] for x in X]).astype(float);M=M-pd.DataFrame(M,index=t.index).groupby(t.slug).transform("mean").values;y=(t[c]-g[c].transform("mean")).values;b=np.linalg.lstsq(M,y,rcond=None)[0];e=y-M@b;s=np.sqrt(e.var()*np.linalg.inv(M.T@M)[0,0]);return "%+.2f±%.2f"%(b[0],1.96*s)
for q in PO:
    t=G[G.pos==q];print("RES A",q[:4],len(t),"| brut : score",ecart(t,"score"),"AA",ecart(t,"aa"),"décisif",ecart(t.assign(z=100*t.pdc),"z"),"| à cotes égales : score",ecart(t,"score",("lf","la")),"AA",ecart(t,"aa",("lf","la")))
# B. ce que le modèle laisse encore
ic=lambda x:"%+.2f±%.2f"%(x.mean(),1.96*x.std()/np.sqrt(max(1,len(x))))
for q in PO:
    t=P[P.pos==q];print("RES B reste",q[:4],"dom",ic(t[t.dom==1].r),"ext",ic(t[t.dom==0].r),"| AA dom",ic(t[t.dom==1].raa),"ext",ic(t[t.dom==0].raa))
for l in GRANDS:
    t=P[P.comp==l];print("RES B reste",l[:12],"dom",ic(t[t.dom==1].r),"ext",ic(t[t.dom==0].r))
# C. effet propre au joueur / à l'équipe : dispersion observée contre hasard (on mélange domicile et extérieur), et stabilité entre deux moitiés
H=Wt[(Wt.gameStarted==1)&Wt.res.notna()].copy();H["raw"]=H.aaj-H.b0;H["saison"]=np.where(H.date.dt.month>=7,H.date.dt.year,H.date.dt.year-1);rg=np.random.default_rng(1)
def diff(cle,dom,v,n=5):
    t=pd.DataFrame({"c":cle,"d":dom,"v":v});a=t.groupby(["c","d"]).v.agg(["mean","size"]).unstack();ok=(a["size"].fillna(0)>=n).all(axis=1);a=a[ok];w=1/(1/a["size"][0]+1/a["size"][1]);return (a["mean"][1]-a["mean"][0]),w
def test(nom,cle,dom,v,date,n):
    cle,dom,v=np.asarray(cle),np.asarray(dom),np.asarray(v,float);x,w=diff(cle,dom,v,n);m=np.average(x,weights=w);obs=np.average((x-m)**2,weights=w);N=[]
    ix=[np.where(cle==c)[0] for c in x.index]
    for _ in range(60):
        z=dom.copy()
        for i in ix:z[i]=rg.permutation(z[i])
        a,b=diff(cle,z,v,n);N.append(np.average((a-np.average(a,weights=b))**2,weights=b))
    vr=obs-np.mean(N)
    o=pd.Series(date).groupby([cle,dom]).rank(method="first").values.astype(int)%2;A,wa=diff(cle[o==0],dom[o==0],v[o==0],max(3,n//2));B,wb=diff(cle[o==1],dom[o==1],v[o==1],max(3,n//2));c=A.index.intersection(B.index);cc=np.cov(A[c],B[c],aweights=np.minimum(wa[c],wb[c]));cr=cc[0,1]/np.sqrt(cc[0,0]*cc[1,1])
    print(f"RES C {nom:26s} {len(x)} groupes, dispersion {np.sqrt(obs):.2f}, hasard {np.sqrt(np.mean(N)):.2f} (p={np.mean(np.array(N)>=obs):.2f}), écart vrai estimé ±{np.sqrt(max(0,vr)):.2f} | stabilité entre deux moitiés {cr:+.3f} ({len(c)})",flush=True)
Hg=H[H.comp.isin(GRANDS)&H.prim]
test("joueur, AA",Hg.slug,Hg.dom,Hg.raw,Hg.date.values,8)
for q in PO:t=Hg[Hg.pos==q];test("joueur, AA, "+q[:4],t.slug,t.dom,t.raw,t.date.values,8)
test("équipe, AA",Hg["eq"],Hg.dom,Hg.raw,Hg.date.values,40)
test("équipe + poste, AA",Hg["eq"].astype(str)+"|"+Hg.pos.astype(str),Hg.dom,Hg.raw,Hg.date.values,20)
test("adversaire, AA",Hg["adv"],Hg.dom,Hg.raw,Hg.date.values,40)
test("joueur, score (reste)",P.slug,P.dom,P.r,P.date.values,6);test("équipe, score (reste)",P["eq"],P.dom,P.r,P.date.values,30)
print("RES",round(time.time()-T0),"s")
