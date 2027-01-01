"""NBA : correction des minutes, puis du score, quand le cinq de départ d'une équipe est confirmé.

Ne joue que sur ce que le modèle ignorait : un remplaçant qui débute, un titulaire laissé sur le banc, et leur effet sur les autres."""
import datetime as D,json,urllib.request
from zoneinfo import ZoneInfo
import numpy as np
C=["tit","sur","st1","st3","st12","base","m3","m12","pos","n","p","mi","ppm","entre","sort","ecart"]
P=dict(objective="l2",learning_rate=.03,num_leaves=8,min_child_samples=120,feature_fraction=.6,bagging_fraction=.8,bagging_freq=1,lambda_l2=20,verbose=-1,num_threads=4)
def traits(X,g,tit,p,mi):
    "g : équipe et match de chaque ligne ; tit : 1 s'il débute, 0 sinon ; p, mi : projection et minutes avant correction"
    import pandas as pd
    Y=X[["st1","st3","st12","base","m3","m12","pos","n"]].astype(float).reset_index(drop=True);Y["tit"]=np.asarray(tit,float);Y["sur"]=Y.tit-Y.st3.fillna(0);Y["p"]=np.asarray(p,float);Y["mi"]=np.asarray(mi,float);Y["ppm"]=Y.p/Y.mi.clip(lower=6)
    g=np.asarray(g,object);h=Y.pos.fillna(1).astype(int).values;e=Y.sur.clip(lower=0);s=(-Y.sur).clip(lower=0)
    Y["entre"]=e.groupby([g,h]).transform("sum")-e;Y["sort"]=s.groupby([g,h]).transform("sum")-s;Y["ecart"]=Y.sur.abs().groupby(g).transform("sum")-Y.sur.abs();return Y[C]
def apprend(Y,dm,graines=3):
    "dm : ce qu'il manquait à des minutes prévues à l'aveugle"
    import lightgbm as lgb
    return [lgb.train({**P,"seed":q},lgb.Dataset(Y,dm),200) for q in range(graines)]
def corrige(R,Y):
    """minutes et points à ajouter. Le score suit les minutes, mieux que corrigé directement (vérifié sur 42 000 matchs de joueurs, six périodes sur six).
    Seuls bougent les joueurs dont le rôle surprend, et ceux du même poste ; les hausses sont réduites de 15 %, elles étaient un peu trop belles."""
    m=sum(q.predict(Y) for q in R)/len(R);ok=Y.tit.notna()&((Y.sur.abs()>=.5)|(Y.entre>=.5)|(Y.sort>=.5));m=np.where(ok,np.clip(m,-15,15),0.)
    s=np.clip(Y.p/Y.mi.clip(lower=8),.3,1.6).values*m;return m,np.where(s>0,.85*s,s)

# ---- cinq publiés par la NBA, environ une demi-heure avant chaque match
ET=ZoneInfo("America/New_York");URL="https://stats.nba.com/js/data/leaders/00_daily_lineups_%s.json"
EQ=dict(ATL="atlanta-hawks",BOS="boston-celtics",BKN="brooklyn-nets",CHA="charlotte-hornets",CHI="chicago-bulls",CLE="cleveland-cavaliers",DAL="dallas-mavericks",DEN="denver-nuggets",DET="detroit-pistons",GSW="golden-state-warriors",HOU="houston-rockets",IND="indiana-pacers",LAC="la-clippers",LAL="los-angeles-lakers",MEM="memphis-grizzlies",MIA="miami-heat",MIL="milwaukee-bucks",MIN="minnesota-timberwolves",NOP="new-orleans-pelicans",NYK="new-york-knicks",OKC="oklahoma-city-thunder",ORL="orlando-magic",PHI="philadelphia-76ers",PHX="phoenix-suns",POR="portland-trail-blazers",SAC="sacramento-kings",SAS="san-antonio-spurs",TOR="toronto-raptors",UTA="utah-jazz",WAS="washington-wizards")
def lire(effectifs,jours=None):
    """effectifs : {équipe: {joueur: nom affiché}} -> {(équipe, jour à New York): {joueur: 1 ou 0}}, pour les cinq confirmés dont au moins quatre noms sont reconnus ; et un compte rendu"""
    from .blesses import net
    n=D.datetime.now(ET);R={};info=[];cle=lambda x:" ".join(w for w in net(x).split() if w not in("jr","sr","ii","iii","iv"))
    for j in jours or [n.date()]:
        try:
            with urllib.request.urlopen(urllib.request.Request(URL%j.strftime("%Y%m%d"),headers={"User-Agent":"sorare-power-ranking (projet perso)"}),timeout=25) as r:G=json.load(r).get("games") or []
        except Exception as e:info.append("%s : %s"%(j,str(e)[:60]));continue
        for g in G:
            for c in("homeTeam","awayTeam"):
                q=g.get(c) or {};t=EQ.get(q.get("teamAbbreviation"));L=[p for p in q.get("players") or [] if p.get("position")];st={p.get("lineupStatus") for p in L}
                if not t or t not in effectifs or len(L)!=5 or st!={"Confirmed"}:info.append("%s %s"%(q.get("teamAbbreviation"),"/".join(sorted(map(str,st))) or "vide"));continue
                N={cle(v):s for s,v in effectifs[t].items()};vu=set();flou=set()
                for p in L:
                    x=cle(p.get("playerName") or "%s %s"%(p.get("firstName"),p.get("lastName")));s=N.get(x)
                    if not s:   # nom écrit autrement : même nom de famille et même initiale, un seul candidat
                        z=[v for k,v in N.items() if k.split()[-1:]==x.split()[-1:] and k[:1]==x[:1]];s=z[0] if len(z)==1 else None
                    if s:vu.add(s)
                    else:flou|={v for k,v in N.items() if k.split()[-1:]==x.split()[-1:]}   # on ne dira rien de ses homonymes
                if len(vu)<4:info.append("%s noms reconnus %d/5"%(q.get("teamAbbreviation"),len(vu)));continue
                R[(t,j.isoformat())]={s:int(s in vu) for s in effectifs[t] if s in vu or s not in flou}
    return R,info
