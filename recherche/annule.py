import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
B='{user(slug:"martinobrie"){boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:%s,first:12){nodes{... on TaskLineup{id aasmState %s}}}}}'
def q(f,r="limited"):return api(B%(r,f))["user"]["boardsLineups"]["nodes"]
N=q("cancelledAt score step{target} board{... on CareerBoard{so5Competition{slug}}} taskAppearances{captain position score score2:score(withBonus:false) card{slug} game{date statusTyped}}")
for x in N:
    A=x["taskAppearances"];noms=[n for n in("doku","fernandes","wirtz","jacquet","ouattara","hecke","dewsbury","raya","degaard") if any(n in a["card"]["slug"] for a in A)]
    print("RES",x["id"][-6:],x["aasmState"],(x.get("board") or {}).get("so5Competition",{}).get("slug"),x["step"]["target"],"annulée",x["cancelledAt"],"score>0",bool(x["score"]),noms if x["aasmState"] in("READY","CANCELLED") else "",[(a["position"][:3],a["captain"],a["game"]["date"][5:16],a["game"]["statusTyped"],a["score"] is not None and a["score"]>0) for a in A])
for f in("draft","submittedAt","index","position","attempt","number","rank","slot","startedAt","validatedAt","confirmedAt","startDate","endDate","readyAt","date","state","name","hidden","livesUsed","life","streak","canCancel","cancellable","myCancellable","locked","taskable{__typename}","user{slug}","aasmEvents","finishedAt","completedAt","cardsLockedUntil","unlockedAt","availableAt","so5Fixture{slug}"):
    try:print("RES ok",f,json.dumps([x.get(f.split("{")[0]) for x in q(f)])[:300])
    except BaseException as e:
        m=str(e)
        if "Did you mean" in m or "doesn't exist" not in m:print("RES non",f,m[:260])
for f in("lives","livesCount","maxLineups","lineupsCount","remainingLineups","lineupsCap","maxLineupsCount","availableLineupsCount","lineups{id}","taskLineups{id}","currentLineups{id}","activeLineups{id}","period","startDate","endDate","resetAt","nextResetAt","expiresAt","streak","attemptsCount","remainingAttempts","maxAttempts"):
    try:print("RES tableau ok",f,json.dumps(api('{user(slug:"martinobrie"){boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){... on CareerBoard{%s}}}}'%f))[:330])
    except BaseException as e:
        m=str(e)
        if "Did you mean" in m or "doesn't exist" not in m:print("RES tableau non",f,m[:260])
