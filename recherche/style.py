"""Qui a une vraie différence domicile / extérieur ? Style du joueur et possession de l'équipe."""
import sys,warnings,pickle,json;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.score import *
from modele.bzzoiro import CHAMPS,PLUS
P,Wt=pickle.load(open("banque/dom.pkl","rb"));C=json.load(open("cache/bz2.json"));rg=np.random.default_rng(1)
B=pd.DataFrame([[k]+p for k,w in C.items() for p in w["s"]],columns=["ev"]+list(CHAMPS+PLUS));num=[c for c in B if c not in("ev","player_id","team_id","rating")];B[num]=B[num].astype(float).fillna(0)
T=B.groupby(["ev","team_id"]).agg(pas=("total_pass","sum"),bons=("accurate_pass","sum"),n=("player_id","size")).reset_index();X=T.merge(T,on="ev",suffixes=("","_o"));X=X[X.team_id!=X.team_id_o];X["poss"]=100*X.pas/(X.pas+X.pas_o);X=X[(X.pas>120)&(X.pas_o>120)];PO_={(a,b):c for a,b,c in zip(X.ev,X.team_id,X.poss)}
for D in(P,Wt):D["poss"]=[PO_.get((a,b),np.nan) for a,b in zip(D.ev,D.bt)]
B["defs"]=B.total_clearance+B.interception+B.won_tackle+B.aerial_won+B.outfielder_block;S=B.set_index(["ev","player_id"])[["total_pass","accurate_opposition_half_passes","defs","touches","duel_won","possession_lost"]];S=S[~S.index.duplicated()]
W=Wt[(Wt.gameStarted==1)&Wt.res.notna()&Wt.comp.isin(GRANDS)].sort_values("date").copy();z=S.reindex(pd.MultiIndex.from_arrays([W.ev,W.bp]));
for c in S:W[c]=z[c].values/W.minsPlayed.clip(lower=30).values*90
print("RES possession connue pour",round(W.poss.notna().mean(),2),"des titularisations, stats joueur",round(W.total_pass.notna().mean(),2))
M=W[W.poss.notna()&W.lf.notna()].drop_duplicates(["gid","eq"])[["gid","eq","adv","dom","date","poss","lf","la","comp"]].sort_values("date");M["eq"]=M["eq"].astype(str);M["adv"]=M["adv"].astype(str)
A=np.column_stack([np.ones(len(M)),M.dom,M.lf-M.la]).astype(float);b=np.linalg.lstsq(A[:,:2],M.poss,rcond=None)[0];b2=np.linalg.lstsq(A,M.poss,rcond=None)[0];print("RES possession : domicile contre extérieur %+.1f points, à cotes égales %+.1f"%(b[1],b2[1]))
M["rp"]=M.poss-A@b2;M["rp"]-=M.groupby("eq").rp.transform("mean")
def D(t,dom,v):
    q=pd.DataFrame({"c":t["eq"].values,"d":dom,"v":t[v].values}).groupby(["c","d"]).v.agg(["mean","size"]).unstack();q=q[(q["size"].fillna(0)>=6).all(axis=1)];return q["mean"][1]-q["mean"][0]
x=D(M,M.dom.values,"rp");N=[D(M,M.groupby("eq").dom.transform(lambda s:rg.permutation(s.values)).values,"rp").var() for _ in range(200)];h=M.groupby(["eq","dom"]).cumcount()%2
q=pd.concat([D(M[h==0],M[h==0].dom.values,"rp"),D(M[h==1],M[h==1].dom.values,"rp")],axis=1).dropna() if (h==0).sum()>800 else pd.DataFrame(np.zeros((3,2)))
u=M.date<"2026-07-01";qs=pd.concat([D(M[u],M[u].dom.values,"rp"),D(M[~u],M[~u].dom.values,"rp")],axis=1).dropna()
print(f"RES possession, écart dom/ext propre à l'équipe : dispersion {x.std():.1f} hasard {np.sqrt(np.mean(N)):.1f} p={np.mean(np.array(N)>=x.var()):.2f} vrai ±{np.sqrt(max(0,x.var()-np.mean(N))):.1f} | moitiés {q.corr().iloc[0,1]:+.2f} ({len(q)}) saisons {qs.corr().iloc[0,1]:+.2f} ({len(qs)})")
# ce qu'on savait avant : style du joueur, possession habituelle de l'équipe (dom et ext) et de l'adversaire
for c in list(S):
    g=W.groupby("slug")[c];s=g.transform(lambda t:t.shift().ewm(halflife=8,ignore_na=True).mean());n=g.transform(lambda t:t.shift().notna().cumsum().clip(upper=12));m=W.groupby("pos")[c].transform("mean");W["s_"+c]=((s.fillna(m)*n+4*m)/(n+4)-m)/W.groupby("pos")[c].transform("std")
