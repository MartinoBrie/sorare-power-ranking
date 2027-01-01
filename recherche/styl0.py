"""NBA : style des adversaires, connu avant chaque match"""
import json,sys,time,warnings,os,pickle,collections,urllib.request;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import nba2
t0=time.time();B=json.load(open("cache/nba.json"));AN=range(2021,2028);nba2.telecharge("cache/pub",AN);H,noms=nba2.publics("cache/pub",AN);T,P,tard=nba2.fusion(B,H,noms);S=nba2.projections(B,P,tard);M,X,K=nba2.rejoue(H)
print("RES lignes",X.shape,"dernier jour",(pd.Timestamp("2000-01-01")+pd.Timedelta(days=int(K.d.max()))).date(),round(time.time()-t0),"s",flush=True)
# points marqués dans la raquette, par équipe
PT={}
for y in AN:
    try:
        u="https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nba_team_boxscores/team_box_%d.parquet"%y;f="/tmp/t%d.parquet"%y;urllib.request.urlretrieve(u,f);d=pd.read_parquet(f)
        if y==2021:print("RES colonnes équipe",[c for c in d.columns if "paint" in c or "fast" in c or "second" in c])
        for g,t,v in zip(d.game_id,d.team_id,pd.to_numeric(d.points_in_paint,errors="coerce")):
            if v==v:PT[(str(g),int(t))]=float(v)
    except Exception as e:print("RES raquette",y,repr(e)[:150])
print("RES raquette connue",len(PT))
I=nba2;SVN=["p2","tpa","tpm","fta","orb","drb","ast","stl","blk","tov","raq","fg_rate"];N=len(SVN)
def styl(v,paint):  # v : somme des lignes d'une équipe
    return np.array([v[0]-3*v[7]-.78*v[9],v[10],v[7],v[9],v[1],v[2],v[3],v[4],v[5],v[6],paint,(v[8]-v[10])/max(v[8],1)*100.])
LG=np.array([56,36,13,22,11,33,26,8,5,14,48,58.])
D=collections.defaultdict(lambda:np.ones((2,N)));O=collections.defaultdict(lambda:np.ones((2,N)));SA={};KK=np.array([[.07],[.025]])
TY=("meneur_slasheur","shooteur","intérieur_ecarte","intérieur")
R=collections.defaultdict(lambda:[np.zeros((4,4)),np.zeros(4)])  # résidus par profil : total, points, rebonds, 3 points
J={};AB=collections.defaultdict(lambda:np.zeros(4));OUT={}
def taux(j,p):
    s,m=J.get(j,(np.zeros(12),0.));return (s+nba2.PRI[p]*120)/(m+120)
def typ(r,p):
    big=p==2 or r[1]+r[2]>.215;sh=r[10]/max(r[8],.05)>.42;return (2 if sh else 3) if big else (1 if sh else 0)
