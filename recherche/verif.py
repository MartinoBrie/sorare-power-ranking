import sys;sys.path.insert(0,".")
import supa
print("RES noms des secrets Supabase",sorted(x["name"] for x in supa.gestion("secrets")))
