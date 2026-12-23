import os,json,sys;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip());U="martinobrie"
def q(n,t,**v):
    try:r=api(t,**v);return r
    except BaseException as e:print("RES",n,"ERREUR",str(e)[:400],flush=True)
C="engineConfiguration{activeClubs averageScores boost captain collection differentNationalities grade lineup multiGameScoreAggregator player positionStacks positions sameActiveClub scarcity season specialEditionCard specialEditionCards xpMultiplier}"
r=q("pro","query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){title steps{level %s displayedTypedRules{__typename key descriptions{title}}}}}}"%C,s=U)
if r:
    for b in r["user"]["boards"][:2]:
        for k in(0,5):x=b["steps"][k];print("RES pro",b["title"],k,json.dumps({a:c for a,c in x["engineConfiguration"].items() if c not in(None,{},[])})[:1500],[(y["key"],[d["title"] for d in y["descriptions"]]) for y in x["displayedTypedRules"]])
for sp in("FOOTBALL","NBA"):
    r=q("arcade","query($s:String!){user(slug:$s){setBoard(sport:%s,mode:CAREER){steps{level %s displayedTypedRules{__typename key descriptions{title}}}}}}"%(sp,C),s=U)
    if r:x=r["user"]["setBoard"]["steps"][5];print("RES arcade",sp,json.dumps({a:c for a,c in x["engineConfiguration"].items() if c not in(None,{},[])})[:1500],[(y["key"],[d["title"] for d in y["descriptions"]]) for y in x["displayedTypedRules"]])
r=q("bonus","query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){title ... on CareerBoard{bonuses{key title bonusBasisPoints maxBonusBasisPoints description}}}}}",s=U)
if r:print("RES bonus",json.dumps(r["user"]["boards"][:3],ensure_ascii=False)[:1800])
# comment un total est réellement calculé : équipes terminées, sans noms
for sp,ra in(("FOOTBALL","limited"),("FOOTBALL","common"),("NBA","common")):
    r=q("lineups "+sp+ra,"query($s:String!){user(slug:$s){boardsLineups(sport:%s,mode:CAREER,rarity:%s,first:20){nodes{... on TaskLineup{aasmState score bonusPoints bonuses{key bonusBasisPoints} step{level target} taskAppearances{index captain bonus bonusPoints score brut:score(withBonus:false) card{power} }}}}}}"%(sp,ra),s=U)
    if not r:continue
    N=r["user"]["boardsLineups"]["nodes"];print("RES équipes",sp,ra,len(N))
    for n in N[:12]:
        A=n["taskAppearances"];print("RES  ",n["aasmState"],"total",n["score"],"bonus",n["bonusPoints"],[(b["key"],b["bonusBasisPoints"]) for b in n["bonuses"]],"palier",n["step"] and n["step"]["target"],"|",[(round(a["brut"],2),round(a["score"],2),a["bonus"],a["captain"],(a["card"] or {}).get("power")) for a in A])
