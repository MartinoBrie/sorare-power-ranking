import sys,os,json,urllib.request
sys.path.insert(0,".");import sorare_collecte as S
def api(q,**v):
    r=urllib.request.Request(S.URL,json.dumps({"query":q,"variables":v}).encode(),{"content-type":"application/json","user-agent":"outil-perso-sorare/1","APIKEY":os.environ["SORARE_API_KEY"].strip()})
    j=json.load(urllib.request.urlopen(r,timeout=60));assert not j.get("errors"),j;return j["data"]
for lg in("premier-league-gb-eng","ligue-1-fr","bundesliga-de","laliga-es"):
    c=S.pages(lambda c: api(S.CLUBS, slug=lg, after=c)["football"]["competition"]["teams"]);print("RES",lg,len(c),"sans nom",sum(not x.get("slug") for x in c)) if hasattr(S,"pages") else print("RES",lg,len(api(S.CLUBS,slug=lg,after=None)["football"]["competition"]["teams"]["nodes"]))
