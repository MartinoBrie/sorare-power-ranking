import os, json, urllib.request, collections
def q(query, v=None):
    r = urllib.request.Request("https://api.sorare.com/graphql", json.dumps({"query": query, "variables": v or {}}).encode(), {"Content-Type": "application/json", "APIKEY": os.environ["SORARE_API_KEY"]})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: return {"http": e.code, "corps": e.read()[:500].decode()}
print("COMPTE", json.dumps(q('{ user(slug:"martinobrie"){ cardsCount f: cardCounts(sport: FOOTBALL){ common customSeries limited rare superRare unique total } } }')))
def tout(args):
    a, o = None, []
    while 1:
        d = q('query($a:String){ user(slug:"martinobrie"){ cards(first:50, after:$a%s){ pageInfo{hasNextPage endCursor} nodes{ slug rarityTyped seasonYear inSeasonEligible sealed sport anyPlayer{slug} cardEditionName } } } }' % args, {"a": a})
        if not d.get("data"): print(args, json.dumps(d)[:400]); return o
        c = d["data"]["user"]["cards"]; o += c["nodes"]
        if not c["pageInfo"]["hasNextPage"]: return o
        a = c["pageInfo"]["endCursor"]
A = tout(", sport: FOOTBALL"); B = tout(", sport: FOOTBALL, rarities:[limited,rare]"); C = tout("")
for n, l in (("foot", A), ("foot lim+rare", B), ("tout", C)):
    print(n, len(l), len({c["slug"] for c in l}), collections.Counter((c["sport"], c["rarityTyped"]) for c in l), "scellées", sum(bool(c["sealed"]) for c in l), "sans joueur", sum(not c["anyPlayer"] for c in l))
print(collections.Counter((c["rarityTyped"], c["seasonYear"], c["inSeasonEligible"]) for c in A if c["rarityTyped"] not in ("limited", "rare")))
