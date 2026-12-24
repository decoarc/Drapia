// Ponte entre a página do Drapia e a extensão. Só roda em http://127.0.0.1:8420.
document.documentElement.dataset.drapiaExt = chrome.runtime.getManifest().version;
const ports = new Map();

addEventListener("message", e => {
  if (e.source !== window || e.origin !== location.origin) return;
  const {drapia, id, url} = e.data || {};
  const reply = m => postMessage({...m, id}, location.origin);
  if (drapia === "parar") { ports.get(id)?.disconnect(); ports.delete(id); }
  if (drapia !== "buscar") return;
  let port;
  try { port = chrome.runtime.connect(); }
  catch { return reply({drapia: "erro", text: "A extensão foi atualizada. Recarregue esta página e tente de novo."}); }
  ports.set(id, port);
  const alive = setInterval(() => port.postMessage({}), 20000); // o Chrome encerra a extensão ociosa após 30 s
  let ended = false;
  port.onMessage.addListener(m => { ended ||= m.drapia !== "foto"; reply(m); });
  port.onDisconnect.addListener(() => {
    clearInterval(alive);
    ports.delete(id);
    if (!ended) reply({drapia: "erro", text: "A extensão parou no meio da busca. Tente de novo."});
  });
  port.postMessage({url});
});
