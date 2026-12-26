#!/usr/bin/env python3
"""Récupère ta galerie Sorare et les données de match, et crée sorare-data.json.

Lecture seule : ce script ne vend, n'achète et n'aligne rien.
Python 3.8+ suffit, rien à installer.

    python sorare_collecte.py mon-pseudo                       (galerie + les 4 grands championnats)
    python sorare_collecte.py mon-pseudo --scouting ligue-1-fr  (galerie + un seul championnat)
    python sorare_collecte.py mon-pseudo --scouting aucun      (galerie seule, plus rapide)
    python sorare_collecte.py mon-pseudo --ligues        (liste les championnats)

La clé API (sorare.com/settings/developer) est demandée au lancement et n'est
jamais écrite sur le disque. Tu peux aussi la mettre dans SORARE_API_KEY.
"""
import argparse, getpass, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

URL = os.environ.get("SORARE_API_URL", "https://api.sorare.com/graphql")

CARTES = """
query Cartes($slug: String!, $after: String, $rarities: [Rarity!]) {
  user(slug: $slug) {
    cards(first: 50, after: $after, sport: FOOTBALL, rarities: $rarities) {
      pageInfo { hasNextPage endCursor }
      nodes {
        slug rarityTyped inSeasonEligible seasonYear serialNumber power grade pictureUrl
        cardSet { slug } skinEdition { skinName variantName bonus }
        anyPositions
        anyPlayer { slug }
        liveSingleSaleOffer { receiverSide { amounts { eurCents usdCents gbpCents wei lamport } } }
      }
    }
  }
}"""

TOUTES = ["common", "limited", "rare", "super_rare", "unique", "custom_series"]   # la galerie montre toutes les cartes

REGLAGES = """
query Reglages {
  config { exchangeRate { rates } }
  cardSet { currentSet(sport: FOOTBALL) { slug name endDate } }
}"""

QUI = """
query Qui($slug: String!) { user(slug: $slug) { slug nickname } }"""

PROPRIO = """
query Proprietaire($slug: String!) {
  anyCard(slug: $slug) { user { slug nickname } tokenOwner { user { slug nickname } } }
}"""

EQUIPE = """
fragment Cotes on TeamGameStatsInterface {
  ... on FootballTeamGameStats {
    cleanSheetOdds winOddsBasisPoints drawOddsBasisPoints loseOddsBasisPoints
  }
}"""

JOUEURS = """
query Joueurs($slugs: [String!]) {
  players(slugs: $slugs) {
    ... on Player {
      slug displayName position cardPositions avatarPictureUrl
      activeClub { slug name shortName domesticLeague { slug displayName } }
      l5: averageScore(type: LAST_FIVE_SO5_AVERAGE_SCORE)
      l10: averageScore(type: LAST_TEN_PLAYED_SO5_AVERAGE_SCORE)
      l15: averageScore(type: LAST_FIFTEEN_SO5_AVERAGE_SCORE)
      nextClassicFixtureProjectedScore
      nextClassicFixturePlayingStatusOdds { starterOddsBasisPoints }
      activeInjuries { kind expectedEndDate }
      activeSuspensions { reason endDate }
      %PRIX%
      anyFutureGameStats(first: 4) {
        anyTeam { slug }
        ... on PlayerGameStats {
          footballPlayingStatusOdds(newVersion: true) { starterOddsBasisPoints }
        }
        anyGame {
          id date
          so5Fixture { gameWeek }
          homeTeam { slug name shortName }
          awayTeam { slug name shortName }
          ... on Game {
            competition { slug displayName }
            homeStats { ...Cotes }
            awayStats { ...Cotes }
          }
        }
      }
    }
  }
}""" + EQUIPE

LIGUES = """
query Ligues {
  football { leaguesOpenForGameStats { slug displayName } }
}"""

