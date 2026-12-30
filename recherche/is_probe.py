import sys,os,json,urllib.request,urllib.error,re,collections,time
sys.path.insert(0,".")
def raw(q,**v):
    t=time.time();r=urllib.request.Request("https://api.sorare.com/graphql",json.dumps({"query":q,"variables":v}).encode(),{"content-type":"application/json","user-agent":"outil-perso-sorare/1","APIKEY":os.environ["SORARE_API_KEY"].strip()})
    try:j=json.load(urllib.request.urlopen(r,timeout=60));c=200
    except urllib.error.HTTPError as e:c=e.code;j=e.read()[:1500].decode(errors="replace")
    return c,j,round(time.time()-t,1)
PAS="steps{level target state}";EQ="nodes{... on TaskLineup{id aasmState cancelledAt score step{target} board{... on CareerBoard{so5Competition{slug}}} taskAppearances{captain position score brut:score(withBonus:false) card{slug} game{date statusTyped}}}}"
def q(s,r):return "query($s:String!){user(slug:$s){%s:boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:%s,first:20){%s}}}"%(s,r,EQ)
for n,qq in(("complet","query($s:String!){user(slug:$s){setBoard(sport:FOOTBALL,mode:CAREER){%s} c:boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:common,first:20){%s} boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){... on CareerBoard{so5Competition{slug} %s}} l:boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:limited,first:20){%s}}}"%(PAS,EQ,PAS,EQ)),("commun",q("c","common")),("limited",q("l","limited"))):
    c,j,t=raw(qq,s="martinobrie");print("RES",n,c,t,"s",str(j.get("errors") if isinstance(j,dict) else j)[:500])
    u=((j.get("data") or {}).get("user") if isinstance(j,dict) else None) or {}
    for k in"cl":
        for x in (u.get(k) or {}).get("nodes",[]):
            if x and x.get("aasmState") in("READY","CANCELLED"):print("RES  ",k,x["aasmState"],(x.get("board") or {}).get("so5Competition"),"palier",(x.get("step") or {}).get("target"),"total>0",(x.get("score") or 0)>0,[((a.get("game") or {}).get("date","")[5:16],(a.get("game") or {}).get("statusTyped"),"pts" if (a["score"] or 0)>0 else a["score"]) for a in x["taskAppearances"]])
