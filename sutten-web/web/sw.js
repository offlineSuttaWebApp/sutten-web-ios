const V='__VERSION__', FILES=__FILES__;
addEventListener('install',e=>e.waitUntil(caches.open(V)
  .then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'}))))
  .then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys()
  .then(keys=>Promise.all(keys.filter(k=>k.startsWith('sutten-')&&k!==V).map(k=>caches.delete(k))))
  .then(()=>clients.claim())));
addEventListener('fetch',e=>e.respondWith(caches.open(V)
  .then(c=>c.match(e.request,{ignoreSearch:true}))
  .then(r=>r||fetch(e.request))));
