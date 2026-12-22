import os, json, urllib.request
def q(query, v=None):
    r = urllib.request.Request("https://api.sorare.com/graphql", json.dumps({"query": query, "variables": v or {}}).encode(), {"Content-Type": "application/json", "APIKEY": os.environ["SORARE_API_KEY"]})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: return {"http": e.code, "corps": e.read()[:900].decode()}
for f in ('pictureUrl', 'a: pictureUrl(derivative:"tinified")', 'pictureUrl b: backPictureUrl'):
    print("CARTE", f, json.dumps(q('{ user(slug:"martinobrie"){ cards(first:3, sport: FOOTBALL, rarities:[limited]){ nodes{ slug %s } } } }' % f), indent=0)[:1200])
print("COMMON", json.dumps(q('{ user(slug:"martinobrie"){ cards(first:3, sport: FOOTBALL, rarities:[common]){ nodes{ slug pictureUrl power grade serialNumber } } } }'))[:900])
for f in ('avatarPictureUrl', 'pictureUrl', 'squaredPictureUrl', 'avatarUrl', 'activeClub{ slug pictureUrl }', 'a: pictureUrl(derivative:"avatar")', 'avatarImageUrl'):
    print("JOUEUR", f, json.dumps(q('{ players(slugs:["florian-richard-wirtz"]){ ... on Player { slug %s } } }' % f))[:500])
