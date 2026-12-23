import os,json,urllib.request as U,urllib.error
t=os.environ.get("SUPABASE_ACCESS_TOKEN","").strip();print("RES jeton présent",bool(t),"préfixe attendu",t.startswith("sbp_"),"| mot de passe présent",bool(os.environ.get("SUPABASE_DB_PASSWORD")))
def a(p):
    try:return json.load(U.urlopen(U.Request("https://api.supabase.com/v1/"+p,headers={"Authorization":"Bearer "+t,"User-Agent":"sorare-power-ranking"}),timeout=30))
    except urllib.error.HTTPError as e:print("RES ERR",p,e.code,e.read()[:200])
for p in a("projects") or []:print("RES projet",p.get("name"),p.get("id") or p.get("ref"),p.get("region"),p.get("status"))
