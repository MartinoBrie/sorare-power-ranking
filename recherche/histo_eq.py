import sys,os,json,collections;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip());U="martinobrie"
def T(n):
    r=api("query($n:String!){__type(name:$n){kind fields{name args{name} type{name kind ofType{name kind ofType{name}}}} possibleTypes{name}}}",n=n)["__type"]
    print("RES type",n,[(f["name"]+("("+",".join(a["name"] for a in f["args"])+")" if f["args"] else ""),(f["type"]["name"] or (f["type"]["ofType"] or {}).get("name") or ((f["type"]["ofType"] or {}).get("ofType") or {}).get("name"))) for f in r["fields"] or []],[p["name"] for p in r["possibleTypes"] or []])
r=api("query{__type(name:\"User\"){fields{name args{name type{name kind ofType{name}}} type{name kind ofType{name}}}}}")["__type"]["fields"];print("RES",[f for f in r if f["name"]=="boardsLineups"])
T("TaskLineup");T("TaskAppearance");T("TaskStep" )if 0 else None
for sp,ra in(("FOOTBALL","common"),("FOOTBALL","limited"),("NBA","common"),("NBA","limited")):
    n=0;c=None;st=collections.Counter();lv=collections.Counter()
    for _ in range(6):
        d=api("query($s:String!,$a:String){user(slug:$s){boardsLineups(sport:%s,mode:CAREER,rarity:%s,first:50,after:$a){pageInfo{hasNextPage endCursor} nodes{__typename ... on TaskLineup{aasmState score step{level target}}}}}}"%(sp,ra),s=U,a=c)["user"]["boardsLineups"]
        for x in d["nodes"]:n+=1;st[x.get("aasmState")]+=1;lv[(x.get("step") or {}).get("target")]+=1
        c=d["pageInfo"]["endCursor"]
        if not d["pageInfo"]["hasNextPage"]:break
    print("RES",sp,ra,n,dict(st),dict(lv))
