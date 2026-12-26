"""On se place au 11 décembre 2026 : la prévision faite comme en production est-elle celle des essais ?"""
import sys,warnings,pickle,json;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
from modele import troisieme as T3
d=pickle.load(open("src/etat.pkl","rb"))[0];C=json.load(open("cache/bz2.json"));J=pd.Timestamp("2026-12-11",tz="UTC");dc=d[d.club&(d.comp!="friendlies")]
We=voisins(etats(dc,effets(contexte(dc),J),**REG),**REG);S=T3.joueurs(C);T=T3.brut(T3.table(We),S);M=T3.Troisieme(T[T.date<J]);E=T[(T.date>=J)&(T.date<J+pd.Timedelta(days=5))&T.comp.isin(GRANDS)].drop_duplicates("slug")
dp=dc[dc.date<J];F=dp.groupby("j").tail(1).copy();F[["aa","score","gf","ga","lf","la","xg","xa"]]=np.nan;F[["goals","goalAssist"]]=0;F["date"],F["gid"],F["comp"],F["minsPlayed"],F["gameStarted"]=J,"futur",GRANDS[0],90.,1.
W=voisins(etats(pd.concat([dp,F],ignore_index=True),effets(contexte(dp),J),**REG),**REG);B=W[(W.gid=="futur")&W.prim].drop_duplicates("slug").set_index("slug",drop=False);c=[s for s in E.slug if s in B.index];B=B.loc[c].copy();e=E.set_index("slug",drop=False).loc[c]
for k in("lf","la","dom","f_opp","f_env","comp"):B[k]=e[k]
C2={k:v for k,v in C.items() if pd.Timestamp(v["d"]).tz_localize(None)<J.tz_localize(None)};X=T3.brut(B.assign(ev="futur"),T3.joueurs(C2,J));a,b=M(X),M(e);u=a.notna()&b.notna()
print("RES joueurs",int(u.sum()),"corr %.4f écart moyen %.2f biais %+.2f 99%% %.2f"%(np.corrcoef(a[u],b[u])[0,1],(a-b)[u].abs().mean(),(a-b)[u].mean(),(a-b)[u].abs().quantile(.99)));x,y=M.x(X[u]),M.x(e[u]);z=((x-y).abs()/(y.std()+1e-9)).mean().sort_values(ascending=False);print("RES variables les plus différentes",z.head(6).round(2).to_dict())
