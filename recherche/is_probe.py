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


for k in range(4):
    c,j,tt=raw(q("aasmState score taskAppearances{captain score brut:score(withBonus:false) card{power inSeasonEligible}}",8),s="martinobrie");print("RES",c,tt)
    if c==200 and not j.get("errors"):break
n=ok=0
for x in j["data"]["user"]["l"]["nodes"]:
    if x["aasmState"]!="READY":continue
    S=0
    for a in x["taskAppearances"]:
        b=a["brut"] or 0;v=b*(float(a["card"]["power"])+(.5 if a["captain"] else 0));S+=v
        if b>0:n+=1;ok+=abs(v-a["score"])<.06
    print("RES total ecart",round(abs(S-(x["score"] or 0)),2))
print("RES formule exacte",ok,"/",n)
