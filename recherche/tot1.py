import pandas as pd,numpy as np
E=pd.read_pickle("banque/tot.pkl");E["st"]=(E.gameStarted==1)*1;E["en"]=((E.st==0)&(E.minsPlayed>0))*1;F=E[E.ps.notna()]
print("RES lignes",len(F),"titulaires",F.st.mean().round(3),"dans le groupe",F.banc.mean().round(3))
for nom,G in(("tout",F),("dans le groupe",F[F.banc.astype(bool)])):
    for a,b in((.4,.5),(.5,.6),(.6,.7),(.7,.8),(.8,.9),(.9,.95),(.95,1.01)):
        t=G[(G.ps>=a)&(G.ps<b)];u=t[t.st==0];print("RES",nom,a,"-",b,len(t),"annoncé %.3f réel %.3f"%(t.ps.mean(),t.st.mean()),"| sinon entre %.2f, hors groupe %.2f, score s'il entre %.1f"%(u.en.mean(),1-u.banc.mean(),u[u.en==1].score.mean()))
u=F[(F.ps>=.5)&(F.st==0)]
for q in("Goalkeeper","Defender","Midfielder","Forward"):
    t=u[u.pos==q];z=t[t.en==1].score;print("RES remplaçant",q,len(t),"entre",t.en.mean().round(3),"score",np.percentile(z,[5,10,20,35,50,65,80,90,95]).round(0).tolist() if len(z)>20 else len(z),"écart à la projection",round((z-t[t.en==1].pred).mean(),1))
t=F[F.st==1];print("RES titulaires : biais",(t.score-t.pred).mean().round(2),"MAE",(t.score-t.pred).abs().mean().round(3),"RMSE",round(float(((t.score-t.pred)**2).mean()**.5),3),"corr",np.corrcoef(t.pred,t.score)[0,1].round(4),"| ancien mélange RMSE",round(float(((t.score-t.base2)**2).mean()**.5),3))
for a,b in((0,40),(40,45),(45,50),(50,55),(55,60),(60,65),(65,100)):
    z=t[(t.pred>=a)&(t.pred<b)];print("RES projeté",a,b,len(z),"annoncé %.1f réel %.1f"%(z.pred.mean(),z.score.mean()),"part sous q5..q95",[round(float((z.score<z["q%d"%i]).mean()),3) for i in(0,2,4,6,8)])
