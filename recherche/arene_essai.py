import sys,os,json,time;sys.path.insert(0,".")
import sorare_collecte as S,arene
api=S.Api(os.environ["SORARE_API_KEY"].strip());t=time.time();r=arene.lire(api,True);print("RES",json.dumps(r["conf"]));[print("RES",k,v) for k,v in r["gw"].items()];print("RES requêtes",api.n,round(time.time()-t),"s")
