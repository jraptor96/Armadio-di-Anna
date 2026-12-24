const CACHE='armadio-v22';
const FILE=['./','index.html','manifest.json','icon.png','icon-maskable.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILE))));
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;
  e.respondWith(fetch(e.request).then(r=>{
    if(r.ok){const copia=r.clone();caches.open(CACHE).then(c=>c.put(e.request,copia))}
    return r;
  }).catch(()=>caches.match(e.request,{ignoreSearch:true})));
});
