const CACHE = "tablero-erp-v1";
const ASSETS = ["/", "/icon-192.png", "/icon-512.png", "/manifest.json"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(ASSETS))
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    )
  );
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);

  // Archivos estáticos de Next.js (nombres con hash, nunca cambian):
  // caché primero, y si no están, se bajan y se guardan.
  if (url.pathname.startsWith("/_next/static/")) {
    event.respondWith(
      caches.match(event.request).then((cached) => {
        if (cached) return cached;
        return fetch(event.request).then((res) => {
          const copia = res.clone();
          caches.open(CACHE).then((cache) => cache.put(event.request, copia));
          return res;
        });
      })
    );
    return;
  }

  // Lo demás: red primero, caché como respaldo sin conexión.
  // Si no hay nada guardado, se responde un error de red limpio
  // en vez de romper el service worker.
  event.respondWith(
    fetch(event.request).catch(() =>
      caches.match(event.request).then((cached) => cached ?? Response.error())
    )
  );
});
