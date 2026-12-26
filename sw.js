// Réseau d'abord, cache en secours : la dernière édition reste lisible hors ligne.
const CACHE='moitie-v2';
const BASE=['./','manifest.webmanifest','editions/index.json','citations.json','icons/icon-180.png','icons/icon-192.png',
  ...['gabarito','figtree'].flatMap(f=>[`fonts/${f}-latin-wght-normal.woff2`,`fonts/${f}-latin-ext-wght-normal.woff2`])];
self.addEventListener('install',e=>e.waitUntil((async()=>{
  const c=await caches.open(CACHE);await c.addAll(BASE);
  const days=await(await c.match('editions/index.json')).json();
  if(days[0])await c.add(`editions/${days[0]}.json`);
  await self.skipWaiting()})()));
self.addEventListener('activate',e=>e.waitUntil((async()=>{
  for(const k of await caches.keys())if(k.startsWith('moitie-')&&k!==CACHE)await caches.delete(k);
  await self.clients.claim()})()));
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=='GET'||u.origin!==location.origin||!u.href.startsWith(self.registration.scope))return;
  e.respondWith((async()=>{
    const c=await caches.open(CACHE),nav=e.request.mode==='navigate',key=nav?'./':e.request;
    const old=()=>c.match(key,{ignoreSearch:true});
    try{
      const net=fetch(e.request).then(async r=>{if(r.ok&&!r.redirected)await c.put(key,r.clone());return r});
      // Réseau trop lent : on sert la copie si elle existe
      const slow=new Promise((ok,no)=>setTimeout(async()=>{const o=await old();o?ok(o):net.then(ok,no)},4000));
      net.catch(()=>{});
      return await Promise.race([net,slow]);
    }catch(err){const o=await old();if(o)return o;throw err}})())});
