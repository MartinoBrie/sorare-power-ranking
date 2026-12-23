import base64,sys,time;sys.path.insert(0,".")
import supa
from playwright.sync_api import sync_playwright as P
U="https://martinobrie.github.io/sorare-power-ranking/test.html";T=str(int(time.time()));A,B="essai-admin-%s@example.com"%T,"essai-pote-%s@example.com"%T;er=[]
if any(not v["email"].startswith("essai-") for v in supa.rest("profils?select=email")):print("RES vrais comptes présents : arrêt");sys.exit()
with P() as p:
    b=p.webkit.launch()
    def page(w=390):
        c=b.new_context(**{**p.devices['iPhone 13'],'viewport':{'width':w,'height':760}},locale='fr-FR',timezone_id='Europe/Paris');g=c.new_page();g.set_default_timeout(20000);g.on('pageerror',lambda e:er.append(str(e)));g.on('dialog',lambda d:d.dismiss());return g
    def s(g,n):g.wait_for_timeout(700);print('RES',n,'débord',g.evaluate('document.documentElement.scrollWidth-innerWidth'));print('IMG',n,base64.b64encode(g.screenshot(type='jpeg',quality=60,scale='css')).decode())
    def ins(g,n,m,code=''):
        g.goto(U);g.wait_for_selector('#f1');s(g,n+'0') if n=='a' else None;g.tap('[data-v=inscription]');g.fill('#f0',n.title());g.fill('#f1',m);g.fill('#f2','motdepasse-essai-1');g.fill('#f3',code);g.tap('#pf .b.p')
    lie=lambda m,slug:supa.rest("profils?email=eq."+m,{"sorare_slug":slug,"sorare_nom":slug},"PATCH")
    try:
        a=page();ins(a,'a',A);a.wait_for_selector('#pf h2:has-text("Relie")');s(a,'relier');a.tap('#pf .b.p');a.wait_for_url('**sorare.com/**');print('RES arrivée',a.url.split('?')[0]);a.wait_for_timeout(5000);s(a,'sorare')
        lie(A,"martinobrie");a.goto(U+"#sorare-ok");a.wait_for_selector('#pf h2:has-text("récupère")');s(a,'cartes');t=time.time();a.wait_for_selector('.tile',timeout=120000);print('RES cartes en',round(time.time()-t),'s');s(a,'galerie');print('RES',a.inner_text('#gsum'),a.inner_text('#majt'))
        a.tap('.tabs a[href="#compos"]');a.tap('#auto');a.wait_for_timeout(2500);five=a.inner_text('#five');a.tap('.mo[data-v=nba]');a.wait_for_selector('.tile .eto,.slot');a.wait_for_timeout(2500);a.tap('#auto');a.wait_for_timeout(2500);print('RES nba',a.inner_text('#five').replace('\n',' ')[:120])
        a.tap('#cpt');s(a,'menu');a.tap('[data-c=admin]');a.wait_for_selector('.code');s(a,'admin');code=a.inner_text('.code');a.tap('#admin [data-close]')
        g=page(320);ins(g,'pote',B,'FAUX');g.wait_for_selector('.er:not(:empty)');print('RES mauvais code :',g.inner_text('.er'));g.fill('#f3',code.lower());g.tap('#pf .b.p');g.wait_for_selector('#pf h2:has-text("Compte créé")');s(g,'attente')
        a.reload();a.wait_for_selector('.tile,.slot',timeout=40000);a.wait_for_timeout(1500);print('RES pastille',a.inner_text('#cpn'));a.tap('#cpt');a.tap('[data-c=admin]');a.wait_for_selector('[data-s=actif]');s(a,'demande');a.tap('[data-s=actif]')
        g.wait_for_selector('#pf h2:has-text("Relie")',timeout=30000);print('RES accepté : la page du pote s ouvre seule');lie(B,"martinobrie2-inexistant") if 0 else None
        # rendu d'un pote sans carte
        i=supa.rest("profils?email=eq."+B)[0]["id"]
        for sp in("foot","nba"):supa.envoie("galeries/%s-%s.gz"%(i,sp),{"pseudo":"pote-essai","cards":[]},i)
        lie(B,"pote-essai");g.reload();g.wait_for_selector('#gsum b',timeout=40000);s(g,'pote');print('RES pote voit',g.inner_text('#gsum').replace('\n',' '),'| onglets',[x for x in g.locator('.tabs a:visible').all_inner_texts()]);g.tap('.tabs a[href="#scouting"]');g.wait_for_timeout(500);print('RES scouting',g.inner_text('#ssum').replace('\n',' '));g.tap('#cpt');s(g,'menupote');print('RES menu pote',g.inner_text('#cmd2').replace('\n',' | '));g.tap('#compte [data-close]')
        # second appareil : compos retrouvées
        d=page();d.goto(U);d.fill('#f1',A);d.fill('#f2','motdepasse-essai-1');d.tap('#pf .b.p');d.wait_for_selector('.tile',timeout=40000);d.tap('.tabs a[href="#compos"]');d.wait_for_timeout(600);print('RES compo retrouvée sur un autre appareil',d.inner_text('#five')==five);d.tap('#cpt');d.tap('[data-c=sortie]');d.wait_for_selector('#f1');print('RES déconnecté');d.fill('#f1',A);d.fill('#f2','faux-faux-faux');d.tap('#pf .b.p');d.wait_for_selector('.er:not(:empty)');print('RES',d.inner_text('.er'))
        # nouveau mot de passe par l'admin
        a.tap('[data-l]');a.wait_for_selector('button:has-text("Partager le lien")');l=a.get_attribute('button:has-text("Partager le lien")','data-lien');print('RES lien ok',l.startswith(U+'#cle='));m=page();m.goto(l);m.wait_for_selector('h2:has-text("Nouveau mot")');s(m,'mdp');m.fill('#f2','un-nouveau-mdp');m.tap('#pf .b.p');m.wait_for_selector('#gsum b',timeout=40000);print('RES mot de passe changé, connecté')
        # blocage
        a.tap('[data-s=bloque]');a.wait_for_timeout(1500);g.reload();g.wait_for_selector('h2:has-text("Accès fermé")');print('RES bloqué : écran fermé')
    except Exception as x:
        print('RES ARRÊT',repr(x)[:600])
        for n,q in(('xa',locals().get('a')),('xg',locals().get('g'))):
            if q:s(q,n)
    finally:
        print('RES erreurs',er[:5])
        for v in supa.rest("profils?select=id,email"):
            if v["email"].startswith("essai-"):
                supa.req(supa.BASE+"/auth/v1/admin/users/"+v["id"],None,"DELETE",supa.service());supa.req(supa.BASE+"/storage/v1/object/donnees",{"prefixes":["galeries/%s-%s.gz"%(v["id"],q) for q in("foot","nba")]},"DELETE",supa.service())
        print('RES comptes restants',len(supa.rest("profils?select=id")))
