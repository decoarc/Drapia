const $ = id => document.getElementById(id);
const files = {person: null, garment: null};
let current = null, list = [], job = null, lastDrop = null;

async function api(url, opts) {
  let r;
  try { r = await fetch(url, opts); }
  catch { throw new Error("O Drapia não está respondendo. Veja se o programa ainda está aberto."); }
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof body.detail === "string" ? body.detail : "O pedido não foi aceito.");
  return body;
}

function fail(e) { $("error").textContent = e ? e.message : ""; $("error").hidden = !e; }

function setFile(kind, file) {
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) return fail(new Error("Use uma imagem JPG, PNG ou WebP."));
  fail(null);
  files[kind] = file;
  const drop = document.querySelector(`[data-kind=${kind}]`), img = drop.querySelector("img");
  if (img.src) URL.revokeObjectURL(img.src);
  img.src = URL.createObjectURL(file);
  img.alt = kind === "person" ? "Pessoa escolhida" : "Peça escolhida";
  img.hidden = false;
  drop.querySelector(".empty").hidden = true;
  drop.querySelector(".swap").hidden = false;
  drop.classList.add("full");
  refresh();
}

function refresh() {
  $("go").disabled = !!job || !files.person || !files.garment;
  for (const b of ["final", "again", "remove"]) $(b).disabled = !!job;
}

for (const drop of document.querySelectorAll(".drop")) {
  const kind = drop.dataset.kind, input = drop.querySelector("input");
  input.onchange = () => { if (input.files[0]) setFile(kind, input.files[0]); input.value = ""; };
  drop.querySelector(".swap").onclick = () => input.click();
  drop.onpointerenter = () => lastDrop = kind;
  drop.onpointerleave = () => lastDrop = null;
  drop.ondragover = e => { e.preventDefault(); drop.classList.add("over"); };
  drop.ondragleave = () => drop.classList.remove("over");
  drop.ondrop = e => { e.preventDefault(); drop.classList.remove("over"); if (e.dataTransfer.files[0]) setFile(kind, e.dataTransfer.files[0]); };
}
addEventListener("dragover", e => e.preventDefault());
addEventListener("drop", e => e.preventDefault());
// cola no quadro sob o mouse; sem mouse em cima, no primeiro vazio, e depois na peça
addEventListener("paste", e => {
  const f = [...e.clipboardData.files].find(f => f.type.startsWith("image/"));
  if (f) return setFile(lastDrop || (files.person ? "garment" : "person"), f);
  const text = e.clipboardData.getData("text/plain");
  if (/https?:\/\//.test(text)) { e.preventDefault(); $("link").value = text.trim(); search(); }
});

// busca pelo link: a extensão do Chrome abre a loja e devolve as fotos do produto
let searching = null;
const ask = m => postMessage({...m, id: searching}, location.origin);

function endSearch(text) {
  searching = null;
  $("fetch").textContent = "Buscar";
  $("linkstatus").textContent = text;
}

function search() {
  if (searching) { ask({drapia: "parar"}); endSearch(""); }
  fail(null);
  const url = $("link").value.match(/https?:\/\/[^\s"<>]+/)?.[0];
  if (!url?.startsWith("https://")) return fail(new Error("O link precisa começar com https://."));
  if (!document.documentElement.dataset.drapiaExt)
    return fail(new Error("Para usar links, instale a extensão do Drapia no Chrome (veja extension/README.md) e recarregue esta página."));
  for (const i of $("photos").querySelectorAll("img")) URL.revokeObjectURL(i.src);
  $("photos").replaceChildren();
  $("photos").hidden = true;
  searching = crypto.randomUUID();
  $("fetch").textContent = "Cancelar";
  $("linkstatus").textContent = "Abrindo a página da loja";
  ask({drapia: "buscar", url});
}

function addPhoto({n, data}) {
  const [head, body] = data.split(","), type = head.slice(5).split(";")[0];
  const file = new File([Uint8Array.from(atob(body), c => c.charCodeAt(0))], `produto-${n + 1}`, {type});
  const li = document.createElement("li"), b = document.createElement("button"), i = new Image();
  li.dataset.n = n;
  b.type = "button";
  b.setAttribute("aria-pressed", "false");
  i.src = URL.createObjectURL(file);
  i.alt = `Foto ${n + 1} do produto`;
  b.onclick = () => {
    for (const o of $("photos").querySelectorAll("button")) o.setAttribute("aria-pressed", o === b);
    setFile("garment", file);
  };
  b.append(i); li.append(b);
  $("photos").insertBefore(li, [...$("photos").children].find(o => o.dataset.n > n) || null); // na ordem da loja
  $("photos").hidden = false;
}

addEventListener("message", e => {
  if (e.source !== window || e.origin !== location.origin || !searching || e.data?.id !== searching) return;
  if (e.data.drapia === "foto") addPhoto(e.data);
  if (e.data.drapia === "fim") endSearch("Prefira a foto que mostra só a peça, de frente.");
  if (e.data.drapia === "erro") { endSearch(""); fail(new Error(e.data.text)); }
});
$("fetch").onclick = () => { if (searching) { ask({drapia: "parar"}); endSearch(""); } else search(); };
$("link").onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); search(); } };