L=M.copy();L["pe"]=L.groupby("eq").poss.transform(lambda t:t.shift().ewm(halflife=12).mean());L["po"]=100-L.groupby("adv").poss.transform(lambda t:t.shift().ewm(halflife=12).mean())
L["pd"]=L.groupby(["eq","dom"]).poss.transform(lambda t:t.shift().ewm(halflife=8).mean());L["nd"]=L.groupby(["eq","dom"]).cumcount();L[["pe","po","pd"]]=L[["pe","po","pd"]].fillna(50);L["split"]=(L.pd-L.pe)*L.nd/(L.nd+8);L["mois"]=L.date.dt.strftime("%Y-%m");L["att"]=np.nan;L["att0"]=np.nan
for m in sorted(L.mois.unique())[3:]:
    a,b_=L[L.mois<m],L.mois==m
    for n,F in(("att0",lambda t:np.column_stack([t.pe,t.po,t.dom,t.lf-t.la])),("att",lambda t:np.column_stack([t.pe,t.po,t.dom,t.lf-t.la,t.split]))):L.loc[b_,n]=ridge(F(a),a.poss,None,20)(F(L[b_]))
o=L.att.notna();print("RES prévoir la possession : sans écart dom/ext de l'équipe corr %.3f, avec %.3f (cotes seules %.3f)"%(np.corrcoef(L.att0[o],L.poss[o])[0,1],np.corrcoef(L.att[o],L.poss[o])[0,1],np.corrcoef((L.lf-L.la)[o],L.poss[o])[0,1]))
K=W.merge(L[["gid","eq","pe","po","att","split"]],on=["gid","eq"],how="left").set_index(["slug","gid"]);K=K[~K.index.duplicated()];P=P.reset_index(drop=True);j=pd.MultiIndex.from_frame(P[["slug","gid"]])
for c in["s_"+c for c in S]+["pe","po","att","split"]:P[c]=K[c].reindex(j).values
P=P[P.att.notna()&(P.pos!="Goalkeeper")].copy();P["dp"]=(P.att-P.pe)/10;P["vp"]=(P.poss-P.att)/10;P["lm"]=P.lf-P.la;P["sem"]=P.date.dt.strftime("%G-%V");P["mois"]=P.date.dt.strftime("%Y-%m");print("RES prévisions étudiées",len(P))
ic=lambda t:"%+.2f±%.2f"%(t.mean(),1.96*t.std()/np.sqrt(max(1,len(t))))
for q_ in PO[1:]:
    t=P[P.pos==q_];print("RES possession surprise (10 points de plus que prévu), effet sur l'AA",q_[:4],"%+.2f"%np.polyfit(t.vp,t.raa,1)[0],"| gros passeurs %+.2f, petits passeurs %+.2f"%tuple(np.polyfit(t[u].vp,t[u].raa,1)[0] for u in(t.s_total_pass>.5,t.s_total_pass<-.5)))
    for n,c in(("passes","s_total_pass"),("passes camp adverse","s_accurate_opposition_half_passes"),("actions défensives","s_defs"),("possession équipe","pe"),("écart de possession dom/ext","split")):
        a,b_=t[c].quantile([.33,.67]);r=[]
        for k,u in(("bas",t[c]<=a),("haut",t[c]>=b_)):r.append(k+" dom "+ic(t[u&(t.dom==1)].r)+" ext "+ic(t[u&(t.dom==0)].r))
        print("RES groupe",q_[:4],n.ljust(28)," | ".join(r))
