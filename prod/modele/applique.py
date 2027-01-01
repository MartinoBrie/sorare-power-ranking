"""Ajoute au fichier du site le score projeté, les moyennes par poste et la chance d'être titulaire.

Usage : python -m modele.applique site/sorare-data.json
Données : API Sorare, Fantasy Premier League, et FPL Core Insights (https://github.com/olbauday/FPL-Core-Insights) pour les xG / xA.
En cas d'erreur le programme s'arrête et le site garde sa dernière version.
"""
import json, os, pickle, sys, time, urllib.request, warnings
warnings.filterwarnings("ignore")
from . import bzzoiro
from .modele import *
from . import score as SC
from . import titulaire as T, titu, risque, troisieme
from .historique import charger
PL = GRANDS[0]


def fpl_direct():
    """État des joueurs en ce moment : disponibilité, et nouvelle éventuelle."""
    try:
        r = urllib.request.Request("https://fantasy.premierleague.com/api/bootstrap-static/", headers={"user-agent": "Mozilla/5.0 outil-perso"})
        e = pd.DataFrame(json.load(urllib.request.urlopen(r, timeout=60))["elements"])[["code", "status", "chance_of_playing_next_round", "news"]]; src = "en direct"
    except Exception as x:
        print("  FPL en direct indisponible :", x); s = "2026-2027"; e = pd.read_csv(f"{FPL}/{s}/playerstats.csv").drop_duplicates("id", keep="last"); src = "copie du jour"
        e["code"] = e.id.map(pd.read_csv(f"{FPL}/{s}/players.csv").drop_duplicates("player_id").set_index("player_id").player_code)
    e["chance"] = dispo(e.status, e.chance_of_playing_next_round); print("  disponibilités FPL :", src, len(e)); return e.dropna(subset=["code"]).drop_duplicates("code").set_index("code")


def bilan(t):
    """Moyennes sur les 5 et 15 derniers matchs joués en club, au poste demandé."""
    c = t[t.club & (t.comp != "friendlies")]; j = c[c.minsPlayed > 0]; o = {}
    if len(j):
        for n in (5, 15):
            x = j.tail(n); o["l%d" % n], o["ds%d" % n], o["aa%d" % n] = (round(float(x[k].mean()), 1) for k in ("score", "dec", "aa"))
    x = c.tail(10); o["s10"] = round(float((x.gameStarted == 1).mean()), 2) if len(x) else None
    return o


class Chances:
    """Disponibilité annoncée, de 0 à 100 ; vide quand on ne sait rien."""
    def __init__(self, passe, code, direct, J, compos):
        self.p, self.gw, self.saison = passe; self.code, self.d, self.J = code, direct, {q["s"]: q for q in J}; self.t = pd.Timestamp.now(tz="UTC"); self.bz = {}
        for x in compos: self.bz.update({s: v for s, v in x["abs"].items()})
    def passe(self, s, t, comp):
        k = t.date(); return self.p.get((self.code.get(s), self.saison.get(k), self.gw.get(k)), np.nan) if comp == PL else np.nan
    def absent(self, s, t):
        q, loin = self.J.get(s, {}), (t - self.t).total_seconds() > 12 * 86400; b = self.bz.get(s)
        if q.get("abs"): return not (pd.Timestamp(q["absf"]) < t if q.get("absf") else loin)
        return bool(b) and not loin and "doubt" not in b[0].lower()
    def __call__(self, s, t):
        c = self.code.get(s); q = self.J.get(s, {}); proche = (t - self.t).total_seconds() < 10 * 86400
        if q.get("lg") == PL and c in self.d.index:
            v = self.d.loc[c]; return 0. if v.status == "u" else float(v.chance) if proche else np.nan
        if self.absent(s, t): return 0.
        return 50. if proche and "doubt" in (self.bz.get(s) or [""])[0].lower() else np.nan


