"use strict";
// Segurança: nada vindo das fontes externas é inserido como HTML.
// Todo texto entra via textContent; links só abrem se forem https.
// Os ícones são SVG constantes definidos aqui (não vêm de fora).

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];
const WEEKDAYS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"];
const CONTRACT_LABELS = { estagio: "Estágio", efetivo: "Efetivo", contrato: "Contrato / Freelancer", nao_informado: "Tipo não informado" };
const MODALITY_LABELS = { remoto: "Remoto", hibrido: "Híbrido", presencial: "Presencial", nao_informado: "Modalidade não informada" };
const PROFILE_DESC = {
  tech: "Desenvolvimento, dados e IA, cloud, QA, suporte, segurança, produto e UX.",
};
const PROFILE_ICON = { tech: "laptop" };

// ---------- ícones (SVG, traço) ----------
const ICONS = {
  search: "M11 19a8 8 0 1 1 0-16 8 8 0 0 1 0 16zM21 21l-4.35-4.35",
  building: "M3 21h18M5 21V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16M9 7h1M14 7h1M9 11h1M14 11h1M9 15h1M14 15h1M10 21v-3h4v3",
  chart: "M3 3v18h18M7 15v2M11 11v6M15 7v10M19 12v5",
  check: "M20 6 9 17l-5-5",
  bell: "M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.73 21a2 2 0 0 1-3.46 0",
  info: "M12 22a10 10 0 1 1 0-20 10 10 0 0 1 0 20zM12 16v-4M12 8h.01",
  refresh: "M21 12a9 9 0 1 1-2.64-6.36M21 3v6h-6",
  swap: "M7 4 3 8l4 4M3 8h14M17 20l4-4-4-4M21 16H7",
  external: "M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6M15 3h6v6M10 14 21 3",
  x: "M18 6 6 18M6 6l12 12",
  laptop: "M4 5h16v11H4zM2 20h20",
  globe: "M12 22a10 10 0 1 1 0-20 10 10 0 0 1 0 20zM2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20",
  pin: "M12 22s-7-6.2-7-12a7 7 0 0 1 14 0c0 5.8-7 12-7 12zM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z",
  lock: "M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4",
  shield: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z",
  logout: "M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9",
  arrow: "M5 12h14M13 5l7 7-7 7",
  news: "M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-2 2zm0 0a2 2 0 0 1-2-2v-9h4M10 6h8M10 10h8M10 14h5",
  book: "M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5v14zM20 17v4H6.5A2.5 2.5 0 0 1 4 18.5",
  eyeoff: "M3 3l18 18M10.6 10.6a2 2 0 0 0 2.8 2.8M9.9 5.1A10 10 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-3.2 4.2M6.6 6.6C3.9 8.4 2 12 2 12s3.5 7 10 7a9.7 9.7 0 0 0 5.4-1.6",
  briefcase: "M3 8h18v12H3zM8 8V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v3M3 13h18",
  more: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
  sliders: "M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0M14 4v4M8 10v4M16 16v4",
  back: "M15 18l-6-6 6-6",
  chevron: "M9 18l6-6-6-6",
  user: "M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z",
  clock: "M12 22a10 10 0 1 1 0-20 10 10 0 0 1 0 20zM12 6v6l4 2",
  file: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h8M8 9h2",
  target: "M12 22a10 10 0 1 1 0-20 10 10 0 0 1 0 20zM12 18a6 6 0 1 1 0-12 6 6 0 0 1 0 12zM12 14a2 2 0 1 1 0-4 2 2 0 0 1 0 4z",
  plus: "M12 5v14M5 12h14",
  trash: "M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6",
  download: "M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3",
  edit: "M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z",
};
function icon(name) {
  const span = document.createElement("span");
  span.setAttribute("data-icon", name);
  fillIcon(span);
  return span;
}
function fillIcon(span) {
  const d = ICONS[span.getAttribute("data-icon")];
  if (!d || span.firstChild) return;
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", d);
  svg.append(path);
  span.append(svg);
}
const hydrateIcons = (root = document) => root.querySelectorAll("[data-icon]").forEach(fillIcon);

// ---------- estado ----------
let META = null;
const newFilters = () => ({ subareas: new Set(), contract: "", modality: "", company: "", place: "", visa: "", text: "", onlyNew: false, sort: "recent" });
const state = {
  profile: null, country: "BR", tab: "companies", jobs: [], alert: null,
  filters: { companies: newFilters(), sites: newFilters() },
  sc: { subarea: null, modalities: new Set(), contract: "", place: "DE" },
  metricsCountry: "ALL", metricsArea: null, metricsRole: null,
};