CLUBS = """
query Clubs($slug: String!, $after: String) {
  football { competition(slug: $slug) {
    slug displayName
    clubs(first: 50, after: $after) { pageInfo { hasNextPage endCursor } nodes { slug } }
  } }
}"""

EFFECTIF = """
query Effectif($slug: String!, $after: String) {
  football { club(slug: $slug) {
    activePlayers(first: 50, after: $after) { pageInfo { hasNextPage endCursor } nodes { slug } }
  } }
}"""


CALENDRIER = """
query Calendrier($slug: String!) {
  football { club(slug: $slug) {
    slug name shortName pictureUrl
    upcomingGames(first: 10) {
      id date so5Fixture { gameWeek } competition { slug displayName }
      homeTeam { slug name shortName } awayTeam { slug name shortName }
      homeStats { ...Cotes } awayStats { ...Cotes }
    }
  } }
}""" + EQUIPE


def req_joueurs(raretes):
    """Prix plancher par rareté, en distinguant in-season et classic."""
    p = []
    for r in raretes:
        for nom, val in (("in", "true"), ("cl", "false")):
            p.append("%s_%s: lowestPriceAnyCard(rarity: %s, inSeason: %s) "
                     "{ anyPositions liveSingleSaleOffer { receiverSide { amounts { eurCents usdCents gbpCents wei lamport } } } }" % (r, nom, r, val))
    return JOUEURS.replace("%PRIX%", "\n      ".join(p))


class ErreurAPI(Exception):
    pass


class Api:
    def __init__(self, cle):
        self.cle, self.n = cle, 0
        self.pause = 60 / (180 if cle else 18)   # sous la limite officielle (200 / 20 par minute)

    def __call__(self, requete, **variables):
        corps = json.dumps({"query": requete, "variables": variables}).encode()
        entetes = {"content-type": "application/json", "user-agent": "outil-perso-sorare/1"}
        if self.cle:
            entetes["APIKEY"] = self.cle
        for essai in range(6):
            time.sleep(self.pause)
            self.n += 1
            try:
                r = urllib.request.Request(URL, corps, entetes)
                with urllib.request.urlopen(r, timeout=60) as f:
                    d = json.load(f)
            except urllib.error.HTTPError as e:
                if e.code == 429 or e.code >= 500:
                    try:
                        attente = float(e.headers.get("Retry-After") or 0)
                    except ValueError:
                        attente = 0
                    time.sleep(min(max(attente, 3 * (essai + 1)), 90))
                    continue
                if e.code in (401, 403):
                    raise SystemExit("Accès refusé (%d) : vérifie ta clé API." % e.code)
                raise ErreurAPI("HTTP %d : %s" % (e.code, e.read()[:300].decode("utf8", "replace")))
            except (urllib.error.URLError, TimeoutError) as e:
                if essai == 5:
                    raise SystemExit("Sorare est injoignable : %s" % e)
                time.sleep(3 * (essai + 1))
                continue
            if d.get("errors") and not d.get("data"):
                raise ErreurAPI("; ".join(x.get("message", "?") for x in d["errors"])[:400])
            return d["data"]
        raise SystemExit("Sorare limite les requêtes. Réessaie dans quelques minutes.")


def par_lots(api, requete, slugs, taille, titre):
    """Interroge par lots ; coupe le lot en deux si Sorare le juge trop lourd."""
    file, total, sortie = [slugs[i:i + taille] for i in range(0, len(slugs), taille)], len(slugs), []
    fait = 0
    while file:
        lot = file.pop(0)
        try:
            sortie += [j for j in api(requete, slugs=lot)["players"] if j and j.get("slug")]
        except ErreurAPI as e:
            if len(lot) == 1:
                print("\n  ignoré : %s (%s)" % (lot[0], e))
            else:
                m = len(lot) // 2
                # les lots suivants prennent aussi la taille réduite
                reste = lot + [s for l in file for s in l]
                file = [reste[i:i + m] for i in range(0, len(reste), m)]
                continue
        fait += len(lot)
        print("\r  %s : %d/%d" % (titre, fait, total), end="", flush=True)
    print()
    return sortie


