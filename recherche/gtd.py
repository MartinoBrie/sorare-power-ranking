"""Un joueur annoncé incertain ou probable joue-t-il vraiment ? Rapports officiels de la NBA contre feuilles de match."""
import sys,time,io,re,collections,pickle,datetime as D,urllib.request;sys.path.insert(0,".")
import numpy as np,pandas as pd,pypdf
from modele import blesses,nba2
import glob
AN=range(2026,2028);nba2.telecharge("cache/pub",AN);P=pd.concat([pd.read_parquet("cache/pub/box_%d.parquet"%y) for y in AN],ignore_index=True);P=P[P.athlete_id.notna()&P.season_type.isin([2,3])].copy();P["m"]=pd.to_numeric(P.minutes,errors="coerce").fillna(0);P["j"]=pd.to_datetime(P.game_date).dt.strftime("%Y-%m-%d");noms=dict(zip(P.athlete_id.astype(int),P.athlete_display_name));J=sorted(P.j.unique());J=[x for x in J if x>="2026-10-20"]+[x for x in J if "2025-12-20"<=x<"2026-04-10"][::2]
def lit(j,h):
    d=D.datetime.fromisoformat(j)
    for f in("%Y-%m-%d_"+h+"_30PM","%Y-%m-%d_"+h+"PM","%Y-%m-%d_"+h+"_15PM"):
        try:
            time.sleep(.5);b=urllib.request.urlopen(urllib.request.Request("https://ak-static.cms.nba.com/referee/injury/Injury-Report_"+d.strftime(f)+".pdf",headers={"User-Agent":"sorare-power-ranking (projet perso)"}),timeout=30).read();return " ".join(p.extract_text().replace("\n"," ") for p in pypdf.PdfReader(io.BytesIO(b)).pages)
        except Exception:pass
E=pd.read_pickle("banqueN/E.pkl");E["jj"]=E.d;px=E.set_index(["d","j"])[["pred","sc","m"]];px=px[~px.index.duplicated()];R=[];ko=0
for j in J:
    t=lit(j,"05")
    if not t:ko+=1;continue
    blesses.texte=lambda t=t:(D.datetime.now(),t)
    S,_=blesses.lire(noms);G=P[P.j==j];jo=dict(zip(G.athlete_id.astype(int),G.m));d=(pd.Timestamp(j)-pd.Timestamp("2000-01-01")).days
    for (a,dj),s in S.items():
        if dj==j and a in jo:v=px.loc[(d,a)] if (d,a) in px.index else None;R.append((j,a,s,jo[a]>0,jo[a],*(v.values if v is not None else (np.nan,)*3)))
R=pd.DataFrame(R,columns=["j","a","s","joue","m","pred","sc","m2"]);print("RES rapports lus",len(J)-ko,"sur",len(J),"lignes",len(R))
for s,t in R.groupby("s"):
    u=t[t.joue&t.pred.notna()];print("RES",s,len(t),"jouent %.3f"%t.joue.mean(),"| cette saison %.3f (%d)"%(t[t.j>="2026-10"].joue.mean(),(t.j>="2026-10").sum()),"| s'ils jouent :",len(u),"projeté %.1f réel %.1f"%(u.pred.mean(),u.sc.mean()) if len(u) else "")