// ---------- utilidades ----------
const profileCountries = () => profileMeta().countries;
function placeLabel(code) {
  if (code === "EU") return "🇪🇺 Europa (remoto)";
  if (code === "WW") return "🌍 Remoto (vários países)";
  const e = META.europe.find((x) => x.code === code);
  return e ? `${e.flag} ${e.name}` : code;
}
const PLACE_ORDER = () => [...META.europe.map((e) => e.code), "EU", "WW"];
const VISA_LABEL = { sim: "Menciona patrocínio de visto", reloc: "Fala só de ajuda com mudança (relocation), não de visto", nao: "Diz que não patrocina visto" };
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else if (k === "i") node.style.setProperty("--i", Math.min(v, 18));
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) if (c !== null && c !== undefined && c !== false) node.append(c);
  return node;
}
function isHttps(url) { try { return new URL(url).protocol === "https:"; } catch (_) { return false; } }
function safeLink(url, label, cls = "btn primary small", withIcon = true) {
  if (!isHttps(url)) return el("span", { class: "tag warn", text: "link inválido" });
  return el("a", { href: url, target: "_blank", rel: "noopener noreferrer", class: cls, onclick: (e) => e.stopPropagation() },
    label, withIcon ? icon("external") : null);
}
async function api(path, opts = {}) {
  const res = await fetch(path, {
    method: opts.method || "GET", credentials: "same-origin",
    headers: opts.body ? { "Content-Type": "application/json" } : {},
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  if (res.status === 401 && path !== "/api/login") { showScreen("login"); throw new Error("login"); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Dados inválidos.");
  return data;
}
function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  t.style.animation = "none"; void t.offsetWidth; t.style.animation = "";
  clearTimeout(toast._t);
  toast._t = setTimeout(() => t.classList.add("hidden"), 4500);
}
function fmtDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d)) return "";
  const days = Math.floor((Date.now() - d) / 86400000);
  if (days <= 0) return "hoje";
  if (days === 1) return "ontem";
  if (days < 30) return `há ${days} dias`;
  return d.toLocaleDateString("pt-BR");
}
// Cor do ícone da vaga segue uma regra fixa pela situação (não pela empresa):
// nova = vermelho · já vista = cinza · já aplicada = preto.
function jobLogoClass(j) { return j.applied_at ? "done" : (j.is_new ? "new" : ""); }
const profileMeta = (id = state.profile) => META.profiles.find((p) => p.id === id);
const subareaName = (id) => profileMeta().subareas.find((s) => s.id === id)?.name || id;
const sourceName = (j) => j.origin === "empresa" ? (META.ats[j.source] || j.source) : (META.sources.find((s) => s.id === j.source)?.name || j.source);
const countryName = (c) => META.countries.find((x) => x.code === c)?.name || c;
const initial = (text) => (text || "?").trim().charAt(0).toUpperCase() || "?";
const store = {
  get: (k) => { try { return localStorage.getItem(k); } catch (_) { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch (_) { /* modo privado */ } },
  del: (k) => { try { localStorage.removeItem(k); } catch (_) { /* */ } },
};
function animateNumber(node, to) {
  const from = +node.textContent || 0;
  if (from === to) { node.textContent = to; return; }
  const start = performance.now();
  const step = (t) => {
    const p = Math.min(1, (t - start) / 520);
    node.textContent = Math.round(from + (to - from) * (1 - Math.pow(1 - p, 3)));
    if (p < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
// transição de página: View Transitions API quando existe; senão, animação CSS
function transition(update) {
  if (document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    document.startViewTransition(update);
  } else {
    update();
  }
}

// ---------- telas ----------
function showScreen(name) {
  for (const s of ["login", "home", "app"]) $(`#${s}`).classList.toggle("hidden", s !== name);
  window.scrollTo({ top: 0 });
}

$("#login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("#login-error").textContent = "";
  try {
    await api("/api/login", { method: "POST", body: { password: $("#login-password").value } });
    $("#login-password").value = "";
    start();
  } catch (err) { $("#login-error").textContent = err.message; }
});
$("#logout").addEventListener("click", async () => {
  await api("/api/logout", { method: "POST" }).catch(() => {});
  showScreen("login");
});

// ---------- escolha do perfil ----------
function renderHome() {
  history.replaceState(null, "", location.pathname);
  const sum = (obj, id) => Object.entries(obj || {}).filter(([k]) => k.startsWith(id + "|")).reduce((a, [, v]) => a + v, 0);
  $("#profile-buttons").replaceChildren(...META.profiles.map((p) => {
    const n = sum(META.new_counts, p.id), open = sum(META.open_counts, p.id);
    return el("button", { class: "profile-btn", type: "button", onclick: () => transition(() => openProfile(p.id)) },
      el("span", { class: "pb-top" },
        el("span", { class: "pb-icon" }, icon(PROFILE_ICON[p.id] || "search")),
        n ? el("span", { class: "pill-new", text: `${n} novas` }) : null),
      el("span", { class: "pb-title", text: `Vagas de ${p.name}` }),
      el("span", { class: "pb-desc", text: PROFILE_DESC[p.id] || "" }),
      el("span", { class: "pb-foot" },
        el("span", { text: open ? `${open} vagas para aplicar` : "Nenhuma vaga ainda" }),
        el("span", { class: "pb-go" }, "Entrar", icon("arrow"))));
  }));
  showScreen("home");
}
async function switchProfile() {
  store.del("jw-profile");
  META = await api("/api/meta");
  transition(renderHome);
}
$("#profile-card").addEventListener("click", switchProfile);
$("#m-profile").addEventListener("click", switchProfile);

// ---------- perfil ----------
async function openProfile(id) {
  state.profile = id;
  state.country = store.get(`jw-country-${id}`) || "BR";
  // país guardado que não existe mais neste perfil (ex.: Tecnologia · Irlanda virou Europa)
  if (!profileMeta().countries.some((c) => c.code === state.country)) state.country = profileMeta().countries[0].code;
  state.filters = { companies: newFilters(), sites: newFilters() };
  state.metricsCountry = "ALL";
  state.metricsArea = null;
  state.metricsRole = null;
  state.metricsView = "overview";
  $("#metrics-body").replaceChildren();
  store.set("jw-profile", id);
  history.replaceState(null, "", `#${id}`);
  const p = profileMeta();
  $("#p-icon").replaceChildren(icon(PROFILE_ICON[id] || "search"));
  $("#p-name").textContent = p.name;
  $("#m-title").textContent = p.name;
  $$("[data-only]").forEach((n) => n.classList.toggle("hidden", n.dataset.only !== id));
  renderBottomNav();
  renderCountrySwitch();
  initShortcuts();
  setTab("companies", false);
  showScreen("app");
  await loadJobs();
}

// Seletor de país: no topo de todas as páginas, com o nº de vagas em cada país
function renderCountrySwitch() {
  const counts = (META && META.open_counts) || {};
  $("#country-tabs").replaceChildren(...profileCountries().map((c) => {
    const n = counts[`${state.profile}|${c.code}`] || 0;
    const active = c.code === state.country;
    return el("button", { type: "button", role: "tab", "aria-selected": active ? "true" : "false",
        class: `country-tab ${active ? "active" : ""}`, onclick: () => selectCountry(c.code) },
      el("span", { class: "ct-code", text: c.code }),
      el("span", { class: "ct-text" }, el("strong", { text: c.name }),
        el("small", { text: `${n} ${n === 1 ? "vaga para aplicar" : "vagas para aplicar"}` })),
      active ? el("span", { class: "ct-check" }, icon("check")) : null);
  }));
}

function selectCountry(code) {
  if (state.country === code) return;
  state.country = code;
  store.set(`jw-country-${state.profile}`, code);
  state.filters = { companies: newFilters(), sites: newFilters() };
  renderCountrySwitch();
  initShortcuts();
  transition(() => loadJobs());
  if (state.tab === "alerts") renderAlerts();
  toast(`Mostrando só vagas: ${countryName(code)}`);
}

// ---------- navegação ----------
const TAB_ICONS = { companies: "building", sites: "search", cv: "user", metrics: "chart", news: "news", applied: "check", alerts: "bell", sources: "info" };
const TAB_SHORT = { companies: "Empresas", sites: "Sites", cv: "Currículo", metrics: "Estudos", news: "Notícias", applied: "Aplicadas", alerts: "Alertas", sources: "Fontes" };
const JOB_TABS = ["companies", "sites", "applied"];

function renderBottomNav() {
  const tabs = ["companies", "sites", "applied", "cv", "metrics", "news", "alerts"];
  $("#bottom-nav").replaceChildren(...tabs.map((t) =>
    el("button", { type: "button", "data-tab": t, class: t === state.tab ? "active" : "", onclick: () => setTab(t) },
      icon(TAB_ICONS[t]), el("span", { text: TAB_SHORT[t] }))));
}

function setTab(name, animate = true) {
  const update = () => {
    state.tab = name;
    $$("[data-tab]").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
    $$(".panel").forEach((p) => p.classList.toggle("hidden", p.id !== `tab-${name}`));
    const panel = $(`#tab-${name}`);
    $("#page-title").textContent = panel.dataset.title;
    $("#page-sub").textContent = panel.dataset.sub;
    $("#page-ic").replaceChildren(icon(panel.dataset.iconName || "search"));
    $("#page-eyebrow").textContent = `${profileMeta().name} · ${countryName(state.country)}`;
    $("#kpis").classList.toggle("hidden", !JOB_TABS.includes(name));
    $(".page-actions").classList.toggle("hidden", !JOB_TABS.includes(name));
    if (name === "cv" && window.renderCv) window.renderCv();
    if (!document.startViewTransition) { panel.classList.remove("enter"); void panel.offsetWidth; panel.classList.add("enter"); }
    if (name === "alerts") renderAlerts();
    if (name === "sources") renderSources();
    if (name === "metrics") loadMetrics();
    if (name === "news") loadNews();
    window.scrollTo({ top: 0, behavior: animate ? "smooth" : "auto" });
  };
  animate ? transition(update) : update();
}
$("#nav").addEventListener("click", (e) => { const t = e.target.closest("[data-tab]"); if (t) setTab(t.dataset.tab); });
document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-goto]");
  if (!t) return;
  if (t.dataset.goto === "companies") { state.filters.companies.onlyNew = t.dataset.filter === "new"; renderFilters("companies"); renderList("companies"); }
  setTab(t.dataset.goto);
});

// ---------- vagas ----------
function showSkeleton(kind) {
  const box = $(`[data-list="${kind}"]`);
  if (box) box.replaceChildren(...[0, 1, 2, 3, 4, 5].map(() => el("div", { class: "skeleton row-sk" })));
}
async function loadJobs() {
  showSkeleton("companies"); showSkeleton("sites");
  try {
    const [data, meta] = await Promise.all([
      api(`/api/jobs?profile=${state.profile}&country=${state.country}`), api("/api/meta")]);
    META.open_counts = meta.open_counts; META.new_counts = meta.new_counts;
    state.jobs = data.jobs;
    state.alert = data.alert;
    renderAll();
    $("#page-eyebrow").textContent = `${profileMeta().name} · ${countryName(state.country)}`;
  } catch (err) { if (err.message !== "login") toast(err.message); }
}
function renderAll() {
  renderFilters("companies"); renderFilters("sites");
  renderList("companies"); renderList("sites");
  renderApplied(); renderStats();
}
const openJobs = (origin) => state.jobs.filter((j) => !j.hidden && !j.applied_at && (!origin || j.origin === origin));

