from playwright.sync_api import sync_playwright as P
import base64
import subprocess,urllib.request,os,time,shutil
os.makedirs("s",exist_ok=True);shutil.copy("index.html","s");[shutil.copy("statique/"+f,"s") for f in os.listdir("statique")]
urllib.request.urlretrieve("https://martinobrie.github.io/sorare-power-ranking/sorare-data.json","s/sorare-data.json")
subprocess.Popen(["python3","-m","http.server","8123","-d","s"],stderr=subprocess.DEVNULL);time.sleep(1)
U="http://localhost:8123/"
with P() as p:
    b=p.webkit.launch();c=b.new_context(**{**p.devices['iPhone 15'],'locale':'fr-FR','timezone_id':'Europe/Paris','device_scale_factor':1.5});g=c.new_page();g.set_default_timeout(8000);er=[];g.on('pageerror',lambda e:er.append(str(e)));ko=[];g.on('requestfailed',lambda r:ko.append(r.url[-60:]))
    def shot(n):b=g.screenshot(type='jpeg',quality=60);t=base64.b64encode(b).decode();[print(f'IMG {n} '+t[i:i+4000]) for i in range(0,len(t),4000)]
    g.goto(U);g.wait_for_selector('.tile',timeout=60000);g.wait_for_timeout(5000);shot('w1')
    print('RES',g.inner_text('#gsum').replace('\n',' '),'images',g.evaluate("[...document.images].filter(i=>i.complete&&i.naturalWidth).length"),'/',g.evaluate("document.images.length"),'police',g.evaluate("document.fonts.check('20px \"Sofia Sans Condensed\"')"))
    g.locator('.tile').first.tap();g.wait_for_timeout(3000);shot('w2');g.locator('#fc [data-close]').tap()
    g.select_option('#gr','common');g.wait_for_timeout(3000);shot('w3');print('RES common',g.inner_text('#gsum').replace('\n',' '));g.tap('#graz')
    n=0
    for _ in range(80):
        g.evaluate('scrollTo(0,document.body.scrollHeight)');g.wait_for_timeout(120);m=g.locator('.tile').count()
        if m==n and m>3000:break
        n=m
    print('RES cartes affichées en bas de liste',g.locator('.tile').count())
    g.tap('.tabs a[href="#compos"]');g.wait_for_timeout(300);g.select_option('#cl','premier-league-gb-eng');g.tap('#auto');g.wait_for_timeout(2500);g.evaluate('scrollTo(0,0)');shot('w4');print('RES bouton visible',g.evaluate("(()=>{const b=document.getElementById('auto').getBoundingClientRect();return [b.bottom,innerHeight-document.querySelector('.tabs').offsetHeight]})()"));g.evaluate('scrollTo(0,560)');g.wait_for_timeout(300);shot('w5')
    g.evaluate('scrollTo(0,0)');g.locator('.slot').nth(1).tap();g.wait_for_timeout(2500);shot('w6');g.tap('[data-ch]');g.wait_for_timeout(2500);shot('w7');g.locator('#pick [data-close]').tap()
    g.tap('.tabs a[href="#scouting"]');g.wait_for_timeout(3000);shot('w8');print('RES scouting',g.inner_text('#ssum').replace('\n',' '))
    print('RES largeur',g.evaluate('document.documentElement.scrollWidth-innerWidth'),'erreurs',er,'échecs',len(ko),ko[:3])
