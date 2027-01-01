#!/usr/bin/env python3
"""NBA : cartes Arcade, matchs, absences, minutes et scores prévus -> sortie/nba.json

    python nba_maj.py choix     y a-t-il quelque chose à faire maintenant ? (écrit go=1 pour GitHub Actions)
    python nba_maj.py           mise à jour
"""
import collections, datetime as D, json, os, pickle, sys, time, urllib.request
from zoneinfo import ZoneInfo
import sorare_collecte as S
import paliers
from modele import blesses, nba
from modele.nba import ST, W, jour
F, MOD, SUI = "cache/nba.json", "cache/nba_modeles.pkl", "cache/nba_suivi.json"
MOD2 = "cache/nba2_modeles.pkl"
URL = "https://raw.githubusercontent.com/MartinoBrie/sorare-power-ranking/donnees/nba-etat.json"
UTC = D.timezone.utc
QJ = "query($d:ISO8601DateTime,$f:ISO8601DateTime){competitionGames(sport:NBA,fromDate:$d,toDate:$f){competition{slug} games{... on GameOfBasketball{id date statusTyped homeScore awayScore homeTeam{slug} awayTeam{slug}}}}}"
PJ = " ".join("projected" + k for k in ("Points", "Rebounds", "Assists", "Steals", "Blocks", "Turnovers", "ThreePointsMade", "DoubleDouble", "TripleDouble"))
QG = "query($g:ID!){anyGame(id:$g){... on GameOfBasketball{playerGameScores{score projectedScore scoreStatus ... on BasketballPlayerGameScore{basketballPlayer{slug} positionTyped basketballPlayerGameStats{anyTeam{slug} minsPlayed points rebounds assists steals blocks turnovers threePointsMade playedInGame onGameSheet " + PJ + "}}}}}}"
QC = "query($slug:String!,$after:String){user(slug:$slug){cards(first:50,after:$after,sport:NBA,rarities:[common]){pageInfo{hasNextPage endCursor} nodes{slug rarityTyped inSeasonEligible seasonYear serialNumber power grade pictureUrl cardSet{slug} skinEdition{skinName variantName bonus} anyPositions anyPlayer{slug} liveSingleSaleOffer{receiverSide{amounts{eurCents usdCents gbpCents wei lamport}}}}}}}"
QP = """query($slugs:[String!]){players(slugs:$slugs){... on NBAPlayer{slug displayName avatarPictureUrl cardPositions activeClub{slug name shortName pictureUrl}
 l5:averageScore(type:LAST_FIVE_SO5_AVERAGE_SCORE) l10:averageScore(type:LAST_TEN_PLAYED_SO5_AVERAGE_SCORE) activeInjuries{kind status expectedEndDate}
 anyFutureGameStats(first:5){... on PlayerGameStatsBasketball{anyTeam{slug} """ + PJ + """ anyGame{id date homeTeam{slug} awayTeam{slug}}}}}}}"""
