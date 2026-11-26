const CACHE = "pwp-tourist-safety-v1";
const APP_SHELL = [
  "/",
  "/index.html",
  "/form.html",
  "/offline.html",
  "/css/style.css",
  "/js/app.js",
  "/static/intl-tel-input/css/intlTelInput.min.css",
  "/static/intl-tel-input/js/intlTelInputWithUtils.min.js",
  "/static/intl-tel-input/js/utils.js",
  "/static/intl-tel-input/img/flags.webp",
  "/static/intl-tel-input/img/flags@2x.webp",
  "/manifest.webmanifest",
  "/icons/icon.svg"
];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(APP_SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(key => key !== CACHE).map(key => caches.delete(key)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", event => {
  if (event.request.method !== "GET") return;
  event.respondWith(
    fetch(event.request).catch(async () => {
      const cached = await caches.match(event.request);
      if (cached) return cached;
      if (event.request.headers.get("accept")?.includes("text/html")) {
        return caches.match("/offline.html");
      }
      return new Response("Offline", { status: 503, statusText: "Offline" });
    })
  );
});
