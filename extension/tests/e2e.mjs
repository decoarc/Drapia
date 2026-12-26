// node extension/tests/e2e.mjs  (precisa de Chrome e openssl; não acessa a internet)
import {spawn, execFileSync} from "node:child_process";
import {mkdtempSync, readFileSync, rmSync} from "node:fs";
import http from "node:http";
import https from "node:https";
import os from "node:os";
import path from "node:path";
import assert from "node:assert/strict";

const root = path.resolve(import.meta.dirname, "../..");
const tmp = mkdtempSync(path.join(os.tmpdir(), "drapia-e2e-"));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";

// --- página do Drapia (mesma CSP do servidor) e loja falsa
const csp = [...readFileSync(root + "/app/server.py", "utf8").matchAll(/"(default-src [^"]+)"/g)][0][1];
const drapia = http.createServer((q, r) => {
  r.setHeader("Content-Security-Policy", csp);
  if (q.url === "/api/results" || q.url.startsWith("/api/items/")) return r.setHeader("Content-Type", "application/json"), r.end("[]");
  const f = q.url === "/" ? "index.html" : path.basename(q.url);
  r.setHeader("Content-Type", {html: "text/html", js: "text/javascript", css: "text/css"}[f.split(".").pop()] || "text/plain");
  try { r.end(readFileSync(`${root}/app/static/${f}`)); } catch { r.statusCode = 404; r.end(); }
}).listen(0, "127.0.0.1");

execFileSync("openssl", ["req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=loja",
  "-keyout", path.join(tmp, "k.pem"), "-out", path.join(tmp, "c.pem")], {stdio: "ignore", env: {...process.env, MSYS_NO_PATHCONV: "1"}});
const jpg = readFileSync(root + "/fixtures/garments/blue-flat.jpg");
const ld = o => `<script type="application/ld+json">${JSON.stringify(o)}</script>`;
const cdn = n => `https://static.zara.net/${n}`;
const pages = {
  "/grupo": ld({"@type": "BreadcrumbList"}) + ld([{"@type": "ProductGroup", image: [cdn("a.jpg"), {url: cdn("b.jpg")}, cdn("c.jpg")]}]),
  "/parcial": ld({"@graph": [{"@type": ["Product"], image: [cdn("a.jpg"), cdn("sumiu.jpg"), cdn("semcors.jpg")]}]}),
  "/og": `<meta property="og:image" content="${cdn("og.jpg")}">`,
  "/nada": "<h1>Access Denied</h1>",
};
const store = https.createServer({key: readFileSync(tmp + "/k.pem"), cert: readFileSync(tmp + "/c.pem")}, (q, r) => {
  const p = q.url.split("?")[0];
  if (p === "/trava") return;
  if (p.endsWith(".jpg")) {
    if (p === "/sumiu.jpg") return r.writeHead(404), r.end();
    if (p !== "/semcors.jpg") r.setHeader("Access-Control-Allow-Origin", "*");
    return r.setHeader("Content-Type", "image/jpeg"), r.end(jpg);
  }
  r.setHeader("Content-Type", "text/html");
  r.end(`<!doctype html><title>loja</title>${pages[p] ?? ""}`);
}).listen(0, "127.0.0.1");
await sleep(100);

