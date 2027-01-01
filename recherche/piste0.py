"""NBA : nouvelles informations tirées du détail des matchs, connues avant chaque match"""
import json,sys,time,warnings,os,pickle,collections,urllib.request,math;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import nba2
U="https://github.com/sportsdataverse/sportsdataverse-data/releases/download/";LOC=os.environ.get("LOC");t0=time.time();AN=range(2021,2028)
def prend(u,f):
    if not os.path.exists(f):urllib.request.urlretrieve(U+u,f)
    return f
dd="/tmp/sdv";os.makedirs(dd,exist_ok=True)
if LOC:
    os.makedirs("cachel/pub",exist_ok=True);nba2.telecharge("cachel/pub",AN);H,noms=nba2.publics("cachel/pub",AN);H=H[-int(LOC):];M,X,K=nba2.rejoue(H);S=None
else:
    B=json.load(open("cache/nba.json"));nba2.telecharge("cache/pub",AN);H,noms=nba2.publics("cache/pub",AN);T,P,tard=nba2.fusion(B,H,noms);S=nba2.projections(B,P,tard);M,X,K=nba2.rejoue(H)
print("RES lignes",X.shape,round(time.time()-t0),"s",flush=True)
# ---------- détail des matchs
ZP=np.array([.66,.43,.42,.385,.355]);ZV=np.array([2,2,2,3,3.])   # près du cercle, courte, mi-distance, coin, face
PB={}   # match -> joueur -> dict ; et le match lui-même
def lit(y,garde):
    C=["game_id","type_text","text","period_number","start_game_seconds_remaining","away_score","home_score","scoring_play","score_value","team_id","home_team_id","shooting_play","points_attempted","coordinate_x_raw","coordinate_y_raw","shooter_player_id","assist_player_id","rebound_player_id","sub_in_player_id","sub_out_player_id","block_player_id","steal_player_id","turnover_player_id","foul_player_id","home_team_spread","game_spread_available","order_index","clock_minutes","clock_seconds"]
    d=pd.read_parquet(prend("espn_nba_pbp/play_by_play_%d.parquet"%y,f"{dd}/play_by_play_{y}.parquet"),columns=C);d["game_id"]=d.game_id.astype(str);d=d[d.game_id.isin(garde)];d=d.sort_values(["game_id","order_index"],kind="stable")
    for g,G in d.groupby("game_id",sort=False):yield g,G
