/* ===========================================================
   SeaSpeaker - lógica de la interfaz (streaming + licencias)
   =========================================================== */
"use strict";
const $ = s => document.querySelector(s);

const srcSel = $("#src"), tgtSel = $("#tgt"), textEl = $("#text");
const outEl = $("#out"), statusEl = $("#status"), player = $("#player");
const speakBtn = $("#speak"), stopBtn = $("#stop"), dlBtn = $("#download");
const voiceBadge = $("#voiceBadge"), counter = $("#counter");

let LANGS = [];          // catálogo de idiomas disponibles
let stopFlag = false;    // bandera de parada del streaming
let currentResolve = null;
let objectUrls = [];

/* ---------------- utilidades UI ---------------- */
function setStatus(msg, cls = "") {
  statusEl.className = "status " + cls;
  statusEl.innerHTML = (cls === "load" ? '<span class="spinner"></span>' : "") + (msg || "");
}
function setOut(txt) {
  if (txt) { outEl.textContent = txt; outEl.classList.remove("empty"); }
  else { outEl.textContent = "La traducción aparecerá aquí."; outEl.classList.add("empty"); }
}
function langName(code) {
  const l = LANGS.find(x => x.code === code);
  return l ? `${l.flag ? l.flag + " " : ""}${l.name}` : code;
}
function updateVoiceBadge() {
  const l = LANGS.find(x => x.code === tgtSel.value);
  if (!l) { voiceBadge.className = "badge"; voiceBadge.textContent = ""; return; }
  if (l.engine === "piper") { voiceBadge.className = "badge piper"; voiceBadge.textContent = "voz natural"; }
  else { voiceBadge.className = "badge espeak"; voiceBadge.textContent = "voz básica"; }
}

/* ---------------- carga inicial ---------------- */
async function init() {
  // tema persistido
  const saved = localStorage.getItem("ss-theme");
  if (saved) document.documentElement.setAttribute("data-theme", saved);

  try {
    const cfg = await (await fetch("/api/config")).json();
    $("#ver").textContent = "v" + cfg.version;
    if (!cfg.licensing_enabled) $("#licenseSection").classList.add("hidden");
    refreshLicenseStatus(cfg.license);
  } catch (e) { /* noop */ }

  await loadLanguages();
}

async function loadLanguages() {
  try {
    const data = await (await fetch("/api/languages")).json();
    LANGS = data.languages || [];
    if (!LANGS.length) { setStatus("No hay idiomas disponibles (revisa licencia/config)", "err"); return; }
    for (const sel of [srcSel, tgtSel]) {
      const prev = sel.value;
      sel.innerHTML = "";
      for (const l of LANGS) {
        const o = document.createElement("option");
        o.value = l.code;
        o.textContent = `${l.flag ? l.flag + "  " : ""}${l.name}`;
        sel.appendChild(o);
      }
      if (prev && LANGS.some(l => l.code === prev)) sel.value = prev;
    }
    if (!LANGS.some(l => l.code === srcSel.value)) srcSel.value = LANGS[0].code;
    if (!LANGS.some(l => l.code === tgtSel.value)) tgtSel.value = (LANGS[1] || LANGS[0]).code;
    updateVoiceBadge();
  } catch (e) { setStatus("No se pudo contactar con el servidor", "err"); }
}

/* ---------------- traducción (vista previa) ---------------- */
let tTimer;
async function previewTranslate() {
  const text = textEl.value.trim();
  counter.textContent = textEl.value.length;
  if (!text) { setOut(""); return; }
  if (srcSel.value === tgtSel.value) { setOut(text); return; }
  try {
    const r = await fetch("/api/translate", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, source: srcSel.value, target: tgtSel.value })
    });
    if (!r.ok) return;
    const j = await r.json();
    setOut(j.text);
  } catch (e) { /* noop */ }
}

/* ---------------- streaming de voz ---------------- */
function renderSentences(sentences) {
  outEl.classList.remove("empty");
  outEl.innerHTML = "";
  sentences.forEach((s, i) => {
    const span = document.createElement("span");
    span.className = "sent"; span.id = "sent-" + i;
    span.textContent = s + " ";
    outEl.appendChild(span);
  });
}
function highlight(i) {
  document.querySelectorAll(".sent.active").forEach(e => e.classList.remove("active"));
  const el = $("#sent-" + i);
  if (el) { el.classList.add("active"); el.scrollIntoView({ block: "nearest", behavior: "smooth" }); }
}
function markDone(i) {
  const el = $("#sent-" + i);
  if (el) { el.classList.remove("active"); el.classList.add("done"); }
}

async function fetchSentenceBlob(text, target) {
  const r = await fetch("/api/tts", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, target, play: false })
  });
  if (!r.ok) throw new Error((await r.text()) || "TTS error");
  return URL.createObjectURL(await r.blob());
}
function playUrl(url) {
  return new Promise(resolve => {
    currentResolve = resolve;
    player.src = url;
    player.onended = () => resolve();
    player.onerror = () => resolve();
    const p = player.play();
    if (p && p.catch) p.catch(() => resolve());
  });
}
function cleanupUrls() { objectUrls.forEach(u => URL.revokeObjectURL(u)); objectUrls = []; }

function startUI() { speakBtn.classList.add("hidden"); stopBtn.classList.remove("hidden"); dlBtn.disabled = true; }
function endUI() { speakBtn.classList.remove("hidden"); stopBtn.classList.add("hidden"); dlBtn.disabled = false; }

