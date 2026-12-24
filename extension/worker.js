const DRAPIA = "http://127.0.0.1:8420";
const LIMIT = 20000, MAX = 12;
const MANUAL = "Abra a página da loja, copie a foto da peça e cole a imagem aqui.";
const sleep = ms => new Promise(r => setTimeout(r, ms));

/** Roda dentro da página da loja: endereços das fotos do produto. */
function list(max) {
  const urls = [];
  const add = v => {
    for (const i of [v].flat()) {
      try {
        const u = new URL(typeof i === "string" ? i : i.url || i.contentUrl, document.baseURI);
        if (u.protocol === "https:" && !urls.includes(u.href)) urls.push(u.href);
      } catch {}
    }
  };
  const walk = o => {
    if (!o || typeof o !== "object" || urls.length) return;
    if ([o["@type"]].flat().some(t => t === "Product" || t === "ProductGroup") && o.image) add(o.image);
    for (const v of Object.values(o)) walk(v);
  };
  for (const s of document.querySelectorAll('script[type="application/ld+json"]')) try { walk(JSON.parse(s.textContent)); } catch {}
  const ready = document.readyState === "complete";
  if (!urls.length && ready) add(document.querySelector('meta[property="og:image"]')?.content);
  return {urls: urls.slice(0, max), ready};
}

/** Roda dentro da página da loja: baixa uma foto e devolve como data URL, ou null. */
async function grab(url) {
  try {
    const r = await fetch(url, {credentials: "omit"});
    let b = await r.blob();
    if (!r.ok || !b.type.startsWith("image/")) return null;
    if (!["image/jpeg", "image/png", "image/webp"].includes(b.type)) { // AVIF e outros viram JPEG
      const m = await createImageBitmap(b), c = new OffscreenCanvas(m.width, m.height);
      c.getContext("2d").drawImage(m, 0, 0);
      b = await c.convertToBlob({type: "image/jpeg", quality: .95});
    }
    if (b.size > 25 * 1024 * 1024) return null;
    return await new Promise((ok, no) => {
      const f = new FileReader();
      f.onload = () => ok(f.result);
      f.onerror = no;
      f.readAsDataURL(b);
    });
  } catch { return null; }
}

async function allowed(host, opener) {
  const origins = [`https://${host}/*`];
  if (await chrome.permissions.contains({origins})) return true;
  const tab = await chrome.tabs.create({url: `permit.html?host=${encodeURIComponent(host)}`, openerTabId: opener});
  await new Promise(done => chrome.tabs.onRemoved.addListener(function gone(id) {
    if (id === tab.id) { chrome.tabs.onRemoved.removeListener(gone); done(); }
  }));
  return chrome.permissions.contains({origins});
}

async function search(address, port, opener) {
  let open = true, tab = null;
  const send = m => { if (open) port.postMessage(m); };
  const close = () => { if (tab) chrome.tabs.remove(tab.id).catch(() => {}); tab = null; };
  port.onDisconnect.addListener(() => { open = false; close(); });
  const fail = text => {
    send({drapia: "erro", text});
    if (tab) chrome.tabs.update(tab.id, {active: true}).catch(() => {}); // a pessoa vê o que a loja mostrou
    tab = null;
  };

  let url;
  try { url = new URL(address); } catch {}
  if (url?.protocol !== "https:") return fail("O link precisa começar com https://.");
  if (!await allowed(url.hostname, opener)) return fail(`Sem a permissão para ${url.hostname}, não dá para buscar as fotos. ${MANUAL}`);
  if (!open) return;
  tab = await chrome.tabs.create({url: url.href, active: false, openerTabId: opener});
  if (!open) return close();

  const end = Date.now() + LIMIT;
  const run = (func, arg) => Promise.race([
    chrome.scripting.executeScript({target: {tabId: tab.id}, func, args: [arg]}).then(r => r[0].result),
    sleep(Math.max(0, end - Date.now())),
  ]);
  let found = null;
  for (let idle = 0; open && Date.now() < end && idle < 10; await sleep(500)) {
    try { await chrome.tabs.get(tab.id); }
    catch { tab = null; return fail("A aba da loja foi fechada antes de as fotos chegarem. Tente de novo."); }
    const r = await run(list, MAX).catch(() => null); // a página ainda não abriu
    if (r?.urls.length) { found = r.urls; break; }
    if (r?.ready) idle++; // página pronta e sem fotos: espera mais 5 s
  }
  if (!open) return;
  if (!found) return fail(`Não achei as fotos do produto: a loja pode ter bloqueado a página. ${MANUAL}`);

  let sent = 0;
  await Promise.all(found.map(async (u, n) => {
    const data = await run(grab, u).catch(() => null);
    if (data) { sent++; send({drapia: "foto", n, data}); }
  }));
  if (!open) return;
  if (!sent) return fail(`A loja não liberou as fotos. ${MANUAL}`);
  close();
  send({drapia: "fim"});
}

chrome.runtime.onConnect.addListener(port => {
  const {origin, tab} = port.sender;
  if (origin !== DRAPIA) return port.disconnect();
  port.onMessage.addListener(m => {
    if (typeof m.url !== "string") return;
    search(m.url, port, tab.id).catch(() => {
      try { port.postMessage({drapia: "erro", text: `A busca falhou. ${MANUAL}`}); } catch {}
    });
  });
});
