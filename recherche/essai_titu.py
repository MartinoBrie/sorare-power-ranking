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
U = X[X.mois >= "2026-02"].copy(); y = U.st; lig = [("tout", slice(None))] + [(g, U.comp == g) for g in GRANDS]
def note(n, p, dd=None):
    p = p.reindex(U.index).clip(.005, .995); o = []
    for l, m in lig:
        a, b = p[m], y[m]; k = a.rank(); auc = (k[b == 1].sum() - (b == 1).sum() * ((b == 1).sum() + 1) / 2) / ((b == 1).sum() * (b == 0).sum()); o.append(f"{l[:9]} Brier {((a-b)**2).mean():.4f} LL {-(b*np.log(a)+(1-b)*np.log(1-a)).mean():.4f} AUC {auc:.3f} justes {((a>.5)==b).mean():.3f}")
    print(f"RES {n:22s}", " | ".join(o), f"{time.time()-t0:.0f}s", flush=True)
note("titulaire dernier match", U.d1.clip(.12, .82)); note("part des 6 derniers", U.champ6.fillna(.3))
base = etude(["f1", "f4", "f12", "d1", "hg", "m3"], "x"); note("habitudes simples", base)
sc = [c for c in COL if c not in ("rot", "rot_c", "mandat", "fc", "fc_n")]; note("sans entraîneur", etude(sc, "x")); tout = etude(COL, "x"); note("complet", tout); note("sans dispo FPL", etude([c for c in COL if c != "chance"], "x"))
for f in (.5, 1.): note(f"complet équilibré {f}", pd.Series(equilibre(U, tout.reindex(U.index).values, f), index=U.index))
p = pd.Series(equilibre(U, tout.reindex(U.index).values, .5), index=U.index)
for l, m in lig[:1] + [("hors PL", U.comp != GRANDS[0])]: print("\n".join("RES " + z for z in (l + "\n" + pd.DataFrame({"p": p[m], "y": y[m]}).groupby(pd.cut(p[m], [0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1])).agg(n=("y", "size"), prevu=("p", "mean"), reel=("y", "mean")).round(3).to_string()).split("\n")))
for n, m in (("avant ou après l'Europe", (U.suiv_eu > 0) | (U.prec_eu > 0)), ("semaine normale", U.rep > 5.5), ("retour d'absence", U.hg >= 2), ("entraîneur qui tourne", U.rot > U.rot.quantile(.8)), ("entraîneur stable", U.rot < U.rot.quantile(.2)), ("nouvel entraîneur", U.mandat < 5)): print("RES", n, int(m.sum()), "prévu", round(p[m].mean(), 3), "réel", round(y[m].mean(), 3), "Brier", round(((p[m] - y[m]) ** 2).mean(), 4), "habitudes simples", round(((base.reindex(U.index)[m] - y[m]) ** 2).mean(), 4))
xi = []
for _, t in U.assign(p=p).groupby(["gid", "eq"]):
    if t.st.sum() >= 10: xi.append(t.nlargest(11, "p").st.sum() / min(11, t.st.sum()))
print("RES onze probable : bons titulaires sur 11 :", round(11 * np.mean(xi), 2), "sur", len(xi), "équipes")
