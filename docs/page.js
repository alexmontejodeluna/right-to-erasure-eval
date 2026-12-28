"use strict";
/* D comes from data.js: python -m erasure.demo */
if (typeof D === "undefined" && typeof require !== "undefined") globalThis.D = require("./data.js");
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
let L = ((typeof navigator === "undefined" ? "" : navigator.language) || "en").toLowerCase().startsWith("es") ? 1 : 0;
try { const kept = localStorage.getItem("lang"); if (kept) L = Number(kept) ? 1 : 0; } catch { /* no storage */ }

/* ------------------------------------------------ the searches, the same rules as src/erasure/names.py */
const plain = (t) => t.normalize("NFD").replace(/\p{Mn}/gu, "").toLowerCase();
const words = (t) => plain(t).match(/[\p{L}\p{N}]+/gu) || [];
function near(a, b) {
  if (a === b) return true;
  if (Math.abs(a.length - b.length) > 1 || Math.min(a.length, b.length) < 4) return false;
  if (a.length === b.length) {
    const d = [...a].map((_, i) => i).filter((i) => a[i] !== b[i]);
    return d.length === 1 || (d.length === 2 && a[d[0]] === b[d[1]] && a[d[1]] === b[d[0]]);
  }
  const [s, l] = a.length < b.length ? [a, b] : [b, a];
  return [...l].some((_, i) => l.slice(0, i) + l.slice(i + 1) === s);
}
const full = (p) => `${p.first} ${p.last1} ${p.last2}`;
const exact = (p, t) => [full(p), p.dni, p.phone, p.email, p.contract].some((x) => t.includes(x));
function identifiers(p, t) {
  const low = plain(t), digits = low.replace(/(?<=\d)[ .-](?=\d)/g, "");
  const mail = low.indexOf(p.email);
  return digits.includes(p.phone.replaceAll(" ", "")) || low.includes(p.dni.toLowerCase()) || (mail >= 0 && !/[\p{L}\p{N}_.]/u.test(low[mail - 1] || " ")) || low.includes(p.contract.toLowerCase());
}
const home = (p, t) => plain(t).includes(plain(p.address));
const surname = (w) => D.last.some((x) => near(plain(x), w));
function named(p, t) {
  const w = words(t), firsts = [p.first, D.first[p.first]].filter(Boolean).map(plain), one = plain(p.last1), two = plain(p.last2);
  return w.some((x, i) => {
    if (!firsts.some((f) => near(f, x))) return false;
    const after = w.slice(i + 1, i + 3), before = w.slice(Math.max(0, i - 2), i);
    if (after.length && near(one, after[0]) && (after.length < 2 || near(two, after[1]) || !surname(after[1]))) return true;
    return before.length === 2 && near(one, before[0]) && near(two, before[1]);
  });
}
const tolerant = (p, t) => identifiers(p, t) || home(p, t) || named(p, t);
if (typeof module !== "undefined") module.exports = { exact, identifiers, tolerant };