def un(G,r):
    eq={j:t for t in r["L"] for j,_,m,*_ in r["L"][t] if m>0};box={j:m for t in r["L"] for j,_,m,*_ in r["L"][t]}
    per=G.period_number.values.astype(int);ck=pd.to_numeric(G.clock_minutes,errors="coerce").fillna(0).values*60+pd.to_numeric(G.clock_seconds,errors="coerce").fillna(0).values
    f=lambda c:np.nan_to_num(G[c].values.astype(float)).astype(np.int64)
    sh,as_,rb,si,so,bk,st,tv,fo=[f(c+"_player_id") for c in("shooter","assist","rebound","sub_in","sub_out","block","steal","turnover","foul")]
    ty=G.type_text.fillna("").values;sv=f("score_value");sp=G.scoring_play.fillna(False).values.astype(bool);pa=f("points_attempted");xr=G.coordinate_x_raw.values.astype(float);yr=G.coordinate_y_raw.values.astype(float);hs=f("home_score");aw=f("away_score")
    A=collections.defaultdict(lambda:dict(z=np.zeros(5),zm=np.zeros(5),ft=0,ftm=0,asd=0,t=0.,ng=0.,cl=0.,h1=0.,fpng=0.,fr=0));ST=[];Tng=Tcl=0.;fau=collections.Counter()
    for q in range(1,per.max()+1):
        ix=np.where(per==q)[0]
        if not len(ix):continue
        # cinq de début de période : ceux qu'on voit agir ou sortir avant d'être entrés
        ent=set();deb={t:[] for t in r["L"]}
        for i in ix:
            if "Substitution" in ty[i]:
                a,b=si[i],so[i]
                if b in eq and b not in ent and b not in deb[eq[b]]:deb[eq[b]].append(b)
                ent.add(a)
            elif "echnical" not in ty[i]:
                for p in(sh[i],as_[i],rb[i],bk[i],st[i],tv[i],fo[i]):
                    if p in eq and p not in ent and p not in deb[eq[p]]:deb[eq[p]].append(p)
        cur={}
        for t in deb:
            l=deb[t][:5]
            if len(l)<5:
                av=([j for j,_,m,_,s,_ in r["L"][t] if s and m>0] if q==1 else list(prec.get(t,())))
                l+= [p for p in av if p not in l][:5-len(l)]
            cur[t]=set(l)
        dur=720 if q<=4 else 300;tp=dur;buf=collections.defaultdict(lambda:[0.,0.])
        def ferme(a,b,mar,cur,buf):
            nonlocal Tng,Tcl
            dt=max(0,a-b);gar=(q==4 and abs(mar)>=18 and a<=600) or (q==4 and abs(mar)>=24) or (q==3 and abs(mar)>=32) or q>4;clo=q==4 and a<=360 and abs(mar)<=10
            if not gar:Tng+=dt
            if clo:Tcl+=dt
            for t in cur:
                for p in cur[t]:
                    z=A[p];z["t"]+=dt
                    if not gar:z["ng"]+=dt;z["fpng"]+=buf[p][0] if p in buf else 0
                    if clo:z["cl"]+=dt
                    if q<=2:z["h1"]+=dt
                ST.append((t,frozenset(cur[t]),dt,{p:tuple(buf[p]) for p in cur[t] if p in buf}))
        mar=0
        for i in ix:
            c=min(ck[i],tp) if ck[i]<=dur else tp
            if "Substitution" in ty[i]:
                a,b=si[i],so[i];t=eq.get(a) or eq.get(b)
                if t is None:continue
                if c<tp or buf:ferme(tp,c,mar,cur,buf);tp=c;buf=collections.defaultdict(lambda:[0.,0.])
                cur={k:set(v) for k,v in cur.items()};cur[t].discard(b)
                if a in eq and len(cur[t])<5:cur[t].add(a)
                continue
            mar=hs[i]-aw[i];p=sh[i];F="Free Throw" in ty[i]
            if p in eq and (F or pa[i]>0):
                if F:A[p]["ft"]+=1;A[p]["ftm"]+=sp[i];buf[p][1]+=.44
                else:
                    di=math.hypot(xr[i]-25,yr[i]);rim=any(k in ty[i] for k in("Layup","Dunk","Tip","Putback"))
                    z=(3 if abs(xr[i]-25)>=21 and yr[i]<9 else 4) if pa[i]==3 else(0 if rim or di<4.5 else 1 if di<11 else 2);A[p]["z"][z]+=1;A[p]["zm"][z]+=sp[i];buf[p][1]+=1
                    if sp[i] and as_[i] in eq:A[p]["asd"]+=1
                if sp[i]:buf[p][0]+=sv[i]+(pa[i]==3)
            if sp[i] and as_[i] in eq:buf[as_[i]][0]+=1.5
            if rb[i] in eq:buf[rb[i]][0]+=1.2
            if bk[i] in eq:buf[bk[i]][0]+=3
            if st[i] in eq:buf[st[i]][0]+=3
            if tv[i] in eq:buf[tv[i]][0]-=2;buf[tv[i]][1]+=1
            if fo[i] in eq and "echnical" not in ty[i]:
                fau[fo[i]]+=1;n=fau[fo[i]]
                if (q==1 and n==2) or (q==2 and n==3 ) or (q==3 and n==4) or (q==4 and n==5 and ck[i]>240):A[fo[i]]["fr"]=1
        ferme(tp,0,mar,cur,buf);prec=cur
    s=G.iloc[0];spd=float(s.home_team_spread) if bool(s.game_spread_available) and s.home_team_spread==s.home_team_spread else np.nan
    e=[abs(A[j]["t"]/60-box[j]) for j in eq if j in A];return dict(A={j:dict(v) for j,v in A.items()},ST=ST,Tng=Tng,Tcl=Tcl,sp=spd),e
