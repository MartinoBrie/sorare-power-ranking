import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,t,f=lambda r:r,l=1500,**v):
    try:r=api(t,**v);print("RES ok",n,json.dumps(f(r),ensure_ascii=False)[:l],flush=True);return r
    except BaseException as e:print("RES non",n,str(e)[:420],flush=True)


B="query($s:String!){so5{so5Leaderboard(slug:$s){%s}}}"
for lb in("26-29-dec-2026-seasonal-england-in_season_england_rare","26-29-dec-2026-seasonal-england-in_season_england_limited"):
    r=api(B%"displayedTypedRules{key descriptions{title}}",s="football-"+lb)["so5"]["so5Leaderboard"]["displayedTypedRules"]
    for x in r:print("RES regle",lb[-7:],x["key"],[d["title"] for d in x["descriptions"]])
U='userFixtureResults(userSlug:"martinobrie"){so5LeaderboardContenders{nodes{so5Leaderboard{slug} so5Lineup{%s}}}}'
def Q(fx,f):return api('query{so5{so5Fixture(slug:"%s"){%s}}}'%(fx,U%f))["so5"]["so5Fixture"]["userFixtureResults"]["so5LeaderboardContenders"]["nodes"]
FP="football-18-22-dec-2026"
for f in("score(withBonus:false)","bonus","playerGameScore{score}","so5Score{score}","anyGame{date}","game{date}","anyPlayer{slug}","sub","substitute","bench","index","rawScore","anyPlayerGameStats{anyGame{date}}"):
    try:n=Q(FP,"so5Appearances{%s}"%f);print("RES ok",f,json.dumps(n[0]["so5Lineup"]["so5Appearances"][:2])[:200])
    except BaseException as e:print("RES non",f,str(e)[30:200])
for f in("so5Subs{id}","subs{id}","substitutes{id}","benchAppearances{id}","cancelledAt","hidden","rewardMultiplier","so5SubAppearances{id}"):
    try:n=Q(FP,f);print("RES eq ok",f,json.dumps(n[0]["so5Lineup"])[:200])
    except BaseException as e:print("RES eq non",f,str(e)[30:200])
fx=[x["slug"] for x in api('query{so5{so5Fixtures(sport:FOOTBALL,first:40){nodes{slug}}}}')["so5"]["so5Fixtures"]["nodes"]]
for f in fx[3:]:
    try:n=Q(f,"bonuses{key bonusBasisPoints} so5Rankings{score} so5Appearances{captain score status anyCard{power rarityTyped} brut:score(withBonus:false)}")
    except BaseException as e:print("RES x",f,str(e)[:200]);break
    for x in n:
        A=x["so5Lineup"]["so5Appearances"];b={y["key"]:y["bonusBasisPoints"] for y in x["so5Lineup"]["bonuses"]};print("RES eq",x["so5Leaderboard"]["slug"][-44:],b,x["so5Lineup"]["so5Rankings"][0]["score"] if x["so5Lineup"]["so5Rankings"] else None,"somme",round(sum(a["score"] or 0 for a in A),2),[(a["brut"],round(a["score"],2),a["anyCard"]["power"],int(a["captain"])) for a in A if a["brut"]][:4],flush=True)
r=api("query($s:[String!]){players(slugs:$s){l10:averageScore(type:LAST_TEN_PLAYED_SO5_AVERAGE_SCORE) l5:averageScore(type:LAST_FIVE_SO5_AVERAGE_SCORE)}}",s=["corentin-tolisso","bukayo-saka","ousmane-dembele","erling-haaland"]);print("RES l10",r)
r=api("query{user(slug:\"martinobrie\"){cards(first:20,sport:FOOTBALL,rarities:[rare]){nodes{power grade inSeasonEligible seasonYear}}}}");print("RES rares",r["user"]["cards"]["nodes"][:8])
