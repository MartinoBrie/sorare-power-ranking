from playwright.sync_api import sync_playwright as P
import base64,subprocess,os,time,shutil,json
[shutil.copy(f,"s") for f in ["index.html"]+["statique/"+x for x in os.listdir("statique")]]
D=json.load(open("s/sorare-data.json"));print("RES compétitions",sorted({(g.get("cp") or "?") for p in D["players"] for g in p["games"]}),"taille",os.path.getsize("s/sorare-data.json")//1024,"Ko")
subprocess.Popen(["python3","-m","http.server","8123","-d","s"],stderr=subprocess.DEVNULL);time.sleep(1)
with P() as p:
    b=p.webkit.launch();c=b.new_context(**{**p.devices['iPhone 15'],'locale':'fr-FR','timezone_id':'Europe/Paris','device_scale_factor':1.5});g=c.new_page();g.set_default_timeout(8000);er=[];g.on('pageerror',lambda e:er.append(str(e)));T=lambda s:g.inner_text(s).replace('\n',' | ')
    def shot(n):t=base64.b64encode(g.screenshot(type='jpeg',quality=55)).decode();[print(f'IMG {n} '+t[i:i+4000]) for i in range(0,len(t),4000)]
    g.goto("http://localhost:8123/");g.wait_for_selector('.tile',timeout=60000);g.wait_for_timeout(1500);print('RES pro',T('#gsum'))
    g.tap('.tabs a[href="#compos"]');g.select_option('#cl','premier-league-gb-eng');g.tap('#auto');g.wait_for_timeout(200);print('RES auto',T('#tot'));g.locator('.slot').nth(3).tap();g.tap('[data-ch]');g.wait_for_timeout(400)
    if not g.locator('#plist table').count():g.tap('#vueb')
    g.wait_for_timeout(1500);shot('w1');print('RES tableau',T('#pick table')[:500]);g.locator('#pick [data-close]').tap()
    g.tap('.tabs a[href="#matchup"]');g.wait_for_timeout(2000);shot('w2')
    for n in range(5):g.locator('#mnb button').nth(n).tap();g.wait_for_timeout(100);print('RES pro',n+1,T('#msum')[:40],T('#mlist')[:260])
    print('RES europe en pro',g.evaluate("D.clubs.flatMap(c=>c.games.filter(x=>compte(x,c.lg)&&x.cp!==c.lg)).length"),'| joueurs',g.evaluate("D.players.flatMap(p=>ahead(p,9).filter(x=>x.cp!==p.lg)).length"))
    g.locator('.mu').first.tap();g.wait_for_timeout(1200);shot('w3');g.locator('#fc [data-close]').tap()
    g.tap('.tabs a[href="#scouting"]');g.wait_for_timeout(1500);shot('w4');g.tap('#vue');g.wait_for_timeout(400);shot('w5');print('RES scouting',T('#ssum'),T('#stb')[:200]);g.tap('#spx');g.wait_for_timeout(400);shot('w6');g.tap('#pvoir')
    g.tap('.mo[data-v=arcade]');g.wait_for_timeout(300);print('RES europe en arcade',g.evaluate("[...new Set(D.clubs.flatMap(c=>c.games.filter(x=>compte(x,c.lg)&&x.cp!==c.lg).map(x=>x.cp)))]"),g.evaluate("[...new Set(D.players.flatMap(p=>ahead(p,9).filter(x=>x.cp!==p.lg).map(x=>x.cp)))]"))
    g.tap('.tabs a[href="#matchup"]');g.fill('#md2','2027-01-31');g.wait_for_timeout(1500);shot('w7');print('RES arcade',T('#msum'),T('#mlist')[:300]);g.locator('.mu',has_text='Champions').first.scroll_into_view_if_needed();g.wait_for_timeout(800);shot('w8')
    print('RES largeur',g.evaluate('document.documentElement.scrollWidth-innerWidth'),'erreurs',er)
