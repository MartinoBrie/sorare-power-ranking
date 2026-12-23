import sys,time;sys.path.insert(0,".")
import supa
A,_=supa.cles();code=supa.rest("reglages?cle=eq.code_invitation")[0]["valeur"];print("::add-mask::"+code);m="essai-limite-%d@example.com"%time.time()
u=supa.req(supa.BASE+"/auth/v1/signup",{"email":m,"password":"motdepasse-essai-1","data":{"pseudo":"essai","code":code}},"POST",{"apikey":A});i=u["user"]["id"];H={"apikey":A,"Authorization":"Bearer "+u["access_token"]}
def syn():
    try:return "ok",supa.req(supa.BASE+"/functions/v1/api",{"action":"synchro","sport":"nba"},"POST",H)
    except RuntimeError as e:return "refus",str(e)[-150:]
try:
    p=supa.rest("profils?id=eq."+i)[0];print("RES nouveau compte",p["statut"],p["role"])
    supa.rest("profils?id=eq."+i,{"statut":"actif","sorare_slug":"sorare"},"PATCH")
    print("RES utilisateur",syn(),syn());supa.rest("profils?id=eq."+i,{"synchro_nba":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime(time.time()-3700))},"PATCH");print("RES après 1 h 01",syn())
    supa.rest("profils?id=eq."+i,{"role":"admin"},"PATCH");print("RES admin",syn()[0],syn()[0])
finally:
    supa.req(supa.BASE+"/auth/v1/admin/users/"+i,None,"DELETE",supa.service());supa.req(supa.BASE+"/storage/v1/object/donnees",{"prefixes":["galeries/%s-nba.gz"%i]},"DELETE",supa.service());print("RES comptes restants",len(supa.rest("profils?select=id")))
