import os,sys,json;sys.path.insert(0,".")
import supa
print("RES noms des secrets GitHub",sorted(json.loads(os.environ["NOMS"])))
print("RES variables GitHub",os.environ["VARS"])
print("RES noms des secrets Supabase",sorted(x["name"] for x in supa.gestion("secrets")))
