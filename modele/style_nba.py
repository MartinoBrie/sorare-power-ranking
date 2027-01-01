"""NBA : ce que chaque adversaire laisse faire, pour l'indication de la fiche joueur. Ne change pas la projection.

Mesuré sur 2022-2027 : les intérieurs marquent plus contre une raquette ouverte ou quand le grand d'en face manque, les shooteurs quand on leur laisse des tirs à trois points."""
import collections,os,time,urllib.request
import numpy as np
from . import nba2
URL="https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nba_team_boxscores/team_box_%d.parquet"
NMIN,LIM=12,6      # matchs joués cette saison avant de parler d'une équipe ; les six premières et les six dernières
def raquettes(dos,saisons):
    "points marqués dans la raquette : (match, équipe) -> points"
    import pandas as pd
    os.makedirs(dos,exist_ok=True);R={}
    for y in saisons:
        f="%s/equipe_%d.parquet"%(dos,y)
        if not os.path.exists(f) or y==max(saisons) and time.time()-os.path.getmtime(f)>3600:
            try:
                with urllib.request.urlopen(URL%y,timeout=90) as r:b=r.read()
                if len(b)<20000:raise ValueError("fichier trop petit")
                open(f+".tmp","wb").write(b);os.replace(f+".tmp",f)
            except Exception as e:print("  raquette",y,str(e)[:120])
        if os.path.exists(f):
            d=pd.read_parquet(f,columns=["game_id","team_id","points_in_paint"])
            for g,t,v in zip(d.game_id,d.team_id,pd.to_numeric(d.points_in_paint,errors="coerce")):
                if v==v and t==t:R[(str(g),int(t))]=float(v)
    return R
class Style:
    def __init__(s,H,RA,equipes):
        """H : matchs rejoués dans l'ordre ; deux mesures par équipe, rapportées à la ligue et corrigées des adversaires : raquette, tirs à trois points tentés"""
        s.J={};s.M={};D=collections.defaultdict(lambda:np.ones(2));O=collections.defaultdict(lambda:np.ones(2));SA={};NB=collections.Counter();lg=np.array([48.,36.])
        for r in H:
            sa,d=r["sa"],r["d"];hh,aa=r["h"],r["a"]
            for t in(hh,aa):
                if SA.get(t)!=sa:SA[t]=sa;D[t]=1+(D[t]-1)*.5;O[t]=1+(O[t]-1)*.5;NB[t]=0
                for j,p,m,v,*_ in r["L"][t]:
                    if m>0:
                        u,w=s.J.get(j,(np.zeros(12),0.));s.J[j]=(u*.975+v,w*.975+m);a=s.M.get(j,(0.,0.,0,p));s.M[j]=(a[0]*.85+m,a[1]*.85+1,d,p)
            n=sum(x[2] for x in r["L"][hh])
            if n<200:continue
            for t,o in((hh,aa),(aa,hh)):
                x=np.array([RA.get((r["g"],t),np.nan),sum(y[3][nba2.ITPA] for y in r["L"][t] if y[2]>0)])*240/n;x=np.where(np.isnan(x),lg*O[t]*D[o],x);lg=lg+.003*(x-lg);ra=np.clip(x/lg,.3,2.2)
                e,f=ra/O[t],ra/D[o];D[o]=D[o]+.025*(e-D[o]);O[t]=O[t]+.025*(f-O[t]);NB[o]+=1
        L=[t for t in equipes if NB[t]>=NMIN];s.rg=[{t:i+1 for i,t in enumerate(sorted(L,key=lambda t:-D[t][k]))} for k in(0,1)] if len(L)>=28 else [{},{}]
    def profil(s,j,p):
        "0 slasheur ou meneur, 1 shooteur, 2 grand qui s'écarte, 3 intérieur ; None si on le connaît mal"
        u,m=s.J.get(j,(None,0.));p=s.M[j][3] if j in s.M else p
        if m<250:return None
        q=(u+nba2.PRI[p]*120)/(m+120);grand=p==2 or p==1 and q[1]+q[2]>.215;tir=q[10]/max(q[8],.05)>.42;return(2 if tir else 3)if grand else(1 if tir else 0)
    def grand(s,j):
        "un intérieur important de son équipe : au moins 20 minutes par match"
        m=s.M.get(j);return bool(m) and m[0]/m[1]>=20 and (s.profil(j,m[3]) or 0)>=2
    def dit(s,j,p,o,absents):
        """ce qui est marqué dans ce match pour ce profil : [[code, rang ou nom]] ; r raquette, t trois points, i intérieur absent ; + favorable, - défavorable"""
        y=s.profil(j,p);R=[]
        for k,c,ok in((0,"r",y==3),(1,"t",y==1)):
            g=s.rg[k].get(o);n=len(s.rg[k])
            if ok and g:
                if g<=LIM:R.append([c+"+",g])
                elif g>n-LIM:R.append([c+"-",n-g+1])
        if y is not None and y>=2:R+=[["i+",nom] for z,nom in absents if s.grand(z)][:1]
        return R
