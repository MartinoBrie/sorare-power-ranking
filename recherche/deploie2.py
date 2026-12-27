import sys,secrets;sys.path.insert(0,".")
import supa
S=supa.service();C=supa.rest("reglages?cle=eq.code_invitation&select=valeur")[0]["valeur"];print("::add-mask::"+C);anon=supa.cles()[0]
supa.gestion("database/query",{"query":open("serveur/base.sql").read()},"POST");print("RES base ok")
m="essai-%s@example.com"%secrets.token_hex(5);p=secrets.token_urlsafe(18);H={"apikey":anon}
u=supa.req(supa.BASE+"/auth/v1/admin/users",{"email":m,"password":p,"email_confirm":True,"user_metadata":{"code":C,"pseudo":"essai"}},"POST",S)["id"]
try:
    supa.rest("profils?id=eq."+u,{"statut":"actif"},"PATCH");n=lambda:len(supa.rest("alertes?select=id&vide=eq.false&proprio=neq."+u));a=n()
    for k in("a","b"):supa.rest("alertes",{"proprio":u,"cle":k,"type":"abs","titre":k},"POST")
    j=supa.req(supa.BASE+"/auth/v1/token?grant_type=password",{"email":m,"password":p},"POST",H)["access_token"];h={**H,"Authorization":"Bearer "+j};q=supa.BASE+"/rest/v1/alertes?vide=eq.false"
    supa.req(q+"&proprio=eq."+u,{"vide":True,"lu":True},"PATCH",h);print("RES reste",len(supa.req(q+"&select=id",None,"GET",h)),"alertes des autres intactes",n()==a)
    r=supa.rest("alertes?on_conflict=proprio,cle",{"proprio":u,"cle":"a","type":"abs","titre":"a"},"POST",Prefer="resolution=ignore-duplicates,return=representation");print("RES recréée",len(r or []))
finally:supa.req(supa.BASE+"/auth/v1/admin/users/"+u,None,"DELETE",S);print("RES compte d'essai supprimé")