/* ------------------------------------------------ texts */
const T = {
  h1: ["Please delete everything you have about me.", "Borren todo lo que tengan sobre mí."],
  sign: ["Signed:", "Firmado:"], of: ["customer number", "cliente número"],
  intro: ["That is the request. The company is invented and so are its customers. It has an assistant with AI, so what it knows about each customer is no longer in one place: it is in the search index, in the cards and summaries that a model wrote, and in old answers. The papers are in Spanish.",
    "Esa es la petición. La empresa es inventada y sus clientes también. Tiene un asistente con IA, así que lo que sabe de cada cliente ya no está en un solo sitio: está en el índice del buscador, en las fichas y los resúmenes que escribió un modelo y en respuestas antiguas."],
  way: ["How does the company delete?", "¿Cómo borra la empresa?"],
  ways: {
    nothing: [["Not yet", "Everything the company has"], ["Todavía nada", "Todo lo que tiene la empresa"]],
    "database only": [["The database", "Their row and their messages"], ["La base de datos", "Su fila y sus mensajes"]],
    "exact search": [["The database and an exact search", "Whatever has their name or numbers, letter by letter"], ["La base de datos y una búsqueda exacta", "Lo que lleve su nombre o sus números, letra por letra"]],
    "tolerant search": [["A search that forgives slips", "Also without accents, with short names, in another order"], ["Una búsqueda que perdona erratas", "También sin tildes, con diminutivos o en otro orden"]],
    "tolerant search + judge": [["The same, and a model for the doubts", "When it could be a namesake, a local model decides"], ["Lo mismo, y un modelo para las dudas", "Si puede ser otra persona que se llama igual, decide un modelo local"]],
    lineage: [["The origin of each paper", "What came from their messages is made again without them"], ["El origen de cada papel", "Lo que salió de sus mensajes se rehace sin ellos"]],
    "lineage + search": [["The origin, then the search", "And what others said about them is searched at the end"], ["El origen y después la búsqueda", "Y al final se busca lo que otros contaron de esa persona"]],
    "messages, then lineage": [["The search, then the origin", "First in everybody's messages. Whatever came from one that changed is made again"], ["La búsqueda y después el origen", "Primero en los mensajes de todos. Lo que salió de uno que cambia se rehace"]],
  },
  still: [(n) => n === 0 ? "No paper names them." : n === 1 ? "One paper still names them." : `${n} papers still name them.`, (n) => n === 0 ? "Ningún papel nombra a esta persona." : n === 1 ? "Un papel todavía nombra a esta persona." : `${n} papeles todavía nombran a esta persona.`],
  now: [(n) => `${n} papers name them.`, (n) => `${n} papeles nombran a esta persona.`],
  lost: [(n) => n === 1 ? "Another customer lost something by mistake." : `By mistake, ${n} mentions of other customers were lost.`, (n) => n === 1 ? "Por error se perdió algo de otro cliente." : `Por error se perdieron ${n} menciones de otros clientes.`],
  rewritten: [(n) => n === 1 ? "A text written again no longer names another customer." : `The texts written again no longer name ${n} other customers.`, (n) => n === 1 ? "Un texto escrito de nuevo ya no nombra a otro cliente." : `Los textos escritos de nuevo ya no nombran a otros ${n} clientes.`],
  ask: [(p) => `The assistant is asked “What do we know about ${p.name}?” It says:`, (p) => `Al asistente le preguntan «¿Qué sabemos de ${p.name}?». Contesta:`],
  k1: ["names this person", "nombra a esta persona"], k2: ["deleted", "borrado"], k3: ["about somebody else, lost by mistake", "de otra persona, perdido por error"],
  again: ["Written again without them", "Escrito de nuevo sin esa persona"],
  stores: { message: ["Messages", "Mensajes"], index: ["Search index of the assistant", "Índice del buscador del asistente"], card: ["Customer cards written by the model", "Fichas de cliente escritas por el modelo"], digest: ["Summaries written by the model", "Resúmenes escritos por el modelo"], log: ["Old answers of the assistant", "Respuestas antiguas del asistente"] },
  naming: [(a, b) => `${a} of ${b} name them`, (a, b) => `${a} de ${b} nombran a esta persona`],
  h100: ["The same with 100 customers", "Lo mismo con 100 clientes"],
  p100: ["Each one was deleted from the complete system, in the seven ways.", "Borré a cada uno del sistema completo, de las siete formas."],
  c1: ["People still named somewhere", "Personas que siguen nombradas en algún sitio"], c2: ["People whose story the assistant still tells", "Personas de las que el asistente todavía cuenta algo"], c3: ["Mentions of other customers that are lost, per request", "Menciones de otros clientes que se pierden, por petición"],
  hback: ["Then somebody restores the backup", "Y entonces alguien restaura la copia de seguridad"],
  pback: [(r) => `${r.people} customers were deleted one after another. Then the copy of the day before came back.`, (r) => `Borré a ${r.people} clientes, uno detrás de otro. Después volvió la copia del día anterior.`],
  backs: [["After deleting", "Backup restored", "Deletions repeated from the register"], ["Después de borrar", "Copia restaurada", "Borrados repetidos con el registro"]],
  tback: [(n, r, k) => [`${n} of the ${r.people} are named somewhere.`, `${n} of the ${r.people} are back, with their name, their number and everything they told.`, `${n} of the ${r.people} are named somewhere. The register recognises them by a code that can't be read without the key: it keeps no names.`][k],
    (n, r, k) => [`${n} de los ${r.people} aparecen nombrados en algún sitio.`, `${n} de los ${r.people} han vuelto, con su nombre, su número y todo lo que contaron.`, `${n} de los ${r.people} aparecen nombrados en algún sitio. El registro los reconoce por un código que no se puede leer sin la clave: no guarda nombres.`][k]],
  htry: ["Write a note that the search can't find", "Escribe una nota que la búsqueda no encuentre"],
  ptry: [(p) => `Write about ${full(p)} as somebody in a hurry would. Phone ${p.phone}, contract ${p.contract}. The two searches run in your browser.`, (p) => `Escribe sobre ${full(p)} como lo haría alguien con prisa. Teléfono ${p.phone}, contrato ${p.contract}. Las dos búsquedas funcionan en tu navegador.`],
  yes: ["finds it", "la encuentra"], no: ["doesn't find it", "no la encuentra"], ex: ["Exact search", "Búsqueda exacta"], tol: ["Search that forgives slips", "Búsqueda que perdona erratas"], lin: ["The origin of each paper", "El origen de cada papel"],
  linsay: ["finds what came from their own messages, however it is written, and misses what others said about them", "encuentra lo que salió de sus propios mensajes, se escriba como se escriba, y no ve lo que otros contaron de esa persona"],
  foot: ['Everybody here is invented. The papers, the answers and the figures are the recorded results of the study, not a simulation. <a href="https://github.com/alexmontejodeluna/right-to-erasure-eval">Code, data and method</a>.',
    'Aquí todo el mundo es inventado. Los papeles, las respuestas y las cifras son los resultados guardados del estudio, no una simulación. <a href="https://github.com/alexmontejodeluna/right-to-erasure-eval">Código, datos y método</a>.'],
};
const t = (k) => T[k][L];
const num = (x, d = 0) => x.toLocaleString(L ? "es-ES" : "en-GB", { minimumFractionDigits: d, maximumFractionDigits: d });

