"""NBA, moteur nº 2 : sept saisons de statistiques publiques (sportsdataverse) rejouées match par match.

Avant chaque match, les traits ne regardent que le passé et les absences connues ; les matchs à venir passent par la même fonction.
Sorare fournit les absences et ses projections (depuis novembre 2024), recollées aux joueurs de la base publique.
"""
import numpy as np,collections,math
# vecteur d'un match joué
SV=["pts","orb","drb","ast","stl","blk","tov","tpm","fga","fta","tpa","pf"]
NS=len(SV);IP,IO,ID,IA,IS,IB,IT,I3=range(8);IFGA,IFTA,ITPA,IPF=8,9,10,11
WS=np.array([1,1.2,1.2,1.5,3,3,-2,1,0,0,0,0.])
def points(v):
    r=v[IO]+v[ID];b=sum(z>=10 for z in(v[IP],r,v[IA],v[IS],v[IB]));return float(v@WS)+(b>=2)+(b>=3)
HM=np.array([1.5,3.,6.,12.,30.]);DM=.5**(1/HM)       # demi-vies des minutes et scores
HR=np.array([8.,25.,80.,250.]);DR=.5**(1/HR)             # demi-vies des productions par minute
PRI=np.array([[.44,.025,.095,.13,.035,.012,.06,.06,.36,.09,.16,.075],[.44,.045,.14,.075,.032,.02,.05,.058,.34,.09,.15,.09],[.43,.1,.21,.075,.028,.042,.06,.02,.29,.12,.05,.12]])
class J:
    __slots__="n pos eq mw ms mm2 sc st rs rm h der sai nsa mst vu date1 mu pmn".split()
    def __init__(s,pos):
        s.n=0;s.pos=pos;s.eq=None;s.mw=np.zeros(5);s.ms=np.zeros(5);s.mm2=np.zeros(5);s.sc=np.zeros(5);s.st=np.zeros(5);s.rs=np.zeros((4,NS));s.rm=np.zeros(4)
        s.h=collections.deque(maxlen=45);s.der=None;s.sai=None;s.nsa=0;s.mst=np.zeros((2,2));s.vu=collections.deque(maxlen=12);s.date1=None;s.mu=np.zeros(5);s.pmn=0.
class E:
    def __init__(s):s.ros={};s.der=[];s.pace=np.ones(2)*99.;s.off=114.;s.dfn=114.;s.elo=0.;s.alw=np.ones((3,8));s.alt=np.ones(8);s.n=0;s.sai=None;s.w=0;s.l=0;s.typ=20.
