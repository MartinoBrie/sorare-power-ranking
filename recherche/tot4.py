"""Sans palier : total de points réellement marqué, meilleure somme « si tous débutent » contre somme attendue avec risque de banc"""
import sys;sys.path.insert(0,"recherche");sys.argv=["x","1","0.06"]
src=open("recherche/tot2.py").read();src=src[:src.index("def une(a)")];exec(src)
mb=[float((a*b).sum()) for a,b in BA];print("RES score attendu si non titulaire",np.round(mb,1).tolist());rg=np.random.default_rng(3);R=[]
for s in SEM:
    t=E[E["sem"]==s].drop_duplicates("slug");t=t[t.ps>=.25]
    for mode in("arcade","pro"):
        for _ in range(400):
            I=t.index.values
            if mode=="pro":I=I[(E.comp[I]==rg.choice(t.comp.unique())).values]
            I=rg.choice(I,min(len(I),int(rg.integers(60,320) if mode=="arcade" else rg.integers(25,110))),replace=False);bo=rg.choice([1.,1.05,1.1,1.15,1.2,1.3],len(I),p=[.3,.3,.2,.1,.07,.03]);inn=(rg.random(len(I))>.12)*1;d=E.loc[I];ps=d.ps.values.clip(.01,.985);k=d.k.values;v=d.pred.values;sc=np.where(d.minsPlayed>0,d.score,0.).astype(float);z=v*0
            for mi in(.6,.4):
                w=np.where(ps>=mi)[0]
                if min(np.bincount(k[w],minlength=4))<2:continue
                o=[]
                for val in(v,ps*v+(1-ps)*np.array(mb)[k]):
                    D_=departs(k[w],val[w],z[w],bo[w],w,inn[w],mode=="arcade",(0,))
                    if D_ is None:break
                    L=D_[0][0];c=D_[1][0];o.append(sum(sc[w[i]]*(bo[w[i]]+.5*(j==c)) for j,i in enumerate(L)))
                if len(o)==2:R.append((s,mode,mi,*o))
B=pd.DataFrame(R,columns=["s","mode","mi","a","b"]);B["d"]=B.b-B.a
for (m,mi),t in B.groupby(["mode","mi"]):g=t.groupby("s").d.mean();print("RES",m,mi,len(t),"réel site %.1f avec risque %.1f"%(t.a.mean(),t.b.mean()),"gain %+.2f ± %.2f"%(g.mean(),1.96*g.std()/len(g)**.5),"semaines gagnées",(g>0).sum(),"/",len(g),"| très gros totaux (90e centile) %.0f -> %.0f"%(t.a.quantile(.9),t.b.quantile(.9)))