MN=collections.defaultdict(lambda:[0.,0.,0,None,1]);W8=nba2.WS[:8]
for r in H:
    d,sa=r["d"],r["sa"];hh,aa=r["h"],r["a"];n48=sum(x[2] for x in r["L"][hh]) or 240
    for t in(hh,aa):
        if SA.get(t)!=sa:
            SA[t]=sa;D[t]=1+(D[t]-1)*.5;O[t]=1+(O[t]-1)*.5;R[t][0]*=.4;R[t][1]*=.4
    dis={t:(r.get("dis",{}).get(t) or [(x[0],x[1]) for x in r["L"][t]]) for t in(hh,aa)};F={}
    for t in(hh,aa):  # force des présents et absents de l'équipe t (vue par son adversaire)
        ds=set(j for j,_ in dis[t]);a=np.zeros(4);q=np.zeros(4);qm=1e-6
        for j in set(r["ab"][t])|{j for j in MN if MN[j][3]==t and d-MN[j][2]<40 and j not in ds}:
            z=MN.get(j)
            if z is None or z[3]!=t or j in ds or d-z[2]>60:continue
            m=z[0]/max(z[1],1e-6)
            if m>12:u=taux(j,z[4]);a+=[m,m*(z[4]==2 or u[1]+u[2]>.215),m*(u[1]+u[2]),m*u[5]]
        for j,p in dis[t]:
            z=MN.get(j)
            if z:m=z[0]/max(z[1],1e-6);u=taux(j,p);q+=m*np.array([u[1],u[2],u[5],u[4]]);qm+=m
        F[t]=(a,a-AB[t],q/qm*48)
    for t,o in((hh,aa),(aa,hh)):
        dv,of=D[o],O[o];rs=R[o][0]/(R[o][1][:,None]+500.);a,da,q=F[o]
        for j,p in dis[t]:
            u=taux(j,p);y=typ(u,p);p2=u[0]-3*u[7]-.78*u[9];c=np.array([p2,0,3*u[7],.78*u[9],1.2*u[1],1.2*u[2],1.5*u[3],3*u[4],3*u[5],-2*u[6],0,0]);f=[]
            f+=[y]+list(rs[y]*30)                              # ce que son profil fait de plus ou de moins contre cet adversaire
            f+=[30*float(c@(dv[0]-1)),30*float(c@(dv[1]-1))]   # ses propres points de fantasy, stat par stat, contre cette défense
            f+=[30*p2*(dv[1][10]-1),30*3*u[7]*(dv[1][1]-1),30*p2*(dv[1][11]-1),30*1.2*u[2]*(of[1][11]-1),30*1.2*(u[1]+u[2])*(of[1][1]-1),30*3*u[5]*(of[1][10]-1),30*3*u[4]*(of[1][9]-1),30*1.2*u[2]*(of[1][4]-1)]
            f+=list(dv[1][[0,1,3,4,5,10,11]])+list(of[1][[0,1,4,5,9,10,11,8]])
            f+=[a[0],a[1],da[0],da[1],da[2],da[3],30*1.2*(u[1]+u[2])*da[1]/48,p2*30*da[3]]+list(q)
            OUT[(r["g"],t,j)]=f
    # mise à jour
    if n48<200:continue
    Z={t:styl(sum((x[3] for x in r["L"][t] if x[2]>0),np.zeros(12)),PT.get((r["g"],t),np.nan)) for t in(hh,aa)}
    for t in(hh,aa):
        z=Z[t]*np.where(np.arange(N)==11,1,240/n48);Z[t]=np.where(np.isnan(z),np.nan,z)
    for t,o in((hh,aa),(aa,hh)):
        x=np.where(np.isnan(Z[t]),LG*O[t][1]*D[o][1],Z[t]);LG+=.003*(x-LG);ra=np.clip(x/LG,.3,2.2)
        do=ra/O[t][1];oo=ra/D[o][1];D[o]=D[o]+KK*(do-D[o]);O[t]=O[t]+KK*(oo-O[t]);AB[t]+=.08*(F[t][0]-AB[t])
        R[o][0]*=.96;R[o][1]*=.96
        for j,p,m,v,st,pm in r["L"][t]:
            if not m>0:continue
            s,mm=J.get(j,(np.zeros(12),0.))
            if mm>200:
                u=taux(j,p);y=typ(u,p);e=v-u*m
                R[o][0][y]+=[float(e[:8]@W8),e[0],e[1]+e[2],3*e[7]];R[o][1][y]+=m
            J[j]=(s*.975+v,mm*.975+m);z=MN[j];z[0]=z[0]*.85+m;z[1]=z[1]*.85+1;z[2]=d;z[3]=t;z[4]=p
NOM=["type","rt","rp","rr","r3","dv0","dv1","raq","tpa","inte","rebrat","longs","ctr","inter","oreb"]+["d_"+SVN[i] for i in(0,1,3,4,5,10,11)]+["o_"+SVN[i] for i in(0,1,4,5,9,10,11,8)]+["ab","abb","dab","dabb","dabr","dabk","xreb","xraq","qo","qd","qb","qs"]
v=[OUT.get((g,t,j)) for g,t,j in zip(K.gp,K.t,K.j)];vide=[np.nan]*len(NOM);Y=pd.DataFrame([x or vide for x in v],columns=["y_"+n for n in NOM]).astype("float32")
print("RES traits",Y.shape,"manquants",round(float(Y.y_dv1.isna().mean()),4),round(time.time()-t0),"s")
os.makedirs("banqueN",exist_ok=True);pickle.dump((X,K,S,Y),open("banqueN/styl.pkl","wb"))
n=lambda t:next((x for x in [None]),None);NB=[0]
# à quoi ressemblent les équipes aujourd'hui ?
E_=pd.DataFrame({t:D[t][1] for t in D if SA[t]==max(SA.values())},index=SVN).T;print("RES écart entre équipes (défense, lent)",E_.std().round(3).to_dict())