function show(meta) {
  current = meta;
  $("view").hidden = $("actions").hidden = !meta;
  $("blank").hidden = !!meta || !!job;
  $("warning").hidden = !meta?.warning;
  $("worn").hidden = !meta?.mode;
  const pair = meta?.mode ? list.filter(m => m.pair === meta.pair).sort((a, b) => a.mode < b.mode ? -1 : 1) : [];
  $("versions").hidden = pair.length < 2;
  $("versions").replaceChildren(...pair.map((m, n) => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = `Versão ${n + 1}`; b.setAttribute("aria-pressed", m.id === meta.id);
    b.onclick = () => { fail(null); show(m); $("versions").children[n].focus(); };
    return b;
  }));
  if (meta) {
    $("after").src = `/api/results/${meta.id}/result`;
    $("before").src = `/api/results/${meta.id}/person`;
    $("save").href = `/api/results/${meta.id}/result`;
    $("final").hidden = meta.quality === "final";
    $("slider").value = 0;
    $("compare").style.setProperty("--x", "0%");
  }
  for (const b of $("strip").querySelectorAll("button")) b.setAttribute("aria-current", b.dataset.id === meta?.id);
}
$("slider").oninput = e => $("compare").style.setProperty("--x", e.target.value + "%");

async function history() {
  list = await api("/api/results");
  $("history").hidden = !list.length;
  $("strip").replaceChildren(...list.map(m => {
    const li = document.createElement("li"), b = document.createElement("button"), i = new Image(), s = document.createElement("span");
    b.type = "button"; b.dataset.id = m.id; b.onclick = () => { fail(null); show(m); };
    i.src = `/api/results/${m.id}/result`; i.loading = "lazy";
    s.textContent = m.quality === "final" ? "Final" : "Prévia";
    i.alt = `${s.textContent} de ${new Date(m.created * 1000).toLocaleString("pt-BR")}`;
    b.append(i, s); li.append(b);
    return li;
  }));
  return list;
}

async function start(fields) {
  if (job) return;
  fail(null);
  const data = new FormData();
  for (const [k, v] of Object.entries(fields)) data.append(k, v);
  job = "enviando";
  $("busytext").textContent = "Enviando as fotos";
  $("bar").value = 0;
  $("busy").hidden = false; $("blank").hidden = true; $("cancel").disabled = true;
  refresh();
  try {
    job = (await api("/api/jobs", {method: "POST", body: data})).id;
    $("cancel").disabled = false;
    for (;;) {
      const s = await api(`/api/jobs/${job}`);
      $("busytext").textContent = s.text;
      $("bar").value = s.progress;
      if (s.state === "done") { job = null; await history(); show(s.result); break; }
      if (s.state === "error") throw new Error(s.text);
      if (s.state === "cancelled") break;
      await new Promise(r => setTimeout(r, 500));
    }
  } catch (e) { fail(e); }
  job = null;
  $("busy").hidden = true;
  $("blank").hidden = !!current;
  refresh();
}

$("form").onsubmit = e => { e.preventDefault(); start({person: files.person, garment: files.garment, quality: "preview"}); };
$("again").onclick = () => start({source: current.id, quality: "preview"});
$("final").onclick = () => start({source: current.id, quality: "final", seed: current.seed});
$("cancel").onclick = () => { $("cancel").disabled = true; $("busytext").textContent = "Cancelando"; api(`/api/jobs/${job}/cancel`, {method: "POST"}).catch(fail); };
$("remove").onclick = () => $("ask").showModal();
$("ask").onclose = async () => {
  if ($("ask").returnValue !== "yes") return;
  $("ask").returnValue = "";
  try { await api(`/api/results/${current.id}`, {method: "DELETE"}); const l = await history(); show(l[0] || null); } catch (e) { fail(e); }
};
history().then(l => { if (l[0]) show(l[0]); }).catch(fail);