CP = ["projected" + k for k in ("Points", "Rebounds", "Assists", "Steals", "Blocks", "Turnovers", "ThreePointsMade")]
etoiles = lambda l: None if l is None else max(2, min(10, int(l // 5))) / 2


def ligne(n):
    s = n["basketballPlayerGameStats"]
    return [n["basketballPlayer"]["slug"], (s["anyTeam"] or {}).get("slug"), n["positionTyped"], n["score"], n["projectedScore"], n["scoreStatus"], s["playedInGame"], s["onGameSheet"]] + [s[k] for k in ("minsPlayed", "points", "rebounds", "assists", "steals", "blocks", "turnovers", "threePointsMade")] + [s[k] for k in PJ.split()]


def matchs(api, B):
    "complète l'historique : nouveaux matchs joués, et les 40 dernières heures relues (scores corrigés par Sorare)"
    auj = D.datetime.now(UTC).date(); t0 = time.time()
    for a, b in ((D.date(2026, 10, 18), auj + D.timedelta(1)), (D.date(2025, 10, 20), D.date(2026, 6, 25)), (D.date(2024, 11, 10), D.date(2025, 6, 25))):
        j = b - D.timedelta(1)
        while j >= a:
            k = j.isoformat()
            if k not in B["jours"]:
                for c in api(QJ, d=k + "T12:00:00Z", f=(j + D.timedelta(1)).isoformat() + "T11:59:00Z")["competitionGames"]:
                    for g in c["games"]:
                        if g and g["homeTeam"] and g["awayTeam"]: B["liste"][g["id"]] = [g["date"], c["competition"]["slug"], g["homeTeam"]["slug"], g["awayTeam"]["slug"], g["homeScore"], g["awayScore"], g["statusTyped"]]
                if j < auj - D.timedelta(2): B["jours"].append(k)
            j -= D.timedelta(1)
    n = 0; lim = (D.datetime.now(UTC) - D.timedelta(hours=40)).strftime("%Y-%m-%dT%H"); vu = B.setdefault("relu", {})
    for g, v in sorted(B["liste"].items(), key=lambda x: x[1][0], reverse=True):
        if v[1] != "nba" or v[6] != "played" or g in B["feuilles"] and (v[0] < lim or time.time() - vu.get(g, 0) < 14400): continue
        B["feuilles"][g] = [ligne(x) for x in api(QG, g=g)["anyGame"]["playerGameScores"] if x]; vu[g] = time.time(); n += 1
        if n % 300 == 0: json.dump(B, open(F, "w")); print("  %d feuilles, %d s" % (n, time.time() - t0), flush=True)
    B["relu"] = {g: t for g, t in vu.items() if time.time() - t < 2e5}
    print("  %d matchs, %d feuilles lues" % (len(B["feuilles"]), n))


def proj(f):
    "projection de Sorare pour un match à venir, d'après ses statistiques prévues"
    if f[CP[0]] is None: return None
    return sum((f[k] or 0) * W[s] for k, s in zip(CP, ST)) + (f["projectedDoubleDouble"] or 0) + (f["projectedTripleDouble"] or 0)


def collecte(api, B):
    actuel = api("{cardSet{currentSet(sport:NBA){slug name}}}")["cardSet"]["currentSet"]; G = []
    for l in open("pseudos.txt"):
        l = l.split("#")[0].strip()
        if not l: continue
        q = S.trouver(api, l, False); ps = q if isinstance(q, str) else l
        C = S.pages(lambda c: api(QC, slug=ps, after=c)["user"]["cards"])
        G.append({"pseudo": ps, "cards": S.gardees(C, actuel)}); print("  %s : %d cartes" % (ps, len(G[-1]["cards"])))
    lim = (D.datetime.now(UTC) - D.timedelta(days=45)).isoformat()
    sl = {x[0] for g, v in B["liste"].items() if v[0] > lim for x in B["feuilles"].get(g, [])} | {c["p"] for g in G for c in g["cards"]}
    return actuel, G, S.par_lots(api, QP, sorted(sl), 15, "Joueurs")


def moteur2(B):
    "modèle nº 2 (modele/nba2.py) : sept saisons publiques rejouées ; réappris une fois par jour"
    t0 = time.time(); an = nba.saison(D.datetime.now(UTC)) + 1; an = range(an - 6, an + 1); nba2.telecharge("cache/pub", an); H, noms = nba2.publics("cache/pub", an)
    T, P, tard = nba2.fusion(B, H, noms); M, X, K = nba2.rejoue(H); R = pickle.load(open(MOD2, "rb")) if os.path.exists(MOD2) else None
    if len(T) < 30 or len(H) < 5000: raise ValueError("base publique incomplète : %d équipes, %d matchs" % (len(T), len(H)))
    if not R or "RQ" not in R or "CINQ" not in R or time.time() - R["t"] > 72000: R = nba2.apprend(X, K, nba2.projections(B, P, tard)); R["t"] = time.time(); pickle.dump(R, open(MOD2, "wb"))
    print("  nouveau moteur : %d matchs dont %d pas encore publics, %d joueurs recollés, appris sur %s lignes, %d s" % (len(H), sum(r["src"] == "so" for r in H), len(P), R["n"], time.time() - t0)); Y = None
    try: Y = style_nba.Style([r for r in H if r["sa"] >= an[-3]], style_nba.raquettes("cache/pub", an[-3:]), set(T.values())); print("  styles : raquettes", len(Y.rg[0]), "trois points", len(Y.rg[1]), "équipes classées")
    except Exception as e: print("  styles indisponibles :", repr(e)[:200])
    return dict(M=M, T=T, P=P, R=R, Y=Y)
def style(N2, s, p, t, o, abs_):
    "indication de la fiche : style de l'adversaire quand il est marqué et qu'il concerne ce joueur"
    if not N2 or not N2["Y"] or o not in N2["T"]: return []
    return N2["Y"].dit(N2["P"].get(s, s), p, N2["T"][o], abs_)


def calcule(B, J, G, actuel, api):
    import numpy as np, pandas as pd
    t0 = time.time(); M, X, K = nba.rejoue(B); X = pd.DataFrame(X); K = pd.DataFrame(K); print("  historique rejoué en %d s" % (time.time() - t0))
    R = pickle.load(open(MOD, "rb")) if os.path.exists(MOD) else None
    if not R or time.time() - R["t"] > 72000:
        R = nba.entraine(X, K); R["t"] = time.time(); pickle.dump(R, open(MOD, "wb")); print("  modèle appris sur %d lignes, %d s" % (R["n"], time.time() - t0))
    now = D.datetime.now(UTC); by = {j["slug"]: j for j in J}; club = {j["activeClub"]["slug"]: j["activeClub"] for j in J if j.get("activeClub")}
    E = collections.defaultdict(lambda: collections.defaultdict(list))
    for j in J:
        for f in j["anyFutureGameStats"] or []:
            if f and f.get("anyGame") and f.get("anyTeam") and jour(f["anyGame"]["date"]) < now + D.timedelta(days=9): E[f["anyTeam"]["slug"]][(f["anyGame"]["date"], f["anyGame"]["id"])].append((j["slug"], f))
    try: N2 = moteur2(B)
    except Exception as e: N2 = None; print("  nouveau modèle indisponible, ancien utilisé :", repr(e)[:300])
    try: CQ, ci = cinq.lire({t: {s: by[s]["displayName"] for L in gs.values() for s, _ in L} for t, gs in E.items()}); print("  cinq de départ confirmés :", sorted(t for t, _ in CQ), "| en attente :", ci)
    except Exception as e: CQ = {}; print("  cinq de départ illisibles :", repr(e)[:200])
    X2, K2, S2, QN, TI, AV = [], [], [], {}, {}, {}
    XX, KK, extra = [], [], {}
    try: RAP, hr = blesses.lire({j["slug"]: j["displayName"] for j in J})
    except Exception as e: RAP, hr = {}, None; print("  rapport officiel illisible :", repr(e)[:200])
    print("  rapport officiel :", hr, len(RAP), "joueurs"); INC = set(); PRO = set(); ecarts, corr = [], []
    REM = {((by[s].get("activeClub") or {}).get("slug"), d) for s, d in RAP if s in by}  # équipes qui ont déjà rendu leur rapport pour ce jour
    for t, gs in E.items():
        der = M.eq(t)["der"]
        for (d, g), L in sorted(gs.items()):
            a = L[0][1]["anyGame"]; o = a["awayTeam"]["slug"] if a["homeTeam"]["slug"] == t else a["homeTeam"]["slug"]; dt = jour(d)
            pr = sum((proj(f) or 0) > 0 for _, f in L) >= 7; deh = {}
            for s, f in L:
                j_et = dt.astimezone(blesses.ET).date().isoformat(); off = RAP.get((s, j_et)); pj = (proj(f) or 0) > 0; act = by[s]["activeInjuries"] or []
                tit = CQ.get((t, j_et), {}).get(s)
                if tit is not None: TI[(g, s)] = tit
                if tit: continue   # il débute : ni forfait ni incertain
                # le rapport officiel du jour passe avant tout le reste
                if off in ("OUT", "DOUBTFUL"):
                    if pj: ecarts.append(by[s]["displayName"])
                    deh[s] = 1.; continue
                if off == "QUESTIONABLE": INC.add((g, s))
                if off == "PROBABLE": PRO.add((g, s))
                # sinon le statut de Sorare, jusqu'à sa date de fin : un joueur « OUT » y garde parfois une projection
                st = {(i.get("status") or "").upper() for i in act if d < (i.get("expectedEndDate") or "9999")}; hs = st & {"OUT", "DOUBTFUL", "OFS"}
                if not off:
                    if hs and (t, j_et) not in REM:
                        if pj: corr.append(by[s]["displayName"])
                        deh[s] = 1.; continue
                    # équipe au complet dans le rapport sans lui, ou retour prévu depuis moins de trois jours : à confirmer
                    if hs or st & {"GTD", "QUESTIONABLE", "DTD"} or any((i.get("status") or "").upper() in ("OUT", "DOUBTFUL") and i.get("expectedEndDate") and i["expectedEndDate"] <= d and dt < jour(i["expectedEndDate"]) + D.timedelta(days=3) for i in act): INC.add((g, s))
                if pr and not pj: deh[s] = 1.
            x, ctx = M.avant(dt, t, o, a["homeTeam"]["slug"] == t, [(s, (by[s].get("cardPositions") or [None])[0] or 0) for s, _ in L], deh)
            for (s, f), y in zip(L, x):
                XX.append(y); KK.append(dict(g=g, t=t, d=dt, o=o, p=s, pr=int(pr), deh=int(s in deh), so=proj(f) or 0., **{"so_" + k: f[c] for c, k in zip(CP, ST)}))
            extra[(g, t)] = sorted(((M.normal(s), s) for s in deh if M.normal(s) >= 14 and M.J[s].h and (now - M.J[s].h[-1]["d"]).days <= 16), reverse=True)  # les absences récentes : les anciennes sont déjà dans les moyennes
            M.eq(t)["der"] = dt
            if N2 and t in N2["T"] and o in N2["T"]:
                H, Pj, te, dj = N2["M"], N2["P"], N2["T"][t], int((dt.timestamp() - 5 * 3600) // 86400) - 10957; vus = {Pj.get(s, s) for s, _ in L}; ds = [s for s, _ in L if s not in deh]
                ab = [z for z in [Pj.get(s, s) for s in deh] + [z for z in H.effectif(te, dj) if z not in vus] if z in H.J and H.J[z].eq == te]
                y, _ = H.avant(dj, nba.saison(dt) + 1, te, N2["T"][o], a["homeTeam"]["slug"] == t, [Pj.get(s, s) for s in ds], ab, 3 if dt.month in (5, 6) else 2)
                for s, z in zip(ds, y):
                    if z is not None and z["n"] >= 3:
                        f = dict(L)[s]; X2.append(z); K2.append((g, t, s)); S2.append([(proj(f) or np.nan) if pr else np.nan] + [f[c] for c in CP])
                H.E[te].der.append(dj)
        M.eq(t)["der"] = der
    print("  forfaits officiels pas encore vus par Sorare :", ecarts); print("  absents pour Sorare mais encore projetés :", len(corr), sorted(set(corr))); print("  incertains :", len(INC), "probables :", len(PRO)); XX = pd.DataFrame(XX); KK = pd.DataFrame(KK); XX, mi, v = nba.predit(R, XX, KK); jeux = collections.defaultdict(list)
    if X2:
        try:
            K2 = pd.DataFrame(K2, columns=["g", "t", "j"]); v2, m2 = nba2.prevoit(N2["R"], pd.DataFrame(X2).astype("float32"), K2, pd.DataFrame(S2, columns=nba2.SO).astype(float)); q = {k: i for i, k in enumerate(zip(KK.g, KK.p))}; anc = np.array(v, float); v = anc.copy(); mi = np.array(mi, float); nb = 0
            for g, p, e, m in zip(K2.g, K2.j, v2, m2):
                i = q[(g, p)]; gros = abs(e - anc[i]) > 4; nb += gros; v[i] = (e + anc[i]) / 2 if gros else e; mi[i] = (m + mi[i]) / 2 if gros else m
            try:   # cinq de départ confirmé : les minutes changent, le score suit
                if TI:
                    i2 = [q[k] for k in zip(K2.g, K2.j)]; Z = cinq.traits(pd.DataFrame(X2), (K2.g.astype(str) + "|" + K2.t).values, [TI.get(k, np.nan) for k in zip(K2.g, K2.j)], v[i2], mi[i2]); dm, dv = cinq.corrige(N2["R"]["CINQ"], Z)
                    for i, a_, b_ in zip(i2, dm, dv):
                        if abs(b_) >= .5: AV[i] = [round(float(v[i]), 1), round(float(mi[i]), 1)]; mi[i] = min(42., max(0., mi[i] + a_)); v[i] = max(0., v[i] + b_)
                    print("  cinq de départ : %d joueurs connus, %d projections corrigées, hausse max %.1f, baisse max %.1f" % (len(TI), len(AV), dv.max(), dv.min()))
            except Exception as e: AV = {}; print("  correction par le cinq impossible :", repr(e)[:300])
            try:
                from modele import risque
                pj = np.array([v[q[k]] for k in zip(K2.g, K2.j)]); qq = nba2.dispersion(N2["R"], pd.DataFrame(X2), [N2["P"].get(z, z) for z in K2.j], pj); QN = {q[k]: risque.tasse(w) for k, w in zip(zip(K2.g, K2.j), qq)}
                print("  dispersion : score à 20 %% moins projection, de %s" % np.quantile(qq[:, 6] - pj, (.05, .5, .95)).round(1))
            except Exception as e: print("  dispersion indisponible :", repr(e)[:300])
            print("  nouveau modèle : %d prévisions, écart moyen avec l'ancien %.2f, gros désaccords %d" % (len(K2), float(np.abs(v2 - np.array([anc[q[k]] for k in zip(K2.g, K2.j)])).mean()), nb))
        except Exception as e: print("  nouveau modèle en échec, ancien utilisé :", repr(e)[:300])
    nom = lambda s: by[s]["displayName"] if s in by else s
    try:
        sty = [[] if k.deh else style(N2, k.p, nba2.POSO.get((by[k.p].get("cardPositions") or [None])[0], 1), k.t, k.o, [(N2["P"].get(s, s), nom(s)) for n, s in extra.get((k.g, k.o), [])] if N2 else []) for k in KK.itertuples()]; print("  indications de style :", dict(collections.Counter(x[0] for l in sty for x in l)), "sur", len(sty))
    except Exception as e: sty = [[] for _ in KK.itertuples()]; print("  indications de style indisponibles :", repr(e)[:200])
    for i, k in enumerate(KK.itertuples()):
        if k.deh: e, m, c = 0., 0., [0.] * 7
        else:
            e, m = float(v[i]), float(mi[i]); r = [XX["r_" + s].iloc[i] * m for s in ST]; b = sum(x * W[s] for x, s in zip(r, ST)); f = max(.5, min(1.6, e / b)) if b > 1 else 1; c = [round(x * f, 1) for x in r]
        jeux[k.p].append(dict(id=k.g, date=k.d.strftime("%Y-%m-%dT%H:%M:%SZ"), opp=(club.get(k.o) or {}).get("shortName") or k.o, os=k.o, home=bool(XX.dom.iloc[i]), e=round(e, 1), mi=round(m, 1), mh=round(float(XX.m10.iloc[i]), 1), so=round(k.so, 1), c=c, ab=[nom(s) for n, s in extra[(k.g, k.t)] if s != k.p][:4], **({"q": QN[i]} if i in QN and not k.deh else {}), **({"sty": sty[i]} if sty[i] else {}), **({"st": TI[(k.g, k.p)]} if (k.g, k.p) in TI and not k.deh else {}), **({"av": AV[i]} if i in AV and not k.deh else {}), **({"out": 1} if k.deh else {"inc": 1} if (k.g, k.p) in INC else {"pb": 1} if (k.g, k.p) in PRO else {})))
    P = []
    for j in J:
        c = j.get("activeClub") or {}; b = (j["activeInjuries"] or [None])[0]; gm = sorted(jeux.get(j["slug"], []), key=lambda g: g["date"])
        p = dict(s=j["slug"], n=j["displayName"], im=S.image(j.get("avatarPictureUrl"), "https://assets.sorare.com/playerpicture/"), pos=((j.get("cardPositions") or ["basketball_guard"])[0]).replace("basketball_", ""), club=c.get("shortName") or c.get("name") or "Sans club", cs=c.get("slug"), l5=j["l5"], l10=j["l10"], et=etoiles(j["l10"]), games=gm)
        if b: p["bl"] = [b.get("kind"), (b.get("status") or "").upper(), b.get("expectedEndDate")]
        P.append(p)
    # terrain : ce que chaque adversaire laisse marquer (100 = moyenne), en tout et par poste
    ind = {t: [round(100 * q["fp"] / M.lg["fp"])] + [round(100 * x) for x in q["pos"]] for t, q in M.E.items()}
    clubs = []
    for t, c in club.items():
        if t not in E: continue
        gm = []
        for (d, g), L in sorted(E[t].items()):
            a = L[0][1]["anyGame"]; h = a["homeTeam"]["slug"] == t; o = a["awayTeam" if h else "homeTeam"]["slug"]
            gm.append(dict(date=d, opp=(club.get(o) or {}).get("shortName") or o, os=o, home=h, x=ind.get(o, [100] * 4)))
        clubs.append(dict(s=t, n=c.get("shortName") or c["name"], im=(c.get("pictureUrl") or "").replace("https://assets.sorare.com/", ""), games=gm))
    # suivi en conditions réelles : dernière prévision avant chaque match, comparée ensuite au vrai score
    U = json.load(open(SUI)) if os.path.exists(SUI) else {"a": {}, "f": []}
    for p in P:
        for g in p["games"][:1]:
            if g["e"] and jour(g["date"]) > now: U["a"][g["id"] + "|" + p["s"]] = [g["e"], g["so"], p["l10"]]
    for g, L in B["feuilles"].items():
        for x in L:
            q = U["a"].pop(g + "|" + x[0], None)
            if q and x[6]: U["f"].append(q + [x[3], B["liste"][g][0][:10]])
    lim = (now - D.timedelta(days=4)).strftime("%Y-%m-%d"); json.dump(U, open(SUI, "w"))
    f = np.array([x[:4] for x in U["f"] if x[1] and x[2] is not None], float); sui = dict(n=len(f), e=[round(float(np.abs(f[:, i] - f[:, 3]).mean()), 2) for i in range(3)]) if len(f) > 200 else None
    st = collections.Counter(p["bl"][1] for p in P if "bl" in p); print("  statuts d'absence :", dict(st)); print("  projetés :", sum(bool(p["games"]) for p in P), "clubs", len(clubs))
    os.makedirs("sortie", exist_ok=True)
    json.dump({"v": 1, "sport": "nba", "maj": round(time.time()), "genere": now.isoformat(), "set": actuel, "galeries": G, "players": P, "clubs": clubs, "suivi": sui, "paliers": paliers.lire(api, "nba"), "rapport": hr.isoformat() if hr else None}, open("sortie/nba.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("  écrit : %d Ko" % (os.path.getsize("sortie/nba.json") // 1024)); return KK, v


def choix(mode):
    """à la demande : oui. Sinon : toutes les 3 h, et tous les quarts d'heure dès 7 h avant le premier match jusqu'au dernier de la nuit"""
    try:
        with urllib.request.urlopen(URL + "?t=%d" % time.time(), timeout=30) as f: d = json.load(f)
        t = time.time(); p = D.datetime.fromtimestamp(t, ZoneInfo("Europe/Paris")); soir = (p.hour, p.minute) >= (20, 0) or (p.hour, p.minute) < (4, 30)  # la soirée est tenue par nba_soir.py ; ici, secours s'il s'arrête
        dep = {jour(x).timestamp() for x in d["departs"]}; age = (t - d["maj"]) / 3600
        go = mode or age > 2.9 or any(0 < x - t < 7 * 3600 for x in dep) and age > (.45 if soir else .15)
        # tout près d'un coup d'envoi, une seconde lecture quelques minutes plus tard
        bis = not soir and any(0 < x - t < 5400 for x in dep)
    except Exception as e: print(e); go, bis = True, False
    print("go =", bool(go), "bis =", bis)
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as f: f.write("go=%s\nbis=%s\n" % ("1" if go else "", "1" if bis else ""))


if __name__ == "__main__":
    if sys.argv[1:2] != ["choix"]: from modele import nba2, style_nba, cinq  # a besoin de numpy, absent pendant le choix
    if sys.argv[1:2] == ["choix"]: choix((sys.argv[2:] or [""])[0])
    else:
        api = S.Api(os.environ["SORARE_API_KEY"].strip()); os.makedirs("cache", exist_ok=True)
        B = json.load(open(F)) if os.path.exists(F) else {"liste": {}, "feuilles": {}, "jours": []}
        matchs(api, B); json.dump(B, open(F, "w")); a, G, J = collecte(api, B); calcule(B, J, G, a, api); print("  %d appels" % api.n)