function renderStats() {
  const visible = state.jobs.filter((j) => !j.hidden);
  const nNew = visible.filter((j) => j.is_new && !j.applied_at).length;
  const nOpen = visible.filter((j) => !j.applied_at).length;
  const nApplied = visible.filter((j) => j.applied_at).length;
  animateNumber($("#st-new"), nNew); animateNumber($("#st-open"), nOpen); animateNumber($("#st-applied"), nApplied);
  if (META) { META.open_counts = { ...(META.open_counts || {}), [`${state.profile}|${state.country}`]: nOpen }; renderCountrySwitch(); }
  const setCount = (k, v) => $$(`[data-navcount="${k}"]`).forEach((n) => { n.textContent = v || ""; });
  setCount("companies", openJobs("empresa").length); setCount("sites", openJobs("site").length); setCount("applied", nApplied);
  const a = state.alert;
  $("#st-last").textContent = a && a.last_run_at
    ? new Date(a.last_run_at).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" }) : "Nunca";
  $("#st-last-hint").textContent = a && a.last_run_at ? (a.last_result || "").split(" · ")[0] : "toque em Buscar vagas novas";
}

// ---------- filtros ----------
function chip(label, on, onclick, count) {
  return el("button", { type: "button", class: `chip ${on ? "on" : ""}`, onclick },
    label, count !== undefined ? el("span", { class: "count", text: String(count) }) : null);
}
const MODALITIES = ["presencial", "hibrido", "remoto", "nao_informado"];
const CONTRACTS = ["estagio", "efetivo", "contrato", "nao_informado"];
const SORTS = [["recent", "Mais recentes"], ["new", "Novas primeiro"], ["company", "Empresa (A–Z)"]];
const modalityLabel = (m) => m === "nao_informado" ? "Não informada" : MODALITY_LABELS[m];
const contractLabel = (c) => c === "nao_informado" ? "Não informado" : CONTRACT_LABELS[c];
const poolOf = (kind) => openJobs(kind === "companies" ? "empresa" : "site");

// filtros ativos (menos a busca por texto e "só novas", que têm controle próprio na barra)
function activeFilters(kind) {
  const f = state.filters[kind];
  const out = [...f.subareas].map((id) => [subareaName(id), () => f.subareas.delete(id)]);
  if (f.modality) out.push([modalityLabel(f.modality), () => { f.modality = ""; }]);
  if (f.contract) out.push([contractLabel(f.contract), () => { f.contract = ""; }]);
  if (f.company) out.push([f.company, () => { f.company = ""; }]);
  if (f.place) out.push([placeLabel(f.place), () => { f.place = ""; }]);
  if (f.visa) out.push([f.visa === "sim" ? "Patrocina visto" : "Ajuda com mudança", () => { f.visa = ""; }]);
  return out;
}

// painel de filtros na própria página: busca, empresa e ordem no topo; grupos com rótulo alinhado;
// filtros ativos (removíveis) e contagem no rodapé. Dá para recolher os grupos e deixar a página mais curta.
// aberto por padrão no Mac, recolhido no celular (até a pessoa escolher)
const filtersOpen = (kind) => { const v = store.get(`jw-filters-open-${kind}`); return v === null ? innerWidth > 860 : v !== "0"; };
function renderFilters(kind) {
  const f = state.filters[kind];
  const pool = poolOf(kind);
  const box = $(`[data-filters="${kind}"]`);
  const rerender = () => { renderFilters(kind); renderList(kind); };
  const open = filtersOpen(kind);

  const text = el("input", { type: "search", maxlength: "100", value: f.text, "aria-label": "Buscar nas vagas",
    placeholder: "Buscar por cargo, empresa ou palavra (ex.: python, SAP, júnior)" });
  text.addEventListener("input", (e) => { f.text = e.target.value.trim(); renderList(kind); });

  const sort = el("select", { "aria-label": "Ordenar", class: "sort-select" },
    ...SORTS.map(([id, label]) => el("option", { value: id, text: `Ordenar: ${label}` })));
  sort.value = f.sort;
  sort.addEventListener("change", () => { f.sort = sort.value; renderList(kind); });

  const top = [el("div", { class: "search-box grow" }, icon("search"), text)];
  if (kind === "companies") {
    const names = [...new Set(pool.map((j) => j.company))].sort((a, b) => a.localeCompare(b));
    const sel = el("select", { class: "company-select", "aria-label": "Empresa" },
      el("option", { value: "", text: `Todas as empresas (${names.length})` }),
      ...names.map((n) => el("option", { value: n, text: `${n} (${pool.filter((j) => j.company === n).length})` })));
    sel.value = f.company;
    sel.addEventListener("change", () => { f.company = sel.value; rerender(); });
    top.push(sel);
  }
  const active = activeFilters(kind);
  top.push(sort, el("button", { type: "button", class: `btn small toggle-filters ${open ? "on" : ""}`, "aria-expanded": open ? "true" : "false",
    onclick: () => { store.set(`jw-filters-open-${kind}`, open ? "0" : "1"); renderFilters(kind); } },
    icon("sliders"), open ? "Recolher filtros" : "Mostrar filtros",
    !open && active.length ? el("span", { class: "badge", text: String(active.length) }) : null));

  const row = (label, hint, chips) => el("div", { class: "filter-row" },
    el("div", { class: "filter-label" }, el("span", { text: label }), el("small", { text: hint })),
    el("div", { class: "chips" }, chips));
  const rows = [row("Área", "pode marcar várias", [chip("Todas", !f.subareas.size, () => { f.subareas.clear(); rerender(); }),
    ...profileMeta().subareas.map((s) => chip(s.name, f.subareas.has(s.id), () => {
      f.subareas.has(s.id) ? f.subareas.delete(s.id) : f.subareas.add(s.id); rerender();
    }, pool.filter((j) => j.subarea === s.id).length))])];
  if (kind === "companies") {
    rows.push(row("Modalidade", "onde vai trabalhar", [chip("Todas", !f.modality, () => { f.modality = ""; rerender(); }),
      ...MODALITIES.map((m) => chip(modalityLabel(m), f.modality === m,
        () => { f.modality = f.modality === m ? "" : m; rerender(); }, pool.filter((j) => j.modality === m).length))]));
  }
  if (state.country === "EU") {
    const present = PLACE_ORDER().filter((c) => pool.some((j) => (j.places || []).includes(c)));
    rows.push(row("País", "onde fica a vaga", [chip("Todos", !f.place, () => { f.place = ""; rerender(); }),
      ...present.map((c) => chip(placeLabel(c), f.place === c, () => { f.place = f.place === c ? "" : c; rerender(); },
        pool.filter((j) => (j.places || []).includes(c)).length))]));
    rows.push(row("Visto", "lido no texto da vaga", [chip("Todas", !f.visa, () => { f.visa = ""; rerender(); }),
      chip("Patrocina visto", f.visa === "sim", () => { f.visa = f.visa === "sim" ? "" : "sim"; rerender(); },
        pool.filter((j) => j.visa === "sim").length),
      chip("Ajuda com mudança", f.visa === "reloc", () => { f.visa = f.visa === "reloc" ? "" : "reloc"; rerender(); },
        pool.filter((j) => j.visa === "reloc").length)]));
  }
  rows.push(row("Contrato", "como será contratado", [chip("Todos", !f.contract, () => { f.contract = ""; rerender(); }),
    ...CONTRACTS.map((c) => chip(contractLabel(c), f.contract === c,
      () => { f.contract = f.contract === c ? "" : c; rerender(); }, pool.filter((j) => j.contract === c).length))]));

  const newSwitch = el("input", { type: "checkbox" });
  newSwitch.checked = f.onlyNew;
  newSwitch.addEventListener("change", () => { f.onlyNew = newSwitch.checked; renderList(kind); });
  const removable = active.map(([label, clear]) =>
    el("button", { type: "button", class: "chip on removable", "aria-label": `Remover filtro ${label}`,
      onclick: () => { clear(); rerender(); } }, label, icon("x")));

  const focused = document.activeElement && box.contains(document.activeElement) && document.activeElement.type === "search";
  box.replaceChildren(
    el("div", { class: "filter-top" }, top),
    open ? el("div", { class: "filter-rows" }, rows) : null,
    el("div", { class: "filter-foot" },
      el("span", { class: "list-count", "data-count": kind }),
      removable.length ? el("div", { class: "chips active-chips" }, removable,
        el("button", { type: "button", class: "link-btn red", text: "Limpar filtros",
          onclick: () => { const keep = f.text; state.filters[kind] = { ...newFilters(), text: keep, sort: f.sort }; rerender(); } })) : null,
      el("div", { class: "foot-actions" },
        el("label", { class: "switch" }, newSwitch, el("span"), "Só novas"),
        el("button", { type: "button", class: "btn ghost small", onclick: markAllSeen }, icon("check"), "Marcar todas como vistas"))));
  if (focused) { text.focus(); text.setSelectionRange(text.value.length, text.value.length); }
}

