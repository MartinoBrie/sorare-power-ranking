// Notifications seulement : aucune page n'est gardée en mémoire ici
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('push',e=>{let m={};try{m=e.data.json()}catch{}
  e.waitUntil(Promise.all([self.registration.showNotification(m.titre||'SoPowerRanking',{body:m.texte||'',icon:'gameweek-192.png',badge:'gameweek-192.png',data:{lieu:m.lieu||''}}),
    m.n&&self.navigator.setAppBadge?self.navigator.setAppBadge(m.n).catch(()=>{}):0,
    self.clients.matchAll({type:'window'}).then(L=>L.forEach(c=>c.postMessage({alerte:1})))]))});
self.addEventListener('notificationclick',e=>{e.notification.close();const lieu=e.notification.data?.lieu||'';
  e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(L=>{const c=L[0];if(c){c.postMessage({va:lieu});return c.focus()}return self.clients.openWindow('./?va='+encodeURIComponent(lieu))}))});
