from playwright.sync_api import sync_playwright as P
import base64,subprocess,urllib.request,os,time,shutil,json
[shutil.copy(f,"s") for f in ["index.html"]+["statique/"+x for x in os.listdir("statique")]]
N=json.load(open("s/sorare-data.json"));V={p["s"]:p for p in json.load(urllib.request.urlopen("https://martinobrie.github.io/sorare-power-ranking/sorare-data.json"))["players"]}
for p in N["players"]:
    if p["s"] in V: p.update({k:V[p["s"]][k] for k in("pf","games","start","abs","dispo") if k in V[p["s"]]})
json.dump(N,open("s/sorare-data.json","w"))
subprocess.Popen(["python3","-m","http.server","8123","-d","s"],stderr=subprocess.DEVNULL);time.sleep(1)
with P() as p:
    b=p.webkit.launch();c=b.new_context(**{**p.devices['iPhone 15'],'locale':'fr-FR','timezone_id':'Europe/Paris','device_scale_factor':1.5});g=c.new_page();g.set_default_timeout(8000);er=[];g.on('pageerror',lambda e:er.append(str(e)));T=lambda s:g.inner_text(s).replace('\n',' | ')
    def shot(n):t=base64.b64encode(g.screenshot(type='jpeg',quality=55)).decode();[print(f'IMG {n} '+t[i:i+4000]) for i in range(0,len(t),4000)]
    g.goto("http://localhost:8123/");g.wait_for_selector('.tile',timeout=60000);g.wait_for_timeout(2500);print('RES pro',T('#gsum'),'| sans prix',g.evaluate("[...document.querySelectorAll('.tile .eur')].filter(e=>e.textContent=='Pas de prix').length"))
    t=time.time();g.tap('.mo[data-v=arcade]');g.wait_for_timeout(100);print('RES bascule',round(time.time()-t,2),'s');g.wait_for_timeout(3000);shot('w1');print('RES arcade',T('#gsum'),g.eval_on_selector_all('#ge option','l=>l.map(o=>o.text)'))
    g.select_option('#gt','e');g.wait_for_timeout(2500);shot('w2');g.locator('.tile').first.tap();g.wait_for_timeout(2500);shot('w3');g.locator('#fc [data-close]').tap()
    g.tap('.tabs a[href="#compos"]');g.wait_for_timeout(200);t=time.time();g.tap('#auto');g.wait_for_timeout(50);print('RES auto',round(time.time()-t,2),'s',T('#tot'),T('#cgt'));g.wait_for_timeout(2500);shot('w4')
    g.locator('.slot').nth(3).tap();g.tap('[data-ch]');g.wait_for_timeout(2500);shot('w5');print('RES',T('#pt'));g.locator('#pick [data-close]').tap();g.tap('#clear');g.wait_for_timeout(500);shot('w6');g.tap('#oui');print('RES vide',g.locator('.slot.no').count())
    g.tap('.mo[data-v=pro]');g.wait_for_timeout(200)
    for l in g.eval_on_selector_all('#cl option','l=>l.map(o=>o.value)'):g.select_option('#cl',l);g.tap('#auto');g.wait_for_timeout(100);print('RES',l,T('#cgt'),T('#tot'))
    g.fill('#cg','2026-12-26T16:00');g.select_option('#cl','premier-league-gb-eng');g.wait_for_timeout(100);print('RES PL',T('#cgt'))
    g.tap('.tabs a[href="#scouting"]');g.wait_for_timeout(300);g.tap('#vue');g.wait_for_timeout(300);shot('w7');print('RES scouting',T('#ssum'),'lignes visibles',g.evaluate("[...document.querySelectorAll('#stb tr')].filter(r=>{const b=r.getBoundingClientRect();return b.top>150&&b.bottom<innerHeight-62}).length"))
    g.tap('#spx');g.wait_for_timeout(400);x=g.locator('#r2').bounding_box();print('RES curseur',x);g.fill('#pmin','2');g.fill('#pmax','10');g.wait_for_timeout(200);shot('w8');print('RES',T('#pvoir'));g.tap('#pvoir')
    print('RES largeur',g.evaluate('document.documentElement.scrollWidth-innerWidth'),'erreurs',er)
