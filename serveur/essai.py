"""Contrôle des droits avec de faux comptes, supprimés à la fin."""
import sys,time,json,gzip,urllib.parse;sys.path.insert(0,".")
import supa
A,_=supa.cles();H={"apikey":A};N=[0,0]
def ok(n,c,x=""):N[not c]+=1;print("RES","ok " if c else "ÉCHEC",n,x if not c else "")
def ess(f):
    try:return f(),None
    except RuntimeError as e:return None,str(e)
def ins(m,p="motdepasse-essai-1",code=None):return ess(lambda:supa.req(supa.BASE+"/auth/v1/signup",{"email":m,"password":p,"data":{"pseudo":m.split("@")[0],"code":code or ""}},"POST",H))
def con(m,p="motdepasse-essai-1"):return ess(lambda:supa.req(supa.BASE+"/auth/v1/token?grant_type=password",{"email":m,"password":p},"POST",H))
def moi(j,p,c=None,m=None,b=False,**h):return ess(lambda:supa.req(supa.BASE+p,c,m,{**H,"Authorization":"Bearer "+j,**h},b))
api=lambda j,a,**k:moi(j,"/functions/v1/api",{"action":a,**k},"POST")
vrais=supa.rest("profils?select=id,email,role");print("RES vrais comptes déjà là",len(vrais))
if any(not v["email"].startswith("essai-") for v in vrais):print("RES arrêt : de vrais comptes existent, droits vérifiés autrement");sys.exit()
T=str(int(time.time()));ids=[]
try:
    a,e=ins("essai-admin-%s@example.com"%T);ok("premier compte",a and a.get("access_token"),e);ja=a["access_token"];ids.append(a["user"]["id"])
    p,_=moi(ja,"/rest/v1/profils?select=*");ok("premier compte administrateur actif",p[0]["role"]=="admin" and p[0]["statut"]=="actif")
    r,e=api(ja,"admin");ok("page admin",r and r["code"],e);code=r["code"];print("RES admin github",[len(r[k] or []) for k in("foot","nba")])
    _,e=ins("essai-sans-%s@example.com"%T);ok("inscription refusée sans code",e)
    u,e=ins("essai-user-%s@example.com"%T,code=code);ok("inscription avec code",u and u.get("access_token"),e);ju=u["access_token"];iu=u["user"]["id"];ids.append(iu)
    p,_=moi(ju,"/rest/v1/profils?select=*");ok("utilisateur en attente, ne voit que lui",len(p)==1 and p[0]["statut"]=="attente" and p[0]["role"]=="utilisateur")
    supa.envoie("commun/essai.gz",{"x":1});supa.envoie("galeries/%s-foot.gz"%ids[0],{"cards":[]},ids[0]);supa.envoie("galeries/%s-foot.gz"%iu,{"cards":[]},iu)
    F="/storage/v1/object/authenticated/donnees/"
    ok("en attente : aucune donnée",moi(ju,F+"commun/essai.gz",b=True)[1]);ok("en attente : rien ne se lance",api(ju,"synchro",sport="foot")[1])
    ok("sans compte : aucune donnée",ess(lambda:supa.req(supa.BASE+F+"commun/essai.gz",h=H,brut=True))[1]);ok("adresse publique fermée",ess(lambda:supa.req(supa.BASE+"/storage/v1/object/public/donnees/commun/essai.gz",brut=True))[1])
    for c in({"role":"admin"},{"statut":"actif"}):moi(ju,"/rest/v1/profils?id=eq."+iu,c,"PATCH")
    p=supa.rest("profils?id=eq."+iu)[0];ok("ne peut pas se promouvoir",p["role"]=="utilisateur" and p["statut"]=="attente")
    r,e=api(ja,"statut",id=iu,statut="actif");ok("admin accepte",r,e)
    b,e=moi(ju,F+"commun/essai.gz",b=True);ok("accepté : données communes",b and json.loads(gzip.decompress(b))=={"x":1},e)
    ok("sa galerie",moi(ju,F+"galeries/%s-foot.gz"%iu,b=True)[0]);ok("pas la galerie d'un autre",moi(ju,F+"galeries/%s-foot.gz"%ids[0],b=True)[1])
    f,_=moi(ju,"/rest/v1/fichiers?select=nom,proprio");ok("liste des fichiers limitée",all(x["proprio"] in(None,iu) for x in f))
    for x in("admin","lancer","code","supprimer","motdepasse","statut"):ok("utilisateur refusé : "+x,"403" in (api(ju,x,mode="nba",id=ids[0])[1] or ""))
    ok("écriture de fichier refusée",moi(ju,"/storage/v1/object/donnees/commun/essai.gz",b"x","POST")[1])
    _,e=moi(ju,"/rest/v1/compos",{"id":iu,"donnees":{"teams":{}}},"POST",Prefer="resolution=merge-duplicates");ok("compos enregistrées",not e,e);ok("pas les compos d'un autre",moi(ju,"/rest/v1/compos",{"id":ids[0],"donnees":{}},"POST")[1])
    ok("réglages illisibles",moi(ju,"/rest/v1/reglages?select=*")[1]);ok("synchro sans Sorare refusée",api(ju,"synchro",sport="foot")[1])
    r,e=api(ju,"lien");ok("lien Sorare",r and r["url"].startswith("https://sorare.com/oauth/authorize"),e)
    supa.rest("profils?id=eq."+iu,{"sorare_slug":"martinobrie"},"PATCH")
    for s in("nba","foot"):
        t=time.time();r,e=api(ju,"synchro",sport=s);ok("synchro "+s,r,e);print("RES   ",r,round(time.time()-t),"s");ok("  délai entre deux","429" in (api(ju,"synchro",sport=s)[1] or ""))
    b,_=moi(ju,F+"galeries/%s-nba.gz"%iu,b=True);d=json.loads(gzip.decompress(b));print("RES exemple",len(d["cards"]),d["cards"][0])
    r,e=api(ja,"motdepasse",id=iu);ok("lien de mot de passe",r,e);h=r["lien"].split("cle=")[1]
    v,e=ess(lambda:supa.req(supa.BASE+"/auth/v1/verify",{"type":"recovery","token_hash":h},"POST",H));ok("lien utilisable",v and v.get("access_token"),e);moi(v["access_token"],"/auth/v1/user",{"password":"nouveau-mdp-essai"},"PUT")
    ok("nouveau mot de passe",con("essai-user-%s@example.com"%T,"nouveau-mdp-essai")[0]);ok("lien à usage unique",ess(lambda:supa.req(supa.BASE+"/auth/v1/verify",{"type":"recovery","token_hash":h},"POST",H))[1])
    api(ja,"statut",id=iu,statut="bloque");print("RES info : fichier déjà lu, même adresse",bool(moi(ju,F+"commun/essai.gz",b=True)[0]));ok("bloqué : plus de données",moi(ju,F+"commun/essai.gz?v=%s"%T,b=True)[1]);supa.envoie("commun/essai.gz",{"x":2});b,_=moi(ju,F+"commun/essai.gz",b=True);ok("bloqué : jamais de données nouvelles",not b or json.loads(gzip.decompress(b))!={"x":2});ok("bloqué : plus d'actions",api(ju,"synchro",sport="nba")[1])
    r,e=api(ja,"supprimer",id=iu);ok("suppression",r,e);ok("fichiers effacés",ess(lambda:supa.req(supa.BASE+"/storage/v1/object/donnees/galeries/%s-nba.gz"%iu,h=supa.service(),brut=True))[1])
finally:
    for i in ids:ess(lambda:supa.req(supa.BASE+"/auth/v1/admin/users/"+i,None,"DELETE",supa.service()))
    ess(lambda:supa.req(supa.BASE+"/storage/v1/object/donnees",{"prefixes":["commun/essai.gz"]+["galeries/%s-%s.gz"%(i,s) for i in ids for s in("foot","nba")]},"DELETE",supa.service()));supa.rest("fichiers?nom=eq.commun/essai.gz",None,"DELETE")
    print("RES bilan",N[0],"ok",N[1],"échecs ; comptes restants",len(supa.rest("profils?select=id")))
