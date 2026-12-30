import sys,os,json,urllib.request,urllib.error,re,collections,time
sys.path.insert(0,".")
def raw(q,**v):
    t=time.time();r=urllib.request.Request("https://api.sorare.com/graphql",json.dumps({"query":q,"variables":v}).encode(),{"content-type":"application/json","user-agent":"outil-perso-sorare/1","APIKEY":os.environ["SORARE_API_KEY"].strip()})
    try:j=json.load(urllib.request.urlopen(r,timeout=60));c=200
    except urllib.error.HTTPError as e:c=e.code;j=e.read()[:1500].decode(errors="replace")
    return c,j,round(time.time()-t,1)
PAS="steps{level target state}";EQ="nodes{... on TaskLineup{id aasmState cancelledAt score step{target} board{... on CareerBoard{so5Competition{slug}}} taskAppearances{captain position score brut:score(withBonus:false) card{slug} game{date statusTyped}}}}"

B="$s:String!"
def q(sel,n=20,r="limited"):return "query($s:String!){user(slug:$s){l:boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:%s,first:%d){nodes{... on TaskLineup{%s}}}}}"%(r,n,sel)
A="captain position score card{slug} game{date statusTyped}"
T=[("ids20","id aasmState",20),("ids4","id aasmState",4),("sans joueurs","id aasmState cancelledAt score step{target} board{... on CareerBoard{so5Competition{slug}}}",20),("sans score total","id aasmState step{target}",20),
("cartes seules 4","id taskAppearances{captain position card{slug}}",4),("jeu 4","id taskAppearances{game{date statusTyped}}",4),("score 4","id taskAppearances{score}",4),("brut 4","id taskAppearances{score(withBonus:false)}",4),("total 4","id score",4),("cartes+jeu 20","id aasmState taskAppearances{captain position card{slug} game{date statusTyped}}",20),("tout sans scores 8","id aasmState step{target} taskAppearances{captain position card{slug} game{date statusTyped}}",8)]
for n,s,k in T:
    c,j,t=raw(q(s,k),s="martinobrie")
    L=((((j.get("data") or {}).get("user") or {}).get("l") or {}).get("nodes") or []) if isinstance(j,dict) else []
    print("RES",n,c,t,"s",len(L),collections.Counter(x.get("aasmState") for x in L if x),str(j.get("errors"))[:200] if isinstance(j,dict) and j.get("errors") else "")
c,j,t=raw("query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){... on CareerBoard{so5Competition{slug} %s}}}}"%PAS,s="martinobrie");print("RES paliers",c,t)