def pages(lire):
    apres, out = None, []
    while True:
        c = lire(apres)
        out += c["nodes"]
        if not c["pageInfo"]["hasNextPage"]:
            return out
        apres = c["pageInfo"]["endCursor"]


TAUX = {}   # ce que vaut 1 ETH dans chaque monnaie, donné par Sorare


def euros(m):
    """Convertit un montant Sorare en euros, quelle que soit la monnaie de l'annonce."""
    m = m or {}
    if m.get("eurCents"):
        return round(m["eurCents"] / 100, 2)
    e = TAUX.get("eur")
    if not e:
        return None
    if m.get("wei"):
        v = float(m["wei"]) / 1e18 * e
    elif m.get("usdCents") and TAUX.get("usd"):
        v = m["usdCents"] / 100 / TAUX["usd"] * e
    elif m.get("gbpCents") and TAUX.get("gbp"):
        v = m["gbpCents"] / 100 / TAUX["gbp"] * e
    elif m.get("lamport") and TAUX.get("sol"):
        v = float(m["lamport"]) / 1e9 / TAUX["sol"] * e
    else:
        return None
    return round(v, 2) or None


def prix(offre):
    try:
        return euros(offre["receiverSide"]["amounts"])
    except (KeyError, TypeError):
        return None


def image(u, prefixe):
    """Garde seulement la partie utile de l'adresse d'une image (le début est toujours le même)."""
    return u[len(prefixe):] if u and u.startswith(prefixe) else None


def pct(o):
    v = (o or {}).get("starterOddsBasisPoints")
    return None if v is None else round(v / 100)


def cotes(s):
    s = s or {}
    cs = s.get("cleanSheetOdds")
    return {"cs": round(1 / cs, 4) if cs and cs > 1 else None,
            "o": cs, "w": s.get("winOddsBasisPoints"), "d": s.get("drawOddsBasisPoints"), "l": s.get("loseOddsBasisPoints")}


def joueur(j, raretes):
    club = j.get("activeClub") or {}
    ligue = club.get("domesticLeague") or {}
    matchs = []
    for st in j.get("anyFutureGameStats") or []:
        g = (st or {}).get("anyGame") or {}
        dom, ext = g.get("homeTeam") or {}, g.get("awayTeam") or {}
        mien = ((st or {}).get("anyTeam") or {}).get("slug") or club.get("slug")
        if not g.get("date") or mien not in (dom.get("slug"), ext.get("slug")):
            continue
        a_dom = mien == dom.get("slug")
        adv = ext if a_dom else dom
        hs, as_ = cotes(g.get("homeStats")), cotes(g.get("awayStats"))
        moi, lui = (hs, as_) if a_dom else (as_, hs)
        matchs.append({"gw": (g.get("so5Fixture") or {}).get("gameWeek"), "date": g["date"],
                       "opp": adv.get("shortName") or adv.get("name") or "?", "home": a_dom,
                       "comp": (g.get("competition") or {}).get("displayName"), "cp": (g.get("competition") or {}).get("slug"),
                       "ts": mien, "os": adv.get("slug"), "csOddsMe": moi["o"], "csOddsOpp": lui["o"],
                       "w": moi["w"], "d": moi["d"], "l": moi["l"], "cs": moi["cs"], "csOpp": lui["cs"],
                       "sorare": pct(st.get("footballPlayingStatusOdds"))})
    matchs.sort(key=lambda m: m["date"])
    source = "sorare" if any(m["sorare"] is not None for m in matchs) else None
    p2 = pct(j.get("nextClassicFixturePlayingStatusOdds"))
    if source is None and p2 is not None and matchs:
        matchs[0]["sorare"], source = p2, "sorare"
    # poste imprimé sur la carte Classic la moins chère : il peut différer du poste in-season
    classic = next((c["anyPositions"][0] for r in raretes for c in [j.get("%s_cl" % r) or {}] if c.get("anyPositions")), None) or j.get("position")
    absence = fin = None
    for cle, mot, champ in (("activeSuspensions", "Suspendu", "endDate"), ("activeInjuries", "Blessé", "expectedEndDate")):
        if j.get(cle):
            absence, fins = mot, [x.get(champ) for x in j[cle]]
            fin = max(fins) if all(fins) else None
    return {"s": j["slug"], "n": j["displayName"], "pos": (j.get("cardPositions") or [None])[0] or j.get("position"), "posc": classic,
            "club": club.get("shortName") or club.get("name") or "Sans club",
            "lg": ligue.get("slug") or "autre", "lgn": ligue.get("displayName") or "Autre",
            "l5": j.get("l5"), "l10": j.get("l10"), "l15": j.get("l15"), "proj": j.get("nextClassicFixtureProjectedScore"),
            "im": image(j.get("avatarPictureUrl"), "https://assets.sorare.com/playerpicture/"), "abs": absence, "absf": fin, "src": source, "start": None, "games": matchs,
            "price": {r: {k: prix((j.get("%s_%s" % (r, k)) or {}).get("liveSingleSaleOffer"))
                          for k in ("in", "cl")} for r in raretes}}


