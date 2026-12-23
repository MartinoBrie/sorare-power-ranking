import base64,sys,time;sys.path.insert(0,".")
import supa
MODELE={'foot': {'yr': 2026, 'sn': 0, 'gr': 0, 'ask': None}, 'nba': {'yr': 2026, 'sn': 0, 'gr': 0, 'ask': None}}
from playwright.sync_api import sync_playwright as P
U="https://martinobrie.github.io/sorare-power-ranking/";M="essai-live-%d@example.com"%time.time();code=supa.rest("reglages?cle=eq.code_invitation")[0]["valeur"];er=[]
with P() as p:
    b=p.webkit.launch();c=b.new_context(**{**p.devices['iPhone 13'],'viewport':{'width':390,'height':760}},locale='fr-FR',timezone_id='Europe/Paris');g=c.new_page();g.set_default_timeout(30000);g.on('pageerror',lambda e:er.append(str(e)))
    s=lambda n:(g.wait_for_timeout(800),print('IMG',n,base64.b64encode(g.screenshot(type='jpeg',quality=60,scale='css')).decode()))
    try:
        import gzip,json,random;random.seed(4);H={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-expose-headers':'*'};CO={}
        def fausse(r):
            u=r.request.url
            if r.request.method=='OPTIONS':return r.continue_()
            sp='nba' if 'nba.gz' in u else 'foot'
            if sp not in CO:
                import urllib.request;d=json.loads(gzip.decompress(urllib.request.urlopen(urllib.request.Request(supa.BASE+'/storage/v1/object/donnees/commun/%s.gz'%sp,headers=supa.service())).read()));L=[]
                for q in d['players']:
                    if not q.get('games') or random.random()>(.75 if sp=='nba' else .25):continue
                    ed,w=random.choice([('Standard',1.),('Standard',1.),('Shiny',1.05),('Holo',1.1),('Shiny Four Suits',1.15)]);po=q['pos'];L.append(dict(MODELE[sp],id='essai-'+q['s'],p=q['s'],pos=['basketball_'+po if sp=='nba' else po],r='common',ed=ed,pow=w,im=None))
                    if sp=='foot' and random.random()<.5:L.append(dict(MODELE[sp],id='lim-'+q['s'],p=q['s'],pos=[po],r='limited',ed=None,pow=1.04,im=None,**{'in':random.random()<.8}))
                CO[sp]=gzip.compress(json.dumps(dict(cards=L,le=1)).encode())
            r.fulfill(body=CO[sp],headers=H)
        g.route('**/galeries/**',fausse);g.goto(U);g.wait_for_selector('#f1');s('accueil');g.tap('[data-v=inscription]');g.fill('#f0','Essai');g.fill('#f1',M);g.fill('#f2','motdepasse-essai-1');g.fill('#f3',code);g.tap('#pf .b.p');g.wait_for_selector('h2:has-text("Compte créé")');print('RES inscription ok, en attente')
        supa.rest("profils?email=eq."+M,{"statut":"actif"},"PATCH");g.wait_for_selector('h2:has-text("Relie")',timeout=40000);supa.rest("profils?email=eq."+M,{"sorare_slug":"sorare","sorare_nom":"sorare"},"PATCH");g.wait_for_selector('#gsum b',timeout=120000);print('RES relié : la page s ouvre seule',g.inner_text('#gsum').replace('\n',' '));s('galerie')
        E=lambda n:print('RES',n,'|',g.inner_text('#tot').replace('\n',' '),'|',g.inner_text('#ech').replace('\n',' '),'|',g.inner_text('#palp').replace('\n',' '),'|',g.inner_text('#auto'),'|',g.inner_text('#alt') if g.locator('#alt').is_visible() else '','|',g.inner_text('#warn') if g.locator('#warn').is_visible() else '')
        def va(m,t,pal,n):
            g.tap('.mo[data-v=%s]'%m);g.wait_for_timeout(4000);g.tap('.tabs a[href="#%s"]'%t);g.wait_for_timeout(500);g.tap('#auto');g.wait_for_timeout(500);E(n+' score')
            if t=='squad':g.fill('#pal',str(pal));g.press('#pal','Enter')
            else:g.tap('[data-pal="%d"]'%pal)
            x=time.time();g.tap('#auto');g.wait_for_timeout(200);E(n+' %d (%.1fs)'%(pal,time.time()-x));s(n)
        va('arcade','compos',400,'arcade');g.evaluate("document.querySelector('#tab').scrollIntoView()");s('tableau');g.evaluate("scrollTo(0,0)")
        va('pro','compos',380,'pro')
        va('nba','compos',230,'nba');g.tap('.slot >> nth=1 >> .sl');g.wait_for_timeout(400);g.tap('.dfo [data-ch]');g.wait_for_timeout(500);s('choix');g.keyboard.press('Escape')
        va('nba','squad',700,'squad')
    except Exception as e:print('RES ARRÊT',repr(e)[:400]);s('x')
    finally:
        print('RES erreurs',er)
        for v in supa.rest("profils?email=eq.%s&select=id"%M):supa.req(supa.BASE+"/auth/v1/admin/users/"+v["id"],None,"DELETE",supa.service());supa.req(supa.BASE+"/storage/v1/object/donnees",{"prefixes":["galeries/%s-%s.gz"%(v["id"],q) for q in("foot","nba")]},"DELETE",supa.service())
        print('RES comptes',[(x["role"],x["sorare_slug"]) for x in supa.rest("profils?select=role,sorare_slug")])
