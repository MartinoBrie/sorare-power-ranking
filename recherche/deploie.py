import os,subprocess,sys;sys.path.insert(0,".")
import supa
os.makedirs("supabase",exist_ok=True);subprocess.run("rm -rf supabase/functions && cp -r serveur/functions supabase/functions",shell=True,check=True)
r=subprocess.run(["npx","-y","supabase@latest","functions","deploy","api","--project-ref",supa.REF,"--no-verify-jwt","--use-api","--yes"],capture_output=True,text=True);print("RES programme",r.returncode,(r.stdout+r.stderr)[-250:].replace("\n"," "))
try:print("RES sans compte",supa.req(supa.BASE+"/functions/v1/api",{"action":"equipes"},"POST"))
except RuntimeError as e:print("RES sans compte refusé :",str(e)[:120])
sys.exit(r.returncode)