function sortJobs(list, sort) {
  const time = (j) => (j.published_at ? Date.parse(j.published_at) || 0 : 0);
  const byRecent = (a, b) => time(b) - time(a);
  if (sort === "new") return list.sort((a, b) => (b.is_new ? 1 : 0) - (a.is_new ? 1 : 0) || byRecent(a, b));
  if (sort === "company") return list.sort((a, b) => (a.company || "").localeCompare(b.company || "") || byRecent(a, b));
  return list.sort(byRecent);
}
function filtered(kind) {
  const f = state.filters[kind];
  const q = f.text.toLowerCase();
  return sortJobs(poolOf(kind).filter((j) =>
    (!f.subareas.size || f.subareas.has(j.subarea)) && (!f.contract || j.contract === f.contract)
    && (!f.modality || j.modality === f.modality) && (!f.company || j.company === f.company)
    && (!f.place || (j.places || []).includes(f.place)) && (!f.visa || j.visa === f.visa)
    && (!f.onlyNew || j.is_new)
    && (!q || `${j.title} ${j.company} ${j.excerpt} ${j.location}`.toLowerCase().includes(q))), f.sort);
}

// ---------- cards ----------
async function setStatus(j, patch, msg) {
  try {
    await api("/api/jobs/status", { method: "POST", body: { profile: state.profile, country: state.country, job_id: j.id, ...patch } });
    if ("applied" in patch) j.applied_at = patch.applied ? new Date().toISOString() : null;
    if ("hidden" in patch) j.hidden = patch.hidden ? 1 : 0;
    j.is_new = 0;
    renderAll();
    toast(msg);
  } catch (err) { if (err.message !== "login") toast(err.message); }
}
async function markAllSeen() {
  await api("/api/jobs/seen", { method: "POST", body: { profile: state.profile, country: state.country } });
  state.jobs.forEach((j) => { j.is_new = 0; });
  renderAll();
  toast("Todas marcadas como vistas");
}
// card de vaga: compacto e alinhado (mesma altura), com o essencial e as ações rápidas.
// O ícone da empresa segue a regra fixa: vermelho = nova, cinza = já vista, preto = já apliquei.
function jobCard(j, i, appliedView = false) {
  const isNew = j.is_new && !j.applied_at;
  const actions = appliedView
    ? [el("button", { type: "button", class: "btn small", text: "Desfazer",
        onclick: (e) => { e.stopPropagation(); setStatus(j, { applied: false }, "Vaga voltou para a lista"); } })]
    : [el("button", { type: "button", class: "btn small", onclick: (e) => { e.stopPropagation(); setStatus(j, { applied: true }, "Marcada como aplicada"); } },
          icon("check"), "Já apliquei"),
       el("button", { type: "button", class: "icon-btn", title: "Ocultar esta vaga", "aria-label": "Ocultar esta vaga",
          onclick: (e) => { e.stopPropagation(); setStatus(j, { hidden: true }, "Vaga ocultada"); } }, icon("eyeoff"))];
  return el("article", { class: `jcard ${isNew ? "is-new" : ""}`, i, tabindex: "0", role: "button",
      "aria-label": `${isNew ? "Nova vaga: " : ""}${j.title}, ${j.company}`,
      onclick: () => openDrawer(j), onkeydown: (e) => { if (e.key === "Enter") openDrawer(j); } },
    el("div", { class: "jcard-top" },
      el("div", { class: `logo ${jobLogoClass(j)}`, text: initial(j.company) }),
      el("div", { class: "jcard-company" },
        el("strong", { text: j.company || "Empresa não informada" }),
        el("span", { text: fmtDate(appliedView ? j.applied_at : j.published_at) || "data não informada" })),
      isNew ? el("span", { class: "tag red", text: "Nova" }) : null,
      j.applied_at ? el("span", { class: "tag dark", text: "Aplicada" }) : null),
    el("div", { class: "jcard-title", text: j.title }),
    el("div", { class: "jcard-loc" }, icon("pin"), el("span", { text: j.location || "Local não informado" })),
    el("div", { class: "tags" },
      el("span", { class: "tag", text: MODALITY_LABELS[j.modality] || "Modalidade não informada" }),
      el("span", { class: "tag", text: CONTRACT_LABELS[j.contract] || "Tipo não informado" }),
      el("span", { class: "tag soft", text: subareaName(j.subarea) })),
    state.country === "EU" || j.visa ? el("div", { class: "tags" },
      ...(state.country === "EU" ? (j.places || []).map((c) => el("span", { class: "tag place", text: placeLabel(c) })) : []),
      j.visa === "sim" ? el("span", { class: "tag visa-yes", text: "Patrocina visto" }) : null,
      j.visa === "reloc" ? el("span", { class: "tag place", text: "Ajuda com mudança" }) : null,
      j.visa === "nao" ? el("span", { class: "tag warn", text: "Sem patrocínio de visto" }) : null) : null,
    el("div", { class: "jcard-foot" },
      el("span", { class: "via", text: `via ${sourceName(j)}` }),
      el("div", { class: "jcard-actions" }, ...actions)));
}
function emptyState(kind) {
  const none = !poolOf(kind).length;
  return el("div", { class: "empty" }, icon(none ? "search" : "info"),
    el("div", { text: none ? `Ainda não há vagas aqui para ${countryName(state.country)}.` : "Nenhuma vaga com esses filtros." }),
    none ? el("button", { class: "btn primary", type: "button", onclick: refresh }, icon("refresh"), "Buscar vagas agora")
      : el("button", { class: "btn", type: "button", onclick: () => { const keep = state.filters[kind].text; state.filters[kind] = { ...newFilters(), text: keep }; renderFilters(kind); renderList(kind); } }, "Limpar filtros"));
}
function renderList(kind) {
  const jobs = filtered(kind);
  const total = poolOf(kind).length;
  const count = $(`[data-count="${kind}"]`);
  if (count) {
    count.replaceChildren(el("strong", { text: `${jobs.length} ${jobs.length === 1 ? "vaga" : "vagas"}` }),
      jobs.length !== total ? ` de ${total}` : "");
  }
  $(`[data-list="${kind}"]`).replaceChildren(...(jobs.length ? jobs.map((j, i) => jobCard(j, i)) : [emptyState(kind)]));
}
function renderApplied() {
  const applied = state.jobs.filter((j) => j.applied_at && !j.hidden).sort((a, b) => b.applied_at.localeCompare(a.applied_at));
  $("#applied-list").replaceChildren(...(applied.length ? applied.map((j, i) => jobCard(j, i, true))
    : [el("div", { class: "empty" }, icon("check"), el("div", { text: "Quando você marcar “Já apliquei” numa vaga, ela aparece aqui." }))]));
}

// ---------- buscar vagas novas ----------
async function refresh() {
  const btn = $("#refresh");
  if (btn.disabled) return;
  btn.disabled = true;
  btn.querySelector(".spin-wrap").classList.add("spinning");
  btn.querySelector(".label").textContent = "Buscando…";
  if (!state.jobs.length) { showSkeleton("companies"); showSkeleton("sites"); }
  try {
    const r = await api("/api/refresh", { method: "POST", body: { profile: state.profile, country: state.country } });
    const errs = Object.keys(r.errors || {});
    let msg = r.new ? `${r.new} vagas novas: ${r.companies.new} de empresas, ${r.sites.new} de sites` : "Nenhuma vaga nova desde a última busca.";
    if (errs.length) msg += ` · Não respondeu: ${errs.join(", ")}`;
    toast(msg);
    await loadJobs();
    if (state.tab === "metrics") loadMetrics();
  } catch (err) {
    if (err.message !== "login") toast(err.message);
    renderAll();
  } finally {
    btn.disabled = false;
    btn.querySelector(".spin-wrap").classList.remove("spinning");
    btn.querySelector(".label").textContent = "Buscar novas";
  }
}
$("#refresh").addEventListener("click", refresh);