HG={r["g"]:r for r in H};ER=[]
for y in AN:
    n=0
    if LOC and y<2026:continue
    for g,G in lit(y,set(HG)):
        try:PB[g],e=un(G,HG[g]);ER+=e;n+=1
        except Exception as x:
            if LOC:raise
            print("RES match illisible",g,repr(x)[:80])
    print("RES saison",y,n,round(time.time()-t0),"s écart de minutes médian",round(float(np.median(ER)),2) if ER else None,"p90",round(float(np.quantile(ER,.9)),2) if ER else None,flush=True)
# ---------- lieux
V=dict(Atlanta=(33.8,-84.4,-5,1),Boston=(42.4,-71.1,-5,0),Brooklyn=(40.7,-74,-5,0),Charlotte=(35.2,-80.8,-5,.7),Chicago=(41.9,-87.7,-6,.6),Cleveland=(41.5,-81.7,-5,.6),Dallas=(32.8,-96.8,-6,.4),Denver=(39.7,-105,-7,5.3),Detroit=(42.3,-83,-5,.6),Houston=(29.8,-95.4,-6,0),Indianapolis=(39.8,-86.2,-5,.7),Inglewood=(33.9,-118.3,-8,0),Memphis=(35.1,-90,-6,.3),Miami=(25.8,-80.2,-5,0),Milwaukee=(43,-87.9,-6,.6),Minneapolis=(45,-93.3,-6,.8),Orlando=(28.5,-81.4,-5,0),Philadelphia=(39.9,-75.2,-5,0),Phoenix=(33.4,-112.1,-7,1.1),Portland=(45.5,-122.7,-8,0),Sacramento=(38.6,-121.5,-8,0),Toronto=(43.6,-79.4,-5,.3),Washington=(38.9,-77,-5,0))
V.update({"Los Angeles":(34,-118.3,-8,.3),"New Orleans":(30,-90.1,-6,0),"New York":(40.8,-74,-5,0),"Oklahoma City":(35.5,-97.5,-6,1.2),"San Antonio":(29.4,-98.4,-6,.6),"San Francisco":(37.8,-122.4,-8,0),"Salt Lake City":(40.8,-111.9,-7,4.2),"Tampa":(27.9,-82.5,-5,0),"Las Vegas":(36.1,-115.2,-8,2)})
LI={}
for y in AN:
    d=pd.read_parquet(prend("espn_nba_schedules/nba_schedule_%d.parquet"%y,f"{dd}/nba_schedule_{y}.parquet"))
    for g,c in zip(d.game_id.astype(str),d.venue_address_city):LI[g]=V.get(c)
km=lambda a,b:111*math.hypot(a[0]-b[0],(a[1]-b[1])*math.cos(math.radians((a[0]+b[0])/2)))
# ---------- lecture dans l'ordre
SOI={} if S is None else dict(zip(S.index,S.so.values));DM=.5**(1/np.array([3.,12.,40.]));OUT={};J={};EQ={};OO=collections.defaultdict(dict);HI={};OPP=collections.defaultdict(lambda:np.zeros(2))
W8=nba2.WS[:8]
def pj():return dict(w=np.zeros(3),t=np.zeros(3),xp=np.zeros(3),pt=np.zeros(3),ng=np.zeros(3),h1=np.zeros(3),fn=np.zeros(3),tn=np.zeros(3),cl=np.zeros(2),der=(0.,0.,0),z=np.zeros(5),zm=np.zeros(5),f3=[0.,0.],ab=np.zeros(3),wab=0.,bs=[0.,0.],bm=[0.,0.],mso=[0.,0.],eq=None,asd=[0.,0.])
mb=collections.defaultdict(lambda:[0.,0.,0,None,None])  # minutes habituelles, dernier jour, équipe, saison
def duo(t,sa,j,Ab):
    "ce que j produit en plus par 36 minutes quand ces joueurs ne sont pas sur le terrain"
    q=OO[t].get(j)
    if q is None or q[0]!=sa or q[1][0]<12000:return np.zeros(3)
    T,F,Us=q[1];o=np.zeros(3)
    for k in Ab:
        on=q[2].get(k)
        if on is None:continue
        a=T-on[0]
        if a<6000 or on[0]<6000:continue
        r=a/(a+24000.);o[0]+=r*((F-on[1])/a-F/T)*2160;o[1]+=r*((Us-on[2])/a-Us/T)*2160;o[2]+=a/T
    return o
