import os, json, urllib.request, collections
def q(query, v=None):
    r = urllib.request.Request("https://api.sorare.com/graphql", json.dumps({"query": query, "variables": v or {}}).encode(), {"Content-Type": "application/json", "APIKEY": os.environ["SORARE_API_KEY"]})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: return {"http": e.code, "corps": e.read()[:700].decode()}
print("SET", json.dumps(q('{ cardSet { currentSet(sport: FOOTBALL){ slug name startDate endDate customCardEditionNames availableCompetitions{ slug } } previousSet(sport: FOOTBALL){ slug name } } }')))
a, o = None, []
while 1:
    d = q('query($a:String){ user(slug:"martinobrie"){ cards(first:50, after:$a, sport: FOOTBALL, rarities:[common]){ pageInfo{hasNextPage endCursor} nodes{ slug sealed cardSet{slug} cardEditionName formattedCardEditionName grade xp power specialEdition skinEdition{ skinName variantName bonus } anyPositions } } } }', {"a": a})
    if not d.get("data"): print(json.dumps(d)[:500]); break
    c = d["data"]["user"]["cards"]; o += c["nodes"]
    if not c["pageInfo"]["hasNextPage"]: break
    a = c["pageInfo"]["endCursor"]
K = collections.Counter(((c["cardSet"] or {}).get("slug"), c["cardEditionName"], c["formattedCardEditionName"], c["power"], c["grade"]) for c in o)
for k, n in K.most_common(60): print("ED", n, k)
print("AUTRE", collections.Counter((c["specialEdition"], str(c["skinEdition"]), c["sealed"]) for c in o).most_common(12)); print(o[0])
F = 'nodes{ date amounts{ eurCents } deal{ __typename ... on TokenOffer { type senderSide{ anyCards{ slug } } receiverSide{ anyCards{ slug } } } } card{ slug } }'
for p in ("florian-richard-wirtz", "jeremy-doku", "matheus-luiz-nunes", "rio-ngumoha", "florian-thauvin", "arda-guler"):
    for r, s in (("limited", "IN_SEASON"), ("limited", "CLASSIC"), ("rare", "IN_SEASON")):
        d = q('query($p:String!){ anyPlayer(slug:$p){ a: tokenPrices(first:30, rarity:%s, seasonEligibility:%s, includePrivateSales:true){ %s } } }' % (r, s, F), {"p": p})
        try: n = d["data"]["anyPlayer"]["a"]["nodes"]
        except Exception: print(p, r, s, json.dumps(d)[:300]); continue
        g = collections.defaultdict(list)
        for x in n: g[x["deal"].get("type") or x["deal"]["__typename"]].append((x["date"][:10], (x["amounts"]["eurCents"] or 0) / 100, len((x["deal"].get("receiverSide") or {}).get("anyCards", [])), len((x["deal"].get("senderSide") or {}).get("anyCards", []))))
        print("VENTES", p, r, s, len(n), {k: (len(v), v[:3]) for k, v in g.items()})
S = [c["slug"].split("-2026-")[0] for c in o[:10]]
S = ["florian-richard-wirtz", "jeremy-doku", "matheus-luiz-nunes", "rio-ngumoha", "florian-thauvin", "arda-guler", "alisson-ramses-becker", "bruno-miguel-borges-fernandes", "zeno-debast", "treymaurice-nyoni"]
for k in (10, 5, 2):
    d = q("{" + " ".join('p%d: anyPlayer(slug:"%s"){ a: tokenPrices(first:30, rarity:limited, seasonEligibility:IN_SEASON, includePrivateSales:true){ nodes{ date amounts{ eurCents } deal{ __typename ... on TokenOffer { type } } } } }' % (i, s) for i, s in enumerate(S[:k])) + "}")
    print("LOT", k, "ok" if d.get("data") else json.dumps(d)[:400])
