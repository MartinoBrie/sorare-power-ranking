import os,sys;sys.path.insert(0,".")
import sorare_collecte as S
a=S.Api(os.environ["SORARE_API_KEY"].strip())
for t,sel in (("anyPlayer(slug:\"nikola-jokic-19950219\")","{... on NBAPlayer{%s}}"),("anyPlayer(slug:\"nikola-jokic-19950219\")","{... on NBAPlayer{... on AnyPlayerInterface{%s}}}"),("anyCard(slug:\"mitchell-robinson-19980401-2026-common-2bbf374a-74b1-49bc-b2b5-dd536e8b6587\")","{... on NBACard{%s}}")):
    for f in("starRating","stars","star","rating","starsCount","starRank","starTier","currentStarRating","l10Stars","starLevel","starCount","averageScoreStars"):
        try:print("RES OK",f,a("{%s%s}"%(t,sel%f)))
        except S.ErreurAPI as e:
            m=str(e)
            if "Did you mean" in m or "doesn't exist" not in m:print("RES",f,m[:300])