// ---------- painel de detalhes ----------
function closeDrawer() {
  $("#drawer").classList.remove("open");
  $("#drawer").setAttribute("aria-hidden", "true");
  $("#drawer-backdrop").classList.add("hidden");
}
const closeSheets = closeDrawer;
$("#drawer-close").addEventListener("click", closeDrawer);
$("#drawer-backdrop").addEventListener("click", closeDrawer);
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawer(); });

async function openDrawer(j) {
  const body = $("#drawer-body");
  body.replaceChildren(el("div", { class: "skeleton short" }), el("div", { class: "skeleton" }));
  $("#drawer").classList.add("open");
  $("#drawer").setAttribute("aria-hidden", "false");
  $("#drawer-backdrop").classList.remove("hidden");
  try {
    const d = await api(`/api/job?profile=${state.profile}&id=${encodeURIComponent(j.id)}`);
    const logoCls = jobLogoClass(j);
    if (j.is_new) {
      api("/api/jobs/seen", { method: "POST", body: { profile: state.profile, country: state.country, job_id: j.id } })
        .then(() => { j.is_new = 0; renderAll(); }).catch(() => {});
    }
    const meta = (label, value) => el("div", { class: "meta" }, el("b", { text: label }), el("span", { text: value || "Não informado" }));
    body.replaceChildren(
      el("div", { class: "head" },
        el("div", { class: `logo big ${logoCls}`, text: initial(d.company) }),
        el("div", {}, el("div", { class: "job-company", text: d.company || "Empresa não informada" }), el("h2", { text: d.title }))),
      el("div", { class: "meta-grid" },
        meta("Local", d.location), meta("Modalidade", MODALITY_LABELS[d.modality]), meta("Contrato", CONTRACT_LABELS[d.contract]),
        meta("Publicada", d.published_at ? new Date(d.published_at).toLocaleDateString("pt-BR") : ""),
        meta("Área", subareaName(d.subarea || j.subarea)), meta("Salário", d.salary),
        state.country === "EU" ? meta("País", (j.places || []).map(placeLabel).join(", ")) : null,
        meta("Visto", VISA_LABEL[j.visa] || "A vaga não fala de visto")),
      el("div", { class: "source-box" }, icon("shield"),
        el("span", {}, el("b", { text: "De onde veio: " }), d.origin === "empresa" ? `site de carreiras da empresa (${sourceName(d)})` : sourceName(d))),
      el("div", { class: "drawer-actions" },
        safeLink(d.url, d.origin === "empresa" ? "Candidatar no site da empresa" : `Candidatar no ${sourceName(d)}`, "btn primary"),
        j.applied_at
          ? el("button", { type: "button", class: "btn", text: "Desfazer “Já apliquei”", onclick: () => { setStatus(j, { applied: false }, "Vaga voltou para a lista"); closeSheets(); } })
          : el("button", { type: "button", class: "btn", onclick: () => { setStatus(j, { applied: true }, "Marcada como aplicada"); closeSheets(); } }, icon("check"), "Já apliquei")),
      j.applied_at ? null : el("button", { type: "button", class: "link-btn center", onclick: () => { setStatus(j, { hidden: true }, "Vaga ocultada"); closeSheets(); } },
        icon("eyeoff"), "Ocultar esta vaga"),
      el("h3", { text: "Descrição da vaga" }),
      el("p", { class: "description", text: d.description || d.excerpt || "A fonte não enviou a descrição. Abra a vaga no site." }),
      el("p", { class: "muted small", text: "Texto enviado pela fonte, exibido como veio (sem tradução). Confira sempre no site original antes de se candidatar." }));
  } catch (err) {
    if (err.message !== "login") body.replaceChildren(el("p", { class: "error", text: err.message }));
  }
}

// ---------- sites de vagas (links) ----------
function initShortcuts() {
  const subs = profileMeta().subareas;
  if (!state.sc.subarea || !subs.find((s) => s.id === state.sc.subarea)) state.sc.subarea = subs[0].id;
  const drawSubs = () => $("#sc-subareas").replaceChildren(...subs.map((s) =>
    chip(s.name, state.sc.subarea === s.id, () => { state.sc.subarea = s.id; $("#sc-keywords").value = s.shortcut[state.country]; drawSubs(); generateLinks(); })));
  drawSubs();
  const drawPlaces = () => {
    $("#sc-places-row").classList.toggle("hidden", state.country !== "EU");
    $("#sc-places").replaceChildren(...META.europe.map((e) =>
      chip(`${e.flag} ${e.name}`, state.sc.place === e.code, () => { state.sc.place = e.code; drawPlaces(); generateLinks(); })));
  };
  drawPlaces();
  $("#sc-keywords").value = subs.find((s) => s.id === state.sc.subarea).shortcut[state.country];
  const drawMods = () => $("#sc-modalities").replaceChildren(...META.modalities.map((m) =>
    chip(m.label, state.sc.modalities.has(m.id), () => {
      state.sc.modalities.has(m.id) ? state.sc.modalities.delete(m.id) : state.sc.modalities.add(m.id); drawMods(); generateLinks(); })));
  drawMods();
  const drawCon = () => $("#sc-contract").replaceChildren(
    chip("Todos", !state.sc.contract, () => { state.sc.contract = ""; drawCon(); generateLinks(); }),
    ...META.contracts.map((c) => chip(c.label, state.sc.contract === c.id, () => { state.sc.contract = c.id; drawCon(); generateLinks(); })));
  drawCon();
  generateLinks();
}
async function generateLinks() {
  try {
    const p = new URLSearchParams({ keywords: $("#sc-keywords").value, country: state.country, profile: state.profile,
      modalities: [...state.sc.modalities].join(","), contract: state.sc.contract });
    if (state.country === "EU") p.set("place", state.sc.place);
    $("#sc-country-note").textContent = state.country === "EU"
      ? `Sites de vagas de ${placeLabel(state.sc.place)}, mais os que valem para a Europa toda. Escolha o país abaixo.`
      : `Sites de vagas: ${countryName(state.country)}. Troque o país no topo da tela para ver os sites do outro país.`;
    const { links } = await api(`/api/shortcuts?${p}`);
    $("#sc-result").replaceChildren(...links.filter((l) => isHttps(l.url)).map((l, i) =>
      el("a", { class: "site", href: l.url, target: "_blank", rel: "noopener noreferrer", i },
        el("div", { class: "site-head" }, el("span", { class: "logo tiny", text: initial(l.site) }), l.site, el("span", { class: "ext" }, icon("external"))),
        l.note ? el("p", { text: l.note }) : null,
        el("div", { class: "tags" },
          l.tested ? null : el("span", { class: "tag warn", text: "Link não testado" }),
          l.filters_modality ? el("span", { class: "tag", text: "Filtra modalidade" }) : null))));
  } catch (err) { if (err.message !== "login") toast(err.message); }
}
$("#sc-form").addEventListener("submit", (e) => { e.preventDefault(); generateLinks(); });

// ---------- métricas e plano de estudos (os dois perfis) ----------
const tip = $("#tip");
function showTip(e, title, line) {
  tip.replaceChildren(el("strong", { text: title }), el("span", { text: line }));
  tip.classList.remove("hidden");
  const x = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8), y = Math.min(e.clientY + 14, innerHeight - tip.offsetHeight - 8);
  tip.style.left = `${x}px`; tip.style.top = `${y}px`;
}
const hideTip = () => tip.classList.add("hidden");

// barras horizontais de uma série: valor na ponta, tooltip ao passar o mouse
function bars(rows, { max, value, label, tipLine, onClick, selected }) {
  const top = max ?? Math.max(1, ...rows.map(value));
  const box = el("div", { class: "bars", role: "list" });
  rows.forEach((r) => {
    const fill = el("div", { class: "bar-fill" });
    const row = el("div", { class: `bar-row ${onClick ? "clickable" : ""} ${selected && selected(r) ? "selected" : ""}`, role: "listitem",
        tabindex: onClick ? "0" : null,
        onmousemove: (e) => showTip(e, label(r), tipLine(r)), onmouseleave: hideTip,
        onclick: onClick ? () => onClick(r) : null, onkeydown: onClick ? (e) => { if (e.key === "Enter") onClick(r); } : null },
      el("span", { class: "bar-label", text: label(r) }),
      el("div", { class: "bar-track" }, fill),
      el("span", { class: "bar-value", text: r.__text ?? String(value(r)) }));
    box.append(row);
    requestAnimationFrame(() => requestAnimationFrame(() => { fill.style.width = `${(100 * value(r)) / top}%`; }));
  });
  return box;
}