def calendrier(api, club, ligue):
    """Les prochains matchs d'un club, avec les cotes quand elles existent."""
    c = api(CALENDRIER, slug=club)["football"]["club"]
    out = []
    for g in c["upcomingGames"]:
        if not g:
            continue
        a_dom = g["homeTeam"]["slug"] == club
        adv = g["awayTeam"] if a_dom else g["homeTeam"]
        hs, as_ = cotes(g.get("homeStats")), cotes(g.get("awayStats"))
        moi, lui = (hs, as_) if a_dom else (as_, hs)
        out.append({"gw": (g.get("so5Fixture") or {}).get("gameWeek"), "date": g["date"], "opp": adv.get("shortName") or adv.get("name"),
                    "home": a_dom, "comp": g["competition"]["displayName"], "cp": g["competition"]["slug"], "ts": club, "os": adv["slug"],
                    "w": moi["w"], "d": moi["d"], "l": moi["l"], "csOddsMe": moi["o"], "csOddsOpp": lui["o"]})
    return {"s": club, "n": c.get("shortName") or c["name"], "lg": ligue, "im": image(c.get("pictureUrl"), "https://assets.sorare.com/"),
            "games": sorted(out, key=lambda m: m["date"])}


def carte(c):
    k = {"id": c["slug"], "p": c["anyPlayer"]["slug"], "r": c["rarityTyped"], "in": c["inSeasonEligible"],
         "yr": c["seasonYear"], "sn": c["serialNumber"], "pow": float(c["power"] or 1), "gr": c["grade"],
         "pos": c["anyPositions"], "ask": prix(c["liveSingleSaleOffer"]),
         "im": image(c.get("pictureUrl"), "https://assets.sorare.com/")}
    if k["r"] == "common":
        e = c.get("skinEdition") or {}
        k["pow"] = float(e.get("bonus") or 1)
        k["ed"] = " ".join(x for x in (e.get("skinName") or "Standard", e.get("variantName")) if x)
    return k


def gardees(cartes, actuel):
    return [carte(c) for c in cartes if c["rarityTyped"] != "common" or (actuel and (c.get("cardSet") or {}).get("slug") == actuel["slug"])]


def slug_carte(texte):
    """Extrait l'identifiant d'une carte (joueur-2026-limited-123) d'un lien."""
    m = re.search(r"[\w-]+-\d{4}-(?:common|limited|rare|super_rare|unique|custom_series)-\d+",
                  urllib.parse.unquote(texte))
    return m.group(0) if m else None


