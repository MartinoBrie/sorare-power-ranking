import os, json, urllib.request, struct
def q(query, v=None):
    r = urllib.request.Request("https://api.sorare.com/graphql", json.dumps({"query": query, "variables": v or {}}).encode(), {"Content-Type": "application/json", "APIKEY": os.environ["SORARE_API_KEY"]})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: return {"http": e.code, "corps": e.read()[:900].decode()}
d = q('{ user(slug:"martinobrie"){ cards(first:6, sport: FOOTBALL, rarities:[limited]){ nodes{ slug pictureUrl anyPlayer{ slug } } } } }')["data"]["user"]["cards"]["nodes"]
def taille(u):
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "outil-perso-sorare/1"}), timeout=30); h = dict(b.headers); x = b.read()
        return len(x) // 1024, "Ko", struct.unpack(">II", x[16:24]) if x[:4] == b"\x89PNG" else x[:12], h.get("Cache-Control")
    except Exception as e: return repr(e)
for c in d: print(c["slug"], taille(c["pictureUrl"]))
s = [c["anyPlayer"]["slug"] for c in d] + ["matheus-luiz-nunes"]
r = q('query($s:[String!]){ players(slugs:$s){ ... on Player { slug avatarPictureUrl squaredPictureUrl fullPictureUrl pictureUrl activeClub{ slug pictureUrl } } } }', {"s": s})
for p in (r.get("data") or {}).get("players", []) or [print(r)]:
    if p: print(json.dumps(p)); print({k: taille(v) for k, v in p.items() if isinstance(v, str) and v.startswith("http")}, taille((p["activeClub"] or {}).get("pictureUrl") or ""))
