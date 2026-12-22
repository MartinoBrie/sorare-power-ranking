import os, json, urllib.request, collections, random, time
def q(query, v=None):
    r = urllib.request.Request("https://api.sorare.com/graphql", json.dumps({"query": query, "variables": v or {}}).encode(), {"Content-Type": "application/json", "APIKEY": os.environ["SORARE_API_KEY"]})
    for _ in range(4):
        try: return json.load(urllib.request.urlopen(r, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code != 429: return {"http": e.code, "corps": e.read()[:500].decode()}
            time.sleep(10)
D = json.load(urllib.request.urlopen("https://martinobrie.github.io/sorare-power-ranking/sorare-data.json"))
G = {"premier-league-gb-eng", "laliga-es", "bundesliga-de", "ligue-1-fr"}; by = {p["s"]: p for p in D["players"]}
K = [(r, k) for r in ("limited", "rare") for k in ("in", "cl")]
print("GRANDS", sum(p["lg"] in G for p in D["players"]), "joueurs ; sans annonce :", {f"{r}_{k}": sum(p["lg"] in G and p["price"][r][k] is None for p in D["players"]) for r, k in K})
mien = {(c["p"], c["r"], "in" if c["in"] else "cl") for c in D["cards"] if c["r"] != "common"}; sans = [x for x in mien if by[x[0]]["price"][x[1]][x[2]] is None]
print("MES CARTES", len(mien), "sans annonce", len(sans), sans[:5])
print("AU MOINS UN MANQUE", sum(p["lg"] in G and any(p["price"][r][k] is None for r, k in K) for p in D["players"]))
P = 'nodes{ date amounts{ eurCents } card{ seasonYear } deal{ __typename ... on TokenOffer { type senderSide{ anyCards{ slug } } receiverSide{ anyCards{ slug } } } } }'
Q = "query($p:String!){ anyPlayer(slug:$p){ " + " ".join('%s_%s: tokenPrices(last:%d, rarity:%s, seasonEligibility:%s, includePrivateSales:true, since:"2026-06-22T00:00:00Z"){ %s }' % (r, k, 40, r, {"in": "IN_SEASON", "cl": "CLASSIC"}[k], P) for r, k in K) + " } }"
random.seed(4); L = sans[:40] + [(p["s"], r, k) for p in random.sample([p for p in D["players"] if p["lg"] in G], 120) for r, k in K if p["price"][r][k] is None]
C = {}; t = time.time(); T = collections.Counter(); dir3 = collections.Counter(); ex = 0
for s, r, k in L:
    if s not in C:
        d = q(Q, {"p": s}); C[s] = ((d or {}).get("data") or {}).get("anyPlayer")
        if not C[s] and ex < 3: ex += 1; print("ERR", json.dumps(d)[:400])
    if not C[s]: continue
    n = C[s][f"{r}_{k}"]["nodes"]; g = collections.Counter(x["deal"].get("type") or x["deal"]["__typename"] for x in n)
    T.update(g); m = "moi" if (s, r, k) in mien else "scout"
    dir3[(m, r, k, "direct>=3" if g["DIRECT_OFFER"] >= 3 else "direct 1-2" if g["DIRECT_OFFER"] else "marché>=1" if g["SINGLE_SALE_OFFER"] + g["SINGLE_BUY_OFFER"] else "aucune vente entre managers")] += 1
    if ex < 12 and g["DIRECT_OFFER"]: ex += 1; print("EX", s, r, k, [(x["date"][:10], x["amounts"]["eurCents"] / 100, x["deal"].get("type", "ench/achat")[:11], len(x["deal"].get("senderSide", {}).get("anyCards", [])), len(x["deal"].get("receiverSide", {}).get("anyCards", [])), x["card"]["seasonYear"]) for x in n][-8:])
print("REQUETES", len(C), round(time.time() - t), "s"); print("TYPES", T)
for k, n in sorted(dir3.items()): print("  ", k, n)