NV=["t_xp3","t_xp12","t_xp40","t_ch3","t_ch12","t_rim","t_trois","t_asd"]+["m_ng3","m_ng12","m_ng40","m_h3","m_h12","m_fp12","m_fin","m_dng","m_df","m_dg"]+["a_fp","a_us","a_n","a_dfp","a_dus"]+["b_so","b_min","b_dso","b_n"]+["c_ec","c_abs"]+["v_km","v_km7","v_tz","v_alt","v_h"]+["h_r","h_n"]+["o_tit"]+["o_min"]
vide=[np.nan]*len(NV)
for r in H:
    g,d,sa=r["g"],r["d"],r["sa"];hh,aa=r["h"],r["a"];pb=PB.get(g);lieu=LI.get(g);AB_={}
    for t,o in((hh,aa),(aa,hh)):
        L=r["L"][t];lj={x[0]:x for x in L};dis=r.get("dis",{}).get(t) or [(x[0],x[1]) for x in L];ds=set(j for j,_ in dis)
        Ab=[k for k in set(r["ab"][t])|{k for k in mb if mb[k][3]==t and mb[k][4]==sa and d-mb[k][2]<45} if k not in ds and mb[k][3]==t and mb[k][1]>0 and mb[k][0]/mb[k][1]>=14];AB_[t]=Ab
        e=EQ.setdefault(t,dict(pos=None,tr=[]));x=[np.nan]*5
        if lieu:
            k=km(e["pos"],lieu) if e["pos"] else 0.;x=[k,k+sum(z for q,z in e["tr"] if d-q<=7),(lieu[2]-e["pos"][2]) if e["pos"] else 0.,lieu[3],(r["t"]/3600+lieu[2])%24]
        for j,p in dis:
            q=J.get(j);f=[]
            if q is None or q["w"][2]<=0:f+=[np.nan]*18
            else:
                tt=np.maximum(q["t"],1e-6)/60;tn=max(q["tn"][1],1e-6)/60;z=q["z"].sum() or 1;w=np.maximum(q["w"],1e-9);ng=q["ng"]/w
                f+=list(q["xp"]/tt*30)+[(q["pt"][0]-q["xp"][0])/(tt[0]+30)*30,(q["pt"][1]-q["xp"][1])/(tt[1]+30)*30,q["z"][0]/z,(q["z"][3]+q["z"][4])/z,(q["asd"][0]+2)/(q["asd"][1]+4)]
                f+=list(ng)+[q["h1"][0]/w[0]*2,q["h1"][1]/w[1]*2,q["fn"][1]/tn*30 if tn>20 else np.nan,(q["cl"][0]+.6)/(q["cl"][1]+2),q["der"][0],q["der"][1],q["der"][2]]
            a=duo(t,sa,j,Ab);b=q["ab"]/max(q["wab"],1e-9) if q and q["eq"]==t and q["wab"]>0 else np.zeros(3);f+=list(a)+[a[0]-b[0],a[1]-b[1]]
            so=SOI.get((r.get("so") or g,j),np.nan)
            f+=([q["bs"][0]/(q["bs"][1]+4),q["bm"][0]/(q["bm"][1]+4),so-(q["mso"][0]/q["mso"][1]),q["bs"][1]] if q and q["mso"][1]>0 else [np.nan]*4)
            s=pb["sp"] if pb else np.nan;s=s if t==hh else -s;f+=[s,abs(s)]+x;h=HI.get((j,o));f+=[h[0]/(h[1]+5) if h else 0.,h[1] if h else 0.]
            z=lj.get(j);f+=[float(bool(z and z[4])),float(z[2]) if z else 0.];OUT[(g,t,j)]=f
    # mise à jour
    for t,o in((hh,aa),(aa,hh)):
        e=EQ[t]
        if lieu:
            if e["pos"]:e["tr"]=[z for z in e["tr"] if d-z[0]<9]+[(d,km(e["pos"],lieu))]
            e["pos"]=lieu
        for j,p,m,v,st,pm in r["L"][t]:
            if not m>0:continue
            b=mb[j]
            if b[3]!=t or b[4]!=sa:b[0]*=.4;b[1]*=.4
            b[0]=b[0]*.85+m;b[1]=b[1]*.85+1;b[2:]=[d,t,sa];q=J.setdefault(j,pj());sc=nba2.points(v);fx=float(v[:8]@W8)
            # écart à son niveau par minute : pour l'historique contre cet adversaire
            tp=q["t"][2]/60
            if tp>150 and "fb" in q:
                h=HI.setdefault((j,o),[0.,0.]);h[0]=h[0]*.9+(fx-q["fb"][0]/q["fb"][1]*m);h[1]=h[1]*.9+1
            fb=q.setdefault("fb",[0.,1e-6]);fb[0]=fb[0]*.975+fx;fb[1]=fb[1]*.975+m
            so=SOI.get((r.get("so") or g,j))
            if so==so and so:q["bs"]=[q["bs"][0]*.93+(sc-so),q["bs"][1]*.93+1];q["bm"]=[q["bm"][0]*.93+(sc/m-so/max(b[0]/b[1],8))*10,q["bm"][1]*.93+1];q["mso"]=[q["mso"][0]*.8+so,q["mso"][1]*.8+1]
            a=pb["A"].get(j) if pb else None
            if a is None or pb["Tng"]<1200:continue
            z,zm=a["z"],a["zm"];pc=(q["zm"]+ZP*np.array([60,60,60,120,200.]))/(q["z"]+np.array([60,60,60,120,200.]));pf=(q["f3"][0]+39)/(q["f3"][1]+50)
            xp=float((z*ZV*pc).sum()+a["ft"]*pf+z[3]*pc[3]+z[4]*pc[4]);rp=float(v[0]+v[7]);q["z"]=q["z"]*.99+z;q["zm"]=q["zm"]*.99+zm;q["f3"]=[q["f3"][0]*.99+a["ftm"],q["f3"][1]*.99+a["ft"]];q["asd"]=[q["asd"][0]*.96+a["asd"],q["asd"][1]*.96+zm.sum()]
            ng=a["ng"]/pb["Tng"]*48
            if q["w"][2]>0:q["der"]=(ng-q["ng"][1]/q["w"][1],a["fr"],m-ng)
            for c,y in(("w",1.),("t",a["t"]),("xp",xp),("pt",rp),("ng",ng),("h1",a["h1"]/60),("fn",a["fpng"]),("tn",a["ng"])):q[c]=q[c]*DM+y
            if pb["Tcl"]>60:q["cl"]=q["cl"]*.9+[a["cl"]/pb["Tcl"],1]
            a_=duo(t,sa,j,AB_[t])
            if q["eq"]!=t:q["eq"]=t;q["ab"]=np.zeros(3);q["wab"]=0.
            q["ab"]=q["ab"]*.85+a_;q["wab"]=q["wab"]*.85+1
    if pb:
        for t,l,dt,bu in pb["ST"]:
            D=OO[t]
            for j in l:
                q=D.get(j)
                if q is None or q[0]!=sa:q=D[j]=[sa,np.zeros(3),{}]
                b=bu.get(j,(0.,0.));w=np.array([dt,b[0],b[1]]);q[1]+=w
                for k in l:
                    if k!=j:
                        z=q[2].get(k)
                        if z is None:q[2][k]=w.copy()
                        else:z+=w
Y=pd.DataFrame([OUT.get((g,t,j)) or vide for g,t,j in zip(K.gp,K.t,K.j)],columns=NV).astype("float32");print("RES traits",Y.shape,round(time.time()-t0),"s");print("RES manquants",Y.isna().mean().round(2).to_dict())
pl=K.m>0;print("RES lien au score, à minutes habituelles égales",{c:round(float(Y[c][pl].corr((K.sc-X.fp1*X.base)[pl],method="spearman")),3) for c in NV})
mg={r["g"]:r["ph"]-r["pa"] for r in H};q=pd.DataFrame([(pb["sp"],mg[g]) for g,pb in PB.items()]);print("RES sens de la cote",round(float(q[0].corr(q[1])),3))
if not LOC:os.makedirs("banqueN",exist_ok=True);pickle.dump((X,K,S,Y),open("banqueN/piste.pkl","wb"))
