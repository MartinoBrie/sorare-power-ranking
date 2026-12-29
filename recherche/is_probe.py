import sys,os,json,urllib.request,urllib.error
sys.path.insert(0,".");import sorare_collecte as S
def raw(q):
    r=urllib.request.Request(S.URL,json.dumps({"query":q}).encode(),{"content-type":"application/json","user-agent":"outil-perso-sorare/1","APIKEY":os.environ["SORARE_API_KEY"].strip()})
    try:return json.load(urllib.request.urlopen(r,timeout=60))
    except urllib.error.HTTPError as e:return e.read()[:300].decode()
for sp in("NBA","FOOTBALL"):print("RES",sp,json.dumps(raw('{so5{so5Fixtures(sport:%s,first:5,aasmStates:["opened","started"]){nodes{slug gameWeek seasonGameWeek startDate endDate cutOffDate aasmState}}}}'%sp))[:1500])
