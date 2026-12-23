from playwright.sync_api import sync_playwright as P
import base64,subprocess,os,time,shutil,json,collections
[shutil.copy(f,"site") for f in ["index.html"]+["statique/"+x for x in os.listdir("statique")]]
D=json.load(open("site/sorare-data.json"));by={p["s"]:p for p in D["players"]};A=[]
for c in D["cards"]:
    if c["r"]=="common":continue
    p=by[c["p"]];k="in" if c["in"] else "cl";a=((p.get("aff") or {}).get(c["r"]) or {}).get(k);v=p["price"][c["r"]][k]
    if a and v:A.append((v/a[0],p["n"],c["r"],k,v,a[0],a[1],a[3],[by[s]["n"] for s in a[2]]))
print("RES mes cartes estimées",len(A),"à vendre",sum(x[6]==-1 for x in A));[print("RES V",x[1:]) for x in sorted(A,reverse=True) if x[6]==-1][:25]
B=[(p["price"][r][k]/a[0],p["n"],r,k,p["price"][r][k],a[0],a[3]) for p in D["players"] for r,v in (p.get("aff") or {}).items() for k,a in v.items() if a[1]==1];print("RES achats",len(B));[print("RES A",x[1:]) for x in sorted(B)[:15]]
subprocess.Popen(["python3","-m","http.server","8123","-d","site"],stderr=subprocess.DEVNULL);time.sleep(1)
with P() as p:
    b=p.webkit.launch();c=b.new_context(**{**p.devices['iPhone 15'],'locale':'fr-FR','timezone_id':'Europe/Paris','device_scale_factor':1.5});g=c.new_page();g.set_default_timeout(8000);er=[];g.on('pageerror',lambda e:er.append(str(e)));T=lambda s:g.inner_text(s).replace('\n',' | ')
    def shot(n):t=base64.b64encode(g.screenshot(type='jpeg',quality=55)).decode();[print(f'IMG {n} '+t[i:i+4000]) for i in range(0,len(t),4000)]
    deb=lambda:g.evaluate('document.documentElement.scrollWidth-innerWidth')
    g.goto("http://localhost:8123/");g.wait_for_selector('.tile',timeout=60000);g.wait_for_timeout(1500);g.tap('#vueg');g.wait_for_timeout(1500);shot('w1');print('RES liste',T('#gsum'),T('#glist')[:400],deb())
    g.locator('#gve').scroll_into_view_if_needed();g.tap('#gve');g.wait_for_timeout(1500);shot('w2');print('RES vendre',T('#gsum'),T('#glist')[:300],deb());g.locator('#glist .pk').first.tap();g.wait_for_timeout(1000);g.locator('.jg').first.scroll_into_view_if_needed();g.wait_for_timeout(300);shot('w3');print('RES fiche',T('#fc')[-600:]);g.locator('#fc [data-close]').tap()
    g.tap('#vueg');g.wait_for_timeout(1000);shot('w4');g.tap('#graz');g.wait_for_timeout(300);print('RES remis',T('#gsum'),g.input_value('#gt'))
    g.tap('.mo[data-v=arcade]');g.wait_for_timeout(300);g.tap('#vueg');g.wait_for_timeout(1500);shot('w5');print('RES arcade',T('#gsum'),T('#glist')[:300],deb(),'vendre visible',g.locator('#gve').is_visible());g.tap('.mo[data-v=pro]')
    g.tap('.tabs a[href="#scouting"]');g.wait_for_timeout(500);g.locator('#saf').scroll_into_view_if_needed();g.tap('#saf');g.wait_for_timeout(1200);shot('w6');print('RES affaires',T('#ssum'))
    g.tap('.tabs a[href="#galerie"]');g.set_viewport_size({'width':320,'height':620});g.wait_for_timeout(600);shot('w7');print('RES 320',deb(),'coupés',g.evaluate("[...document.querySelectorAll('#glist .sts b')].filter(e=>e.scrollWidth>e.parentElement.clientWidth+1).length"),'erreurs',er)