// progresso do plano ("já estudei"), salvo só neste navegador
const planKey = () => `jw-plan-${state.profile}`;
const planDone = () => { try { return new Set(JSON.parse(store.get(planKey()) || "[]")); } catch (_) { return new Set(); } };
const savePlanDone = (set) => store.set(planKey(), JSON.stringify([...set]));

function progressBar(done, total, label) {
  const pct = total ? Math.round((100 * done) / total) : 0;
  const fill = el("div", { class: "progress-fill" });
  requestAnimationFrame(() => requestAnimationFrame(() => { fill.style.width = `${pct}%`; }));
  return el("div", { class: "progress", title: `${done} de ${total}` },
    el("div", { class: "progress-track" }, fill),
    el("span", { class: "progress-label", text: label ?? `${done}/${total}` }));
}

function renderPlan(plan) {
  const done = planDone();
  const all = plan.phases.flatMap((p) => p.items.map((i) => i.skill));
  const doneCount = all.filter((s) => done.has(s)).length;
  const res = (x) => el("a", { class: "res", href: x.url, target: "_blank", rel: "noopener noreferrer" },
    el("span", { class: "res-title" }, x.title, icon("external")),
    el("span", { class: "res-meta", text: `${x.provider} · ${x.cost} · ${x.lang}` }));
  const toggle = (skill) => { const d = planDone(); d.has(skill) ? d.delete(skill) : d.add(skill); savePlanDone(d); loadMetrics(); };

  const phases = plan.phases.filter((p) => p.items.length).map((p, pi) => {
    const pdone = p.items.filter((i) => done.has(i.skill)).length;
    return el("div", { class: "phase", i: pi },
      el("div", { class: "phase-head" },
        el("span", { class: `phase-num ${pdone === p.items.length ? "complete" : ""}` },
          pdone === p.items.length ? icon("check") : (p.id === "continuo" ? "∞" : String(pi + 1))),
        el("div", { class: "phase-title" }, el("h3", { text: p.title }), el("span", { class: "muted small", text: p.when })),
        progressBar(pdone, p.items.length)),
      el("div", { class: "phase-items" }, ...p.items.map((it) => {
        const isDone = done.has(it.skill);
        return el("div", { class: `plan-item ${isDone ? "done" : ""}` },
          el("div", { class: "plan-top" },
            el("strong", { text: it.skill }),
            it.core
              ? el("span", { class: "tag intern", text: `base da profissão · ${it.pct}% das vagas` })
              : el("span", { class: "tag accent", text: `pedido em ${it.pct}% das vagas` })),
          el("p", { class: "plan-action", text: it.action }),
          it.resources.length ? el("div", { class: "res-list" }, ...it.resources.filter((x) => isHttps(x.url)).map(res))
            : el("p", { class: "muted small", text: "Ainda não tenho um conteúdo verificado para indicar aqui." }),
          el("button", { type: "button", class: `check-btn ${isDone ? "on" : ""}`, "aria-pressed": isDone ? "true" : "false",
            onclick: () => toggle(it.skill) }, icon("check"), isDone ? "Estudado" : "Marcar como estudado"));
      })));
  });

  return el("div", { class: "plan" },
    el("div", { class: "plan-intro" },
      el("div", {},
        el("h2", { text: "Como melhorar seu perfil profissional" }),
        el("p", { class: "muted small", text: `Plano de 12 semanas baseado no que as vagas pedem (${plan.scope}). Sugestão de ${plan.hours_per_week}. As habilidades estão em ordem de quanto aparecem nas vagas.` }),
        plan.small_sample ? el("p", { class: "muted small sample-note", text: `Amostra pequena: este cargo tem só ${plan.small_sample} ${plan.small_sample === 1 ? "vaga" : "vagas"} com descrição, então as porcentagens dizem pouco. Compare com o plano da área inteira.` }) : null),
      el("div", { class: "plan-progress" }, el("span", { class: "kpi-label", text: "Seu progresso" }),
        progressBar(doneCount, all.length, `${doneCount} de ${all.length} habilidades`))),
    ...(phases.length ? phases : [el("p", { class: "muted", text: "Ainda não há dados suficientes para montar o plano. Busque vagas primeiro." })]),
    plan.general.length ? el("div", { class: "phase general" },
      el("div", { class: "phase-head" }, el("span", { class: "phase-num" }, icon("book")),
        el("div", { class: "phase-title" }, el("h3", { text: "Para começar e ir além" }), el("span", { class: "muted small", text: "Conteúdos gerais confiáveis da área" }))),
      el("div", { class: "res-list wide" }, ...plan.general.filter((x) => isHttps(x.url)).map(res))) : null,
    el("p", { class: "method", text: "Os links foram testados em 24/11/2026 e são de fontes oficiais ou reconhecidas. O plano é uma sugestão baseada nos dados: ajuste ao seu ritmo. O progresso fica salvo só neste navegador." }));
}

const METRIC_VIEWS = [["overview", "Visão geral", "chart"], ["areas", "Por área", "building"], ["profile", "Plano de estudos", "book"]];

