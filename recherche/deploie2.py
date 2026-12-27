import os,json,time,urllib.parse,sys;sys.path.insert(0,".")
from datetime import datetime,timedelta,timezone
import supa
supa.service();k=supa.rest("reglages?cle=eq.cle_veille&select=valeur")[0]["valeur"];print("::add-mask::"+k)
u=supa.rest("profils?sorare_slug=eq.martinobrie&select=id,notifs")[0];print("RES reglages",u["notifs"])
def ap():
    D=supa.rest("appareils?proprio=eq."+u["id"]+"&select=endpoint,cree_le");print("RES appareils",[(urllib.parse.urlparse(d["endpoint"]).hostname,d["cree_le"][:16]) for d in D])
ap()
supa.rest("alertes",{"proprio":u["id"],"cle":"essai|%d"%time.time(),"type":"essai","titre":"Notification d’essai","texte":"Si tu lis ceci, les alertes arrivent bien sur ton téléphone.","lieu":""},"POST")
print("RES envoi",supa.req(supa.BASE+"/functions/v1/veille",{},"POST",{"x-veille":k}));ap()
time.sleep(25)
for q in("select timestamp, event_message from function_logs where event_message like '%push%' or event_message like '%error%' order by timestamp desc limit 15","select timestamp, event_message from function_logs order by timestamp desc limit 8"):
    try:
        n=datetime.now(timezone.utc);f=lambda d:d.strftime("%Y-%m-%dT%H:%M:%SZ")
        r=supa.gestion("analytics/endpoints/logs.all?"+urllib.parse.urlencode({"sql":q,"iso_timestamp_start":f(n-timedelta(hours=20)),"iso_timestamp_end":f(n)}))
        for x in (r.get("result") or [])[:15]:print("RES log",datetime.fromtimestamp(x["timestamp"]/1e6,timezone.utc).strftime("%H:%M:%S"),x["event_message"][:220].replace("\n"," "))
        if not r.get("result"):print("RES log vide",str(r)[:200])
    except RuntimeError as e:print("RES log illisible",str(e)[:200])
