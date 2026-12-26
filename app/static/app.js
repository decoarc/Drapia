const $ = id => document.getElementById(id);
const files = {person: null, garment: null}; // arquivo novo ou item salvo (que tem id)
const KIND = {person: "people", garment: "garments"};
const shelf = {people: [], garments: []};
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

const isImage = f => ["image/jpeg", "image/png", "image/webp"].includes(f.type);
const badImage = () => new Error("Use uma imagem JPG, PNG ou WebP.");
const itemUrl = (kind, item) => `/api/items/${KIND[kind]}/${item.id}`;
const photoUrl = (kind, item) => `${itemUrl(kind, item)}/image?v=${item.updated}`;

function setFile(kind, file) {
  if (file && !file.id && !isImage(file)) return fail(badImage());
  fail(null);
  files[kind] = file;
  const drop = document.querySelector(`[data-kind=${kind}]`), img = drop.querySelector("img");
  if (img.src.startsWith("blob:")) URL.revokeObjectURL(img.src);
  if (file) img.src = file.id ? photoUrl(kind, file) : URL.createObjectURL(file);
  else img.removeAttribute("src");
  img.alt = kind === "person" ? "Pessoa escolhida" : "Peça escolhida";
  img.hidden = !file;
  drop.querySelector(".empty").hidden = !!file;
  drop.querySelector(".swap").hidden = !file;
  drop.querySelector(".keep").hidden = !file || !!file.id;
  drop.classList.toggle("full", !!file);
  if (kind === "garment") for (const o of $("photos").querySelectorAll("button")) o.setAttribute("aria-pressed", o.file === file);
  mark(kind);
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
  drop.querySelector(".keep").onclick = () => editItem(kind, null, files[kind]);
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
  if ($("item").open) { if (f) setItemFile(f); return; }
  if (f) return setFile(lastDrop || (files.person ? "garment" : "person"), f);
  if (e.target.id === "search") return;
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
  b.file = file;
  b.onclick = () => setFile("garment", file);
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

$("form").onsubmit = e => { 
  e.preventDefault();
  const fields = {quality: "preview"};
  for (const k in files) files[k].id ? fields[k + "_id"] = files[k].id : fields[k] = files[k];
  start(fields);
};
$("again").onclick = () => start({source: current.id, quality: "preview"});
$("final").onclick = () => start({source: current.id, quality: "final", seed: current.seed});
$("cancel").onclick = () => { $("cancel").disabled = true; $("busytext").textContent = "Cancelando"; api(`/api/jobs/${job}/cancel`, {method: "POST"}).catch(fail); };
$("remove").onclick = () => $("ask").showModal();
$("ask").onclose = async () => {
  if ($("ask").returnValue !== "yes") return;
  $("ask").returnValue = "";
  try { await api(`/api/results/${current.id}`, {method: "DELETE"}); const l = await history(); show(l[0] || null); } catch (e) { fail(e); }
};

// guarda-roupa e minhas fotos
const plain = s => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

function mark(kind) {
  for (const b of $(KIND[kind]).querySelectorAll(".pick")) b.setAttribute("aria-pressed", b.dataset.id === files[kind]?.id);
}

function draw(kind) {
  const all = shelf[KIND[kind]], box = $(KIND[kind]), garment = kind === "garment";
  $("search").hidden = garment ? !all.length : $("search").hidden;
  const words = garment ? plain($("search").value).split(/\s+/) : [];
  const found = all.filter(i => words.every(w => plain(`${i.name} ${i.type} ${i.notes}`).includes(w)));
  box.querySelector(".none").textContent = found.length ? "" : all.length ? "Nenhuma peça encontrada."
    : garment ? "Guarde uma peça para provar de novo sem procurar a foto." : "Guarde uma foto sua para usar em todas as provas.";
  box.querySelector(".cards").replaceChildren(...found.map(item => {
    const li = document.createElement("li"), b = document.createElement("button"), i = new Image(),
      s = document.createElement("span"), e = document.createElement("button");
    b.type = e.type = "button";
    b.className = "pick"; b.dataset.id = item.id; b.title = item.name;
    b.setAttribute("aria-label", `Usar ${item.name}`);
    i.src = photoUrl(kind, item); i.alt = ""; i.loading = "lazy";
    s.textContent = item.name;
    b.onclick = () => { setFile(kind, item); $("form").scrollIntoView({block: "nearest"}); };
    e.className = "edit"; e.textContent = "Editar"; e.setAttribute("aria-label", `Editar ${item.name}`);
    e.onclick = () => editItem(kind, item);
    b.append(i, s); li.append(b, e);
    return li;
  }));
  mark(kind);
}

async function loadShelf(kind) {
  shelf[KIND[kind]] = await api(`/api/items/${KIND[kind]}`);
  draw(kind);
}

let editing = null; // {kind, item, file} enquanto a janela está aberta

function itemFail(e) { $("itemerror").textContent = e ? e.message : ""; $("itemerror").hidden = !e; }

function setItemFile(file) {
  if (!isImage(file)) return itemFail(badImage());
  itemFail(null);
  editing.file = file;
  showItemPhoto(URL.createObjectURL(file));
}

function showItemPhoto(src) {
  const img = $("itemimg");
  if (img.src.startsWith("blob:")) URL.revokeObjectURL(img.src);
  if (src) img.src = src; else img.removeAttribute("src");
  img.hidden = !src;
  $("itempick").textContent = src ? "Trocar foto" : "Escolha ou cole uma foto";
}

function editItem(kind, item, file) {
  const garment = kind === "garment";
  editing = {kind, item, file: null};
  itemFail(null);
  $("itemtitle").textContent = item ? (garment ? "Editar peça" : "Editar foto") : garment ? "Guardar peça" : "Guardar foto";
  $("itemname").value = item?.name || "";
  $("itemtype").value = item?.type || "Camiseta";
  $("itemnotes").value = item?.notes || "";
  for (const l of $("item").querySelectorAll(".only-garment")) l.hidden = !garment;
  $("itemdelete").hidden = !item;
  $("itemsave").disabled = false;
  showItemPhoto(item && photoUrl(kind, item));
  if (file) setItemFile(file);
  $("item").showModal();
}

$("itemfile").onchange = () => { if ($("itemfile").files[0]) setItemFile($("itemfile").files[0]); $("itemfile").value = ""; };
$("itemcancel").onclick = () => $("item").close();
$("itemform").onsubmit = async e => {
  e.preventDefault();
  const was = editing, {kind, item, file} = was;
  if (!item && !file) return itemFail(new Error("Escolha uma foto."));
  const data = new FormData();
  if (file) data.append("image", file);
  data.append("name", $("itemname").value);
  if (kind === "garment") { data.append("type", $("itemtype").value); data.append("notes", $("itemnotes").value); }
  $("itemsave").disabled = true;
  try {
    const saved = await api(item ? itemUrl(kind, item) : `/api/items/${KIND[kind]}`, {method: item ? "PATCH" : "POST", body: data});
    // o quadro passa a usar o item salvo; ao adicionar pela lista, só se ele estiver vazio
    const held = files[kind];
    if (!held || held === file || held.id === saved.id) setFile(kind, saved);
    if (kind === "garment" && !item) $("search").value = ""; // a peça nova não pode nascer escondida pela busca
    if (editing === was) $("item").close();
    await loadShelf(kind);
  } catch (e) { $("item").open ? itemFail(e) : fail(e); }
  $("itemsave").disabled = false;
};
$("itemdelete").onclick = async () => {
  const {kind, item} = editing;
  try {
    const {count} = await api(itemUrl(kind, item) + "/usage");
    const what = kind === "garment" ? "a peça" : "a foto", images = count === 1 ? "1 imagem" : `${count} imagens`;
    $("askitemtext").textContent = `Excluir “${item.name}”?` + (count
      ? ` Ela também está guardada em ${images} das provas anteriores. Se excluir só ${what}, essas provas continuam neste computador.` : "");
    $("askonly").textContent = count ? `Só ${what}` : "Excluir";
    $("askall").hidden = !count;
    $("askall").textContent = count === 1 ? "Excluir também a prova" : `Excluir também as ${count} provas`;
    $("askitem").returnValue = "";
    $("askitem").showModal();
  } catch (e) { itemFail(e); }
};
$("askitem").onclose = async () => {
  const choice = $("askitem").returnValue, {kind, item} = editing;
  if (choice !== "item" && choice !== "all") return;
  try {
    await api(`${itemUrl(kind, item)}?trials=${choice === "all"}`, {method: "DELETE"});
    $("item").close();
    if (files[kind]?.id === item.id) setFile(kind, null);
    await loadShelf(kind);
    if (choice === "all") { const l = await history(); if (!l.some(m => m.id === current?.id)) show(l[0] || null); }
  } catch (e) { $("item").open ? itemFail(e) : fail(e); }
};
$("search").oninput = () => draw("garment");
$("garments").querySelector(".add").onclick = () => editItem("garment");
$("people").querySelector(".add").onclick = () => editItem("person");
loadShelf("garment").catch(fail);
// a foto salva mais recente já entra no quadro
loadShelf("person").then(() => { if (!files.person && shelf.people[0]) setFile("person", shelf.people[0]); }).catch(fail);
history().then(l => { if (l[0]) show(l[0]); }).catch(fail);