def main(chemin, rapide=False):
    site = json.load(open(chemin)); J = site["players"]; gal = site.get("galeries") or [{"cards": site["cards"]}]
    lg = {p["s"]: p["lg"] for p in J}; prim = {p["s"]: p["pos"] for p in J}; POS = set(PO)
    voulus, longs = set(), set()
    for p in J:
        if p["lg"] in GRANDS:
            voulus |= {(p["s"], p["pos"]), (p["s"], p["posc"])}; longs.add((p["s"], p["pos"]))
    for c in (c for g in gal for c in g["cards"]):
        if c["p"] in lg and c["pos"] and (c["r"] != "common" or lg[c["p"]] in GRANDS):
            voulus.add((c["p"], c["pos"][0]))
            if lg[c["p"]] in GRANDS: longs.add((c["p"], c["pos"][0]))
    voulus = {v for v in voulus if v[1] in POS}
    if rapide:   # l'historique ne change qu'une fois par jour : on reprend celui de la nuit
        d, r, prix, passe = pickle.load(open("cache/etat.pkl", "rb")); code = r.set_index("slug").player_code; print("  historique de la nuit :", len(d), "lignes")
    else:
        H = charger(voulus, {v for v in longs if v[1] in POS})
        liste = [{"cle": k, "slug": e["slug"], "prim": k == "%s|%s" % (e["slug"], prim.get(e["slug"])), "displayName": e.get("displayName", e["slug"]), "scores": list(e["m"].values())} for k, e in H.items() if tuple(k.split("|")) in voulus]
        json.dump(liste, open("cache/liste.json", "w"))
        d = sorare("cache/liste.json"); p, M0 = fpl(); r = relier(d, p); d, *_ = preparer(d, p, r, bzzoiro.charger()); d["coach"] = bzzoiro.entraineurs(d)
        code = r.set_index("slug").player_code; prix = p.sort_values("jour").groupby("player_code").prix.last(); g = M0.groupby("jour").agg(gw=("gw", lambda x: x.mode()[0]), saison=("saison", "first"))
        passe = (chances().set_index(["player_code", "saison", "gw"]).chance.to_dict(), g.gw.to_dict(), g.saison.to_dict()); pickle.dump((d, r, prix, passe), open("cache/etat.pkl", "wb"))
        print("  joueurs + postes :", len(liste), "| reliés à la FPL :", len(r), "| dernier match :", d[d.minsPlayed > 0].date.max(), "| dernier xG :", p.jour.max())
    # --- score projeté
    demain = pd.Timestamp.now(tz="UTC") + pd.Timedelta(days=1); F = d.groupby("j").tail(1).copy()
    F[["goals", "goalAssist", "aa", "score", "autre_pos", "neg_dec"]] = 0.0
    F["date"], F["jour"], F["gid"], F["comp"], F["minsPlayed"], F["gameStarted"] = demain, demain.date(), "futur", PL, 90.0, 1.0
    F[["lf", "la", "xg", "xa"]] = np.nan; F["prix"] = F.slug.map(code.map(prix))
    V = variables(pd.concat([d, F], ignore_index=True), ajuste=True)
    A = V[(V.gid != "futur") & V.prim & V.comp.isin(GRANDS) & (V.gameStarted == 1) & (V.date > "2025-08-01") & V.lf.notna()]; B = V[V.gid == "futur"].set_index("j")
    # second modèle : clubs uniquement, chance retirée de l'all-around, tous les scores possibles simulés
    dc = d[d.club & (d.comp != "friendlies")]; F2 = dc.groupby("j").tail(1).copy(); F2[["aa", "score", "gf", "ga", "lf", "la", "xg", "xa"]] = np.nan; F2[["goals", "goalAssist"]] = 0
    F2["date"], F2["gid"], F2["comp"], F2["minsPlayed"], F2["gameStarted"] = demain, "futur", PL, 90.0, 1.0
    W = SC.voisins(SC.etats(pd.concat([dc, F2], ignore_index=True), SC.effets(SC.contexte(dc), demain), **SC.REG), **SC.REG); AW = W[(W.gid != "futur") & W.prim & W.comp.isin(GRANDS) & (W.gameStarted == 1) & (W.date > "2025-08-01") & W.lf.notna()]; BW = W[W.gid == "futur"].drop_duplicates("j").set_index("j", drop=False)
    pa = W[W.gid != "futur"]; opp = SC.table(pa, "adv", pa.res, SC.REG["kopp"], SC.REG["hopp"], demain); env = SC.table(pa, "eq", pa.b0 - pa.groupby("pos").aaj.transform("mean"), 15, SC.REG["hopp"], demain)
    # force des équipes, apprise sur les cotes de toutes les compétitions de clubs à la fois :
    # les coupes d'Europe relient les championnats entre eux, donc un Barcelone - Arsenal se prévoit aussi
    M = d[(d.dom == 1) & d.club & (d.comp != "friendlies") & d.lf.notna()].drop_duplicates("gid").rename(columns={"eq": "hn", "adv": "an"})
    f = forces(M, demain.date(), 90, 1, ("lf", "la")); print("  ", len(M), "matchs avec cotes,", len(set(M.hn) | set(M.an)), "équipes,", len(A), "titularisations")
    def buts(g):
        """Buts attendus pour et contre : les cotes si elles existent, sinon la force des deux équipes."""
        if g.get("w") is not None and g.get("csOddsMe") and g.get("csOddsOpp"): return lambdas(g["w"], g["d"], g["l"], g["csOddsMe"], g["csOddsOpp"]), "cotes"
        try: return (f(g["ts"], g["os"]) if g["home"] else f(g["os"], g["ts"])[::-1]), "forces"
        except KeyError: return (MOY, MOY), "neutre"
    for c in site.get("clubs") or []:
        for g in c["games"]:
            x, g["s"] = buts(g); g["x"] = [round(float(v), 2) for v in x]
            for k in ("w", "d", "l", "csOddsMe", "csOddsOpp"): g.pop(k, None)
    v = [y for c in site.get("clubs") or [] for g in c["games"] if g["cp"] in GRANDS for y in g["x"]]
    site["buts"] = round(float(np.mean(v)), 3) if v else MOY; print("  clubs :", len(site.get("clubs") or []), "| buts attendus en moyenne :", site["buts"])
    L, ou, LW = [], [], []
    par = {}
    for s_, po in voulus: par.setdefault(s_, []).append(po)
    for q in J:
        for po in par.get(q["s"], []):
            k = "%s|%s" % (q["s"], po)
            if k not in B.index: continue
            for g in q["games"]:
                x, src = buts(g)
                z = B.loc[k].copy(); z["lf"], z["la"], z["pos"] = x[0], x[1], po; L.append(z); ou.append((g, po, src))
                if k in BW.index:
                    z = BW.loc[k].copy(); z["lf"], z["la"], z["pos"], z["dom"], z["f_opp"], z["f_env"], z["rang"] = x[0], x[1], po, int(g["home"]), opp.get((g["os"], po), 0.), env.get((g["ts"], po), 0.), len(L) - 1; LW.append(z)
    def net(X):
        for c in X.columns:
            if X[c].dtype == object:
                try: X[c] = pd.to_numeric(X[c])
                except (ValueError, TypeError): pass
        return X
    X = net(pd.DataFrame(L).reset_index(drop=True)); XW = net(pd.DataFrame(LW)); XW = XW.set_index(XW.rang.astype(int)); XW["c_lf"], XW["c_la"], XW["c_dom"] = XW.lf - MOY, XW.la - MOY, XW.dom - .5
    P0 = mecanique(A, X, **CFG); PN = SC.predit(AW, XW, **SC.REG); P = SC.melange(P0, PN); e = []
    # troisième modèle : corrige les deux premiers, sans jamais s'en éloigner de plus de quelques points ; en cas de panne on garde l'ancienne règle
    vieux, fin3, avis = troisieme.final(P.pred), None, None
    try:
        t0 = time.time(); BZ = json.load(open(bzzoiro.CACHE)); F3 = "cache/troisieme.pkl"; av = None
        TT = troisieme.brut(troisieme.table(W), troisieme.joueurs(BZ)); M3 = troisieme.Troisieme(TT)
        if rapide and os.path.exists(F3): av = pickle.load(open(F3, "rb"))
        if av is None or len(av) != len(TT[TT.pos != "Goalkeeper"]): av = troisieme.aveugle(TT); pickle.dump(av, open(F3, "wb"))
        X3 = troisieme.brut(XW.assign(ev="futur"), troisieme.joueurs(BZ, demain)); k3 = M3(X3); avis = pd.DataFrame({"k": k3, "n": X3.q25_m}).reindex(P.index)
        P["pred"] = troisieme.final(P.pred, avis.k, avis.n); e3 = pd.Series(P.pred.values - vieux, P.index); corr = e3.abs() > .005; assert np.nanmax(e3.abs()) < 6 and abs(e3[corr].mean()) < 1.5, "correction anormale : %.2f / %.2f" % (np.nanmax(e3.abs()), e3[corr].mean())
        fin3 = lambda F: troisieme.final(F.pred, av.k.reindex(F.index), av.n.reindex(F.index)); print("  troisième modèle : appris sur", M3.n, "titularisations | prévisions corrigées", int(corr.sum()), "sur", len(P), "| écart moyen", round(float(e3[corr].abs().mean()), 2), "biais", round(float(e3[corr].mean()), 2), "max", round(float(e3.abs().max()), 2), "|", round(time.time() - t0), "s")
    except Exception as x: P["pred"], fin3 = vieux, None; print("  troisième modèle indisponible, ancienne règle gardée :", repr(x)[:300])
    print("  score projeté : simulés", len(PN), "sur", len(P0), "| corrélation des deux modèles", round(np.corrcoef(P0.pred.loc[PN.index], PN.pred)[0, 1], 3), "| manquants", int(PN.pred.isna().sum()))
    try:   # dispersion : scores dépassés dans 95 % ... 5 % des cas ; en cas d'échec la page garde un écart moyen
        t0 = time.time(); fr = risque.foot(A, AW, lambda a, b: mecanique(a, b, **CFG), lambda a, b: SC.predit(a, b, **SC.REG), SC.melange, final=fin3); ok = P.pred.notna(); PQ = dict(zip(P.index[ok], fr(P.pred[ok].values, P.pdec[ok].values, P.slug[ok].values, P.pos[ok].values)))
        w = np.array(list(PQ.values())); print("  dispersion : apprise sur", fr.n, "titularisations | score à 20 % moins projection, de", np.quantile(w[:, 6] - P.pred[ok].values, (.05, .5, .95)).round(1), "|", round(time.time() - t0), "s")
    except Exception as x: PQ = {}; print("  dispersion indisponible :", repr(x)[:300])
    rg = {}
    for q in J:
        for n, g in enumerate(sorted(q["games"], key=lambda g: g["date"])): rg[id(g)] = n
    for i, (g, po, src) in enumerate(ou):
        k = P.loc[i]
        if np.isfinite(k.pred):
            g.setdefault("m", {})[po] = {"e": round(float(k.pred), 1), "d": round(100 * float(k.pdec), 1), "x": [round(float(k.lf), 2), round(float(k.la), 2)], "s": src, **({"q": risque.tasse(PQ[i])} if i in PQ and rg.get(id(g), 9) < 4 else {})}; e.append(k.pred)
    e = np.array(e); assert len(e) > 2000 and 40 < e.mean() < 60 and e.std() < 15, "prévisions anormales"
    # --- moyennes par poste
    G = {k: t for k, t in d.groupby("j", sort=False)}
    for q in J: q["pf"] = {po: bilan(G["%s|%s" % (q["s"], po)]) for po in par.get(q["s"], []) if "%s|%s" % (q["s"], po) in G}
    # --- titularisations
    eqs = {c["s"] for c in site.get("clubs") or []}; eff = {}
    for q in J:
        ts = [g["ts"] for g in q["games"] if g.get("ts") in eqs]
        if q["lg"] in GRANDS and ts: eff[q["s"]] = ts[0]
    u = d.dropna(subset=["bt"]).sort_values("date"); bt = {int(v): k for k, v in u.groupby("eq").bt.last().items() if k in eqs}; bp = {int(v): k for k, v in d.dropna(subset=["bp"]).drop_duplicates("slug").set_index("slug").bp.items()}
    compos = bzzoiro.prochains(bt, bp); ch = Chances(passe, code.to_dict(), fpl_direct(), J, compos); cle = lambda e, t: (e, str(t)[:10])
    S = titu.previsions(d, site.get("clubs") or [], eff, ch, {x["eq"]: x["coach"] for x in compos if x["coach"]}); S = {(s_, e_, t[:10]): v for (s_, e_, t), v in S.items()}; lv = [(q["s"], g["ts"], g["date"][:10], q["pos"], g["m"][q["pos"]]["e"]) for q in J if q["s"] in eff for g in q["games"] if g.get("ts") and q["pos"] in (g.get("m") or {})]; S0 = S; S, nl = titu.niveau(S, lv); print("  titularisations ajustées au niveau :", nl, "| écart moyen %.3f, max %.3f" % ((lambda z: (np.mean(z), np.max(z)))([abs(S[k] - S0[k]) for k in S0]) if S0 else (0, 0))); CO = {cle(x["eq"], x["date"]): x for x in compos}; gk = {}
    for q in J:   # contrôle : les gardiens des équipes où l'un d'eux est annoncé absent
        g = min((g for g in q["games"] if g.get("ts")), key=lambda g: g["date"], default=None)
        if g and q["pos"] == "Goalkeeper" and (q["s"], g["ts"], g["date"][:10]) in S: gk.setdefault(g["ts"], []).append((round(100 * S[(q["s"], g["ts"], g["date"][:10])]), q["n"], ch.absent(q["s"], pd.Timestamp(g["date"]))))
    print("  équipes avec un gardien absent :", {e: [(n_, v) for v, n_, _ in sorted(z, reverse=True)] for e, z in gk.items() if any(x[2] for x in z)})
    n = off = 0; arch = {}
    for q in J:
        q["start"], q["src"] = None, None; q.pop("dispo", None)
        for g in q["games"]:   # le pourcentage officiel de Sorare reste prioritaire dès que l'API le donne (vide depuis le 14/09/2026)
            for c in ("of", "xi"): g.pop(c, None)
            if g.get("sorare") is not None: g["start"] = g["sorare"]; off += 1; continue
            g.pop("start", None); v = S.get((q["s"], g.get("ts"), g["date"][:10])); x = CO.get(cle(g.get("ts"), g["date"]))
            if v is None: continue
            g["start"] = int(round(100 * v)); n += 1
            if x and x["nxi"] >= 11:
                if x["statut"] == "confirmed" and len(x["xi"]) >= 9: g["start"], g["of"] = (100 if q["s"] in x["xi"] else 0), 1
                elif x["statut"] == "predicted": g["xi"] = int(q["s"] in x["xi"]); arch.setdefault("%s|%s" % cle(x["eq"], x["date"]), {})[q["s"]] = [round(v, 3), g["xi"]]
        if q["s"] in ch.bz and not q.get("abs") and "doubt" not in ch.bz[q["s"]][0].lower(): q["abs"] = "Suspendu" if "suspen" in " ".join(ch.bz[q["s"]]).lower() else "Blessé" if "injur" in ch.bz[q["s"]][0].lower() else "Indisponible"
        if q["lg"] == PL and code.get(q["s"]) in ch.d.index:
            w = ch.d.loc[code[q["s"]]]
            if w.chance == 0: q["abs"] = q.get("abs") or {"s": "Suspendu", "i": "Blessé"}.get(w.status, "Indisponible")
            elif w.chance < 100: q["dispo"] = int(w.chance)
    try: vieux = json.load(open("cache/compos.json"))   # gardé pour mesurer plus tard qui voit le plus juste : nous ou Bzzoiro
    except (OSError, ValueError): vieux = {}
    vieux.update(arch); json.dump(vieux, open("cache/compos.json", "w")); mv = d.dropna(subset=["b_market_value_eur"]).sort_values("date").groupby("slug").b_market_value_eur.last() if "b_market_value_eur" in d else {}
    json.dump({k: float(v) for k, v in dict(mv).items()}, open("cache/mv.json", "w"))
    for q in J:
        for g in q["games"]:
            for c in ("csOddsMe", "csOddsOpp", "ts", "os", "sorare"): g.pop(c, None)
    for c in site.get("clubs") or []:
        for g in c["games"]: g.pop("ts", None); g.pop("os", None)
    site["modele"] = {"matchs": int(len(A)), "date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    json.dump(site, open(chemin, "w", encoding="utf8"), ensure_ascii=False)
    print("  prévisions :", len(e), "| moyenne", e.mean().round(1), "|", pd.Series([s for *_, s in ou]).value_counts().to_dict(), "| titularisations connues :", n, "| dont données par Sorare, par match :", off)
    P["ligue"] = [lg[z.slug] for z in L]; P["src"] = [s for *_, s in ou]; P = P.drop_duplicates("slug" if "slug" in P else "nom")
    print(P[P.ligue.isin(GRANDS)].groupby("ligue").apply(lambda t: t.nlargest(6, "pred"))[["nom", "pos", "lf", "la", "eaa", "pdec", "pred", "f_n"]].round(2).to_string())
    c = pd.DataFrame([(q["l5"], q["pf"][q["pos"]].get("l5"), q["l15"], q["pf"][q["pos"]].get("l15"), q["pf"][q["pos"]]["s10"]) for q in J if q["pf"].get(q["pos"], {}).get("l5") is not None and q["l5"] is not None], columns=["a", "b", "c", "d", "s"]).astype(float); c = c[c.s >= .9]
    print("  L5 calculé / Sorare (titulaires réguliers) : écart moyen", (c.a - c.b).abs().mean().round(2), "| L15", (c.c - c.d).abs().mean().round(2))
    for q in J:
        if q["s"] == "matheus-luiz-nunes": print("  NUNES", q["pos"], q["posc"], q["start"], q["pf"], [g.get("m") for g in q["games"]][:1])


if __name__ == "__main__":
    main(sys.argv[1], "rapide" in sys.argv[2:])
