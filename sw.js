const cacheName='terra-atlas-web-E996C70A1408-AF74FD54D8A0-A754F7C42275';
self.addEventListener('install',event=>event.waitUntil((async()=>{
 const cache=await caches.open(cacheName);
 await cache.addAll(['./index.html','./TerraAtlas.json']);
 await self.skipWaiting();
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
 for(const key of await caches.keys())if(key.startsWith('terra-atlas-web-')&&key!==cacheName)await caches.delete(key);
 await self.clients.claim()
})()));
self.addEventListener('fetch',event=>{
 const url=new URL(event.request.url), scope=new URL(self.registration.scope);
 if(url.origin!==scope.origin||event.request.method!=='GET'||!url.pathname.startsWith(scope.pathname))return;
 let key=url.pathname.slice(scope.pathname.length)||'index.html';
 if(!['index.html','TerraAtlas.json'].includes(key))return;
 event.respondWith(caches.open(cacheName).then(async cache=>await cache.match('./'+key)||fetch(event.request)))
});
