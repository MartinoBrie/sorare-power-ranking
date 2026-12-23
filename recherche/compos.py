import json,time,sys,os,collections;sys.path.insert(0,".")
from modele.bzzoiro import *
from modele import bzzoiro as Z
n=[0];ap=Z.appel
def appel(c,**q): n[0]+=1;return ap(c,**q)
Z.appel=appel
auj=time.strftime("%Y-%m-%d",time.gmtime());fin=time.strftime("%Y-%m-%d",time.gmtime(time.time()+16*86400));L=[l for l in Z.pages("/leagues/") if Z.suivie(l)];ids={l["id"]:l["name"] for l in L};EV={}
for l in L:
    E=Z.pages("/events/",league_id=l["id"],status="finished",date_from=DEBUT,date_to=auj)
    for e in E: EV[str(e["id"])]=[l["id"],e["event_date"],e["home_team_id"],e["away_team_id"],(e.get("home_coach") or {}).get("name"),(e.get("away_coach") or {}).get("name")]
json.dump(EV,open("cache/bz_ev.json","w"));print("RES évènements",len(EV),"avec entraîneur",sum(bool(v[4]) for v in EV.values()),"requêtes",n[0])
c=collections.defaultdict(set)
for v in EV.values(): c[v[2]].add(v[4]);c[v[3]].add(v[5])
print("RES entraîneurs par équipe",collections.Counter(len(x) for x in c.values()))
print("RES clés évènement",list(e)[:60])
vu=0
for lid in (3,5,6,1):
    U=Z.pages("/events/",league_id=lid,status="upcoming",date_from=auj,date_to=fin);U.sort(key=lambda e:e["event_date"]);S=collections.Counter()
    for e in U[:11]:
        r=Z.appel("/events/%s/lineups/"%e["id"]);S[r.get("lineup_status")]+=1
        if not vu:
            print("RES LU",json.dumps(r,ensure_ascii=False)[:5000]);vu=1
        h=(r.get("lineups") or {}).get("home") or {}
        print("RES",ids[lid],e["event_date"][:16],e["home_team"],"-",e["away_team"],r.get("lineup_status"),"confiance",h.get("confidence"),"absents",{k:len(v) for k,v in (r.get("unavailable_players") or {}).items()} if isinstance(r.get("unavailable_players"),dict) else len(r.get("unavailable_players") or []),r.get("updated_at"),"xi",[p.get("name") or p.get("player_name") for p in (h.get("players") or h.get("starters") or h.get("starting_xi") or [])][:11])
    print("RES statuts",ids[lid],len(U),dict(S))
P=sorted((v for v in EV.items() if v[1][0]==6),key=lambda v:v[1][1])[-1]
r=Z.appel("/events/%s/lineups/"%P[0]);print("RES PASSÉ",json.dumps(r,ensure_ascii=False)[:300],"... absents",json.dumps(r.get("unavailable_players"),ensure_ascii=False)[:1200])
s=Z.appel("/teams/%s/squad/"%P[1][2]);x=s if isinstance(s,list) else s.get("players") or s.get("results") or s.get("squad") or [];print("RES EFFECTIF",len(x),json.dumps(x[:2],ensure_ascii=False)[:1500]);print("RES requêtes",n[0])