class Monde:
    def __init__(s):s.J={};s.E={};s.lg=dict(pace=99.,ort=114.,pos=PRI[:,:8]*np.array([[95.],[95.],[50.]]),tot=np.array([114,11,33,26,8,5,14,12.5]));s.rep={}
    def eq(s,t):return s.E.setdefault(t,E())
    def base(s,j,d):
        "minutes habituelles quand il joue : récent et saison mélangés, tiré vers peu de minutes si peu de matchs"
        q=s.J.get(j)
        if q is None or q.n==0:return 0.
        w=q.mw[2]+.6*q.mw[4];return (q.ms[2]+.6*q.ms[4]+12*.8)/(w+.8)
    def taux(s,q,k,pr=60.):
        p=PRI[q.pos];lo=(q.rs[3]+p*250)/(q.rm[3]+250);
        return (q.rs[k]+lo*pr)/(q.rm[k]+pr)
    def effectif(s,t,d,maxj=60):return [j for j,v in s.eq(t).ros.items() if (d-v)<=maxj and s.J[j].eq==t]
    def avant(s,d,sa,t,o,dom,dispo,absents,typ=2):
        """d : jour (nombre), dispo : [joueurs disponibles], absents : [joueurs blessés ou au repos] ; renvoie les traits de chaque disponible"""
        T,O=s.eq(t),s.eq(o);lg=s.lg
        base={j:s.base(j,d) for j in list(dispo)+list(absents)}
        # un absent de longue date ne change plus rien : on compare aux absences des derniers matchs du joueur
        pj={}
        for j in dispo:
            q=s.J.get(j);v=list(q.vu) if q else [];w=[.8**i for i in range(len(v))];pj[j]=(sum(a*b for a,b in zip(v[::-1],w))+.6)/(sum(w)+1.2) if q else .2
        att={j:base[j]*pj[j] for j in dispo};tot=sum(att.values()) or 1.;tb=sum(sorted((base[j] for j in dispo),reverse=True)[:10]) or 1.
        ordre=sorted(dispo,key=lambda j:-att[j]);rg={j:i for i,j in enumerate(ordre)}
        AB=frozenset(j for j in absents if base[j]>8);absm=np.zeros(3);abst=np.zeros(NS);abss=0.
        for j in AB:
            q=s.J[j];absm[q.pos]+=base[j];abst+=s.taux(q,1)*base[j];abss+=q.st[3]/max(q.mw[3],1e-6)
        attp=np.zeros(3);usd=0.;usm=0.
        for j in dispo:
            q=s.J.get(j)
            if q:attp[q.pos]+=att[j];r=s.taux(q,1);usd+=att[j]*(r[IFGA]+.44*r[IFTA]+r[IT]);usm+=att[j]
        jt=[x for x in T.der if d-x<30];jo=[x for x in O.der if d-x<30]
        rt=min(8,d-jt[-1]) if jt else 8;ro=min(8,d-jo[-1]) if jo else 8
        pace=T.pace[0]*O.pace[0]/lg["pace"];ec=(T.elo-O.elo)+(2.4 if dom else -2.4) if typ!=9 else 0
        com=dict(dom=int(dom),rt=rt,ro=ro,b2b=int(rt==1),b2bo=int(ro==1),j7=sum(d-x<=7 for x in jt),j4=sum(d-x<=3 for x in jt),pace=pace,opace=O.pace[0],tpace=T.pace[0],odef=O.dfn-lg["ort"],toff=T.off-lg["ort"],ec=ec,aec=abs(ec),
                 absn=len(AB),absm=absm.sum(),abss=abss,tot=tot,tb=tb,ndis=len(dispo),nte=T.n,po=int(typ==3),us_eq=usd/max(usm,1),pct=(T.w+2)/(T.w+T.l+4),opct=(O.w+2)/(O.w+O.l+4),phase=T.w+T.l)
        R=[]
        for j in dispo:
            q=s.J.get(j)
            if q is None or q.n==0:R.append(None);continue
            mw=np.maximum(q.mw,1e-9);m=q.ms/mw;sc=q.sc/mw;st=q.st/mw
            r0,r1,r2=s.taux(q,0,120.),s.taux(q,1,60.),s.taux(q,2,60.);p=q.pos
            f=dict(com);f.update(m1=m[0],m3=m[1],m6=m[2],m12=m[3],m30=m[4],s3=sc[1],s6=sc[2],s12=sc[3],s30=sc[4],st1=st[0],st3=st[1],st12=st[3],sdm=math.sqrt(max(0,q.mm2[3]/mw[3]-m[3]**2)),n=q.n,nsa=q.nsa if q.sai==sa else 0,pos=p,
              mstar=(q.mst[1,0]+m[3]*2)/(q.mst[1,1]+2),mbanc=(q.mst[0,0]+m[3]*2)/(q.mst[0,1]+2),rep=min(60,d-q.der),pj=pj[j],exp=min(3000,d-q.date1),
              base=base[j],att=att[j],part=att[j]/tot*240,rg=rg[j],pf=r1[IPF],pmn=q.pmn)
            L=list(q.h)[-6:]
            f.update(ml=L[-1][0],ml2=L[-2][0] if len(L)>1 else L[-1][0],mmax=max(x[0] for x in L),mmin=min(x[0] for x in L),med=sorted(x[0] for x in L)[len(L)//2])
            # part normale : minutes libérées, en général et à son poste, comparées à ses derniers matchs
            wh=0.;rm=np.zeros(3);rst=np.zeros(NS)
            cw=cm=cs=cst=0.;cw2=cm2=cs2=0.
            meq=0
            for i,x in enumerate(reversed(q.h)):
                k=.88**i;same=x[3]==t
                if same:wh+=k;rm+=k*x[4];rst+=k*x[5]
                if same:
                    # contexte semblable : mêmes absents, pondérés par leurs minutes
                    df=sum(base.get(z,0) or s.base(z,d) for z in x[2]^AB if (z in base) ) 
                    kk=.96**i*math.exp(-df/18.);cw+=kk;cm+=kk*x[0];cs+=kk*x[1];cst+=kk*x[6];meq+=1
            if wh:rm/=wh;rst/=wh
            f.update(meq=meq,cw=cw,cm=(cm+m[2]*.7)/(cw+.7),cs=(cs+sc[2]*.7)/(cw+.7),cst=(cst+st[1]*.7)/(cw+.7))
            f.update(dabs=absm.sum()-rm.sum(),dabp=absm[p]-rm[p],dabv=(absm[max(0,p-1)]+absm[min(2,p+1)])/2-(rm[max(0,p-1)]+rm[min(2,p+1)])/2,
              dusg=(abst[IFGA]+.44*abst[IFTA])-(rst[IFGA]+.44*rst[IFTA]),dreb=abst[ID]+abst[IO]-rst[ID]-rst[IO],dast=abst[IA]-rst[IA],
              attp=attp[p]-att[j],rgp=sum(1 for z in dispo if z!=j and att[z]>att[j] and s.J.get(z) and s.J[z].pos==p))
            al=O.alw[p]*O.alt;v0=r1[:8]*WS[:8];pc=pace/T.pace[0]
            f.update(fp0=float(r0@WS),fp1=float(r1@WS),fp2=float(r2@WS),adv=float((v0*(O.alt-1)).sum()),advp=float((v0*(O.alw[p]-1)).sum()),pc=pc,
              usg=r1[IFGA]+.44*r1[IFTA]+r1[IT],usg0=r0[IFGA]+.44*r0[IFTA]+r0[IT],tpa=r1[ITPA],eff=r1[IP]/max(.05,r1[IFGA]+.44*r1[IFTA]))
            for i,k in enumerate(SV[:8]):f["r_"+k]=r1[i];f["a_"+k]=O.alt[i]
            f["fpx"]=float((v0*O.alt).sum())*pc
            R.append(f)
        return R,(AB,absm,abst)
    def apres(s,d,sa,t,o,L,ctx,pt,po,typ=2):
        """L : [(joueur, poste, minutes, vecteur, titulaire, +/-)] des disponibles, minutes 0 si pas entré"""
        T=s.eq(t);AB,absm,abst=ctx
        if T.sai!=sa:
            T.sai=sa;T.w=T.l=0;T.elo*=.7;T.n=0;T.alw=1+(T.alw-1)*.4;T.alt=1+(T.alt-1)*.4;T.der=[]
            T.off+=.5*(s.lg["ort"]-T.off);T.dfn+=.5*(s.lg["ort"]-T.dfn)
        for j,p,m,v,st,pm in L:
            q=s.J.get(j)
            if q is None:q=s.J[j]=J(p);q.date1=d
            if q.sai!=sa:q.sai=sa;q.nsa=0;q.mw*=.35;q.ms*=.35;q.mm2*=.35;q.sc*=.35;q.st*=.35;q.vu.clear()
            q.pos=p
            if q.eq!=t:q.eq=t;q.vu.clear();q.mst*=.3;q.mw*=.5;q.ms*=.5;q.mm2*=.5;q.sc*=.5;q.st*=.5
            T.ros[j]=d;q.vu.append(m>0)
            if not m>0:continue
            sc=points(v)
            q.mw=q.mw*DM+1;q.ms=q.ms*DM+m;q.mm2=q.mm2*DM+m*m;q.sc=q.sc*DM+sc;q.st=q.st*DM+st
            q.rs=q.rs*DR[:,None]+v;q.rm=q.rm*DR+m;q.mst*=.95;q.mst[int(st)]+=[m,1];q.pmn+=.05*(pm-q.pmn)
            q.n+=1;q.nsa+=1;q.der=d;q.h.append((m,sc,AB,t,absm,abst,st))
        T.der.append(d);T.der=T.der[-12:];T.n+=1
    def fin(s,d,sa,h,a,Lh,La,ph,pa,typ=2):
        "états d'équipe après le match"
        H,A=s.eq(h),s.eq(a);lg=s.lg;S={}
        for t,L in((h,Lh),(a,La)):
            S[t]=sum((v for *_,m,v,st,pm in L if m>0),np.zeros(NS))
        mn=sum(m for _,_,m,*_ in Lh) or 240;pos=.5*sum(S[t][IFGA]+.44*S[t][IFTA]-S[t][IO]+S[t][IT] for t in(h,a));
        if pos<60 or mn<200:return
        pos48=pos*240/mn;k=.07;lg["pace"]+=.004*(pos48-lg["pace"])
        mar=max(-22,min(22,ph-pa));e=mar-(H.elo-A.elo+2.4);H.elo+=.055*e;A.elo-=.055*e
        for t,o,L,p1,p2 in((h,a,Lh,ph,pa),(a,h,La,pa,ph)):
            T,O=s.eq(t),s.eq(o);T.pace[0]+=k*(pos48*lg["pace"]/max(80,O.pace[0])-T.pace[0])
            ort=p1/pos*100;lg["ort"]+=.002*(ort-lg["ort"]);T.off+=k*(ort-O.dfn+lg["ort"]-T.off);O.dfn+=k*(ort-T.off+lg["ort"]-O.dfn)
            st=S[t][:8]*99/pos;lg["tot"]+=.003*(st-lg["tot"]);O.alt+=.05*(np.clip(st/lg["tot"],.4,1.8)-O.alt)
            pp=np.zeros((3,8))
            for j,p,m,v,*_ in L:pp[p]+=v[:8]
            pp*=99/pos;lg["pos"]+=.003*(pp-lg["pos"]);O.alw+=.04*(np.clip(pp/np.maximum(lg["pos"],.5),.3,2.)-O.alw)
            if p1>p2:T.w+=1
            else:T.l+=1

# ---- lecture des deux sources
URL="https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nba_player_boxscores/player_box_%d.parquet"
COL=["points","offensive_rebounds","defensive_rebounds","assists","steals","blocks","turnovers","three_point_field_goals_made","field_goals_attempted","free_throws_attempted","three_point_field_goals_attempted","fouls"]
POS=dict(PG=0,SG=0,G=0,SF=1,PF=1,F=1,C=2);POSO=dict(basketball_guard=0,basketball_forward=1,basketball_center=2)
def telecharge(dos,saisons):
    "les saisons finies une seule fois, celle en cours à chaque passage ; en cas d'échec on garde la dernière copie"
    import os,time,urllib.request
    os.makedirs(dos,exist_ok=True)
    for y in saisons:
        f="%s/box_%d.parquet"%(dos,y)
        if os.path.exists(f) and (y<max(saisons) or time.time()-os.path.getmtime(f)<3600):continue
        for k in range(3):
            try:
                with urllib.request.urlopen(URL%y,timeout=120) as r:b=r.read()
                if len(b)<20000:raise ValueError("fichier trop petit")
                open(f+".tmp","wb").write(b);os.replace(f+".tmp",f);break
            except Exception as e:print("  base publique",y,str(e)[:120]);time.sleep(5)
def _d(x):
    import pandas as pd
    return (pd.Timestamp(x).tz_localize(None).normalize()-pd.Timestamp("2000-01-01")).days
def publics(dos,saisons):
    "une fiche par match : jour, équipes, score, lignes des joueurs"
    import pandas as pd,os
    D=pd.concat([pd.read_parquet("%s/box_%d.parquet"%(dos,y)) for y in saisons if os.path.exists("%s/box_%d.parquet"%(dos,y))],ignore_index=True);D=D[D.season_type.isin([2,3])&D.athlete_id.notna()].copy()
    D["t"]=pd.to_datetime(D.game_date_time,utc=True);D["re"]=D.reason.fillna("").str.upper();D["m"]=pd.to_numeric(D.minutes,errors="coerce").fillna(0.);D["pm"]=pd.to_numeric(D.plus_minus.astype(str).str.replace("+",""),errors="coerce").fillna(0.)
    D["p"]=D.athlete_position_abbreviation.map(POS).fillna(1).astype(int);V=D[COL].fillna(0).values.astype(float);D["i"]=range(len(D));R=[]
    for g,G in D.sort_values("t",kind="stable").groupby("game_id",sort=False):
        h=G[G.home_away=="home"];a=G[G.home_away=="away"]
        if h.empty or a.empty:continue
        z=G.iloc[0];r=dict(g=str(g),t=z.t.timestamp(),d=_d(z.game_date),sa=int(z.season),typ=int(z.season_type),h=int(h.team_id.iloc[0]),a=int(a.team_id.iloc[0]),ph=float(h.team_score.iloc[0]),pa=float(a.team_score.iloc[0]),L={},ab={},src="pub")
        for t,q in((r["h"],h),(r["a"],a)):
            r["L"][t]=[];r["ab"][t]=[]
            for j,n,p,m,st,pm,i,re in zip(q.athlete_id,q.athlete_display_name,q.p,q.m,q.starter,q.pm,q.i,q.re):
                (r["L"][t].append((int(j),p,float(m),V[i],int(bool(st)),pm)) if m>0 or re in("COACH'S DECISION","") else r["ab"][t].append(int(j)))
        R.append(r)
    R.sort(key=lambda r:r["t"]);return R,dict(zip(D.athlete_id.astype(int),D.athlete_display_name))
def _n(x):
    import unicodedata,re
    x=unicodedata.normalize("NFKD",x).encode("ascii","ignore").decode().lower().replace("-"," ").replace("'","").replace(".","")
    return " ".join(w for w in re.sub(r"[^a-z ]"," ",x).split() if w not in("jr","sr","ii","iii","iv"))
def apparie(B,R,noms):
    """recolle les matchs et les joueurs de Sorare à la base publique : par les scores des matchs puis par les feuilles de stats elles-mêmes"""
    from datetime import datetime
    ts=lambda s:datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()
    ix=collections.defaultdict(list)
    for r in R:ix[(r["ph"],r["pa"])].append(r)
    vt=collections.defaultdict(collections.Counter);vj=collections.defaultdict(collections.Counter);M={}
    L=[(g,v,ts(v[0])) for g,v in B["liste"].items() if v[1]=="nba" and v[4] is not None and g in B["feuilles"]]
    for g,v,t in L:
        c=[r for r in ix[(float(v[4]),float(v[5]))] if abs(r["t"]-t)<20*3600]
        if len(c)==1:vt[v[2]][c[0]["h"]]+=1;vt[v[3]][c[0]["a"]]+=1
    T={k:c.most_common(1)[0][0] for k,c in vt.items() if c.most_common(1)[0][1]>=3}
    par=collections.defaultdict(list)
    for r in R:par[(r["h"],r["a"])].append(r)
    for g,v,t in L:
        c=[r for r in par[(T.get(v[2]),T.get(v[3]))] if abs(r["t"]-t)<20*3600]
        if c:
            r=min(c,key=lambda r:abs(r["t"]-t));M[g]=r
            k1=collections.defaultdict(list);k2=collections.defaultdict(list)
            for tt in r["L"]:
                for j,p,m,s,st,pm in r["L"][tt]:
                    if m>0:k1[(tt,)+tuple(int(z) for z in(s[0],s[1]+s[2],s[3],s[4],s[5],s[6],s[7]))].append(j)
            for x in B["feuilles"][g]:
                if x[6] and (x[8] or 0)>0:k2[(T.get(x[1]),)+tuple(int(z or 0) for z in x[9:16])].append(x[0])
            for k,s in k2.items():
                if len(s)==1 and len(k1.get(k,()))==1:vj[s[0]][k1[k][0]]+=1
    P={}
    for s,c in vj.items():
        j,n=c.most_common(1)[0]
        if n>=2 and n>=.6*sum(c.values()):P[s]=j
    # joueurs sans feuille commune : par le nom
    nn=collections.defaultdict(set)
    for j,n in noms.items():nn[_n(n)].add(j)
    pris=set(P.values())
    for g,L_ in B["feuilles"].items():
        for x in L_:
            if x[0] not in P:
                c=nn.get(_n(x[0]),set())-pris
                if len(c)==1:P[x[0]]=next(iter(c));pris|=c
    return T,P,M
def fusion(B,R,noms):
    """matchs publics, avec les absences telles que Sorare les annonçait avant le match, plus les matchs que la base publique n'a pas encore"""
    from datetime import datetime
    T,P,M=apparie(B,R,noms);inv={}
    for g,r in M.items():
        r["so"]=g;H=B["feuilles"][g]
        for sl,t in((B["liste"][g][2],r["h"]),(B["liste"][g][3],r["a"])):
            l=[x for x in H if x[1]==sl]
            if sum((x[4] or 0)>0 for x in l)<7:continue
            di={P.get(x[0],x[0]):x for x in l if (x[4] or 0)>0};L={x[0]:x for x in r["L"][t]}
            # disponibles = ceux que Sorare projetait ; un joueur entré en jeu sans être projeté compte dans l'histoire, pas dans les prévisions
            r.setdefault("dis",{})[t]=[(j,L[j][1] if j in L else POSO.get(x[2],1)) for j,x in di.items()];r["ab"][t]=[P.get(x[0],x[0]) for x in l if not (x[4] or 0)>0];r.setdefault("sl",{}).update({(t,j):x for j,x in di.items()})
    if R:
        der=max(r["t"] for r in R)
        for g,v in B["liste"].items():
            if g in M or g not in B["feuilles"] or v[1]!="nba" or v[2] not in T or v[3] not in T or v[4] is None:continue
            t=datetime.fromisoformat(v[0].replace("Z","+00:00")).timestamp()
            if t<der-5*86400:continue
            r=dict(g=g,so=g,t=t,d=int((t-5*3600)//86400)-10957,sa=R[-1]["sa"],typ=R[-1]["typ"],h=T[v[2]],a=T[v[3]],ph=float(v[4]),pa=float(v[5]),L={},ab={},src="so")
            for sl in(v[2],v[3]):
                l=[x for x in B["feuilles"][g] if x[1]==sl];z=[]
                for x in l:
                    if not x[7]:continue
                    m=float(x[8] or 0) if x[6] else 0.;s=[float(q or 0) for q in x[9:16]]
                    z.append((P.get(x[0],x[0]),POSO.get(x[2],1),m,np.array([s[0],.24*s[1],.76*s[1],s[2],s[3],s[4],s[5],s[6],.78*s[0]+.03*m,.19*s[0],s[6]*2.75,.09*m]),0,0.))
                for i in sorted(range(len(z)),key=lambda i:-z[i][2])[:5]:z[i]=z[i][:4]+(1,0.)
                r["L"][T[sl]]=z;r["ab"][T[sl]]=[P.get(x[0],x[0]) for x in l if not x[7]]
            R.append(r)
        R.sort(key=lambda r:r["t"])
    return T,P
def rejoue(R):
    M=Monde();X=[];K=[]
    for r in R:
        h,a,d,sa,typ=r["h"],r["a"],r["d"],r["sa"],r["typ"];C={}
        for t,o in((h,a),(a,h)):
            L=r["L"][t];lj={x[0]:x for x in L};dis=r.get("dis",{}).get(t) or [(x[0],x[1]) for x in L];ds=[j for j,_ in dis];vu=set(ds)
            ab=[j for j in dict.fromkeys(r["ab"][t]+M.effectif(t,d)) if j in M.J and j not in vu and M.J[j].eq in(t,None)]
            f,ctx=M.avant(d,sa,t,o,t==h,ds,ab,typ);C[t]=(L,ctx)
            for j,y in zip(ds,f):
                if y is None:continue
                z=lj.get(j);m=z[2] if z else 0.;X.append(y);K.append((r.get("so") or r["g"],d,sa,t,o,j,m,points(z[3]) if m>0 else 0.,int(t in r.get("dis",{})),r["g"]))
        M.apres(d,sa,h,a,*C[h],r["ph"],r["pa"],typ);M.apres(d,sa,a,h,*C[a],r["pa"],r["ph"],typ);M.fin(d,sa,h,a,C[h][0],C[a][0],r["ph"],r["pa"],typ)
    import pandas as pd
    return M,pd.DataFrame(X).astype("float32"),pd.DataFrame(K,columns="g d sa t o j m sc so gp".split())
