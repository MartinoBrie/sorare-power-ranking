import base64
from playwright.sync_api import sync_playwright as P
with P() as p:
    b=p.webkit.launch()
    for w in(390,320):
        c=b.new_context(**{**p.devices['iPhone 13'],'viewport':{'width':w,'height':700}},locale='fr-FR',timezone_id='Europe/Paris');g=c.new_page();er=[];g.on('pageerror',lambda e:er.append(str(e)));g.goto('https://martinobrie.github.io/sorare-power-ranking/');g.wait_for_selector('.tile',timeout=60000)
        def s(n):
            g.wait_for_timeout(900);print('RES',w,n,'débord',g.evaluate('document.documentElement.scrollWidth-innerWidth'));print('IMG',f'{n}{w}',base64.b64encode(g.screenshot(type='jpeg',quality=60,scale='css')).decode()) if w==390 else None
        g.tap('.mo[data-v=nba]');g.wait_for_selector('.tile .eto',timeout=60000);s('gal');print('RES',g.inner_text('#gsum'),g.inner_text('#majt'))
        g.tap('.tabs a[href="#compos"]');g.tap('#auto');s('solo');print('RES',g.inner_text('#five').replace('\n',' '),g.inner_text('#tot').replace('\n',' '))
        print('RES',g.inner_text('#budg'));g.locator('.slot').nth(4).tap();g.tap('[data-ch]');s('choix');print('RES',g.locator('.pk.trop').count(),'grises');g.tap('#pet');s('etoiles');g.tap('#etd .b.p');g.locator('.pk.trop .go').first.tap();s('alerte');print('RES',g.inner_text('#budg'));print('RES erreurs',er);c.close()