def trouver(api, saisie, demander=True):
    """Renvoie l'identifiant exact du manager, à partir d'un pseudo ou du lien d'une de ses cartes."""
    saisie = saisie.strip()
    while True:
        carte = slug_carte(saisie)
        if carte:
            try:
                c = api(PROPRIO, slug=carte)["anyCard"]
                u = c.get("user") or (c.get("tokenOwner") or {}).get("user")
                if u:
                    print("Propriétaire de cette carte : %s (identifiant %s)" % (u["nickname"], u["slug"]))
                    return u["slug"]
                print("Cette carte n'a pas de propriétaire visible.")
            except ErreurAPI as e:
                print("Carte introuvable (%s)" % e)
        elif saisie:
            coupe = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", saisie)
            essais = [saisie] + [re.sub(r"[^a-z0-9]+", x, y.lower()).strip("-")
                                 for y in (saisie, coupe) for x in ("-", "")]
            for e in dict.fromkeys(x for x in essais if x):
                try:
                    u = api(QUI, slug=e)["user"]
                    print("Manager trouvé : %s (identifiant %s)" % (u["nickname"], u["slug"]))
                    return u["slug"]
                except ErreurAPI as err:
                    if "not found" not in str(err).lower():
                        raise
            print("Aucun manager trouvé pour « %s »." % saisie)
        if not demander:
            return None
        print("\nOuvre une de TES cartes sur sorare.com, copie l'adresse de la page et colle-la ici.")
        try:
            saisie = input("Lien de la carte : ").strip()
        except EOFError:
            raise SystemExit("Arrêté.")


