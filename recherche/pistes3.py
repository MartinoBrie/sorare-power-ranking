import re,pickle
src=open("recherche/pistes2.py").read();src=src[:src.index("R={}\nfor n,v in")];exec(src)
R=pickle.load(open("banque/R2.pkl","rb"));N0=P.pred
def ens(*l):return sum(l)/len(l)
A0=ens(R["arbres net"],R["arbres net fins"],R["arbres score"]);E0=ens(A0,R["linéaire net"],R["forêt net"]);mel=lambda k,w=.6:(1-w)*P.pred+w*k
ligne("référence : trois ensemble .6",mel(R["trois"]));ligne("plus d'arbres dans le mélange",mel(E0))
# modèle à deux têtes : all-around débarrassé du scénario du match, et taux de décisives appris sur les xG
CC=["c_gf","c_ga","c_cs","c_dec"];P["aan"]=P.aa
for q in PO[1:]:
    t=P[(P.pos==q)&(P.mois<"2026-02")];M=np.column_stack([t[CC].astype(float),t.b20,t.lf,t.la,np.ones(len(t))]);b=np.linalg.lstsq(M,t.aa.values.astype(float),rcond=None)[0][:4];u=P.pos==q;P.loc[u,"aan"]=P.aa[u]-P.loc[u,CC].astype(float).values@b
P["xm"]=xm;P["xlt"]=xm*0+xm
aaG=gbm(TT,"aan");aaL=lin(JO,"aan");dG=gbm(TT,"xm",200,objective="tweedie",tweedie_variance_power=1.3,lambda_l2=5);aaS=ens(aaG,aaL)
lam=dG.clip(.005,3);E_=sum(poisson.pmf(k,lam.fillna(.1).values)*LV[k] for k in range(5))+poisson.sf(4,lam.fillna(.1).values)*100;T2=pd.Series(E_,P.index).where(dG.notna())+aaS
for m in MO:
    a,b=P[(P.mois<m)&CH&T2.notna()&OK],(P.mois==m)&CH;T2[b]+=(P.score[a.index]-T2[a.index]).groupby(P.pos).transform("mean").mean() if len(a)>500 else 0
ligne("deux têtes, seul",T2);ligne("deux têtes, part .5",mel(T2,.5));E1=ens(A0,R["linéaire net"],R["forêt net"],T2);[ligne(f"QUATRE ENSEMBLE, part {w}",mel(E1,w)) for w in(.5,.6,.7,.8)]
# poids aux matchs récents
def gbmw(c,cible,nt,h):
    o=pd.Series(np.nan,P.index)
    for m in MO:
        a,b=P[(P.mois<m)&CH],P[(P.mois==m)&CH];w=.5**((a.date.max()-a.date).dt.days/h);z=0
        for s in range(3):z=z+lgb.train(dict(objective="l2",learning_rate=.03,num_leaves=15,min_child_samples=200,feature_fraction=.3,bagging_fraction=.7,bagging_freq=1,lambda_l2=50,verbose=-1,num_threads=4,seed=s),lgb.Dataset(f(a,c),a[cible],weight=w),nt).predict(f(b,c))/3
        o[b.index]=z
    return o
ligne("arbres net, matchs récents favorisés",mel(gbmw(TT,"net",250,150),.5))
# gardiens
GK=~CH;CH0=CH;CH=GK;QG=["q25_saves","q25_goals_prevented","q25_total_clearance","q25_accurate_pass","q25_accurate_long_balls","q25_touches"]+BA+["t_e_tir","t_a_tir","t_a_xgt","t_oe_xgt","t_oe_tir","t_a_poss","t_e_poss"];kg=dict(num_leaves=5,min_child_samples=80)
def ling(l):
    o=pd.Series(np.nan,P.index);S=lambda t,r:((t[QG]-r[QG].mean())/(r[QG].std()+1e-9)).fillna(0).clip(-4,4).values
    for m in MO:a,b=P[(P.mois<m)&GK],P[(P.mois==m)&GK];o[b.index]=ridge(S(a,a),a.score,None,l)(S(b,a))
    return o
