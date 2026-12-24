import sys,pickle,time,warnings;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from modele.modele import *
t0=time.time();d=pickle.load(open("cache/etat.pkl","rb"))[0];M=d[(d.dom==1)&d.club&(d.comp!="friendlies")&d.lf.notna()].drop_duplicates("gid").rename(columns={"eq":"hn","adv":"an"}).copy();M["jour"]=M.date.dt.date;R=[]
for t in pd.date_range("2026-02-01","2026-12-10",freq="14D"):
    f=forces(M,t.date(),90,1,("lf","la"))
    for h,(a,b) in enumerate(((0,7),(7,14),(14,28))):
        for x in M[(M.jour>=(t+pd.Timedelta(days=a)).date())&(M.jour<(t+pd.Timedelta(days=b)).date())&M.comp.isin(GRANDS)].itertuples():
            try:u,v=f(x.hn,x.an)
            except KeyError:continue
            R+=[(h,u,x.lf),(h,v,x.la)]
R=np.array(R,float)
for h in(0,1,2):
    r=R[R[:,0]==h];a,b=np.log(r[:,1]),np.log(r[:,2]);p,c=np.polyfit(a,b,1);e=r[:,1]>2.2;print("RES horizon",h,len(r),"pente %.3f"%p,"corr %.3f"%np.corrcoef(a,b)[0,1],"écart-type erreur %.3f"%np.std(b-a),"écart-type forces %.3f cotes %.3f"%(a.std(),b.std()),"gros favoris annoncés %.2f cotes %.2f"%(r[e,1].mean(),r[e,2].mean()))
