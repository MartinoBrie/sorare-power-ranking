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

N=[]
for k in range(4):
    c,j,tt=raw(q("id aasmState "+"taskAppearances{position score brut:score(withBonus:false) card{slug} game{date statusTyped}}",8),s="martinobrie");print("RES lecture",k,c,tt)
    if c==200 and not j.get("errors"):N=[x for x in j["data"]["user"]["l"]["nodes"] if x["aasmState"]=="READY"];break
ids=[x["id"] for x in N];print("RES type id",re.sub(r"[0-9a-f]{6,}","*",ids[0]) if ids else None)
if ids:
    for n,qq in(("node",'{node(id:"%s"){__typename}}'%ids[0]),("nodes",'{nodes(ids:["%s"]){__typename}}'%ids[0]),("taskLineup",'{taskLineup(id:"%s"){id}}'%ids[0]),("nodeT",'{node(id:"TaskLineup:%s"){__typename}}'%ids[0]),("cards.lineups",'{anyCard(slug:"%s"){taskLineups{id}}}'%N[0]["taskAppearances"][0]["card"]["slug"])):
        c,j,tt=raw(qq);print("RES",n,c,tt,str(j)[:260])
P=collections.defaultdict(list)
for x in N:
    for a in x["taskAppearances"]:P[a["position"]].append((a["card"]["slug"],a))
for o,L in P.items():
    c,j,tt=raw("query($c:[String!]!){anyCards(slugs:$c){slug anyPlayer{playerGameScores(last:6,position:%s){score anyGame{date statusTyped}} anyFutureGameStats(first:4){... on PlayerGameStats{anyGame{date statusTyped}}}}}}"%o,c=[s for s,_ in L])
    if c!=200 or j.get("errors"):print("RES scores",o,c,tt,str(j)[:300]);continue
    V={x["slug"]:x["anyPlayer"] for x in j["data"]["anyCards"]};ok=0;et=collections.Counter()
    for s,a in L:
        g=next((g for g in V[s]["playerGameScores"] if g and g["anyGame"]["date"]==a["game"]["date"]),None);et[(a["game"]["statusTyped"],g and g["anyGame"]["statusTyped"])]+=1;ok+=abs((g["score"] if g else 0 or 0)-(a["brut"] or 0))<.05
    print("RES scores",o,tt,"s","identiques",ok,"/",len(L),dict(et))
