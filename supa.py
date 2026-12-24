"""Accès du robot GitHub à Supabase. La clé de service est lue à la volée et masquée dans les journaux."""
import gzip, hashlib, json, os, time, urllib.error, urllib.request
REF = "nlkydhrtfbqkpadvxpkq"; BASE = "https://%s.supabase.co" % REF; PUB = "cache/publie.json"
_cle = None


def req(url, corps=None, m=None, h=None, brut=False):
    d = corps if isinstance(corps, (bytes, type(None))) else json.dumps(corps).encode()
    for essai in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, d, {"Content-Type": "application/json", "User-Agent": "gameweek", **(h or {})}, method=m), timeout=60) as f:
                b = f.read(); return b if brut else json.loads(b) if b else None
        except urllib.error.HTTPError as e:
            t = e.read()[:400].decode("utf8", "replace")
            if e.code < 500 and e.code != 429 or essai == 3: raise RuntimeError("%s %s : %s" % (e.code, url.split("?")[0].replace(BASE, ""), t))
        except urllib.error.URLError:
            if essai == 3: raise
        time.sleep(3 * (essai + 1))


def gestion(p, corps=None, m=None): return req("https://api.supabase.com/v1/projects/%s/%s" % (REF, p), corps, m, {"Authorization": "Bearer " + os.environ["SUPABASE_ACCESS_TOKEN"].strip()})


def cles():
    k = {c["name"]: c for c in gestion("api-keys?reveal=true")}; return k["anon"]["api_key"], k["service_role"]["api_key"]


def service():
    global _cle
    if not _cle: _cle = cles()[1]; print("::add-mask::" + _cle)
    return {"apikey": _cle, "Authorization": "Bearer " + _cle}


def rest(p, corps=None, m=None, **h): return req(BASE + "/rest/v1/" + p, corps, m, {**service(), **h})


def envoie(nom, obj, proprio=None, force=True):
    "dépose un fichier compressé ; sans force, seulement s'il a changé depuis la dernière fois"
    t = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode(); e = hashlib.sha256(t).hexdigest(); V = json.load(open(PUB)) if os.path.exists(PUB) else {}
    if not force and V.get(nom) == e: return False
    if proprio: obj = {**obj, "le": round(time.time() * 1000)}; t = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
    z = gzip.compress(t, 6, mtime=0)
    req(BASE + "/storage/v1/object/donnees/" + nom, z, "POST", {**service(), "Content-Type": "application/octet-stream", "x-upsert": "true", "cache-control": "max-age=0"})
    rest("fichiers?on_conflict=nom", {"nom": nom, "proprio": proprio, "maj": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "octets": len(z)}, "POST", Prefer="resolution=merge-duplicates")
    V[nom] = e; os.makedirs("cache", exist_ok=True); json.dump(V, open(PUB, "w")); print("  déposé : %s, %d Ko" % (nom.split("/")[0] + "/" + ("galerie" if proprio else nom.split("/")[1]), len(z) // 1024)); return True


def gens(): return rest("profils?statut=eq.actif&sorare_slug=not.is.null&select=id,sorare_slug")


def pseudos(fichier="pseudos.txt"):
    "ajoute les comptes reliés à la liste des galeries à lire"
    try: L = [g["sorare_slug"] for g in gens()]
    except Exception as e: print("  comptes illisibles, liste habituelle :", str(e)[:150]); return
    d = {x.split("#")[0].strip() for x in open(fichier)}; open(fichier, "a").write("".join("\n" + x for x in L if x not in d)); print("  %d comptes reliés" % len(L))


def publie(sport, d, force=False):
    "partie commune pour tous, galerie de chacun pour lui seul"
    G = {g["pseudo"]: g["cards"] for g in d["galeries"]}; mes = d.get("mes") or {}; envoie("commun/%s.gz" % sport, {k: v for k, v in d.items() if k not in ("galeries", "cards", "pseudo", "mes")})
    for u in gens():
        if u["sorare_slug"] in G: envoie("galeries/%s-%s.gz" % (u["id"], sport), {"pseudo": u["sorare_slug"], "cards": G[u["sorare_slug"]], "mes": mes.get(u["sorare_slug"], [])}, u["id"], force)


if __name__ == "__main__":
    import sys
    if sys.argv[1] == "pseudos": pseudos()
    else: publie(sys.argv[1], json.load(open(sys.argv[2])), "force" in sys.argv)
