import json, os, collections, sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, ".")
import numpy as np, pandas as pd
import sorare_collecte as S
from modele.modele import forces, GRANDS, MOY
api = S.Api(os.environ["SORARE_API_KEY"])
cl = {}
for l in GRANDS: cl.update({c["slug"]: l for c in S.pages(lambda a: api(S.CLUBS, slug=l, after=a)["football"]["competition"]["clubs"])})
print("clubs", len(cl))
Q = """query C($slug:String!){ football { club(slug:$slug){ slug name shortName pictureUrl upcomingGames(first:8){ id date so5Fixture{ gameWeek } competition{ slug displayName } homeTeam{ slug shortName } awayTeam{ slug shortName } homeStats{ ...Cotes } awayStats{ ...Cotes } } } } }""" + S.EQUIPE
C = collections.Counter(); K = collections.Counter(); N = []
for i, s in enumerate(cl):
    try: c = api(Q, slug=s)["football"]["club"]
    except S.ErreurAPI as e: print("ERR", str(e)[:300]); break
    g = c["upcomingGames"]; N.append(len(g))
    for x in g: C[x["competition"]["slug"]] += 1; K[x["competition"]["slug"], bool((x["homeStats"] or {}).get("winOddsBasisPoints"))] += 1
    if i in (0, 50): print(json.dumps(c)[:700])
print("matchs par club", collections.Counter(N)); print(C); print(K)
d = pd.read_pickle("cache/d.pkl"); E = d[(d.dom == 1) & d.club & d.lf.notna()].drop_duplicates("gid").rename(columns={"eq": "hn", "adv": "an"})
print(E.comp.value_counts().head(20)); print("équipes", len(set(E.hn) | set(E.an)))
R = []
for m in pd.date_range("2026-08-15", "2026-12-20", freq="14D"):
    t0 = m.date(); te = E[(E.jour >= t0) & (E.jour < (m + pd.Timedelta(days=14)).date())]
    nat = E[~E.comp.isin(["friendlies"])]
    J = {k: forces(nat, t0, 90, k, ("lf", "la")) for k in (1, 3)}; F = {l: forces(E[E.comp == l], t0, 90, 3, ("lf", "la")) for l in GRANDS}
    for r in te.itertuples():
        o = {"c": r.comp if r.comp in GRANDS else "europe/coupes", "comp": r.comp, "y": r.lf, "y2": r.la}
        for k, f in J.items():
            try: o["j%d" % k], o["J%d" % k] = f(r.hn, r.an)
            except KeyError: pass
        if r.comp in F:
            try: o["f"], o["F"] = F[r.comp](r.hn, r.an)
            except KeyError: pass
        R.append(o)
R = pd.DataFrame(R)
for c, t in list(R.groupby("c")) + [(x, R[R.comp == x]) for x in R[R.c == "europe/coupes"].comp.value_counts().head(5).index]:
    o = {"n": len(t)}
    for n, a, b in (("joint1", "j1", "J1"), ("joint3", "j3", "J3"), ("ligue", "f", "F")):
        u = t.dropna(subset=[a, b])
        if len(u) > 5: y = np.r_[u.y, u.y2]; p = np.r_[u[a], u[b]]; o[n] = "n=%d mae %.2f corr %.2f" % (len(u), abs(y - p).mean(), np.corrcoef(y, p)[0, 1])
    y = np.r_[t.y, t.y2]; o["neutre"] = "mae %.2f" % abs(y - MOY).mean(); print(c, o)
