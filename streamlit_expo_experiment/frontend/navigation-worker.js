const root = new URL(self.registration.scope);
const shell = new URL("index.html", root);

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.mode !== "navigate" || url.origin !== root.origin || !url.pathname.startsWith(root.pathname)) return;
  event.respondWith(fetch(shell, { cache: "no-store" }));
});
