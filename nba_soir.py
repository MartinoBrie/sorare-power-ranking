#!/usr/bin/env python3
"""Soirées NBA : une seule tâche reste ouverte et relit absences, minutes et scores tous les quarts d'heure, de 20 h à 4 h 30 (Paris).

GitHub coupe une tâche au bout de 6 h : elle s'arrête avant et demande elle-même la suivante (sortie suite=1).
"""
import datetime as D, json, os, subprocess, sys, time, urllib.request
from zoneinfo import ZoneInfo
PARIS = ZoneInfo("Europe/Paris"); DUREE = 5 * 3600; MIN = (7, 22, 37, 52)  # finit quelques minutes avant les coups d'envoi (heure pile et demie)
URL = "https://raw.githubusercontent.com/MartinoBrie/sorare-power-ranking/donnees/nba-etat.json"
def bornes(t):
    "début et fin de la soirée en cours ou à venir"
    p = D.datetime.fromtimestamp(t, PARIS); j = p.date() - D.timedelta(1) if (p.hour, p.minute) < (4, 30) else p.date(); f = lambda d, h, m: D.datetime(d.year, d.month, d.day, h, m, tzinfo=PARIS).timestamp()
    return f(j, 20, 0), f(j + D.timedelta(1), 4, 30)
def suivant(t):
    "prochain passage : 07, 22, 37 ou 52"
    b = t - t % 3600; return min(x for h in (0, 3600) for x in (b + h + m * 60 for m in MIN) if x > t)
def departs():
    with urllib.request.urlopen(URL + "?t=%d" % time.time(), timeout=30) as r: return [D.datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp() for x in json.load(r)["departs"]]
def passage():
    for c in (["git", "pull", "-q", "--ff-only"], [sys.executable, "supa.py", "pseudos"], [sys.executable, "-u", "nba_maj.py"], ["bash", "nba_pousse.sh"], [sys.executable, "-u", "suivi.py", "nba", "sortie/nba.json"], [sys.executable, "supa.py", "nba", "sortie/nba.json"], [sys.executable, "alertes.py"]):
        r = subprocess.run(c, timeout=1500)
        if r.returncode and c[0] != "git" and not {"suivi.py", "alertes.py"} & set(c): raise RuntimeError(" ".join(c[-2:]))
CINQ = "https://stats.nba.com/js/data/leaders/00_daily_lineups_%s.json"
def confirmes():
    "équipes dont le cinq de départ est confirmé ; None si le fichier est illisible"
    j = D.datetime.now(ZoneInfo("America/New_York")).strftime("%Y%m%d")
    try:
        with urllib.request.urlopen(urllib.request.Request(CINQ % j, headers={"User-Agent": "sorare-power-ranking (projet perso)"}), timeout=20) as r: G = json.load(r).get("games") or []
    except Exception: return None
    S = set()
    for g in G:
        for c in ("homeTeam", "awayTeam"):
            L = [p for p in (g.get(c) or {}).get("players") or [] if p.get("position")]
            if len(L) == 5 and all(p.get("lineupStatus") == "Confirmed" for p in L): S.add(g[c].get("teamAbbreviation"))
    return S
def attend(x, jeux, vus):
    "attend le prochain passage, mais part tout de suite si un nouveau cinq est confirmé dans l'heure avant un match"
    while True:
        t = time.time()
        if t >= x: return
        if x - t > 60 and any(0 < h - t < 3600 for h in jeux):
            c = confirmes()
            if c is not None and c - vus: print("nouveaux cinq confirmés :", sorted(c - vus), flush=True); return
        time.sleep(min(60, max(0, x - time.time())))
def main():
    t0 = time.time(); a, b = bornes(t0); n = rate = 0
    if a - t0 > 3 * 3600: return print("trop tôt")
    try: jeux = [x for x in departs() if a - 1800 < x < b + 3600]
    except Exception as e: jeux = [b]; print("calendrier illisible :", e)
    if not jeux: return print("pas de match cette nuit")
    vus = confirmes() or set()
    while True:
        t = time.time(); x = suivant(max(t, a))
        if x > b or x - t0 > DUREE: break
        attend(x, jeux, vus); vus |= confirmes() or set(); print("== passage de", D.datetime.now(PARIS).strftime("%H:%M"), flush=True)
        try: passage(); n += 1
        except Exception as e: rate += 1; print("  passage raté :", repr(e)[:200], flush=True)
        print("== fini à", D.datetime.now(PARIS).strftime("%H:%M"), flush=True)
    suite = suivant(time.time()) <= b; print("passages réussis : %d, ratés : %d, suite : %s" % (n, rate, suite))
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as f: f.write("suite=%s\n" % ("1" if suite else ""))
    if rate > n: sys.exit(1)
if __name__ == "__main__": main()
