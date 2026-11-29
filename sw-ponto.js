// Service worker do Ponto: deixa a página abrir sem internet (as batidas ficam guardadas no aparelho e são enviadas depois).
var V='ponto-v1';
self.addEventListener('install',function(e){self.skipWaiting();e.waitUntil(caches.open(V).then(function(c){return c.addAll(['./ponto.html','./Logotipo_PLS.png','./manifest-ponto.webmanifest']).catch(function(){});}));});
self.addEventListener('activate',function(e){e.waitUntil(caches.keys().then(function(ks){return Promise.all(ks.filter(function(k){return k!==V;}).map(function(k){return caches.delete(k);}));}).then(function(){return self.clients.claim();}));});
self.addEventListener('fetch',function(e){
  var r=e.request,u=new URL(r.url);
  if(r.method!=='GET')return;
  if(u.hostname.indexOf('supabase.co')>=0)return;
  var cdn=u.hostname==='cdn.jsdelivr.net';
  var propria=u.origin===location.origin&&/\/(ponto(\.html)?|Logotipo_PLS\.png|manifest-ponto\.webmanifest|icon-[\w-]+\.png)$/.test(u.pathname);
  if(cdn){ // bibliotecas e modelos: usa o guardado; se não tiver, busca e guarda
    e.respondWith(caches.match(r).then(function(h){return h||fetch(r).then(function(x){if(x&&(x.ok||x.type==='opaque')){var c=x.clone();caches.open(V).then(function(ca){ca.put(r,c);});}return x;});}));
  }else if(propria){ // a página: tenta a internet (pega a versão nova); sem internet usa a guardada
    e.respondWith(fetch(r).then(function(x){if(x&&x.ok){var c=x.clone();caches.open(V).then(function(ca){ca.put(r,c);});}return x;}).catch(function(){return caches.match(r,{ignoreSearch:true});}));
  }
});
