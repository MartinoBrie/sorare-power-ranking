"""Rapport officiel des blessures de la NBA (PDF public, refait tous les quarts d'heure)."""
import datetime as D,io,re,unicodedata,urllib.request
from zoneinfo import ZoneInfo
ET=ZoneInfo("America/New_York")
net=lambda t:re.sub(r"[^a-z0-9 ,/]","",unicodedata.normalize("NFD",t).encode("ascii","ignore").decode().lower().replace("-"," "))
def texte():
    import pypdf
    n=D.datetime.now(ET);n=n.replace(minute=n.minute//15*15)
    for k in range(9):
        d=n-D.timedelta(minutes=15*k)
        try:b=urllib.request.urlopen(urllib.request.Request("https://ak-static.cms.nba.com/referee/injury/Injury-Report_"+d.strftime("%Y-%m-%d_%I_%M%p")+".pdf",headers={"User-Agent":"sorare-power-ranking (projet perso)"}),timeout=30).read()
        except Exception:continue
        return d," ".join(p.extract_text().replace("\n"," ") for p in pypdf.PdfReader(io.BytesIO(b)).pages)
    return None,""
def lire(noms):
    """noms : {slug: nom affiché} -> {(slug, jour du match à New York): statut}, heure du rapport"""
    h,t=texte();R={}
    if not t:return R,None
    t=re.sub(r"\s+"," ",net(re.sub(r"Injury Report: .*? Page \d+ of \d+","",re.sub(r"\s+"," ",t).replace("- ","-"))))
    bouts=re.split(r"(\d\d/\d\d/\d{4})",t)
    for j,x in zip(bouts[1::2],bouts[2::2]):
        j=D.datetime.strptime(j,"%m/%d/%Y").date().isoformat()
        L={(a,b):s for a,b,s in re.findall(r"(?=\b((?:[a-z0-9]+ ){0,3}[a-z0-9]+), ((?:[a-z0-9]+ ){0,2}?[a-z0-9]+) (out|doubtful|questionable|probable|available)\b)",x)}
        F={}
        for (a,b),s in L.items():
            m=a.split()
            for k in range(len(m)):F[(" ".join(m[k:]),b)]=s
        for g,n in noms.items():
            m=net(n).split()
            for k in range(1,len(m)):
                s=F.get((" ".join(m[k:]),"" if 0 else " ".join(m[:k])))
                if s:R[(g,j)]=s.upper();break
    return R,h
