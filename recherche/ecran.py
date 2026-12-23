from playwright.sync_api import sync_playwright as P
import base64,subprocess,os,time,shutil,json
[shutil.copy(f,"site") for f in ["index.html"]+["statique/"+x for x in os.listdir("statique")]]
subprocess.Popen(["python3","-m","http.server","8123","-d","site"],stderr=subprocess.DEVNULL);time.sleep(1)
with P() as p:
    b=p.webkit.launch();c=b.new_context(**{**p.devices['iPhone 15'],'locale':'fr-FR','timezone_id':'Europe/Paris','device_scale_factor':1.5});g=c.new_page();g.set_default_timeout(8000);er=[];g.on('pageerror',lambda e:er.append(str(e)));T=lambda s:g.inner_text(s).replace('\n',' | ')
    def shot(n):t=base64.b64encode(g.screenshot(type='jpeg',quality=55)).decode();[print(f'IMG {n} '+t[i:i+4000]) for i in range(0,len(t),4000)]
    deb=lambda:g.evaluate('document.documentElement.scrollWidth-innerWidth')
    g.goto("http://localhost:8123/");g.wait_for_selector('.tile',timeout=60000);g.wait_for_timeout(1800);shot('w1');print('RES galerie',T('.sumr'),'débord',deb())
    g.tap('#majg');g.wait_for_timeout(500);print('RES bouton sans jeton',g.locator('#gh').evaluate('d=>d.open'),T('#gh')[:200]);g.locator('#gh [data-close]').tap()
    g.tap('.tabs a[href="#scouting"]');g.wait_for_timeout(1500);print('RES scouting',T('#ssum'));g.tap('#saf');g.wait_for_timeout(1500);shot('w2');print('RES affaires',T('#ssum'),'|',T('#slist')[:500],'débord',deb())
    for r in('limited','rare'):
        for s in('in','cl'):g.select_option('#sr',r);g.select_option('#ss',s);g.wait_for_timeout(200);print('RES',r,s,T('#ssum'))
    g.select_option('#sr','limited');g.select_option('#ss','in');g.wait_for_timeout(200);g.locator('#slist .pk').first.tap();g.wait_for_timeout(1200);shot('w3');print('RES liste',g.evaluate("sdata===undefined?0:0") if 0 else '');print('RES fiche',T('#fc')[:900]);g.locator('.jg').first.scroll_into_view_if_needed();g.wait_for_timeout(300);shot('w4');g.locator('#fc [data-close]').tap()
    g.tap('#vue');g.wait_for_timeout(500);shot('w5');print('RES tableau',T('#stb')[:200],'débord',deb());g.tap('#saf');g.wait_for_timeout(300);print('RES tous',T('#ssum'))
    for l in('laliga-es','bundesliga-de','ligue-1-fr','premier-league-gb-eng'):
        g.tap('.tabs a[href="#compos"]');g.select_option('#cl',l);g.wait_for_timeout(150);g.tap('#auto');g.wait_for_timeout(200);print('RES compo',l,T('#tot'),'|',g.evaluate("getComputedStyle(document.getElementById('warn')).display!='none'?document.getElementById('warn').textContent:''")[:120])
    g.select_option('#cl','ligue-1-fr');g.locator('.slot').nth(2).tap();g.wait_for_timeout(500)
    if g.locator('#fiche[open] [data-ch]').count():g.tap('[data-ch]')
    g.wait_for_timeout(1500);shot('w6');print('RES choix',T('#pt'),T('#plist')[:400]);g.locator('#pick [data-close]').tap();g.tap('#set');g.wait_for_timeout(400);g.locator('#mjs').scroll_into_view_if_needed();g.wait_for_timeout(300);shot('w7');print('RES maj',T('#mjs'));g.locator('#cfg [data-close]').tap()
    g.tap('.mo[data-v=arcade]');g.tap('.tabs a[href="#galerie"]');g.wait_for_timeout(1800);shot('w8');print('RES arcade',T('.sumr'),deb());g.set_viewport_size({'width':320,'height':600});g.wait_for_timeout(300);print('RES 320 px',deb(),'erreurs',er)
