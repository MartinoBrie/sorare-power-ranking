import os,urllib.request as U,urllib.error
h={"Accept":"application/vnd.github+json","User-Agent":"gameweek","Authorization":"Bearer "+os.environ.get("GH_JETON","").strip()};B="https://api.github.com/repos/MartinoBrie/sorare-power-ranking/actions/workflows/nba.yml/"
for n,u,d in(("lecture",B+"runs?per_page=1",None),("lancement",B+"dispatches",b'{"ref":"main","inputs":{"mode":"nba"}}')):
    try:
        with U.urlopen(U.Request(u,d,h),timeout=30) as r:print("RES GH_JETON",n,r.status,"expire",r.headers.get("github-authentication-token-expiration"))
    except urllib.error.HTTPError as e:print("RES GH_JETON",n,"refusé",e.code)