async function speak() {
  const text = textEl.value.trim();
  if (!text) { setStatus("Escribe algo primero", "err"); return; }
  startUI(); stopFlag = false;
  try {
    setStatus("Traduciendo…", "load");
    const r = await fetch("/api/prepare", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, source: srcSel.value, target: tgtSel.value })
    });
    if (!r.ok) { setStatus("Error: " + (await r.text()), "err"); return; }
    const prep = await r.json();
    const sentences = prep.sentences || [];
    if (!sentences.length) { setStatus("Nada que decir", "err"); return; }
    renderSentences(sentences);

    // pipeline con prefetch de la siguiente frase mientras suena la actual
    let nextPromise = fetchSentenceBlob(sentences[0], tgtSel.value);
    for (let i = 0; i < sentences.length; i++) {
      if (stopFlag) break;
      let url;
      try { url = await nextPromise; }
      catch (e) { setStatus("Error al generar voz: " + e.message, "err"); break; }
      objectUrls.push(url);
      if (i + 1 < sentences.length && !stopFlag) {
        nextPromise = fetchSentenceBlob(sentences[i + 1], tgtSel.value).catch(e => { throw e; });
      }
      if (stopFlag) break;
      highlight(i);
      setStatus(`Reproduciendo… (${i + 1}/${sentences.length})`, "load");
      await playUrl(url);
      markDone(i);
    }
    setStatus(stopFlag ? "Detenido" : "Listo ✓", stopFlag ? "" : "ok");
  } catch (e) {
    setStatus("Fallo en la reproducción", "err");
  } finally {
    endUI(); cleanupUrls();
  }
}

function stop() {
  stopFlag = true;
  try { player.pause(); } catch (e) {}
  if (currentResolve) { currentResolve(); currentResolve = null; }
}

/* ---------------- descarga WAV (fichero único) ---------------- */
async function download() {
  const text = textEl.value.trim();
  if (!text) { setStatus("Escribe algo primero", "err"); return; }
  dlBtn.disabled = true;
  setStatus("Generando audio…", "load");
  try {
    const r = await fetch("/api/speak", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, source: srcSel.value, target: tgtSel.value, play: false })
    });
    if (!r.ok) { setStatus("Error: " + (await r.text()), "err"); return; }
    const blob = await r.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = `sea-speaker-${tgtSel.value}.wav`; a.click();
    URL.revokeObjectURL(url);
    setStatus("Descargado ✓", "ok");
  } catch (e) { setStatus("No se pudo generar el audio", "err"); }
  finally { dlBtn.disabled = false; }
}

/* ---------------- licencia ---------------- */
function refreshLicenseStatus(info) {
  const el = $("#licenseStatus");
  if (!info) return;
  if (info.valid) {
    el.className = "lic-status ok";
    el.textContent = `✓ Activa${info.customer ? " · " + info.customer : ""}${info.expires ? " · caduca " + info.expires : ""}`;
  } else {
    el.className = "lic-status err";
    el.textContent = "✗ " + (info.reason || "Sin licencia");
  }
}
async function activateLicense() {
  const key = $("#licenseKey").value.trim();
  if (!key) return;
  $("#activate").disabled = true;
  try {
    const r = await fetch("/api/license", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ key })
    });
    const j = await r.json();
    if (!r.ok) { $("#licenseHint").textContent = j.detail || "Licencia no válida"; refreshLicenseStatus({ valid: false, reason: j.detail }); return; }
    refreshLicenseStatus({ valid: true, customer: j.customer, expires: j.expires });
    $("#licenseHint").textContent = "Idiomas activados: " + (j.languages || []).join(", ");
    await loadLanguages();  // recarga el catálogo con los nuevos packs
  } catch (e) { $("#licenseHint").textContent = "Error de conexión"; }
  finally { $("#activate").disabled = false; }
}

/* ---------------- eventos ---------------- */
speakBtn.addEventListener("click", speak);
stopBtn.addEventListener("click", stop);
dlBtn.addEventListener("click", download);
$("#clear").addEventListener("click", () => { textEl.value = ""; counter.textContent = "0"; setOut(""); setStatus(""); textEl.focus(); });
$("#copyBtn").addEventListener("click", () => {
  const t = outEl.classList.contains("empty") ? "" : outEl.textContent.trim();
  if (t) navigator.clipboard?.writeText(t).then(() => setStatus("Copiado ✓", "ok"));
});
$("#swap").addEventListener("click", () => {
  const a = srcSel.value; srcSel.value = tgtSel.value; tgtSel.value = a;
  updateVoiceBadge();
  const out = outEl.classList.contains("empty") ? "" : outEl.textContent.trim();
  if (out) { textEl.value = out; counter.textContent = out.length; setOut(""); }
  previewTranslate();
});
textEl.addEventListener("input", () => { clearTimeout(tTimer); counter.textContent = textEl.value.length; tTimer = setTimeout(previewTranslate, 500); });
srcSel.addEventListener("change", previewTranslate);
tgtSel.addEventListener("change", () => { updateVoiceBadge(); previewTranslate(); });

$("#themeBtn").addEventListener("click", () => {
  const cur = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", cur);
  localStorage.setItem("ss-theme", cur);
});
$("#settingsBtn").addEventListener("click", () => $("#modal").classList.remove("hidden"));
$("#closeModal").addEventListener("click", () => $("#modal").classList.add("hidden"));
$("#modal").addEventListener("click", e => { if (e.target.id === "modal") $("#modal").classList.add("hidden"); });
$("#activate").addEventListener("click", activateLicense);

init();
