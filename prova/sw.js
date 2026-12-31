const CACHE='anna-prova-045-v47';
const FILE=['./','index.html','esempi.json','motore.js','viaggi.js','manifest.json','icon.png','icon-maskable.png'];
// scarica sempre copie fresche, non quelle tenute da parte dal browser
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILE.map(f=>new Request(f,{cache:'reload'})))).then(()=>self.skipWaiting())));
// le copie delle versioni passate si cancellano: senza rete non devono tornare fuori
self.addEventListener('activate',e=>e.waitUntil(caches.keys()
  .then(n=>Promise.all(n.filter(x=>x.startsWith('anna-prova-045-v')&&x!==CACHE).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
const salva=(richiesta,r)=>{const copia=r.clone();caches.open(CACHE).then(c=>c.put(richiesta,copia))};
const copia=richiesta=>caches.open(CACHE).then(c=>c.match(richiesta,{ignoreSearch:true}));
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET')return;
  const u=new URL(e.request.url);
  // caratteri tipografici: una volta scaricati restano
  if(u.hostname==='fonts.googleapis.com'||u.hostname==='fonts.gstatic.com')
    return e.respondWith(caches.match(e.request).then(c=>c||fetch(e.request).then(r=>{const k=r.clone();caches.open('anna-prova-caratteri').then(x=>x.put(e.request,k));return r})));
  if(u.origin!==location.origin)return;
  // prima la rete, per avere l'ultima versione; se non risponde in fretta, la copia sul telefono
  e.respondWith((async()=>{
    const rete=fetch(e.request.url,{cache:'no-cache'}).then(r=>{if(r.ok)salva(e.request,r);return r});
    const presto=await Promise.race([rete.catch(()=>null),new Promise(ok=>setTimeout(ok,2500,null))]);
    if(presto&&presto.ok)return presto;
    return await copia(e.request)||(e.request.mode==='navigate'&&await copia('index.html'))||rete;
  })());
});
