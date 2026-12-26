"""Le module tel qu'il tournera : prévisions mois par mois, puis fiabilité des chances de palier, ancien contre nouveau."""
import sys,warnings,time,pickle,json;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
from modele import risque as RQ, troisieme as T3
T0=time.time();d=pickle.load(open("src/etat.pkl","rb"))[0];C=json.load(open("cache/bz2.json"));rg=np.random.default_rng(1)
g_=lambda V:V[V.prim&V.comp.isin(GRANDS)&(V.gameStarted==1)&(V.date>"2025-08-01")&V.lf.notna()].sort_values("date").assign(mois=lambda t:t.date.dt.strftime("%Y-%m")).drop_duplicates(["slug","gid"])
ix=lambda t:t.set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"])
dc=d[d.club&(d.comp!="friendlies")];V=ix(g_(variables(d,ajuste=True)));Wt=voisins(etats(dc,effets(contexte(dc),pd.Timestamp("2026-01-01",tz="UTC")),**REG),**REG);W=ix(g_(Wt));S=T3.joueurs(C);T=T3.brut(T3.table(Wt),S);T["mois"]=T.date.dt.strftime("%Y-%m");Ti=ix(T)
f1=lambda a,b:mecanique(a,b,**CFG);f2=lambda a,b:predit(a,b,**REG);O=[]
for m in sorted(V.mois.unique()):
    if m<"2026-02" or (V.mois==m).sum()<60:continue
    A,AW=V[V.mois<m],W[W.mois<m];k=f2(AW,W[W.mois==m]);p=melange(f1(A,V[V.mois==m]),k[~k.index.duplicated()]);p=p[p.pred.notna()].copy();t=time.time();TA=T[T.mois<m];M=T3.Troisieme(TA);X=Ti.reindex(p.index);X=X[X.score.notna()];kk=M(X).reindex(p.index);n=X.q25_m.reindex(p.index);t1=time.time()-t
    p["old"]=T3.final(p.pred);p["new"]=T3.final(p.pred,kk,n);OO=T3.aveugle(TA);t2=time.time()-t
    fn=lambda F:T3.final(F.pred,OO.k.reindex(F.index),OO.n.reindex(F.index))
    ro=RQ.foot(A.reset_index(drop=True),AW.reset_index(drop=True),f1,f2,melange);rn=RQ.foot(A.reset_index(drop=True),AW.reset_index(drop=True),f1,f2,melange,final=fn)
    qo=ro(p.old.values,p.pdec.values,p.slug.values,p.pos.values);qn=rn(p.new.values,p.pdec.values,p.slug.values,p.pos.values)
    for i in range(9):p["o%d"%i]=qo[:,i];p["n%d"%i]=qn[:,i]
    O.append(p);print("RES",m,len(p),"modèle %.0fs, aveugle %.0fs, total %.0fs"%(t1,t2,time.time()-T0),flush=True)
P=pd.concat(O);import os;os.makedirs("banque",exist_ok=True);pickle.dump(P,open("banque/verif3.pkl","wb"))