# correction apprise sur les mois précédents seulement
ST=["s_total_pass","s_accurate_opposition_half_passes","s_defs","s_touches","s_duel_won"];Z=lambda t,c:np.column_stack([t[x].fillna(0) for x in c])
def F1(t):h=(t.dom-.5).values[:,None];return np.column_stack([h,h*Z(t,ST),h*((t.pe-50)/10).values[:,None]])
def F2(t):return np.column_stack([t.dp,t.dp.values[:,None]*Z(t,ST),(t.pe-50)/10,(t.po-50)/10])
def F3(t):return np.column_stack([F1(t),F2(t),Z(t,ST)])
from sklearn.ensemble import HistGradientBoostingRegressor as GB
def marche(f,l):
    o=pd.Series(0.,P.index)
    for m in sorted(P.mois.unique()):
        if m<"2026-03":continue
        for q_ in PO[1:]:
            a,b_=P[(P.mois<m)&(P.pos==q_)],P[(P.mois==m)&(P.pos==q_)]
            if len(b_):o[b_.index]=ridge(f(a),a.r,None,l)(f(b_))-a.r.mean()
    return o
def arbres():
    o=pd.Series(0.,P.index);c=ST+["pe","po","att","split","dom","lm","lf","la"]
    for m in sorted(P.mois.unique()):
        if m<"2026-03":continue
        a,b_=P[P.mois<m],P[P.mois==m];f=lambda t:np.column_stack([t[c].astype(float),t.pos.map({x:i for i,x in enumerate(PO)})]);o[b_.index]=GB(max_iter=60,learning_rate=.04,max_depth=3,min_samples_leaf=150,l2_regularization=50).fit(f(a),a.r-a.r.mean()).predict(f(b_))
    return o
for n,e in{"dom x style":marche(F1,300),"dom x style, prudent":marche(F1,3000),"possession prévue x style":marche(F2,300),"possession, prudent":marche(F2,3000),"tout":marche(F3,1000),"arbres de décision":arbres()}.items():
    O=[]
    for nom,u in(("tout",P.mois>="2026-03"),("fin 25-26",(P.mois>="2026-03")&(P.mois<"2026-07")),("26-27",P.mois>="2026-07")):
        t=P[u];x=e[u].values;r=t.r.values-t.r.mean();g=pd.DataFrame({"s":t["sem"].values,"d":r**2-(r-x)**2}).groupby("s").d.agg(["sum","size"]);bo=[(lambda y:y["sum"].sum()/y["size"].sum())(g.iloc[rg.integers(0,len(g),len(g))]) for _ in range(400)];O.append(f"{nom} gain {g['sum'].sum()/g['size'].sum():+.2f} [{np.quantile(bo,.05):+.2f};{np.quantile(bo,.95):+.2f}] corr {np.corrcoef(t.pred,t.score)[0,1]:.4f}>{np.corrcoef(t.pred+x,t.score)[0,1]:.4f}")
    print("RES D",n.ljust(26),"±%.2f |"%e[P.mois>="2026-03"].std()," | ".join(O),flush=True)
# repérer les joueurs un par un : ceux qui ressortent dans une moitié de leurs matchs ressortent-ils dans l'autre ?
H=W[W.prim].copy();H["o"]=H.groupby(["slug","dom"]).cumcount()%2
def dj(t):
    g=t.groupby(["slug","dom"]).res.agg(["mean","size","var"]).unstack();g=g[(g["size"].fillna(0)>=5).all(axis=1)];d_=g["mean"][1]-g["mean"][0];return d_,d_/np.sqrt(g["var"][0]/g["size"][0]+g["var"][1]/g["size"][1])
(a,za),(b_,zb)=dj(H[H.o==0]),dj(H[H.o==1]);c=a.index.intersection(b_.index);R=[]
for s1,z1,s2 in((a,za,b_),(b_,zb,a)):
    for s in(1.5,2,2.5):
        k=[x for x in c if abs(z1[x])>=s];y=np.sign(s1[k])*s2[k];R.append((s,len(k),np.abs(s1[k]).mean(),y.mean(),1.96*y.std()/np.sqrt(len(k))))
print("RES joueurs repérés (seuil, nombre, écart vu, écart retrouvé ensuite, marge) sur",len(c),[tuple(round(float(v),2) for v in r) for r in R]);d_,zz=dj(H);print("RES au-delà de 2 écarts-types :",int((zz.abs()>2).sum()),"sur",len(zz),"attendu par hasard",round(.055*len(zz)))
