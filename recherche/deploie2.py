import os,json,time,collections,urllib.request,urllib.error,sys,secrets;sys.path.insert(0,".")
import supa
S=supa.service();C=supa.rest("reglages?cle=eq.code_invitation&select=valeur")[0]["valeur"];print("::add-mask::"+C);anon=supa.cles()[0]
U=supa.gens();moi=[u["id"] for u in U if u["sorare_slug"]=="martinobrie"][0]
A=supa.rest("alertes?select=type,titre,texte,cree_le,lu,pousse,proprio&order=id.desc&limit=200")
print("RES total",len(A),"par type",dict(collections.Counter(a["type"] for a in A)))
M=[a for a in A if a["proprio"]==moi];print("RES pour lui",len(M))
for a in M[:12]:print("RES  ",a["type"],a["titre"],"|",a["texte"],a["cree_le"][:16],"lu" if a["lu"] else "")
D=supa.rest("appareils?select=proprio");print("RES ses appareils",sum(d["proprio"]==moi for d in D))
V=supa.rest("veille?select=cle,maj");print("RES veille",[(v["cle"] if v["cle"]=="nba" else v["cle"].split(":")[0],v["maj"][:16]) for v in V])
print("RES appels",supa.gestion("database/query",{"query":"select status_code,count(*),max(created)::text from net._http_response group by 1"},"POST"))
# compte d'essai : même lecture que la page, puis suppression
m="essai-%s@example.com"%secrets.token_hex(5);p=secrets.token_urlsafe(18);H={"apikey":anon}
u=supa.req(supa.BASE+"/auth/v1/admin/users",{"email":m,"password":p,"email_confirm":True,"user_metadata":{"code":C,"pseudo":"essai"}},"POST",S)["id"]
try:
    supa.rest("profils?id=eq."+u,{"statut":"actif"},"PATCH")
    supa.rest("alertes",{"proprio":u,"cle":"essai","type":"abs","titre":"Essai"},"POST")
    j=supa.req(supa.BASE+"/auth/v1/token?grant_type=password",{"email":m,"password":p},"POST",H)["access_token"];h={**H,"Authorization":"Bearer "+j}
    q=supa.BASE+"/rest/v1/alertes?select=id,type,titre,texte,lieu,cree_le,lu&order=id.desc&limit=40"
    r=supa.req(q,None,"GET",h);print("RES lecture page",len(r),"ligne, la sienne seulement :",[x["titre"] for x in r]==["Essai"])
    supa.req(supa.BASE+"/rest/v1/alertes?id=eq.%d"%r[0]["id"],{"lu":True},"PATCH",h);print("RES marquée lue",supa.req(q,None,"GET",h)[0]["lu"])
    try:supa.req(supa.BASE+"/rest/v1/alertes?id=eq.%d"%r[0]["id"],{"titre":"x"},"PATCH",h);print("RES PROBLEME titre modifiable")
    except RuntimeError as e:print("RES titre protégé",str(e)[:60])
finally:supa.req(supa.BASE+"/auth/v1/admin/users/"+u,None,"DELETE",S);print("RES compte d'essai supprimé")
