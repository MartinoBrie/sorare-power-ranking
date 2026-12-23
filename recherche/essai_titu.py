import sys, os, time, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, ".")
from modele.titu import *; from modele import titulaire as T, bzzoiro as Z; from modele.base import *
t0 = time.time()
if len(sys.argv) > 1: d = pd.read_pickle(sys.argv[1]); ch = None
else:
    d0 = sorare("cache/liste.json"); p, M0 = fpl(); r = relier(d0, p); d, *_ = preparer(d0, p, r, json.load(open("cache/bz2.json"))); EV = json.load(open("cache/bz_ev.json"))
    d["coach"] = [None if e is None or str(e) not in EV else EV[str(e)][4] if EV[str(e)][2] == b else EV[str(e)][5] for e, b in zip(d.ev, d.bt)]
    c = chances().set_index(["player_code", "saison", "gw"]).chance.to_dict(); code = r.set_index("slug").player_code.to_dict(); gw = M0.groupby("jour").agg(gw=("gw", lambda x: x.mode()[0]), saison=("saison", "first")); GW = gw.to_dict("index"); ch = True
X = tableau(d); print("RES lignes", len(X), "coach connu", round(X.coach.notna().mean(), 3), f"{time.time()-t0:.0f}s")
if ch:
    def ch_(s, dd, comp):
        if comp != GRANDS[0]: return np.nan
        g = GW.get(dd.date()); return c.get((code.get(s), g["saison"], g["gw"]), np.nan) if g else np.nan
    X["chance"] = [ch_(*v) for v in zip(X.slug, X.date, X.comp)]; print("RES dispo connue en PL", round(X[X.comp == GRANDS[0]].chance.notna().mean(), 3))
X["mois"] = X.date.dt.strftime("%Y-%m"); q = X.groupby(["comp", "mois", "gid", "eq"]).st.sum().groupby(["comp", "mois"]).mean().unstack(0).round(1); print("\n".join("RES " + z for z in ("titulaires suivis par match\n" + q.to_string()).split("\n")))
R = rotations(d[d.club & d.prim & (d.comp != "friendlies")].assign(st=lambda t: (t.gameStarted == 1).astype(int)).pipe(lambda t: t if "coach" in t else t.assign(coach=None))); 
if ch:
    f = R[(R.date > "2025-08-01") & R.chg.notna() & R["eq"].isin(X["eq"].unique())]; v = f.groupby("coach").chg.agg(["mean", "size"]); v = v[v["size"] >= 14].sort_values("mean"); print("RES rotation moyenne", round(f.chg.mean(), 3)); print("RES tournent le moins", [(k, round(a, 2), int(b)) for k, a, b in v.head(14).itertuples()]); print("RES tournent le plus", [(k, round(a, 2), int(b)) for k, a, b in v.tail(14).itertuples()]); print("RES cités", [(k, round(a, 2), int(b)) for k, a, b in v.itertuples() if "Enrique" in k or "nesio" in k])
    a = f.sort_values("date"); a["m1"] = a.groupby("coach").cumcount(); g = a[a["size"] if False else a.coach.isin(v.index)]; h = g.groupby("coach").apply(lambda t: pd.Series({"a": t.chg.iloc[::2].mean(), "b": t.chg.iloc[1::2].mean()})); print("RES habitude stable (matchs pairs / impairs)", round(h.corr().iloc[0, 1], 3))
def etude(cols, nom, mt=None, garde=False):
    global COL; s = COL; import modele.titu as Q; Q.COL = cols; O = []
    for x in sorted(X.mois.unique()):
        if x < "2026-02": continue
        a, b = X[X.mois < x], X[X.mois == x]; O.append(pd.Series(proba(apprend(a, 2), b), index=b.index))
    Q.COL = s; return pd.concat(O)
U = X[X.mois >= "2026-02"].copy(); y = U.st; EU = ~U.comp.isin(GRANDS); lig = [("saison championnats", (U.mois >= "2026-08") & ~EU), ("PL", (U.mois >= "2026-08") & (U.comp == GRANDS[0])), ("Liga", (U.mois >= "2026-08") & (U.comp == GRANDS[1])), ("Bund", (U.mois >= "2026-08") & (U.comp == GRANDS[2])), ("L1", (U.mois >= "2026-08") & (U.comp == GRANDS[3])), ("Europe", (U.mois >= "2026-08") & EU)]
def note(n, p, dd=None):
    p = p.reindex(U.index).clip(.005, .995); o = []
    for l, m in lig:
        a, b = p[m], y[m]; k = a.rank(); auc = (k[b == 1].sum() - (b == 1).sum() * ((b == 1).sum() + 1) / 2) / ((b == 1).sum() * (b == 0).sum()); o.append(f"{l[:9]} Brier {((a-b)**2).mean():.4f} LL {-(b*np.log(a)+(1-b)*np.log(1-a)).mean():.4f} AUC {auc:.3f} justes {((a>.5)==b).mean():.3f}")
    print(f"RES {n:22s}", " | ".join(o), f"{time.time()-t0:.0f}s", flush=True)
note("titulaire dernier match", U.d1.clip(.12, .82)); base = etude(["f1", "f4", "f12", "d1", "hg", "m3"], "x"); note("habitudes simples", base); tout = etude(COL, "x"); note("complet", tout)
for f in (.3, .6, 1.): note(f"équilibré {f}", pd.Series(equilibre(U, tout.reindex(U.index).values, f), index=U.index))
if ch:   # ancien modèle Premier League, sur les mêmes matchs
    ex = T.exemples(d, r, M0); ex["mois"] = ex.date.dt.strftime("%Y-%m"); O = []
    for x in sorted(ex.mois.unique()):
        a, b = ex[ex.mois < x], ex[ex.mois == x]
        if x >= "2026-08": w = T.apprendre(T.variables_t(a[T.NOMS[:5]], a.chance), a.y.values); O.append(b.assign(o=T.predire(T.variables_t(b[T.NOMS[:5]], b.chance), w)))
    O = pd.concat(O).merge(U.assign(n=tout.reindex(U.index))[["slug", "date", "n"]], on=["slug", "date"]); print("RES ancien modèle PL", len(O), "Brier ancien", round(((O.o - O.y) ** 2).mean(), 4), "nouveau", round(((O.n - O.y) ** 2).mean(), 4))
p = tout.reindex(U.index); m = U.mois >= "2026-08"
print("\n".join("RES " + z for z in pd.DataFrame({"p": p[m], "y": y[m]}).groupby(pd.cut(p[m], [0, .05, .2, .4, .6, .8, .9, 1])).agg(n=("y", "size"), prevu=("p", "mean"), reel=("y", "mean")).round(3).to_string().split("\n")))
xi = {}
for (g_, e_), t in U.assign(p=p)[m].groupby(["gid", "eq"]):
    if t.st.sum() == 11: xi.setdefault(t.comp.iloc[0], []).append(t.nlargest(11, "p").st.sum())
print("RES onze probable, bons titulaires sur 11 :", {k: (round(np.mean(v), 2), len(v)) for k, v in xi.items()})
z = U.assign(p=p)[m]; z = z[(z.p >= .6)]; print("RES filtre 60 % : vraiment titulaires", z.groupby("comp").st.mean().round(3).to_dict()); print("RES titulaires gardés", U.assign(p=p)[m & (y == 1)].groupby("comp").p.apply(lambda v: (v >= .6).mean()).round(3).to_dict())
