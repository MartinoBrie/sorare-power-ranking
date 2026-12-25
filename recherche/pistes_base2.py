"""Table de travail : prévisions du site à l'aveugle + tout ce qu'on pouvait savoir avant chaque match."""
import sys,warnings,time,pickle,os,json;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
from modele.bzzoiro import CHAMPS,PLUS
T0=time.time();d=pickle.load(open("src/etat.pkl","rb"))[0];C=json.load(open("cache/bz2.json"))
def garde(V):V=V[V.prim&V.comp.isin(GRANDS)&(V.gameStarted==1)&(V.date>"2025-08-01")&V.lf.notna()].sort_values("date").copy();V["mois"]=V.date.dt.strftime("%Y-%m");return V.set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"]).pipe(lambda t:t[~t.index.duplicated()])
dc=d[d.club&(d.comp!="friendlies")];V=garde(variables(d,ajuste=True));Wt=voisins(etats(dc,effets(contexte(dc),pd.Timestamp("2026-01-01",tz="UTC")),**REG),**REG);W=garde(Wt);O=[]
for m in sorted(V.mois.unique()):
    if m<"2025-12" or (V.mois==m).sum()<60:continue
    k=predit(W[W.mois<m],W[W.mois==m],**REG);k=k[~k.index.duplicated()];a=mecanique(V[V.mois<m],V[V.mois==m],**CFG);p=melange(a,k);p["m1"]=a.pred;p["m2"]=k.pred.reindex(p.index)
    for c in("att","aut","ea","base","tend","long","mv","f_opp","f_env","f_part","f_part3","f_n","f_ici","f_repos","f_min_s","f_aa6","f_aa20","f_aa20_e"):
        if c in k:p["k_"+c]=k[c].reindex(p.index)
    O.append(p[p.pred.notna()])
P=pd.concat(O);P["pred"]=P.pred+.15*(P.pred-52).clip(lower=0);P["r"]=P.score-P.pred
PS=P
A=Wt[Wt.prim&(Wt.comp.isin(GRANDS)|Wt.comp.isin(EUROPE))&(Wt.gameStarted==1)&(Wt.date>"2025-08-01")&Wt.lf.notna()].drop_duplicates(["slug","gid"]).set_index(["slug","gid"],drop=False).rename_axis(["s_","g_"])
for c in("pred","r","m1","m2","pdec","eaa"):A[c]=PS[c].reindex(A.index)
for h in(6,20,45):A["b%d"%h]=(A["f_aa%d"%h]+4*A.groupby("pos").aaj.transform("mean"))/(A["f_aa%d_e"%h]+4)
for c in("xg","xa"):A["t"+c]=(A["f_"+c]+6*A["f_"+c].groupby(A.pos).transform("sum")/A["f_%s_e"%c].groupby(A.pos).transform("sum"))/(A["f_%s_e"%c]+6)
for c in("pen","sot","shot"):A["t"+c]=(A["f_"+c]+8*A["f_"+c].groupby(A.pos).transform("sum")/A.f_vol_e.groupby(A.pos).transform("sum"))/(A.f_vol_e+8)
P=A
# stats détaillées, par match, toutes compétitions de clubs
B=pd.DataFrame([[k]+p for k,w in C.items() for p in w["s"]],columns=["ev"]+list(CHAMPS+PLUS));num=[c for c in PLUS if c not in("rating","market_value_eur")]+["key_pass","total_shots","expected_goals","expected_assists"];B[num]=B[num].astype(float).fillna(0);B["rating"]=B.rating.astype(float)
D={k:pd.Timestamp(v["d"]) for k,v in C.items()};B["date"]=B.ev.map(D);B["date"]=pd.to_datetime(B.date,utc=True);B=B.sort_values("date").drop_duplicates(["ev","player_id"]);B["m90"]=B.minutes_played.astype(float)/90
Tm=B.groupby(["ev","team_id"]).agg(pas=("total_pass","sum"),tir=("total_shots","sum"),xgt=("expected_goals","sum"),opp=("accurate_opposition_half_passes","sum"),dfs=("total_clearance","sum"),duel=("duel_won","sum"),lb=("accurate_long_balls","sum"),cr=("total_cross","sum"),date=("date","first")).reset_index();X=Tm.merge(Tm,on="ev",suffixes=("","_o"));X=X[X.team_id!=X.team_id_o].copy();X["poss"]=100*X.pas/(X.pas+X.pas_o).clip(lower=1);X=X.sort_values("date")
TC=["poss","pas","tir","xgt","opp","dfs","duel","lb","cr"];
E=X[["ev","team_id","team_id_o"]].copy()
for c in TC:
    E["e_"+c]=X.groupby("team_id")[c].transform(lambda t:t.shift().ewm(halflife=10).mean());E["a_"+c]=X.assign(o=X[c+"_o"] if c+"_o" in X else 100-X[c]).groupby("team_id").o.transform(lambda t:t.shift().ewm(halflife=10).mean())   # ce que l'équipe fait / ce qu'elle laisse faire
