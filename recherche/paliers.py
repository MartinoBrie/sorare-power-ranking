import os,json,sys;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,t,**v):
    try:r=api(t,**v);print("RES",n,json.dumps(r,ensure_ascii=False)[:3500],flush=True);return r
    except Exception as e:print("RES",n,"ERREUR",str(e)[:500],flush=True)
q("moi","{currentUser{slug}}")
B="""__typename id title description endDate ... on CareerBoard{configSlug rarities so5Competition{slug displayName}} steps{__typename level target originalTarget ... on SquadStep{minimumLineupsToStartStep} displayedTypedRules{__typename key descriptions{__typename}}}"""
ST="steps{__typename level target originalTarget ... on SquadStep{minimumLineupsToStartStep totalLineups} ... on CareerStep{displayedTypedRules{__typename}}}"
for sp in ("FOOTBALL","NBA"):
    for m in ("CAREER","SQUAD"):
        q(sp+" "+m,"query($s:String!){user(slug:$s){setBoard(sport:%s,mode:%s){__typename title description endDate %s}}}"%(sp,m,ST),s="martinobrie")
r=api('{t:__type(name:"User"){fields{name args{name type{name kind ofType{name}}} type{name kind ofType{name kind ofType{name}}}}} b:__type(name:"CareerBoard"){fields{name}} sq:__type(name:"Squad"){fields{name}} ss:__type(name:"SquadStep"){fields{name description}}}')
import re
print("RES User",[(f["name"],[a["name"] for a in f["args"]]) for f in r["t"]["fields"] if re.search("oard|pro|step|streak|squad|lineup|task",f["name"],re.I)])
print("RES tous",[f["name"] for f in r["t"]["fields"]])
print("RES sstep",[(f["name"],f["description"]) for f in r["ss"]["fields"]])
q("board direct","query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){__typename id title %s}}}"%ST,s="martinobrie")
