import os,json,time,urllib.request,urllib.error,sys;sys.path.insert(0,".")
import supa
supa.service();k=supa.rest("reglages?cle=eq.cle_veille&select=valeur")[0]["valeur"];print("::add-mask::"+k)
def ap(h):
    try:return urllib.request.urlopen(urllib.request.Request(supa.BASE+"/functions/v1/veille",b"{}",{"Content-Type":"application/json",**h}),timeout=120).read().decode()
    except urllib.error.HTTPError as e:return "%d %s"%(e.code,e.read()[:300].decode())
print("RES sans clé",ap({}))
for _ in range(2):print("RES veille",ap({"x-veille":k}))
print("RES cron",supa.gestion("database/query",{"query":"select jobname,schedule,active from cron.job"},"POST"))
A=supa.rest("alertes?select=type,titre,texte,proprio&order=id.desc&limit=30");moi=[u["id"] for u in supa.gens() if u["sorare_slug"]=="martinobrie"][0]
print("RES alertes",len(A),"dont pour martinobrie :",[(a["type"],a["titre"],a["texte"]) for a in A if a["proprio"]==moi][:8])