gg=gbm(QG,"score",100,**kg);gl=ling(1500);ge=ens(gg,gl)
for w in(.3,.5,.7):ligne(f"gardiens, part {w}",mel(ge,w),GK)
CH=CH0
# ce qui compte pour choisir : les mieux notés de chaque semaine
FIN=mel(E1,.6);FIN=FIN.where(FIN.notna()&CH,P.pred);pickle.dump((P[["slug","gid","date","pos","comp","score","pred"]],FIN,E1),open("banque/fin3.pkl","wb"))
def choix(k,u):
    t=P[u&OK].assign(k=k);o=[]
    for (s,q),g in t.groupby(["sem","pos"]):
        if len(g)>=20:n=max(1,len(g)//10);o.append((s,g.nlargest(n,"k").score.mean()-g.nlargest(n,"pred").score.mean(),g.nlargest(n,"k").score.mean(),g.nlargest(n,"pred").score.mean(),g.score.mean()))
    return pd.DataFrame(o,columns=["s","d","n","a","m"])
for nom,u in(("choix",(P.mois>="2026-02")&(P.mois<F0)),("CONTRÔLE",P.mois>=F0)):
    x=choix(FIN,u&CH);g=x.groupby("s").d.mean();bo=[g.iloc[rg.integers(0,len(g),len(g))].mean() for _ in range(1000)];print("RES top 10 % par poste et semaine,",nom,"moyenne tous %.2f | site %.2f | nouveau %.2f | gain %+.2f [%+.2f;%+.2f]"%(x.m.mean(),x.a.mean(),x.n.mean(),x.d.mean(),*np.quantile(bo,(.05,.95))))
u=(P.mois>="2026-02")&OK
for q in PO[1:]:t=P[u&(P.pos==q)];k=FIN[t.index];print("RES poste",q[:4],"corr %.4f>%.4f RMSE %.3f>%.3f"%(np.corrcoef(t.pred,t.score)[0,1],np.corrcoef(k,t.score)[0,1],np.sqrt((t.r**2).mean()),np.sqrt(((t.score-k)**2).mean())))
for l in GRANDS:t=P[u&CH&(P.comp==l)];k=FIN[t.index];print("RES ligue",l[:10],"corr %.4f>%.4f RMSE %.3f>%.3f"%(np.corrcoef(t.pred,t.score)[0,1],np.corrcoef(k,t.score)[0,1],np.sqrt((t.r**2).mean()),np.sqrt(((t.score-k)**2).mean())))
t=P[u&CH];k=FIN[t.index];print("RES écart de prévision nouveau moins site : moyen %.2f, 95 %% sous %.2f, max %.1f"%((k-t.pred).abs().mean(),(k-t.pred).abs().quantile(.95),(k-t.pred).abs().max()),"| L15 corr %.4f"%np.corrcoef(t.f_l15,t.score)[0,1]);z=t.proj>0;print("RES projection Sorare, mêmes matchs",int(z.sum()),"sorare %.4f site %.4f nouveau %.4f"%tuple(np.corrcoef(v[z],t.score[z])[0,1] for v in(t.proj,t.pred,k)))
print("RES calibration nouveau :",[(int(a),round(float(k[c].mean()),1),round(float(t.score[c].mean()),1),int(c.sum())) for a in(35,40,45,50,55,60,65) for c in[(k>=a)&(k<a+5)]]);print("RES calibration site    :",[(int(a),round(float(t.pred[c].mean()),1),round(float(t.score[c].mean()),1),int(c.sum())) for a in(35,40,45,50,55,60,65) for c in[(t.pred>=a)&(t.pred<a+5)]])
for v,n in((k,"nouveau"),(t.pred,"site")):
    pas=t[(t.pos=="Defender")&t.q25_total_pass.notna()];a,b=pas.q25_total_pass.quantile([.33,.67]);print("RES défenseurs",n,"peu de passes %+.2f, beaucoup %+.2f"%((pas.score-v[pas.index])[pas.q25_total_pass<=a].mean(),(pas.score-v[pas.index])[pas.q25_total_pass>=b].mean()))
