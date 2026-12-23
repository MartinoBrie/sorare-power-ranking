import json,re,io,urllib.request,datetime as D,sys;sys.path.insert(0,".")
from modele.nba import ST,W
B=json.load(open("cache/nba.json"));e=[]
for g,L in B["feuilles"].items():
    for x in L:
        if x[4] and x[16] is not None:e.append(abs(x[4]-sum((x[16+i] or 0)*W[k] for i,k in enumerate(ST))-(x[23] or 0)-(x[24] or 0)))
e.sort();print("RES projection Sorare recalculée : écart médian",e[len(e)//2],"95 %",e[int(.95*len(e))],len(e))
N=json.load(open("sortie/nba.json"));by={p["n"].lower():p for p in N["players"]}
now=D.datetime.now(D.timezone.utc)
for p in sorted((p for p in N["players"] if p["games"]),key=lambda p:-p["games"][0]["e"])[:14]:g=p["games"][0];print("RES T",p["n"],p["club"],g["date"][5:16],"e",g["e"],"Sorare",g["so"],"L10",p["l10"],"★",p["et"],"min",g["mi"],"/",g["mh"],g["c"],"absents",g["ab"],p.get("bl"))
for p in sorted((p for p in N["players"] if p["games"] and p["games"][0]["e"]>12),key=lambda p:-(p["games"][0]["mi"]-p["games"][0]["mh"]))[:12]:g=p["games"][0];print("RES M+",p["n"],p["club"],"e",g["e"],"Sorare",g["so"],"L10",p["l10"],"min",g["mi"],"/",g["mh"],"absents",g["ab"],p.get("bl"))
print("RES somme minutes par équipe",[round(sum(p["games"][0]["mi"] for p in N["players"] if p["games"] and p["cs"]==c["s"])) for c in N["clubs"]][:30])
print("RES clubs",[(c["n"],c["games"][0]["opp"],c["games"][0]["x"]) for c in N["clubs"][:6]])
import pypdf
et=now-D.timedelta(hours=5,minutes=35);et=et.replace(minute=et.minute//15*15)
try:
    b=urllib.request.urlopen("https://ak-static.cms.nba.com/referee/injury/Injury-Report_"+et.strftime("%Y-%m-%d_%I_%M%p")+".pdf",timeout=30).read()
    tx="\n".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(b)).pages);R=re.findall(r"([^\n,]+?), ?([^\n]+?)\s+(Out|Doubtful|Questionable|Probable|Available)\b",tx)
    print("RES TXT",repr(tx[:1500]))
    ok=di=ab=0
    for n,p,s in R:
        q=by.get((p.strip()+" "+n.strip()).lower())
        if not q or not q["games"]:ab+=1;continue
        g=q["games"][0]
        if D.datetime.fromisoformat(g["date"].replace("Z","+00:00"))-now>D.timedelta(hours=22):continue
        o=bool(g.get("out"));m=(s in("Out","Doubtful"))==o;ok+=m;di+=not m
        if not m or s in("Questionable","Probable"):print("RES PDF",p,n,s,"| site absent" if o else "| site joue",g["e"],q.get("bl"))
    print("RES PDF accord",ok,"désaccord",di,"non trouvés",ab,len(R))
except Exception as x:print("RES PDF",repr(x)[:300])
