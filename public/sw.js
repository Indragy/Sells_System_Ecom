const CACHE_NAME = "alfred-shell-v3";
const SHELL_URLS = ["/app", "/manifest.json", "/icon-192.png", "/icon-512.png"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(SHELL_URLS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((nomes) =>
      Promise.all(nomes.filter((n) => n !== CACHE_NAME).map((n) => caches.delete(n)))
    )
  );
  self.clients.claim();
});

// Nunca intercepta POST/PUT/etc nem chamadas de API: chat, dashboard e
// upload sempre precisam de dados frescos, nunca de cache. Só o "casco"
// estático do app (HTML/manifest/ícones) ganha fallback offline.
self.addEventListener("fetch", (event) => {
  const { request } = event;
  const url = new URL(request.url);
  // Só o próprio site: bibliotecas de terceiros (ex.: login do Supabase na
  // CDN) e o serviço de login seguem direto para a rede, sem cache.
  if (request.method !== "GET" || url.origin !== self.location.origin || url.pathname.startsWith("/api/")) {
    return;
  }
  event.respondWith(
    fetch(request)
      .then((resposta) => {
        const copia = resposta.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(request, copia));
        return resposta;
      })
      .catch(() => caches.match(request))
  );
});
