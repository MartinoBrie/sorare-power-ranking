import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip());U="martinobrie"
def q(n,t,f=lambda u:u):
    try:r=api(t,s=U);print("RES ok",n,json.dumps(f(r["user"]),ensure_ascii=False)[:900],flush=True)
    except BaseException as e:print("RES non",n,str(e)[:260],flush=True)
for sp in("FOOTBALL","NBA"):
    q("arcade "+sp,"query($s:String!){user(slug:$s){setBoard(sport:%s,mode:CAREER){__typename steps{level target state}}}}"%sp)
    q("arcade mes "+sp,"query($s:String!){user(slug:$s){setBoard(sport:%s,mode:CAREER){steps{level myLineups{__typename id}}}}}"%sp)
    for m in("CAREER","SQUAD"):q("eq sans rareté %s %s"%(sp,m),"query($s:String!){user(slug:$s){boardsLineups(sport:%s,mode:%s,first:20){totalCount nodes{__typename id}}}}"%(sp,m))
    for r in("common","unique","super_rare"):q("eq %s %s"%(sp,r),"query($s:String!){user(slug:$s){boardsLineups(sport:%s,mode:CAREER,rarity:%s,first:20){nodes{__typename id}}}}"%(sp,r))
q("mode","query($s:String!){user(slug:$s){boardsLineups(sport:FOOTBALL,mode:XXX,first:2){nodes{id}}}}")
q("args","query($s:String!){user(slug:$s){boardsLineups{nodes{id}}}}")
q("mystep","query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){... on CareerBoard{so5Competition{slug} myCurrentStep{level target state}}}}}")
q("pro toutes","query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){... on CareerBoard{so5Competition{slug} steps{target state}}}}}")
q("app","query($s:String!){user(slug:$s){boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:limited,first:3){nodes{__typename ... on TaskLineup{id aasmState score cancellable:updatable step{state} taskAppearances{captain position score brut:score(withBonus:false) card{slug power assetId} game{date statusTyped}}}}}}}",lambda u:[{**n,"taskAppearances":[{k:v for k,v in a.items() if k!="card"} for a in n["taskAppearances"]]} for n in u["boardsLineups"]["nodes"]])