def main():
    a = argparse.ArgumentParser(description="Collecte Sorare (lecture seule)")
    a.add_argument("pseudo", nargs="*", help="un ou plusieurs pseudos, ou le lien d'une carte entre guillemets")
    a.add_argument("--pseudos", help="fichier texte avec un pseudo par ligne (mise à jour automatique)")
    a.add_argument("--scouting", default="premier-league-gb-eng,laliga-es,bundesliga-de,ligue-1-fr",
                   help="championnats à scouter, séparés par des virgules, ou aucun")
    a.add_argument("--raretes", default="limited,rare", help="limited,rare,super_rare,unique")
    a.add_argument("--ligues", action="store_true", help="liste les championnats et s'arrête")
    a.add_argument("--sortie", default="sorare-data.json")
    o = a.parse_args()
    raretes = [r.strip() for r in o.raretes.split(",") if r.strip()]
    if set(raretes) - {"common", "limited", "rare", "super_rare", "unique"}:
        raise SystemExit("Rareté inconnue dans --raretes")

    cle = os.environ.get("SORARE_API_KEY")
    if o.pseudos and not cle:
        raise SystemExit("La clé manque : ajoute le secret SORARE_API_KEY au dépôt GitHub.")
    if cle is None:
        cle = getpass.getpass("Clé API Sorare (invisible quand tu la colles, Entrée si tu n'en as pas) : ")
    api = Api(cle.strip())

    reg = api(REGLAGES)
    TAUX.update(reg["config"]["exchangeRate"]["rates"]["eth"])
    actuel = reg["cardSet"]["currentSet"]

    if o.ligues:
        for l in sorted(api(LIGUES)["football"]["leaguesOpenForGameStats"], key=lambda x: x["displayName"]):
            print("%-45s %s" % (l["slug"], l["displayName"]))
        return

    voulus = list(o.pseudo)
    if o.pseudos:
        with open(o.pseudos, encoding="utf8") as f:
            voulus += [l.split("#")[0].strip() for l in f if l.split("#")[0].strip()]
    galeries = []
    for v in voulus or [""]:
        qui = trouver(api, v, demander=not o.pseudos)
        if not qui or qui in [g["pseudo"] for g in galeries]:
            continue
        print("Galerie %d…" % (len(galeries) + 1))
        cartes = pages(lambda c: api(CARTES, slug=qui, after=c, rarities=TOUTES)["user"]["cards"])
        print("  %d cartes" % len(cartes))
        galeries.append({"pseudo": qui, "cartes": cartes})
    if not galeries:
        raise SystemExit("Aucune galerie trouvée : vérifie les pseudos.")
    cartes = [c for g in galeries for c in g["cartes"]]
    mes = {c["anyPlayer"]["slug"] for c in cartes}

    cibles, calendriers = set(), []
    for lg in [x.strip() for x in o.scouting.split(",") if x.strip() not in ("", "aucun")]:
        try:
            clubs = pages(lambda c: api(CLUBS, slug=lg, after=c)["football"]["competition"]["clubs"])
        except ErreurAPI as e:
            print("  %s ignoré (%s). Liste des noms : ajoute --ligues à la commande." % (lg, e))
            continue
        for n, cl in enumerate(clubs, 1):
            print("\r  %s : effectif %d/%d" % (lg, n, len(clubs)), end="", flush=True)
            cibles |= {p["slug"] for p in pages(
                lambda c: api(EFFECTIF, slug=cl["slug"], after=c)["football"]["club"]["activePlayers"])}
            try:
                calendriers.append(calendrier(api, cl["slug"], lg))
            except (ErreurAPI, KeyError, TypeError) as e:
                print("\n  calendrier ignoré : %s (%s)" % (cl["slug"], str(e)[:120]))
        print()

    slugs = sorted(mes) + sorted(cibles - mes)
    bruts = par_lots(api, req_joueurs(raretes), slugs, 20 if cle else 2, "Joueurs")
    joueurs = [joueur(j, raretes) for j in bruts]

    # joueurs possédés seulement en Common et hors des championnats suivis : pas besoin de leurs matchs
    utiles = cibles | {c["anyPlayer"]["slug"] for c in cartes if c["rarityTyped"] != "common"}
    for j in joueurs:
        if j["s"] not in utiles:
            j["games"] = []

    if not joueurs:
        raise SystemExit("Aucun joueur reçu : rien n'est enregistré.")
    for g in galeries:
        # Common : seulement le set en cours ; leur bonus vient de l'édition (Shiny, Holo...), pas du niveau
        g["cards"] = gardees(g.pop("cartes"), actuel)
    sortie = {"v": 1, "genere": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "depot": os.environ.get("GITHUB_REPOSITORY"), "raretes": raretes, "set": actuel, "clubs": calendriers,
              "pseudo": galeries[0]["pseudo"], "cards": galeries[0]["cards"],
              "galeries": galeries, "players": joueurs}
    with open(o.sortie, "w", encoding="utf8") as f:
        json.dump(sortie, f, ensure_ascii=False)

    avec = [j for j in joueurs if j["games"]]
    def part(f):
        return "%d/%d" % (sum(1 for j in avec if f(j)), len(avec))
    print("\nBilan")
    print("  Cartes ............................", len(cartes))
    print("  Joueurs ...........................", len(joueurs), "dont", len(avec), "avec un match à venir")
    print("  Cotes victoire/nul/défaite ........", part(lambda j: j["games"][0]["w"] is not None))
    print("  Cotes clean sheet .................", part(lambda j: j["games"][0]["cs"] is not None))
    print("  Projection Sorare .................", part(lambda j: j["proj"] is not None))
    print("  Au moins un prix ..................", "%d/%d" % (
        sum(1 for j in joueurs if any(x for r in j["price"].values() for x in r.values())), len(joueurs)))
    print("  Requêtes envoyées .................", api.n)
    print("\nFichier créé : %s. Importe-le dans la page." % o.sortie)


if __name__ == "__main__":
    try:
        main()
    except ErreurAPI as e:
        sys.exit("\nRéponse de Sorare : %s" % e)
    except KeyboardInterrupt:
        sys.exit("\nArrêté.")