async function loadMetrics() {
  state.metricsView = state.metricsView || "overview";
  const mOptions = [["ALL", profileCountries().map((c) => c.name).join(" + ")], ...profileCountries().map((c) => [c.code, c.name])];
  $("#metrics-country").replaceChildren(...mOptions.map(([c, l]) =>
    el("button", { type: "button", class: state.metricsCountry === c ? "active" : "", text: l,
      onclick: () => { state.metricsCountry = c; state.metricsArea = null; state.metricsRole = null; transition(loadMetrics); } })));
  const body = $("#metrics-body");
  if (!body.firstChild) body.replaceChildren(el("div", { class: "skeleton short" }), el("div", { class: "skeleton" }));
  let m;
  const q = new URLSearchParams({ profile: state.profile, country: state.metricsCountry, area: state.metricsArea || "", role: state.metricsRole || "" });
  try { m = await api(`/api/metrics?${q}`); }
  catch (err) { if (err.message !== "login") body.replaceChildren(el("p", { class: "error", text: err.message })); return; }

  const cov = m.total ? Math.round((100 * m.with_description) / m.total) : 0;
  $("#metrics-note").textContent = `${m.with_description} de ${m.total} vagas têm descrição (${cov}%).`;
  if (!m.total) {
    body.replaceChildren(el("div", { class: "empty" }, icon("chart"), el("div", { text: `Ainda não há vagas de ${profileMeta().name} guardadas. Busque vagas para gerar as métricas.` })));
    return;
  }
  // trocar de área sempre zera o cargo; o cargo só é escolhido pelo botão "Plano de estudos deste cargo"
  const go = (view, area, role) => {
    state.metricsView = view;
    if (area !== undefined) { state.metricsArea = area; state.metricsRole = role || null; }
    transition(loadMetrics); window.scrollTo({ top: 0, behavior: "smooth" });
  };
  const curArea = m.areas.find((a) => a.id === state.metricsArea);
  const curRole = curArea?.roles?.find((r) => r.id === state.metricsRole);
  const subnav = el("nav", { class: "subtabs", role: "tablist" }, ...METRIC_VIEWS.map(([id, label, ic]) =>
    el("button", { type: "button", role: "tab", class: `subtab ${state.metricsView === id ? "active" : ""}`, "aria-selected": state.metricsView === id ? "true" : "false",
      onclick: () => go(id) }, icon(ic), label)));
  const scope = state.metricsArea ? el("div", { class: "scope-pill" },
    `Área: ${curArea?.name || state.metricsArea}${curRole && state.metricsView === "profile" ? ` · Cargo: ${curRole.name}` : ""}`,
    el("button", { type: "button", class: "icon-btn tiny", "aria-label": "Ver todas as áreas", onclick: () => go(state.metricsView, null) }, icon("x"))) : null;

  let view;
  if (state.metricsView === "overview") {
    const topArea = m.areas[0], topSkill = m.top_skills[0];
    const kpi = (label, value, hint) => el("div", { class: "kpi" }, el("span", { class: "kpi-label", text: label }),
      el("strong", { text: value }), el("span", { class: "kpi-hint", text: hint }));
    const areaChart = el("div", { class: "chart-card" },
      el("div", {}, el("h3", { text: "Vagas por área" }), el("p", { class: "chart-sub", text: "Clique numa área para ver o detalhe dela." })),
      bars(m.areas, { value: (a) => a.jobs, label: (a) => a.name, tipLine: (a) => `${a.jobs} vagas · ${a.with_description} com descrição`,
        selected: (a) => a.id === state.metricsArea, onClick: (a) => go("areas", a.id) }));
    const skillChart = el("div", { class: "chart-card" },
      el("div", {}, el("h3", { text: "O que as vagas mais pedem" }), el("p", { class: "chart-sub", text: "% das vagas com descrição que citam cada habilidade." })),
      bars(m.top_skills.slice(0, 10).map((s) => ({ ...s, __text: `${s.pct}%` })), { max: 100, value: (s) => s.pct, label: (s) => s.skill, tipLine: (s) => `citada em ${s.count} vagas · ${s.group}` }));
    const shortcut = (ic, title, text, cta, onclick, primary) => el("button", { type: "button", class: `shortcut ${primary ? "primary" : ""}`, onclick },
      el("span", { class: "sc-icon" }, icon(ic)),
      el("span", { class: "sc-text" }, el("strong", { text: title }), el("span", { text })),
      el("span", { class: "sc-cta" }, cta, icon("arrow")));
    view = el("div", { class: "metrics-view" },
      el("div", { class: "metric-kpis" },
        kpi("Vagas analisadas", String(m.total), state.metricsCountry === "ALL" ? profileCountries().map((c) => c.name).join(" + ") : countryName(state.metricsCountry)),
        kpi("Com descrição", `${cov}%`, `${m.with_description} vagas`),
        kpi("Área com mais vagas", topArea ? topArea.name : "—", topArea ? `${topArea.jobs} vagas` : ""),
        kpi("Habilidade mais pedida", topSkill ? topSkill.skill : "—", topSkill ? `${topSkill.pct}% das vagas` : "")),
      el("div", { class: "charts-2" }, areaChart, skillChart),
      el("div", { class: "shortcuts" },
        shortcut("book", "Como melhorar seu perfil profissional", "Plano de estudos de 12 semanas com o que as vagas pedem e onde estudar.", "Ver plano", () => go("profile"), true),
        shortcut("building", "Detalhe por área", "Habilidades, idiomas, senioridade e quem mais contrata em cada área.", "Ver áreas", () => go("areas"))));
  } else if (state.metricsView === "areas") {
    const SEN_ORDER = ["Estágio", "Júnior", "Pleno", "Sênior", "Staff / Principal / Lead", "Gestão", "Não informado"];
    const picker = el("div", { class: "chips area-picker" },
      chip("Todas", !state.metricsArea, () => go("areas", null)),
      ...m.areas.map((a) => chip(a.name, state.metricsArea === a.id, () => go("areas", a.id), a.jobs)));
    const visible = state.metricsArea ? m.areas.filter((a) => a.id === state.metricsArea) : m.areas;
    // blocos de estatística, iguais para a área e para cada cargo
    const statBlocks = (a, nSkills) => {
      const sen = [...a.seniority].sort((x, y) => SEN_ORDER.indexOf(x.label) - SEN_ORDER.indexOf(y.label));
      return [
        a.skills.length ? el("div", {}, el("div", { class: "mini-title", text: "O que mais pedem" }),
          bars(a.skills.slice(0, nSkills).map((s) => ({ ...s, __text: `${s.pct}%` })), { max: 100, value: (s) => s.pct, label: (s) => s.skill, tipLine: (s) => `citada em ${s.count} de ${a.with_description} vagas` }))
          : el("p", { class: "muted small", text: "Sem descrições suficientes nesta área para medir as habilidades." }),
        a.languages.length ? el("div", {}, el("div", { class: "mini-title", text: "Idiomas citados" }),
          el("div", { class: "facts" }, ...a.languages.map((l) => el("span", { class: "tag", text: `${l.skill} · ${l.pct}%` })))) : null,
        el("div", {}, el("div", { class: "mini-title", text: "Senioridade (pelo título)" }),
          el("div", { class: "facts" }, ...sen.map((s) => el("span", { class: "tag", text: `${s.label} · ${s.count}` })))),
        el("div", {}, el("div", { class: "mini-title", text: "Experiência pedida" }),
          el("p", { class: "small", text: a.years_median != null
            ? `Mediana de ${a.years_median} ano${a.years_median === 1 ? "" : "s"} (em ${a.years_count} vagas que citam anos de experiência).`
            : "Nenhuma vaga desta área cita anos de experiência de forma clara." })),
        el("div", {}, el("div", { class: "mini-title", text: "Quem mais contrata" }),
          el("div", { class: "facts" }, ...a.top_companies.map((c) => el("span", { class: "tag", text: `${c.label} · ${c.count}` }))))];
    };
    const head = (name, a) => el("div", { class: "area-head" }, el("h3", { text: name }), el("span", { text: `${a.jobs} vagas · ${a.with_description} com descrição` }));
    const areaCards = visible.map((a, i) => el("div", { class: "area-card", i }, head(a.name, a), ...statBlocks(a, 8),
      el("button", { type: "button", class: "btn small", onclick: () => go("profile", a.id) }, icon("book"), "Plano de estudos desta área")));
    // com uma área escolhida: um cartão por cargo (só pelo título da vaga)
    const roleCard = (a, r, i) => r.id === "other"
      ? el("div", { class: "area-card role-card other", i }, head(r.name, r),
          el("p", { class: "muted small", text: "Vagas cujo título não se encaixa em nenhum cargo da lista. Exemplos:" }),
          el("div", { class: "facts" }, ...(r.examples || []).map((t) => el("span", { class: "tag soft", text: t }))))
      : el("div", { class: "area-card role-card", i }, head(r.name, r),
          r.small_sample ? el("p", { class: "muted small sample-note", text: `Amostra pequena (${r.with_description} ${r.with_description === 1 ? "vaga" : "vagas"} com descrição): os números dizem pouco.` }) : null,
          ...statBlocks(r, 6),
          r.skills.length ? el("button", { type: "button", class: "btn small", onclick: () => go("profile", a.id, r.id) }, icon("book"), "Plano de estudos deste cargo") : null);
    const rolesSection = state.metricsArea && visible[0]?.roles?.length ? el("section", { class: "roles-section" },
      el("h3", { class: "roles-title", text: "Cargos nesta área" }),
      el("p", { class: "muted small", text: "O cargo vem do título da vaga. Cada cartão mostra o que as vagas daquele cargo mais pedem." }),
      el("div", { class: "area-grid" }, ...visible[0].roles.map((r, i) => roleCard(visible[0], r, i)))) : null;
    view = el("div", { class: "metrics-view" }, picker, el("div", { class: "area-grid" }, ...areaCards), rolesSection);
  } else {
    view = el("div", { class: "metrics-view" }, renderPlan(m.plan));
  }

  body.replaceChildren(...[subnav, scope, view].filter(Boolean),
    el("p", { class: "method", text: "Como é calculado: o app conta quantas vagas citam cada habilidade no título ou na descrição, por palavra-chave (uma habilidade citada como “diferencial” também conta). O nome da própria empresa não conta. A senioridade vem só do título. Tudo é calculado no seu Mac." }));
}

// ---------- notícias ----------
const newsState = { items: [], region: "", source: "", text: "", profile: null, sources: [], errors: {} };

// capa: imagem servida pelo próprio app (token); sem imagem ou se falhar, capa gerada com a cor do veículo
function cover(n, big = false) {
  const fallback = el("div", { class: "cover-fallback" },
    el("span", { class: "cf-initial", text: initial(n.source) }), el("span", { class: "cf-name", text: n.source }));
  const box = el("div", { class: `cover ${big ? "big" : ""}` }, fallback);
  if (n.image && n.image.startsWith("/api/news/img/")) {
    const img = el("img", { src: n.image, alt: "", loading: big ? "eager" : "lazy", decoding: "async" });
    img.addEventListener("load", () => box.classList.add("loaded"));
    img.addEventListener("error", () => img.remove());
    box.append(img);
  }
  return box;
}