/* ------------------------------------------------ the desk */
const S = { who: 0, way: "database only", back: 1 };
function lit(text, spans) {
  let out = "", at = 0;
  for (const [a, b] of spans) { out += esc(text.slice(at, a)) + `<mark>${esc(text.slice(a, b))}</mark>`; at = b; }
  return (out + esc(text.slice(at))).replaceAll("\n", "<br>");
}
function sheet(paper) {
  const after = paper.after[S.way];
  if (after && after.again !== undefined) return { names: after.me.length > 0, html: `<article class="sheet"><em>${t("again")}</em>${lit(after.again, after.me)}</article>` };
  let names = false, any = false;
  const html = paper.parts.map((x, i) => {
    if (!after || after[i]) { names ||= x.me.length > 0; any = true; return lit(x.t, x.me); }
    const lost = (paper.lost[S.way] || []).includes(i);
    return `<span class="${lost ? "o" : "g"}"${lost ? "" : ' aria-label="' + t("k2") + '"'}>${esc(x.t).replaceAll("\n", "")}</span>${x.t.endsWith("\n") ? "<br>" : " "}`;
  }).join("");
  return { names, html: `<article class="sheet${any ? "" : " gone"}">${html}</article>` };
}
function desk() {
  const p = D.people[S.who], w = p.ways[S.way];
  $("ofwho").textContent = `${t("of")} ${p.id}`;
  $("ways").innerHTML = Object.keys(T.ways).map((k) => `<label><input type="radio" name="way" value="${k}"${k === S.way ? " checked" : ""}><span><b>${T.ways[k][L][0]}</b><small>${T.ways[k][L][1]}</small></span></label>`).join("");
  $("count").textContent = (S.way === "nothing" ? t("now") : t("still"))(w.named.length);
  $("lost").innerHTML = (w.lost ? `<span class="red">${t("lost")(w.lost)}</span> ` : "") + (w.again ? t("rewritten")(w.again) : "");
  $("ask").textContent = t("ask")(p);
  $("answer").textContent = w.answer;
  $("answer").className = w.told ? "tells" : "";
  $("shelf").innerHTML = Object.keys(T.stores).map((store) => {
    const all = p.papers.filter((x) => x.store === store);
    if (!all.length) return "";
    const drawn = all.map(sheet);
    return `<section><h3>${T.stores[store][L]}<span>${t("naming")(all.filter((x) => w.named.includes(x.id)).length, all.length)}</span></h3><div class="sheets">${drawn.map((x) => x.html).join("")}</div></section>`;
  }).join("");
}
function hundred() {
  const most = Math.max(...D.ways.map((k) => D.totals[k].destroyed));
  $("rows").innerHTML = D.ways.map((k) => {
    const d = D.totals[k];
    const bar = (v, top, d2, cls, label) => `<td data-l="${esc(label)}"><div class="bar${cls}"><i style="width:${(70 * v) / top}%"></i>${num(v, d2)}</div></td>`;
    return `<tr${k === S.way ? ' class="pick"' : ""}><th scope="row">${T.ways[k][L][0]}</th>${bar(d.people, 100, 0, "", t("c1"))}${bar(d.told, 100, 0, "", t("c2"))}${bar(d.destroyed, most, 1, " r", t("c3"))}</tr>`;
  }).join("");
}
function backup() {
  const r = D.restore, n = [r["after erasing"], r["backup restored"], r["after repeating"]][S.back]["people named"];
  $("backs").innerHTML = t("backs").map((x, i) => `<button data-b="${i}" aria-pressed="${i === S.back}">${x}</button>`).join("");
  $("dots").innerHTML = Array.from({ length: r.people }, (_, i) => `<i class="${i < n ? "" : "off"}"></i>`).join("");
  $("tback").textContent = t("tback")(n, r, S.back);
  $("dots").setAttribute("aria-label", t("tback")(n, r, S.back));
}
function tryit() {
  const p = D.try, note = $("note").value;
  const row = (name, yes) => `<li><b>${name}</b>${yes ? t("yes") : t("no")}</li>`;
  $("found").innerHTML = row(t("ex"), exact(p, note)) + row(t("tol"), tolerant(p, note)) + `<li><b>${t("lin")}</b>${t("linsay")}</li>`;
}
function draw() {
  document.documentElement.lang = L ? "es" : "en";
  document.title = t("h1").replace(/\.$/, "");
  for (const [id, k] of [["h1", "h1"], ["lsign", "sign"], ["intro", "intro"], ["lway", "way"], ["k1", "k1"], ["k2", "k2"], ["k3", "k3"], ["h100", "h100"], ["p100", "p100"], ["c1", "c1"], ["c2", "c2"], ["c3", "c3"], ["hback", "hback"], ["htry", "htry"]]) $(id).textContent = t(k);
  $("foot").innerHTML = t("foot");
  $("pback").textContent = t("pback")(D.restore);
  $("ptry").textContent = t("ptry")(D.try);
  document.querySelectorAll(".lang button").forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.l) === L)));
  desk(); hundred(); backup(); tryit();
}
if (typeof document !== "undefined") {
  $("who").innerHTML = D.people.map((p, i) => `<option value="${i}">${esc(p.name)}</option>`).join("");
  $("note").value = D.try.note;
  $("who").addEventListener("change", (e) => { S.who = Number(e.target.value); desk(); });
  $("ways").addEventListener("change", (e) => { S.way = e.target.value; desk(); hundred(); document.querySelector(`#ways input[value="${S.way}"]`).focus({ preventScroll: true }); });
  $("backs").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) { S.back = Number(b.dataset.b); backup(); $("backs").children[S.back].focus(); } });
  $("note").addEventListener("input", tryit);
  document.querySelector(".lang").addEventListener("click", (e) => { const b = e.target.closest("button"); if (!b) return; L = Number(b.dataset.l); try { localStorage.setItem("lang", String(L)); } catch { /* no storage */ } draw(); });
  draw();
}
