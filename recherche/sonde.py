import os, json, urllib.request, collections, time
def q(query, v=None):
    r = urllib.request.Request("https://api.sorare.com/graphql", json.dumps({"query": query, "variables": v or {}}).encode(), {"Content-Type": "application/json", "APIKEY": os.environ["SORARE_API_KEY"]})
    for _ in range(4):
        try: return json.load(urllib.request.urlopen(r, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code != 429: return {"http": e.code, "corps": e.read()[:500].decode()}
            time.sleep(10)
D = json.load(urllib.request.urlopen("https://martinobrie.github.io/sorare-power-ranking/sorare-data.json"))
G = {"premier-league-gb-eng", "laliga-es", "bundesliga-de", "ligue-1-fr"}
M = "liveSingleSaleOffer { receiverSide { amounts { eurCents usdCents gbpCents wei lamport referenceCurrency } anyCards { slug } } }"
print("CARTE", json.dumps(q('{ players(slugs:["antonio-joao-pereira-albuquerque-tavares-silva"]){ slug lowestPriceAnyCard(rarity: limited, inSeason: true){ slug publicMinPrices{ eurCents referenceCurrency } %s } } }' % M))[:900])
S = [p["s"] for p in D["players"] if p["lg"] in G][::4]
C = collections.Counter(); K = [("limited", "true"), ("limited", "false"), ("rare", "true"), ("rare", "false")]
for i in range(0, len(S), 20):
    d = q("query($s:[String!]){ players(slugs:$s){ ... on Player { slug " + " ".join("%s_%s: lowestPriceAnyCard(rarity:%s, inSeason:%s){ slug %s }" % (r, k, r, k, M) for r, k in K) + " } } }", {"s": S[i:i + 20]})
    if not d.get("data"): print(json.dumps(d)[:300]); break
    for p in d["data"]["players"]:
        for r, k in K:
            c = p["%s_%s" % (r, k)]
            a = ((c or {}).get("liveSingleSaleOffer") or {}).get("receiverSide")
            C[(r, k, "aucune carte" if not c else "sans offre" if not a else "euro" if a["amounts"]["eurCents"] else "autre monnaie " + str(a["amounts"]["referenceCurrency"]) if a["amounts"]["referenceCurrency"] else "vide")] += 1
for k, n in sorted(C.items()): print("  ", k, n)
print("TAUX", json.dumps(q('{ config { exchangeRate { id rates } } }'))[:900])
