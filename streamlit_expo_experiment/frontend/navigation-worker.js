const root = new URL(self.registration.scope);
const shell = new URL("index.html", root);

async function loadEntry() {
  const response = await fetch(shell, { cache: "no-store" });
  if (!response.ok) return response;
  const html = await response.text();
  const headers = new Headers(response.headers);
  headers.delete("Content-Length");
  headers.delete("Content-Encoding");
  headers.delete("ETag");
  // A navigation can be several segments below the component asset directory.
  const entry = html.replace(/\b(src|href)="\.\//g, (_, attribute) => `${attribute}="${root.pathname}`);
  return new Response(entry, { status: response.status, headers });
}

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.mode !== "navigate" || url.origin !== root.origin || !url.pathname.startsWith(root.pathname)) return;
  event.respondWith(loadEntry());
});
