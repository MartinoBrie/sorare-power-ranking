"""Banque de prévisions à l'aveugle, foot : pour chaque mois, ce que le modèle savait et ce qui est arrivé."""
import sys,warnings,time,pickle;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
from modele import risque as RQ
T0=time.time();d=pickle.load(open("src/etat.pkl","rb"))[0];print("RES lignes",len(d),d.date.max())
def garde(V):V=V[V.prim&V.comp.isin(GRANDS)&(V.gameStarted==1)&(V.date>"2025-08-01")&V.lf.notna()].sort_values("date").copy();V["mois"]=V.date.dt.strftime("%Y-%m");return V.set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"]).pipe(lambda t:t[~t.index.duplicated()])
dc=d[d.club&(d.comp!="friendlies")];V=garde(variables(d,ajuste=True));W=garde(voisins(etats(dc,effets(contexte(dc),pd.Timestamp("2026-01-01",tz="UTC")),**REG),**REG))
f1=lambda a,b:mecanique(a,b,**CFG)
SUP=["att","aut","negp","ea","lp","base","tend","long","r_sot","r_shot","r_pen","mv","f_n","f_min_s","f_part","f_opp","f_env","su"]
def complet(a,wa,b,wb):
    k=predit(wa,wb,**REG);k=k[~k.index.duplicated()];p=melange(f1(a,b),k);p=p[p.pred.notna()].copy()
    for c in SUP:
        if c in k:p["k_"+c]=k[c].reindex(p.index)
    return p
GARD=["slug","gid","eq","adv","dom","pos","date","mois","comp","score","aa","dec","goals","goalAssist","gf","ga","minsPlayed","pred","pdec","lf","la"]
O={}
for m in sorted(V.mois.unique()):
    if m<"2026-01":continue
    a,b,wa,wb=V[V.mois<m],V[V.mois==m],W[W.mois<m],W[W.mois==m]
    if len(b)<60:continue
    P=complet(a,wa,b,wb);c=a.date.quantile(np.linspace(0,1,6)[1:-1]).values;x,y=np.searchsorted(c,a.date.values),np.searchsorted(c,wa.date.values);F=pd.concat([complet(a[x!=k],wa[y!=k],a[x==k],wa[y==k]) for k in range(5)])
    col=[z for z in GARD if z in P]+[z for z in P if z.startswith("k_")]
    r=RQ.foot(a.reset_index(drop=True),wa.reset_index(drop=True),f1,lambda u,v:predit(u,v,**REG),melange);q=r(P.pred.values,P.pdec.values,P.slug.values,P.pos.values);P=P[col].copy()
    for i in range(9):P["q%d"%i]=q[:,i]
    O[m]=(F[col].reset_index(drop=True),P.reset_index(drop=True));print("RES",m,len(F),len(P),round(time.time()-T0),"s",flush=True)
import os;os.makedirs("banque",exist_ok=True);pickle.dump(O,open("banque/foot.pkl","wb"))