Eo=E.drop(columns="team_id_o").rename(columns={c:"o"+c for c in E if c[:2] in("e_","a_")}).rename(columns={"team_id":"team_id_o"});E=E.merge(Eo,on=["ev","team_id_o"],how="left");Ei=E.set_index(["ev","team_id"]);Ei=Ei[~Ei.index.duplicated()]
j=pd.MultiIndex.from_arrays([P.ev,P.bt])
for c in[c for c in Ei if c!="team_id_o"]:P["t_"+c]=Ei[c].reindex(j).values
P["poss_reel"]=X.set_index(["ev","team_id"]).poss.pipe(lambda s:s[~s.index.duplicated()]).reindex(j).values
g=B.groupby("player_id")
for h in(8,25):
    dn=g.m90.transform(lambda t:t.shift().ewm(halflife=h,adjust=True).sum())
    for c in num:B[f"q{h}_{c}"]=g[c].transform(lambda t:t.shift().ewm(halflife=h).sum())
    B[f"q{h}_m"]=dn
B["q_note"]=g.rating.transform(lambda t:t.shift().ewm(halflife=12,ignore_na=True).mean())
Bi=B.set_index(["ev","player_id"]);j=pd.MultiIndex.from_arrays([P.ev,P.bp]);P["note"]=Bi.q_note.reindex(j).values
for h in(8,25):
    n=Bi[f"q{h}_m"].reindex(j).fillna(0).values;P[f"q{h}_m"]=n
    for c in num:
        s=pd.Series(Bi[f"q{h}_{c}"].reindex(j).fillna(0).values,index=P.index);m0=s.groupby(P.pos.values).transform("sum")/pd.Series(n,index=P.index).groupby(P.pos.values).transform("sum");P[f"q{h}_{c}"]=(s+4*m0)/(n+4)
P=P.sort_values('date')
c=d[(d.minsPlayed>0)].sort_values("date");L={k:(t.date.values.astype("datetime64[s]").astype(float)/86400,t.minsPlayed.values) for k,t in c.groupby("slug")}
def charge(s,t,n):
    if s not in L:return 0
    a,b=L[s];u=(a<t-.2)&(a>=t-n);return b[u].sum()
ts=P.date.values.astype("datetime64[s]").astype(float)/86400
for n in(5,10,30):P["ch%d"%n]=[charge(s,t,n) for s,t in zip(P.slug,ts)]
os.makedirs("banque",exist_ok=True);pickle.dump(P,open("banque/pistes2.pkl","wb"));print("RES table",P.shape,"stats joueur",round((P.q8_m>0).mean(),3),"équipe",round(P.t_e_poss.notna().mean(),3),"mois",P.groupby(P.date.dt.strftime("%Y-%m")).size().to_dict(),round(time.time()-T0),"s")
