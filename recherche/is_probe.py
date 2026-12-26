import sys,os,json,re,urllib.request,urllib.error,itertools,time;sys.path.insert(0,".")
import sorare_collecte as S
K=os.environ["SORARE_API_KEY"].strip()
def raw(q):
    time.sleep(.4);r=urllib.request.Request(S.URL,json.dumps({"query":q}).encode(),{"content-type":"application/json","user-agent":"outil-perso-sorare/1","APIKEY":K})
    try:return json.load(urllib.request.urlopen(r,timeout=60))
    except urllib.error.HTTPError as e:
        b=e.read().decode("utf8","replace")
        try:return json.loads(b)
        except Exception:return {"errors":[{"message":b[:200]}]}
def val(n,q):
    d=raw(q);print("RES",n,json.dumps(d.get("data"))[:700] if d.get("data") else "NON "+str([e["message"] for e in d.get("errors",[])])[:300],flush=True)
U='{user(slug:"martinobrie"){%s}}'
LI="nodes{__typename ... on TaskLineup{id aasmState score step{target}}}"
for sp,r in(("FOOTBALL","common"),("NBA","common"),("FOOTBALL","limited")):val("liste %s %s"%(sp,r),U%("boardsLineups(sport:%s,mode:CAREER,rarity:%s,first:6){%s}"%(sp,r,LI)))
for sp in("FOOTBALL","NBA"):
    val("sans rareté "+sp,U%("boardsLineups(sport:%s,mode:CAREER,first:6){%s}"%(sp,LI)));val("board "+sp,U%("setBoard(sport:%s,mode:CAREER){__typename id steps{__typename id level target state}}"%sp))
val("args",U%"boardsLineups(zz:1){__typename}");val("mode",U%"boardsLineups(sport:FOOTBALL,mode:ZZZ,first:2){__typename}");val("args set",U%"setBoard(zz:1){__typename}");val("args boards",U%"boards(zz:1){__typename}")
A=["","my","user","current","live","active","last","latest","open","ongoing","best","recent","upcoming","started","in progress","past","previous","all","submitted","published"];B=["lineup","lineups","task lineup","task lineups","attempt","attempts","appearances","task","tasks","so5 lineup","so5 lineups","card slots","composition","cards","entry","entries","participation","progress","run","completion","claim","board lineup","board lineups","step lineup","career lineup","squad lineup","solo lineup"]
def cc(s):
    w=s.split();return w[0]+"".join(x.capitalize() for x in w[1:])
N=sorted({cc((a+" "+b).strip()) for a in A for b in B}|{"engagedIn","lockedIn","lockedUntil","unavailableReason","usage","inUse","taskEligibility","lineupsPaginated","userLineups","highlightedLineup","featuredLineup","result","results","score","currentScore","cardsInLineups","engagement","boardsLineupsPaginated","boardsCurrentLineups","boardsLiveLineups","arcadeLineups","soloLineups","boardLineup","boardsLineup","boardsAppearances"})
d=raw(U%" ".join("%s{__typename}"%x for x in N[:25]));print("RES brut",len(d.get("errors",[])),json.dumps(d.get("errors"))[:900])
for r in("common","limited"):
    for m in("CAREER","SQUAD"):val("boards %s %s"%(r,m),U%("boards(sport:FOOTBALL,mode:%s,rarities:[%s]){__typename id ... on CareerBoard{so5Competition{slug} steps{target state}}}"%(m,r)))
def champs(nom,t):
    bon,vu=set(),{}
    for i in range(0,len(N),25):
        L=N[i:i+25];d=raw(t%" ".join("%s{__typename}"%x for x in L));E=[e["message"] for e in d.get("errors",[])];manque=set()
        for m in E:
            q=re.match(r"Field '(\w+)' doesn't exist on type '(\w+)'(.*)",m)
            if q:
                manque.add(q[1])
                for z in re.findall(r"`(\w+)`",q[3]):vu[z]=q[2]
            else:print("RES   ",nom,m[:200])
        if manque or not E:bon|=set(L)-manque
    print("RES",nom,"existent",sorted(bon),"| suggérés",vu,flush=True)