// --- Chrome temporário, comandado por pipe
const s = `127.0.0.1:${store.address().port}`;
const chrome = spawn(CHROME, ["--headless=new", "--remote-debugging-pipe", "--enable-unsafe-extension-debugging",
  `--user-data-dir=${tmp}/perfil`, "--no-first-run", "--disable-background-networking", "--ignore-certificate-errors",
  `--host-resolver-rules=MAP 127.0.0.1:8420 127.0.0.1:${drapia.address().port}, MAP *.zara.com ${s}, MAP static.zara.net ${s}, MAP loja.test ${s}`,
  "about:blank"], {stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"]});
let seq = 0, buf = "";
const waiting = new Map();
chrome.stdio[4].on("data", d => {
  buf += d;
  for (let i; (i = buf.indexOf("\0")) >= 0; buf = buf.slice(i + 1)) {
    const m = JSON.parse(buf.slice(0, i)), w = waiting.get(m.id);
    if (w) { waiting.delete(m.id); m.error ? w[1](new Error(m.error.message)) : w[0](m.result); }
  }
});
const cdp = (method, params = {}, sessionId) => new Promise((ok, no) => {
  waiting.set(++seq, [ok, no]);
  chrome.stdio[3].write(JSON.stringify({id: seq, method, params, sessionId}) + "\0");
});
const open = async () => {
  const {targetId} = await cdp("Target.createTarget", {url: "http://127.0.0.1:8420/"});
  const {sessionId} = await cdp("Target.attachToTarget", {targetId, flatten: true});
  const js = async expression => {
    const r = await cdp("Runtime.evaluate", {expression, awaitPromise: true, returnByValue: true}, sessionId);
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  await until(() => js("document.readyState==='complete' && typeof setFile==='function'"));
  return js;
};
const until = async (f, ms = 12000) => {
  for (const end = Date.now() + ms; Date.now() < end; await sleep(100)) { const v = await f().catch(() => null); if (v) return v; }
  throw new Error("não aconteceu a tempo: " + f);
};
const tabs = async part => (await cdp("Target.getTargets")).targetInfos.filter(t => t.type === "page" && t.url.includes(part));
const paste = (js, text) => js(`(()=>{const d=new DataTransfer();d.setData("text/plain",${JSON.stringify(text)});
  document.body.dispatchEvent(new ClipboardEvent("paste",{clipboardData:d,bubbles:true,cancelable:true}))})()`);
const thumbs = js => js("document.querySelectorAll('#photos button').length");
const error = js => js("document.getElementById('error').hidden ? '' : document.getElementById('error').textContent");
const Z = "https://www.zara.com";

const cases = {
  async "link com texto em volta traz as fotos e a escolhida vira a peça"() {
    const js = await open();
    await paste(js, `Olha essa jaqueta ${Z}/grupo?v1=1 `);
    await until(async () => await thumbs(js) === 3);
    await js("document.querySelectorAll('#photos button')[2].click()");
    assert.deepEqual(await js("[files.garment.type, files.garment.size, document.querySelectorAll('#photos [aria-pressed=true]').length]"),
      ["image/jpeg", jpg.length, 1]);
    await until(async () => !(await tabs("/grupo")).length);
  },
  async "mostra as fotos que vieram quando outras falham"() {
    const js = await open();
    await paste(js, Z + "/parcial");
    await until(async () => await js("!searching") && await thumbs(js) === 1);
    assert.equal(await error(js), "");
  },
  async "usa og:image quando não há dados do produto"() {
    const js = await open();
    await paste(js, Z + "/og");
    await until(async () => await thumbs(js) === 1);
  },
  async "loja sem fotos avisa e deixa a aba aberta"() {
    const js = await open();
    await paste(js, Z + "/nada");
    assert.match(await until(() => error(js)), /cole a imagem/i);
    assert.equal((await tabs("/nada")).length, 1);
  },
  async "loja que não responde avisa em cerca de 20 s"() {
    const js = await open(), t = Date.now();
    await paste(js, Z + "/trava");
    assert.match(await until(() => error(js), 26000), /cole a imagem/i);
    assert.ok(Date.now() - t > 18000);
  },
  async "http é recusado sem abrir nada"() {
    const js = await open();
    await js("$('link').value='http://www.zara.com/inseguro'; $('fetch').click()");
    assert.match(await until(() => error(js)), /https/);
    assert.equal((await tabs("/inseguro")).length, 0);
  },
  async "cancelar fecha a aba da loja"() {
    const js = await open();
    await paste(js, Z + "/trava?cancelar");
    await sleep(1500);
    await js("$('fetch').click()");
    await sleep(1000);
    assert.equal(await js("!searching"), true);
    assert.equal(await error(js), "");
    const left = (await cdp("Target.getTargets")).targetInfos.filter(t => t.url.includes("cancelar"));
    assert.equal(left.length, 0);
  },
  async "loja nova pede permissão só para ela; recusar avisa"() {
    const js = await open();
    await paste(js, "https://loja.test/grupo");
    const [t] = await until(async () => { const l = await tabs("permit.html"); return l.length && l; });
    assert.match(t.url, /loja\.test/);
    assert.equal((await tabs("loja.test/grupo")).length, 0);
    await cdp("Target.closeTarget", {targetId: t.targetId});
    assert.match(await until(() => error(js)), /permiss/i);
  },
  async "sem a extensão explica a instalação"() {
    const js = await open();
    await js("delete document.documentElement.dataset.drapiaExt");
    await paste(js, Z + "/grupo");
    assert.match(await until(() => error(js)), /extens/i);
  },
};

let failed = 0;
try {
  await cdp("Extensions.loadUnpacked", {path: path.join(root, "extension")});
  await Promise.all(Object.entries(cases).map(async ([name, f]) => {
    try { await f(); console.log("ok    ", name); } catch (e) { failed++; console.log("FALHOU", name, "\n      ", e.message.split("\n")[0]); }
  }));
} catch (e) { failed++; console.log("FALHOU ao preparar:", e.message); }
await Promise.race([cdp("Browser.close").catch(() => {}), sleep(3000)]);
drapia.close(); store.close(); store.closeAllConnections(); drapia.closeAllConnections();
await sleep(500);
try { rmSync(tmp, {recursive: true, force: true, maxRetries: 5}); } catch { console.log("sobrou a pasta", tmp); }
console.log(failed ? `${failed} falharam` : "tudo passou");
process.exit(failed ? 1 : 0);
