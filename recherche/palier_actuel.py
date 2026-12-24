import sys,os,json,re;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip());U="martinobrie"
def q(n,t):
    try:r=api(t,s=U);return r
    except BaseException as e:print("RES non",n,str(e)[:230],flush=True)
B="query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){__typename ... on CareerBoard{so5Competition{slug} %s}}}}"
def pl(r):return [b for b in r["user"]["boards"] if (b.get("so5Competition") or {}).get("slug")=="seasonal-england"]
for f in("title","status","state","aasmState","currentLevel","currentStep{level target}","level","livesCount","lives","remainingLives","attemptsLeft","myLineups{id}","userProgress","progress","startDate","endDate","lineups{nodes{id}}","steps{level target}","steps{level completed}","steps{level status}","steps{level aasmState}","steps{level state}","steps{level current}","steps{level locked}","steps{level claimed}","steps{level lineup{aasmState score}}","steps{level lineups{aasmState score}}","steps{level bestLineup{score}}","steps{level completedAt}","steps{level myLineups{score}}","steps{level tasks{id}}","steps{level lives}"):
    r=q(f,B%f)
    if r:print("RES ok",f,json.dumps(pl(r)[:1],ensure_ascii=False)[:420],flush=True)
for ra in("limited","rare","common"):
    r=q("eq "+ra,"query($s:String!){user(slug:$s){boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:%s,first:50){nodes{... on TaskLineup{aasmState score board{title ... on CareerBoard{so5Competition{slug}}} step{level target} taskAppearances{captain score game{date}}}}}}}"%ra)
    if r:
        for x in r["user"]["boardsLineups"]["nodes"]:print("RES équipe",ra,(x["board"].get("so5Competition") or {}).get("slug") or x["board"]["title"],x["step"],x["aasmState"],x["score"],[(a["game"]or{}).get("date","")[:16] for a in x["taskAppearances"]],flush=True)
