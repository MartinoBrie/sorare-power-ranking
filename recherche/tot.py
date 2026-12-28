"""Toutes les lignes joueur-match, titulaires ou non, avec ce que le site aurait affiché avant : projection, dispersion, chance de débuter."""
import re,sys,warnings,time,pickle,os,json;warnings.filterwarnings("ignore");sys.path.insert(0,".")
def patch(f,a,b):
    s=open(f).read();assert s.count(a)==1,(f,s.count(a));open(f,"w").write(s.replace(a,b))
patch("modele/modele.py","if start[i] != 1 and i < len(t) - 1: continue","if start[i] != 1 and i < len(t) - 1 and jours[i] < np.datetime64('2025-12-15'): continue")
patch("modele/score.py","if st[i] != 1 and i < len(t) - 1: continue","if st[i] != 1 and i < len(t) - 1 and t.date.iat[i] < pd.Timestamp('2025-12-15',tz='UTC'): continue")
patch("modele/score.py",'m = V.groupby("pos").aaj.transform("mean"); V["b0"]','V["aaj"]=V.aaj.where(V.gameStarted==1); m = V.groupby("pos").aaj.transform("mean"); V["b0"]')
patch("modele/score.py",'("f_env", ["eq", "pos"], V.b0 - m, 15)','("f_env", ["eq", "pos"], (V.b0 - m).where(V.gameStarted == 1), 15)')
from modele.score import *
from modele import risque as RQ,troisieme as T3,titu
T0=time.time();d,r,prix,passe=pickle.load(open("src/etat.pkl","rb"));C=json.load(open("cache/bz2.json"));print("RES lu",len(d),d.date.max(),"banc",round(d.banc.mean(),3))
ix=lambda V:V.set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"]).pipe(lambda t:t[~t.index.duplicated()])
def garde(V):V=V[V.prim&V.comp.isin(GRANDS)&(V.date>"2025-08-01")&V.lf.notna()].sort_values("date").copy();V["mois"]=V.date.dt.strftime("%Y-%m");return ix(V)
dc=d[d.club&(d.comp!="friendlies")];V=garde(variables(d,ajuste=True));Wt=voisins(etats(dc,effets(contexte(dc),pd.Timestamp("2026-01-01",tz="UTC")),**REG),**REG);W=garde(Wt);print("RES tables",len(V),len(W),"titulaires",int((V.gameStarted==1).sum()),round(time.time()-T0),"s",flush=True)
S=T3.joueurs(C);Z=Wt[Wt.prim&(Wt.comp.isin(GRANDS)|Wt.comp.isin(EUROPE))&(Wt.date>"2025-08-01")&Wt.lf.notna()].drop_duplicates(["slug","gid"]);Z=ix(T3.brut(Z,S));Z["mois"]=Z.date.dt.strftime("%Y-%m")
f1=lambda a,b:mecanique(a,b,**CFG);f2=lambda a,b:predit(a,b,**REG);O=[]
def pred(m0,cible):   # tout appris avant le mois m0
    s=lambda t:t[(t.mois<m0)&(t.gameStarted==1)];P=melange(f1(s(V),V.loc[cible]),f2(s(W),W.loc[W.index.intersection(cible)]));k=T3.Troisieme(s(Z));z=Z.loc[Z.index.intersection(cible)];P["k3"]=k(z).reindex(P.index);P["n3"]=z.q25_m.reindex(P.index);P["base2"]=P.pred;P["pred"]=T3.final(P.base2,P.k3,P.n3);return P
MO=[m for m in sorted(V.mois.unique()) if m>="2026-01"]
for m in MO:
    c=V.index[V.mois==m]
    if len(c)<100:continue
    P=pred(m,c);P=P[P.pred.notna()];a=T3.aveugle(Z[(Z.mois<m)&(Z.gameStarted==1)]);fin=lambda F:T3.final(F.pred,a.k.reindex(F.index),a.n.reindex(F.index))
    s=lambda t:t[(t.mois<m)&(t.gameStarted==1)].reset_index(drop=True);q=RQ.foot(s(V),s(W),f1,f2,melange,final=fin)(P.pred.values,P.pdec.values,P.slug.values,P.pos.values)
    for i in range(9):P["q%d"%i]=q[:,i]
    O.append(P);print("RES mois",m,len(P),round(time.time()-T0),"s",flush=True)
E=pd.concat(O);X=titu.tableau(d);ch,gw,sai=passe;code=r.set_index("slug").player_code.to_dict();X["chance"]=[ch.get((code.get(s),sai.get(t.date()),gw.get(t.date())),np.nan) if c==GRANDS[0] else np.nan for s,t,c in zip(X.slug,X.date,X.comp)]
X["mois"]=X.date.dt.strftime("%Y-%m");L=[]
for m in MO:
    a,b=X[X.mois<m],X[X.mois==m]
    if len(b):p=titu.proba(titu.apprend(a,3),b);L.append(pd.Series(titu.equilibre(b,p),index=pd.MultiIndex.from_frame(b[["slug","gid"]])))
L=pd.concat(L);E["ps"]=L[~L.index.duplicated()].reindex(E.index).values;E["chance"]=X.set_index(["slug","gid"]).chance.pipe(lambda s:s[~s.index.duplicated()]).reindex(E.index).values
E["sem"]=E.date.dt.strftime("%G-%V");co=["slug","gid","date","eq","adv","comp","pos","mois","sem","gameStarted","minsPlayed","banc","score","dec","aa","pred","base2","pdec","ps","chance","lf","la","dom","f_n","f_part"]+["q%d"%i for i in range(9)];os.makedirs("banque",exist_ok=True);E[co].reset_index(drop=True).to_pickle("banque/tot.pkl")
print("RES fini",len(E),"chance connue",round(E.ps.notna().mean(),3),round(time.time()-T0),"s")
