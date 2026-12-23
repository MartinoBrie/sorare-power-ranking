"""Installe ou met à jour la base et les programmes Supabase."""
import os,subprocess,sys;sys.path.insert(0,".")
import supa
supa.gestion("database/query",{"query":open("serveur/base.sql").read()},"POST");print("RES base ok")
S="https://martinobrie.github.io/sorare-power-ranking/"
c=supa.gestion("config/auth",{"site_url":S,"uri_allow_list":S+"**","mailer_autoconfirm":True,"password_min_length":8,"external_email_enabled":True,"disable_signup":False,"external_anonymous_users_enabled":False},"PATCH");print("RES comptes : sans e-mail de confirmation",c["mailer_autoconfirm"],"longueur",c["password_min_length"])
M=[k for k in("SORARE_API_KEY","SORARE_CLIENT_ID","SORARE_CLIENT_SECRET","GH_JETON") if not os.environ.get(k,"").strip()];print("RES secrets manquants",M)
supa.gestion("secrets",[{"name":k,"value":os.environ[k].strip()} for k in("SORARE_API_KEY","SORARE_CLIENT_ID","SORARE_CLIENT_SECRET","GH_JETON") if k not in M],"POST")
os.makedirs("supabase",exist_ok=True);subprocess.run("rm -rf supabase/functions && cp -r serveur/functions supabase/functions",shell=True,check=True)
for f in("api","sorare-retour"):
    r=subprocess.run(["npx","-y","supabase@latest","functions","deploy",f,"--project-ref",supa.REF,"--no-verify-jwt","--use-api","--yes"],capture_output=True,text=True);print("RES programme",f,r.returncode,(r.stdout+r.stderr)[-250:].replace("\n"," "))
    if r.returncode:sys.exit(1)
print("RES cle publique",supa.cles()[0])
