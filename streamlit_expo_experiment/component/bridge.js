(() => {
  const origin = location.origin;
  const componentRoot = new URL(".", document.currentScript.src).pathname;
  window.__kadaiosComponentBase = componentRoot.slice(0, -1);
  const browserFetch = window.fetch.bind(window);
  const queue = [];
  let ready = false;
  let active;

  function post(type, data) {
    parent.postMessage({ isStreamlitMessage: true, type, ...data }, origin);
  }

  function identifier() {
    return crypto.randomUUID().replaceAll("-", "");
  }

  function sendBatch() {
    if (!ready || active || queue.length === 0) return;
    const entries = queue.splice(0, 20).filter(entry => !entry.signal.aborted);
    if (!entries.length) {
      queueMicrotask(sendBatch);
      return;
    }
    const packet = { id: identifier(), requests: entries.map(entry => entry.request) };
    const timer = setTimeout(() => {
      active = undefined;
      entries.forEach(entry => entry.reject(new Error("Streamlit bridge timed out")));
      sendBatch();
    }, 10_000);
    active = { id: packet.id, entries, timer };
    post("streamlit:setComponentValue", { value: packet, dataType: "json" });
  }

  function respond(entry, reply) {
    if (!reply) {
      entry.reject(new Error("Missing Streamlit bridge response"));
      return;
    }
    const body = reply.status === 204 ? null : reply.body;
    const headers = reply.contentType ? { "Content-Type": reply.contentType } : undefined;
    try {
      entry.resolve(new Response(body, { status: reply.status, headers }));
    } catch (error) {
      entry.reject(error);
    }
  }

  window.addEventListener("message", event => {
    if (event.source !== parent || event.origin !== origin || event.data?.type !== "streamlit:render") return;
    ready = true;
    const reply = event.data.args?.reply;
    if (active && reply?.id === active.id) {
      clearTimeout(active.timer);
      const replies = new Map(reply.responses.map(response => [response.id, response]));
      active.entries.forEach(entry => respond(entry, replies.get(entry.request.id)));
      active = undefined;
    }
    sendBatch();
  });

  window.fetch = async (input, init) => {
    const url = new URL(input instanceof Request ? input.url : input, location.href);
    if (url.origin !== origin || (url.pathname !== "/health" && !url.pathname.startsWith("/api/"))) {
      return browserFetch(input, init);
    }
    const request = new Request(input, init);
    const signal = request.signal;
    const body = request.body ? await request.text() : "";
    return new Promise((resolve, reject) => {
      if (parent === window) {
        reject(new Error("Open KadaiOS through its Streamlit app."));
        return;
      }
      const abort = () => reject(signal.reason);
      if (signal.aborted) {
        abort();
        return;
      }
      signal.addEventListener("abort", abort, { once: true });
      const settle = (callback, value) => {
        signal.removeEventListener("abort", abort);
        callback(value);
      };
      queue.push({
        request: {
          id: identifier(),
          url: url.pathname + url.search,
          method: request.method,
          body,
          credentials: request.credentials,
          demoSession: request.headers.get("X-KadaiOS-Demo-Session") ?? "",
        },
        signal,
        resolve: value => settle(resolve, value),
        reject: error => settle(reject, error),
      });
      queueMicrotask(sendBatch);
    });
  };

  function resize() {
    const viewport = parent.visualViewport;
    post("streamlit:setFrameHeight", { height: Math.round(viewport?.height ?? parent.innerHeight) });
  }

  if (parent !== window) {
    post("streamlit:componentReady", { apiVersion: 1 });
    resize();
    parent.addEventListener("resize", resize);
    parent.visualViewport?.addEventListener("resize", resize);
  }

  if (location.pathname === componentRoot + "index.html") {
    history.replaceState(history.state, "", componentRoot + location.search + location.hash);
  }
  navigator.serviceWorker?.register(componentRoot + "navigation-worker.js", {
    scope: componentRoot, updateViaCache: "none",
  })
    .catch(error => console.warn("KadaiOS deep-link refresh is unavailable", error.message));
})();
