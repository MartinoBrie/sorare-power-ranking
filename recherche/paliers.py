import os,json,sys;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,t,**v):
    try:r=api(t,**v);print("RES",n,json.dumps(r,ensure_ascii=False)[:3500],flush=True);return r
    except Exception as e:print("RES",n,"ERREUR",str(e)[:500],flush=True)
q("moi","{currentUser{slug}}")
B="""__typename id title description endDate ... on CareerBoard{configSlug rarities so5Competition{slug displayName}} steps{__typename level target originalTarget ... on SquadStep{minimumLineupsToStartStep} displayedTypedRules{__typename key descriptions{__typename}}}"""
for s in ("FOOTBALL","NBA"):
    q("compétitions "+s,"query($s:Sport!){so5{so5Competitions(sport:$s){slug displayName}}}",s=s)
for p in ("commun","limited"):
    q("carte "+p,"query($s:String!){user(slug:$s){cards(first:3,rarities:[%s]){nodes{slug eligibleBoards{%s}}}}}"%({"commun":"common"}.get(p,p),B),s="martinobrie")
