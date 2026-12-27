"""Installe ou met à jour la base et les programmes Supabase."""
import os,subprocess,sys;sys.path.insert(0,".")
import supa
supa.gestion("database/query",{"query":open("serveur/base.sql").read()},"POST");print("RES base ok")
S="https://martinobrie.github.io/sorare-power-ranking/"
c=supa.gestion("config/auth",{"site_url":S,"uri_allow_list":S+"**","mailer_autoconfirm":True,"password_min_length":8,"external_email_enabled":True,"disable_signup":False,"external_anonymous_users_enabled":False},"PATCH");print("RES comptes : sans e-mail de confirmation",c["mailer_autoconfirm"],"longueur",c["password_min_length"])
M=[k for k in("SORARE_API_KEY","SORARE_CLIENT_ID","SORARE_CLIENT_SECRET","GH_JETON") if not os.environ.get(k,"").strip()];print("RES secrets manquants",M)
supa.gestion("secrets",[{"name":k,"value":os.environ[k].strip()} for k in("SORARE_API_KEY","SORARE_CLIENT_ID","SORARE_CLIENT_SECRET","GH_JETON") if k not in M],"POST")
if "VAPID_PRIVEE" not in {x["name"] for x in supa.gestion("secrets")}:   # une seule fois : en changer couperait les notifications de tous les appareils
    import json;v=json.loads(subprocess.run(["npx","-y","web-push@3.6.7","generate-vapid-keys","--json"],capture_output=True,text=True,check=True).stdout);print("::add-mask::"+v["privateKey"])
    supa.gestion("secrets",[{"name":"VAPID_PUBLIQUE","value":v["publicKey"]},{"name":"VAPID_PRIVEE","value":v["privateKey"]}],"POST");print("RES clés de notification créées")
os.makedirs("supabase",exist_ok=True);subprocess.run("rm -rf supabase/functions && cp -r serveur/functions supabase/functions",shell=True,check=True)
for f in("api","sorare-retour","veille"):
    r=subprocess.run(["npx","-y","supabase@latest","functions","deploy",f,"--project-ref",supa.REF,"--no-verify-jwt","--use-api","--yes"],capture_output=True,text=True);print("RES programme",f,r.returncode,(r.stdout+r.stderr)[-250:].replace("\n"," "))
    if r.returncode:sys.exit(1)
k=[c for c in supa.gestion("api-keys") if c.get("type")=="publishable"];print("RES cle publique",[c["api_key"] for c in k])
import urllib.parse
try:
    r=supa.req("https://api.sorare.com/oauth/token",urllib.parse.urlencode({"client_id":os.environ["SORARE_CLIENT_ID"].strip(),"client_secret":os.environ["SORARE_CLIENT_SECRET"].strip(),"grant_type":"client_credentials"}).encode(),"POST",{"Content-Type":"application/x-www-form-urlencoded"});print("RES identifiants Sorare valides",bool(r.get("access_token")))
except RuntimeError as e:print("RES identifiants Sorare :",str(e)[:200])
if os.environ.get("NOUVEAU_CODE"):
    import secrets;supa.rest("reglages?cle=eq.code_invitation",{"valeur":"".join(secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(8))},"PATCH");print("RES code changé")
