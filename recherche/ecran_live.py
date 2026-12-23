import base64,sys,time;sys.path.insert(0,".")
import supa
from playwright.sync_api import sync_playwright as P
U="https://martinobrie.github.io/sorare-power-ranking/";M="essai-live-%d@example.com"%time.time();code=supa.rest("reglages?cle=eq.code_invitation")[0]["valeur"];er=[]
with P() as p:
    b=p.webkit.launch();c=b.new_context(**{**p.devices['iPhone 13'],'viewport':{'width':390,'height':760}},locale='fr-FR',timezone_id='Europe/Paris');g=c.new_page();g.set_default_timeout(30000);g.on('pageerror',lambda e:er.append(str(e)))
    s=lambda n:(g.wait_for_timeout(800),print('IMG',n,base64.b64encode(g.screenshot(type='jpeg',quality=60,scale='css')).decode()))
    try:
        g.goto(U);g.wait_for_selector('#f1');s('accueil');g.tap('[data-v=inscription]');g.fill('#f0','Essai');g.fill('#f1',M);g.fill('#f2','motdepasse-essai-1');g.fill('#f3',code);g.tap('#pf .b.p');g.wait_for_selector('h2:has-text("Compte créé")');print('RES inscription ok, en attente')
        supa.rest("profils?email=eq."+M,{"statut":"actif"},"PATCH");g.wait_for_selector('h2:has-text("Relie")',timeout=40000);supa.rest("profils?email=eq."+M,{"sorare_slug":"sorare","sorare_nom":"sorare"},"PATCH");g.wait_for_selector('#gsum b',timeout=120000);print('RES relié : la page s ouvre seule',g.inner_text('#gsum').replace('\n',' '));s('galerie')
        g.tap('.mo[data-v=nba]');g.wait_for_selector('.tile .eto',timeout=40000);print('RES nba',g.inner_text('#gsum'),g.inner_text('#majt'));g.tap('.tabs a[href="#matchup"]');g.wait_for_timeout(500);print('RES matchup',g.inner_text('#msum').replace('\n',' '));g.tap('.tabs a[href="#galerie"]');g.tap('#majg');g.wait_for_timeout(2500);print('RES bouton cartes :',g.inner_text('#toast'));g.tap('#cpt');print('RES admin visible',g.locator('[data-c=admin]').count());g.tap('[data-c=sortie]');g.wait_for_selector('#f1');print('RES déconnecté')
    except Exception as e:print('RES ARRÊT',repr(e)[:400]);s('x')
    finally:
        print('RES erreurs',er)
        for v in supa.rest("profils?email=eq.%s&select=id"%M):supa.req(supa.BASE+"/auth/v1/admin/users/"+v["id"],None,"DELETE",supa.service());supa.req(supa.BASE+"/storage/v1/object/donnees",{"prefixes":["galeries/%s-%s.gz"%(v["id"],q) for q in("foot","nba")]},"DELETE",supa.service())
        print('RES comptes',[(x["role"],x["sorare_slug"]) for x in supa.rest("profils?select=role,sorare_slug")])
