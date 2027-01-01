#!/usr/bin/env python3
"""NBA : fiche des forfaits pour la surveillance, et alertes quand des absences de dernière minute font bondir la projection d'un joueur.

La référence d'un match est la première projection faite dans les 30 heures qui le précèdent ; seules les absences apparues depuis comptent.
"""
import json, os, sys, time
from datetime import datetime
import supa
BASE = "cache/nba_reference.json"; ts = lambda x: datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp()
DEBUT = 2.5   # points gagnés par un remplaçant qui débute
HAUSSE, PART, MINI, POIDS = 5, 1.25, 20, 14   # points gagnés, hausse relative, projection finale, moyenne L10 d'un absent qui compte


def fiche(P, t):
    "prochain match de chaque joueur : [match, forfait, incertain, statut]"
    R = {}
    for p in P:
        g = next((g for g in p["games"] if t < ts(g["date"]) < t + 36 * 3600), None)
        if g: R[p["s"]] = [g["id"], int(bool(g.get("out"))), int(bool(g.get("inc"))), (p.get("bl") or [0, None])[1] or None]
    return R


def hausses(P, B, t):
    "met la référence à jour et renvoie {joueur: (match, avant, après, absents, étoiles)}"
    J = {}; R = {}
    for p in P:
        for g in p["games"]:
            if t < ts(g["date"]) < t + 30 * 3600: J.setdefault(g["id"], []).append((p, g))
    for i, L in J.items():
        if i not in B: B[i] = {"t": round(max(ts(g["date"]) for _, g in L)), "e": {p["s"]: g["e"] for p, g in L}, "o": [p["s"] for p, g in L if g.get("out")]}; continue
        b = B[i]; vieux = set(b["o"]); neufs = {}
        for p, g in L:
            if g.get("out") and p["s"] not in vieux and (p.get("l10") or 0) >= POIDS: neufs.setdefault(p.get("cs"), []).append((p["l10"], p["n"]))
        for p, g in L:
            a, e = b["e"].get(p["s"]), g["e"]; q = [n for _, n in sorted(neufs.get(p.get("cs"), []), reverse=True)]
            if q and a is not None and p["s"] not in vieux and not g.get("out") and ts(g["date"]) < t + 14 * 3600 and e >= MINI and e - a >= HAUSSE and e >= PART * a: R[p["s"]] = (g, a, e, q, p)
    for i in [i for i, b in B.items() if b["t"] < t - 6 * 3600]: del B[i]
    return R


def debuts(P, t):
    "remplaçants qui débutent, cinq confirmé : {joueur: (match, avant, après, None, étoiles)}"
    R = {}
    for p in P:
        for g in p["games"]:
            a = (g.get("av") or [None])[0]
            if g.get("st") == 1 and a is not None and t < ts(g["date"]) < t + 6 * 3600 and g["e"] >= MINI and g["e"] - a >= DEBUT: R[p["s"]] = (g, a, g["e"], None, p)
    return R


def lignes(R, cartes, qui, maxi=3):
    "au plus trois joueurs par personne, parmi ses propres cartes"
    v = lambda x: ("%.0f" % x); L = []
    for s, (g, a, e, q, p) in sorted(R.items(), key=lambda x: x[1][1] - x[1][2]):
        if s in cartes and len(L) < maxi:
            et = p.get("et"); eto = " %s étoile%s." % (("%g" % et).replace(".", ","), "s" if et >= 2 else "") if et else ""
            if q is None: L.append({"proprio": qui, "cle": "debut|%s|%s" % (s, g["id"]), "type": "hausse", "titre": "%s débute ce soir" % p["n"], "lieu": "nba|compos", "texte": "%s points projetés, %s avant l’annonce du cinq.%s" % (v(e), v(a), eto)}); continue
            L.append({"proprio": qui, "cle": "hausse|%s|%s|%d" % (s, g["id"], e // 8), "type": "hausse", "titre": "%s passe à %s points projetés" % (p["n"], v(e)), "lieu": "nba|compos",
                "texte": "%s avant.%s Absent%s : %s." % (v(a), eto, "s" if len(q) > 1 else "", ", ".join(q[:3]))})
    return L


def main(f="sortie/nba.json"):
    d = json.load(open(f)); t = time.time(); B = json.load(open(BASE)) if os.path.exists(BASE) else {}; R = hausses(d["players"], B, t); json.dump(B, open(BASE, "w"), separators=(",", ":"))
    supa.rest("veille?on_conflict=cle", {"cle": "nba", "valeur": fiche(d["players"], t), "maj": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, "POST", Prefer="resolution=merge-duplicates")
    G = {g["pseudo"]: {c["p"] for c in g["cards"]} for g in d["galeries"]}; L = [x for u in supa.gens() for S_ in (R, debuts(d["players"], t)) for x in lignes(S_, G.get(u["sorare_slug"], ()), u["id"])]
    if L: supa.rest("alertes?on_conflict=proprio,cle", L, "POST", Prefer="resolution=ignore-duplicates")
    print("  alertes NBA : %d matchs suivis, %d joueurs en forte hausse, %d alertes" % (len(B), len(R), len(L)))


if __name__ == "__main__": main(*sys.argv[1:])