function newsMeta(n) {
  return el("div", { class: "news-top" },
    el("span", { class: "logo tiny", text: initial(n.source) }),
    el("span", { class: "news-source", text: n.source }),
    el("span", { class: "dot", "aria-hidden": "true", text: "·" }),
    el("span", { class: "news-date", text: fmtDate(n.published_at) || "sem data" }),
    el("span", { class: "tag region", text: n.region }));
}

async function loadNews() {
  const list = $("#news-list");
  if (newsState.profile !== state.profile) {
    Object.assign(newsState, { items: [], region: "", source: "", text: "" });
    list.replaceChildren(el("div", { class: "skeleton news-hero-sk" }), ...[0, 1, 2, 3, 4, 5].map(() => el("div", { class: "skeleton news-sk" })));
  }
  try {
    const data = await api(`/api/news?profile=${state.profile}`);
    Object.assign(newsState, { items: data.items, profile: state.profile, sources: data.sources, errors: data.errors });
    renderNews();
  } catch (err) { if (err.message !== "login") list.replaceChildren(el("p", { class: "error", text: err.message })); }
}

function renderNews() {
  const pool = newsState.items;
  const box = $("#news-filters");
  const q = newsState.text.toLowerCase();
  const seg = el("div", { class: "segmented" }, ...[["", "Todas"], ["Brasil", "Brasil"], ["Irlanda", "Irlanda"], ["Mundo", "Mundo"]].map(([v, l]) =>
    el("button", { type: "button", class: newsState.region === v ? "active" : "",
      onclick: () => { newsState.region = v; transition(renderNews); } },
      l, v ? el("span", { class: "seg-count", text: String(pool.filter((n) => n.region === v).length) }) : null)));
  const sel = el("select", { class: "company-select", "aria-label": "Veículo" },
    el("option", { value: "", text: `Todos os veículos (${newsState.sources.length})` }),
    ...newsState.sources.map((s) => el("option", { value: s.id, text: `${s.name} · ${s.region}` })));
  sel.value = newsState.source;
  sel.addEventListener("change", () => { newsState.source = sel.value; transition(renderNews); });
  const search = el("input", { type: "search", maxlength: "80", value: newsState.text, placeholder: "Buscar nas manchetes", "aria-label": "Buscar nas manchetes" });
  search.addEventListener("input", (e) => { newsState.text = e.target.value.trim(); renderNewsList(); });
  const focused = document.activeElement && document.activeElement.type === "search" && box.contains(document.activeElement);
  box.replaceChildren(
    el("div", { class: "news-toolbar" },
      seg,
      el("div", { class: "search-box grow" }, icon("search"), search),
      sel,
      el("button", { class: "btn ghost small", type: "button", onclick: loadNews }, icon("refresh"), "Atualizar")));
  if (focused) { search.focus(); search.setSelectionRange(search.value.length, search.value.length); }
  renderNewsList();
}

function renderNewsList() {
  const q = newsState.text.toLowerCase();
  const items = newsState.items.filter((n) => (!newsState.region || n.region === newsState.region)
    && (!newsState.source || n.source_id === newsState.source)
    && (!q || `${n.title} ${n.summary}`.toLowerCase().includes(q)));
  const errs = Object.keys(newsState.errors || {});
  $("#news-count").textContent = `${items.length} notícias${errs.length ? ` · não respondeu: ${errs.join(", ")}` : ""}`;
  if (!items.length) {
    $("#news-list").replaceChildren(el("div", { class: "empty" }, icon("news"), el("div", { text: "Nenhuma notícia com esses filtros." })));
    return;
  }
  const heroItem = items.find((n) => n.image) || items[0];
  const rest = items.filter((n) => n !== heroItem);
  const hero = el("a", { class: "news-hero", href: heroItem.url, target: "_blank", rel: "noopener noreferrer" },
    cover(heroItem, true),
    el("div", { class: "news-hero-body" },
      el("span", { class: "eyebrow", text: "Em destaque" }),
      el("h2", { class: "news-hero-title", text: heroItem.title }),
      heroItem.summary ? el("p", { class: "news-summary", text: heroItem.summary }) : null,
      newsMeta(heroItem),
      el("span", { class: "news-read" }, "Ler matéria completa", icon("arrow"))));
  const cards = rest.map((n, i) => el("a", { class: "news-card", href: n.url, target: "_blank", rel: "noopener noreferrer", i },
    cover(n),
    el("div", { class: "news-body" },
      newsMeta(n),
      el("h3", { class: "news-title", text: n.title }),
      n.summary ? el("p", { class: "news-summary", text: n.summary }) : null,
      el("span", { class: "news-read" }, "Ler no site original", icon("external")))));
  $("#news-list").replaceChildren(hero, ...cards);
}

// ---------- alertas ----------
async function renderAlerts() {
  const rows = await Promise.all(profileCountries().map(async (c) => [c, (await api(`/api/jobs?profile=${state.profile}&country=${c.code}`)).alert]));
  $("#alerts-box").replaceChildren(...rows.map(([c, a]) => {
    const toggle = el("input", { type: "checkbox" }); toggle.checked = a.weekly;
    const weekday = el("select", { "aria-label": "Dia" }, ...WEEKDAYS.map((d, i) => el("option", { value: i, text: d }))); weekday.value = a.weekday;
    const hour = el("select", { "aria-label": "Hora" }, ...[...Array(24).keys()].map((h) => el("option", { value: h, text: `${String(h).padStart(2, "0")}:00` }))); hour.value = a.hour;
    const save = async () => {
      try {
        await api("/api/alert", { method: "PUT", body: { profile: state.profile, country: c.code, weekly: toggle.checked, weekday: +weekday.value, hour: +hour.value } });
        toast(toggle.checked ? `Alerta ligado: toda ${WEEKDAYS[+weekday.value].toLowerCase()} às ${hour.value}h` : "Alerta desligado");
      } catch (err) { toast(err.message); }
    };
    [toggle, weekday, hour].forEach((n) => n.addEventListener("change", save));
    return el("div", { class: "alert-row" },
      el("div", { class: "row" }, el("strong", { text: `${profileMeta().name} · ${c.name}` }), el("label", { class: "switch" }, toggle, el("span"), "Toda semana")),
      el("div", { class: "row" }, weekday, hour),
      el("span", { class: "muted small", text: a.last_run_at ? `Última busca: ${new Date(a.last_run_at).toLocaleString("pt-BR")}` : "Ainda não rodou." }));
  }));
}

// ---------- fontes ----------
function renderSources() {
  $("#companies-list").replaceChildren(...META.companies.map((c) =>
    el("span", { class: "company-chip" }, el("span", { class: "logo tiny", text: initial(c.name) }), c.name, el("small", { text: c.ats }))));
  $("#sources-list").replaceChildren(...META.sources.map((s) => el("div", { class: "source-item" },
    el("div", { class: "row-between" }, el("strong", { text: s.name }), safeLink(s.site, "Site", "btn small")),
    el("p", { text: s.covers }), el("p", { class: "muted", text: `Regras da fonte: ${s.terms}` }))));
}

// ---------- início ----------
async function start() {
  hydrateIcons();
  const sess = await api("/api/session");
  if (sess.login_required && !sess.logged_in) return showScreen("login");
  $("#logout").classList.toggle("hidden", !sess.login_required);
  META = await api("/api/meta");
  const fromHash = location.hash.slice(1);
  const saved = META.profiles.some((p) => p.id === fromHash) ? fromHash : store.get("jw-profile");
  if (saved && META.profiles.some((p) => p.id === saved)) openProfile(saved);
  else renderHome();
}
document.addEventListener("mousemove", (e) => {
  const sc = e.target.closest && e.target.closest(".shortcut");
  if (sc) { const r = sc.getBoundingClientRect(); sc.style.setProperty("--mx", `${((e.clientX - r.left) / r.width) * 100}%`); }
});

start().catch((e) => { if (e.message !== "login") toast("Não consegui abrir o app: " + e.message); });
