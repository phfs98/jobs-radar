"use strict";
// Meu currículo (só Tecnologia): perfil profissional, o que falta para as vagas e currículo gerado.
// Segurança: tudo que o usuário escreve entra na tela via textContent (função el); links só https.
// Os dados ficam no banco local do Mac (PUT /api/cv). Nada é enviado para fora.

const CV_LEVELS = [["", "Escolha"], ["estagio", "Estágio"], ["junior", "Júnior"], ["pleno", "Pleno"], ["senior", "Sênior"]];
const LANG_LEVELS = [["", "Nível"], ["basico", "Básico"], ["intermediario", "Intermediário"], ["avancado", "Avançado"], ["fluente", "Fluente"], ["nativo", "Nativo"]];
const LANG_LEVEL_EN = { basico: "Basic", intermediario: "Intermediate", avancado: "Advanced", fluente: "Fluent", nativo: "Native" };
const LANG_NAME_EN = { "inglês": "English", "ingles": "English", "português": "Portuguese", "portugues": "Portuguese", "espanhol": "Spanish",
  "francês": "French", "frances": "French", "alemão": "German", "alemao": "German", "italiano": "Italian", "mandarim": "Mandarin", "japonês": "Japanese" };
const GROUP_EN = { "Linguagens": "Languages", "Ferramentas": "Tools", "Frameworks": "Frameworks", "Cloud e DevOps": "Cloud & DevOps", "Dados e IA": "Data & AI",
  "Bancos de dados": "Databases", "Práticas": "Practices", "Outras": "Other" };
// nomes das habilidades no modelo Europa (inglês). Os que não estão aqui já são usados em inglês nas vagas.
const SKILL_EN = {
  "Negociação": "Negotiation",
  "Pacote Office": "Microsoft Office", "Ágil / Scrum": "Agile / Scrum", "Testes automatizados": "Automated testing",
  "Microsserviços": "Microservices", "APIs REST": "REST APIs", "IA generativa / LLM": "Generative AI / LLM",
};
const MONTHS_PT = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const FIELD_LABELS = { name: "Nome", email: "E-mail", phone: "Telefone", linkedin: "LinkedIn", github: "GitHub", portfolio: "Portfólio",
  url: "Link do projeto", start: "Data de início", end: "Data de fim", year: "Ano", summary_pt: "Resumo (PT)", summary_en: "Resumo (EN)" };

// textos de exemplo e títulos do perfil Tecnologia
const CV_COPY = {
  tech: {
    headline: ["Ex.: Analista de Dados Júnior", "e.g. Junior Data Analyst"],
    summary: ["Ex.: Analista de dados com 2 anos de experiência em Python e SQL, criando relatórios e automações que reduziram…",
      "e.g. Data analyst with 2 years of experience in Python and SQL, building reports and automations that reduced…"],
    role: "e.g. Data Analyst",
    bullets: ["Uma conquista por linha. Ex.:\nAutomatizei relatórios semanais com Python, reduzindo 6h de trabalho manual por semana\nCriei dashboards em Power BI usados por 3 áreas",
      "One achievement per line. e.g.:\nAutomated weekly reports with Python, saving 6 hours of manual work per week"],
    verbs: "Comece com verbo de ação (Desenvolvi, Automatizei, Reduzi) e use números quando puder.",
    skillsTitle: ["Habilidades técnicas", "Technical Skills"],
    extra: "Separe por vírgula. Ex.: Scrum, Jira, Figma",
    projects: "Projetos pessoais ou de estudo mostram prática, principalmente para estágio e júnior.",
    projectUrl: "https://github.com/…",
    course: ["Ex.: Bacharelado em Sistemas de Informação", "e.g. BSc in Information Systems"],
    cert: "Ex.: AWS Certified Cloud Practitioner",
    github: true,
  },
};
const C = () => CV_COPY[state.profile] || CV_COPY.tech;

const cvState = { data: null, catalog: [], updated_at: null, view: "profile", lang: "pt", model: "BR",
  area: "", country: "ALL", analysis: null, saving: false, error: "" };

const emptyItem = {
  experiences: () => ({ role: "", role_en: "", company: "", city: "", start: "", end: "", current: false, bullets_pt: "", bullets_en: "" }),
  education: () => ({ course: "", course_en: "", school: "", start: "", end: "", current: false }),
  certifications: () => ({ name: "", issuer: "", year: "" }),
  languages: () => ({ language: "", level: "" }),
  projects: () => ({ name: "", url: "", desc_pt: "", desc_en: "" }),
};

// ---------- carregar / salvar ----------
async function cvLoad() {
  const r = await api(`/api/cv?profile=${state.profile}`);
  cvState.data = r.cv; cvState.catalog = r.catalog; cvState.updated_at = r.updated_at;
  if (!cvState.area && r.cv.target_areas.length) cvState.area = r.cv.target_areas[0];
}

let cvSaveTimer = null;
function cvChanged() {
  cvState.error = "";
  cvSetStatus("Salvando…");
  clearTimeout(cvSaveTimer);
  cvSaveTimer = setTimeout(cvSave, 900);
}
async function cvSave() {
  try {
    const res = await fetch(`/api/cv?profile=${state.profile}`, { method: "PUT", credentials: "same-origin",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify(cvState.data) });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      const d = Array.isArray(body.detail) ? body.detail[0] : null;
      const field = d && d.loc ? FIELD_LABELS[d.loc[d.loc.length - 1]] || "Um campo" : "Um campo";
      const why = d && d.msg ? d.msg.replace(/^Value error, /, "").replace(/^String should match pattern.*$/, "formato inválido")
        .replace(/^String should have at most (\d+) characters$/, "texto muito longo (máximo $1)") : (body.detail || "dados inválidos");
      cvState.error = `${field}: ${why}`;
      cvSetStatus(`Não salvo — ${cvState.error}`, true);
      return;
    }
    cvState.updated_at = body.updated_at;
    cvState.analysis = null; // perfil mudou: refaz a análise quando abrir
    cvSetStatus(`Salvo às ${new Date(body.updated_at).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" })}`);
  } catch (_) { cvSetStatus("Não salvo — o app está aberto?", true); }
}
function cvSetStatus(text, bad = false) {
  const s = $("#cv-status");
  if (!s) return;
  s.textContent = text;
  s.classList.toggle("bad", bad);
}

// ---------- campos reutilizáveis ----------
function field(label, input, hint) {
  return el("label", { class: "cv-field" }, el("span", { class: "cv-label", text: label }), input,
    hint ? el("span", { class: "cv-hint", text: hint }) : null);
}
function textIn(obj, key, attrs = {}) {
  const i = el("input", { type: "text", value: obj[key] || "", maxlength: attrs.maxlength || "160", ...attrs });
  i.addEventListener("input", () => { obj[key] = i.value; cvChanged(); });
  return i;
}
function areaIn(obj, key, max, attrs = {}) {
  const t = el("textarea", { maxlength: String(max), rows: attrs.rows || "4", ...attrs });
  t.value = obj[key] || "";
  const count = el("span", { class: "cv-count", text: `${t.value.length}/${max}` });
  t.addEventListener("input", () => { obj[key] = t.value; count.textContent = `${t.value.length}/${max}`; cvChanged(); });
  return el("div", { class: "cv-area" }, t, count);
}
function selectIn(obj, key, options, onChange) {
  const s = el("select", {}, ...options.map(([v, l]) => el("option", { value: v, text: l })));
  s.value = obj[key] || "";
  s.addEventListener("change", () => { obj[key] = s.value; cvChanged(); if (onChange) onChange(); });
  return s;
}
// mês/ano com duas listas (funciona em qualquer navegador) -> "AAAA-MM"
function monthIn(obj, key, disabled = false) {
  const [y, m] = (obj[key] || "").split("-");
  const year = new Date().getFullYear();
  const ms = el("select", { "aria-label": "Mês" }, el("option", { value: "", text: "Mês" }),
    ...MONTHS_PT.map((n, i) => el("option", { value: String(i + 1).padStart(2, "0"), text: n })));
  const ys = el("select", { "aria-label": "Ano" }, el("option", { value: "", text: "Ano" }),
    ...Array.from({ length: 50 }, (_, i) => String(year + 1 - i)).map((v) => el("option", { value: v, text: v })));
  ms.value = m || ""; ys.value = y || "";
  const upd = () => { obj[key] = ms.value && ys.value ? `${ys.value}-${ms.value}` : ""; cvChanged(); };
  ms.addEventListener("change", upd); ys.addEventListener("change", upd);
  ms.disabled = ys.disabled = disabled;
  return el("div", { class: "cv-month" }, ms, ys);
}
function section(ic, title, desc, ...content) {
  return el("section", { class: "cv-card" },
    el("header", { class: "cv-card-head" }, el("span", { class: "cv-card-ic" }, icon(ic)),
      el("div", {}, el("h3", { text: title }), desc ? el("p", { text: desc }) : null)),
    ...content);
}
// lista repetível (experiências, formação...): cada item num bloco com mover/remover
function repeat(listKey, title, render, addLabel) {
  const list = cvState.data[listKey];
  const items = list.map((item, idx) => el("div", { class: "cv-item" },
    el("div", { class: "cv-item-head" },
      el("strong", { text: `${title} ${idx + 1}` }),
      el("div", { class: "cv-item-actions" },
        idx > 0 ? el("button", { type: "button", class: "icon-btn", title: "Subir", "aria-label": "Subir",
          onclick: () => { [list[idx - 1], list[idx]] = [list[idx], list[idx - 1]]; cvChanged(); renderCv(); } }, icon("back")) : null,
        el("button", { type: "button", class: "icon-btn", title: "Remover", "aria-label": "Remover",
          onclick: () => { list.splice(idx, 1); cvChanged(); renderCv(); } }, icon("trash")))),
    render(item)));
  return el("div", { class: "cv-repeat" }, ...items,
    el("button", { type: "button", class: "btn small add-btn", onclick: () => { list.push(emptyItem[listKey]()); cvChanged(); renderCv(); } },
      icon("plus"), addLabel));
}
const L = () => cvState.lang; // idioma dos textos livres no formulário

// ---------- 1. Meu perfil ----------
function viewProfile() {
  const d = cvState.data;
  const lang = L();
  const langSwitch = el("div", { class: "segmented" }, ...[["pt", "Português"], ["en", "English"]].map(([v, l]) =>
    el("button", { type: "button", class: cvState.lang === v ? "active" : "", text: l, onclick: () => { cvState.lang = v; renderCv(); } })));

  const groups = {};
  cvState.catalog.forEach((c) => { (groups[c.group] = groups[c.group] || []).push(c.name); });
  const demand = {};
  (cvState.analysis ? [...cvState.analysis.have, ...cvState.analysis.missing] : []).forEach((x) => { demand[x.skill] = x.pct; });
  const skillSet = new Set(d.skills);
  const skillGroups = Object.entries(groups).map(([g, names]) => el("div", { class: "cv-skill-group" },
    el("span", { class: "cv-label", text: g }),
    el("div", { class: "chips" }, ...names.map((n) => chip(n, skillSet.has(n), () => {
      const i = d.skills.indexOf(n); i >= 0 ? d.skills.splice(i, 1) : d.skills.push(n); cvChanged(); renderCv();
    }, demand[n] !== undefined ? `${demand[n]}%` : undefined)))));
  const extra = el("input", { type: "text", maxlength: "600", value: d.extra_skills.join(", "),
    placeholder: C().extra });
  extra.addEventListener("input", () => {
    d.extra_skills = extra.value.split(",").map((s) => s.trim()).filter(Boolean).slice(0, 40).map((s) => s.slice(0, 60)); cvChanged();
  });

  const areas = profileMeta().subareas;
  const targetSet = new Set(d.target_areas);

  const main = el("div", { class: "cv-form" },
    el("div", { class: "cv-lang-bar" }, icon("globe"),
      el("span", {}, el("strong", { text: "Idioma dos textos livres: " }), "resumo, título e experiências têm versão em português e em inglês."),
      langSwitch),

    section("user", "Dados de contato", "Aparecem no topo do currículo. Use um e-mail profissional.",
      el("div", { class: "cv-grid" },
        field("Nome completo", textIn(d, "name", { maxlength: "120", autocomplete: "name" })),
        field(lang === "pt" ? "Título profissional (PT)" : "Professional title (EN)",
          textIn(d, `headline_${lang}`, { placeholder: C().headline[lang === "pt" ? 0 : 1] }),
          "Igual ao nome das vagas que você quer."),
        field("Cidade / país", textIn(d, "city", { maxlength: "120", placeholder: "Ex.: São Paulo, SP" })),
        field("E-mail", textIn(d, "email", { type: "email", maxlength: "200", autocomplete: "email" })),
        field("Telefone", textIn(d, "phone", { type: "tel", maxlength: "40", placeholder: "+55 (11) 90000-0000" })),
        field("LinkedIn", textIn(d, "linkedin", { type: "url", maxlength: "300", placeholder: "https://www.linkedin.com/in/…" })),
        C().github ? field("GitHub", textIn(d, "github", { type: "url", maxlength: "300", placeholder: "https://github.com/…" })) : null,
        field("Portfólio / site", textIn(d, "portfolio", { type: "url", maxlength: "300", placeholder: "https://…" })))),

    section("target", "O que você busca", "Define com quais vagas o app compara o seu perfil.",
      el("div", { class: "cv-grid" },
        field("Áreas de interesse", el("div", { class: "chips" }, ...areas.map((a) => chip(a.name, targetSet.has(a.id), () => {
          const i = d.target_areas.indexOf(a.id); i >= 0 ? d.target_areas.splice(i, 1) : d.target_areas.push(a.id);
          if (!cvState.area || !d.target_areas.includes(cvState.area)) cvState.area = d.target_areas[0] || "";
          cvChanged(); renderCv();
        })))),
        field("Nível", selectIn(d, "level", CV_LEVELS)))),

    section("file", lang === "pt" ? "Resumo profissional (PT)" : "Professional summary (EN)",
      "3 a 5 linhas: quem você é, sua área, as principais habilidades (com as mesmas palavras das vagas) e o que você busca.",
      areaIn(d, `summary_${lang}`, 1500, { rows: "5", placeholder: C().summary[lang === "pt" ? 0 : 1] })),

    section("chart", C().skillsTitle[0], cvState.analysis
      ? "Marque o que você sabe usar. O número mostra em quantas vagas da área escolhida a habilidade aparece."
      : "Marque o que você sabe usar. Os nomes são os mesmos que as vagas usam, o que ajuda nos filtros automáticos (ATS).",
      ...skillGroups, field("Outras habilidades", extra, "Ferramentas que não estão na lista acima.")),

    section("briefcase", "Experiência profissional", "Da mais recente para a mais antiga. Estágios, freelas e trabalho voluntário também contam.",
      repeat("experiences", "Experiência", (x) => el("div", { class: "cv-grid" },
        lang === "pt" ? field("Cargo (PT)", textIn(x, "role", { maxlength: "120" }))
          : field("Job title (EN)", textIn(x, "role_en", { maxlength: "120", placeholder: x.role || C().role })),
        field("Empresa", textIn(x, "company", { maxlength: "120" })),
        field("Cidade", textIn(x, "city", { maxlength: "120" })),
        el("div", { class: "cv-dates" },
          field("Início", monthIn(x, "start")),
          field("Fim", monthIn(x, "end", x.current)),
          cvCheck(x, "current", "Trabalho aqui")),
        el("div", { class: "cv-wide" }, field(lang === "pt" ? "O que você fez e conquistou (PT)" : "What you did and achieved (EN)",
          areaIn(x, `bullets_${lang}`, 2500, { rows: "5", placeholder: C().bullets[lang === "pt" ? 0 : 1] }),
          C().verbs))), "Adicionar experiência")),

    section("check", "Projetos", C().projects,
      repeat("projects", "Projeto", (x) => el("div", { class: "cv-grid" },
        field("Nome do projeto", textIn(x, "name", { maxlength: "120" })),
        field("Link (https)", textIn(x, "url", { type: "url", maxlength: "300", placeholder: C().projectUrl })),
        el("div", { class: "cv-wide" }, field(lang === "pt" ? "Descrição (PT)" : "Description (EN)",
          areaIn(x, `desc_${lang}`, 700, { rows: "3" }), "O problema, o que você usou e o resultado."))), "Adicionar projeto")),

    section("book", "Formação acadêmica", null,
      repeat("education", "Formação", (x) => el("div", { class: "cv-grid" },
        lang === "pt" ? field("Curso (PT)", textIn(x, "course", { maxlength: "160", placeholder: C().course[0] }))
          : field("Degree (EN)", textIn(x, "course_en", { maxlength: "160", placeholder: x.course || C().course[1] })),
        field("Instituição", textIn(x, "school", { maxlength: "160" })),
        el("div", { class: "cv-dates" },
          field("Início", monthIn(x, "start")),
          field("Conclusão", monthIn(x, "end", x.current)),
          cvCheck(x, "current", "Cursando"))), "Adicionar formação")),

    section("shield", "Certificações e cursos", null,
      repeat("certifications", "Certificação", (x) => el("div", { class: "cv-grid three" },
        field("Nome", textIn(x, "name", { maxlength: "160", placeholder: C().cert })),
        field("Instituição", textIn(x, "issuer", { maxlength: "120" })),
        field("Ano", textIn(x, "year", { maxlength: "4", inputmode: "numeric", placeholder: "2025" }))), "Adicionar certificação")),

    section("globe", "Idiomas", "Vagas da Europa pedem inglês; informe o nível com honestidade.",
      repeat("languages", "Idioma", (x) => el("div", { class: "cv-grid" },
        field("Idioma", textIn(x, "language", { maxlength: "60", placeholder: "Ex.: Inglês" })),
        field("Nível", selectIn(x, "level", LANG_LEVELS))), "Adicionar idioma")));

  return el("div", { class: "cv-layout" }, main, el("aside", { class: "cv-side" }, completenessCard()));
}
function cvCheck(obj, key, label) {
  const c = el("input", { type: "checkbox" });
  c.checked = !!obj[key];
  c.addEventListener("change", () => { obj[key] = c.checked; if (c.checked) obj.end = ""; cvChanged(); renderCv(); });
  return el("label", { class: "switch cv-check" }, c, el("span"), label);
}

function completeness() {
  const d = cvState.data;
  const hasEn = d.summary_en.trim() && (!d.experiences.length || d.experiences.every((e) => e.bullets_en.trim() || !e.bullets_pt.trim()));
  return [
    ["Contato completo (nome, e-mail, cidade)", d.name && d.email && d.city],
    ["LinkedIn informado", d.linkedin],
    ["Área de interesse e nível", d.target_areas.length && d.level],
    ["Resumo profissional (PT)", d.summary_pt.trim().length >= 120],
    ["Pelo menos 6 habilidades marcadas", d.skills.length + d.extra_skills.length >= 6],
    ["Experiência ou projeto com descrição", d.experiences.some((e) => e.bullets_pt.trim() || e.bullets_en.trim()) || d.projects.some((p) => p.desc_pt.trim() || p.desc_en.trim())],
    ["Formação", d.education.some((e) => e.course)],
    ["Idiomas", d.languages.some((l) => l.language && l.level)],
    ["Textos em inglês (para a Europa)", hasEn],
  ].map(([label, ok]) => ({ label, ok: !!ok }));
}
function completenessCard() {
  const items = completeness();
  const done = items.filter((i) => i.ok).length;
  return el("div", { class: "cv-side-card" },
    el("span", { class: "kpi-label", text: "Seu perfil" }),
    el("strong", { class: "cv-big", text: `${Math.round((100 * done) / items.length)}%` }),
    progressBar(done, items.length, `${done} de ${items.length} itens`),
    el("ul", { class: "cv-checklist" }, ...items.map((i) => el("li", { class: i.ok ? "ok" : "" },
      el("span", { class: "ck" }, i.ok ? icon("check") : null), i.label))),
    el("p", { class: "cv-saved", id: "cv-status", text: cvState.updated_at
      ? `Salvo em ${new Date(cvState.updated_at).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })}` : "Ainda não salvo" }),
    el("p", { class: "muted small", text: "Salva sozinho enquanto você digita. Fica só neste Mac." }));
}

// ---------- 2. O que falta ----------
async function loadAnalysis() {
  const q = new URLSearchParams({ profile: state.profile, country: cvState.country, area: cvState.area });
  cvState.analysis = await api(`/api/cv/analysis?${q}`);
}
function viewGaps() {
  const a = cvState.analysis;
  const areas = profileMeta().subareas;
  const d = cvState.data;
  const areaSel = el("select", { "aria-label": "Área" }, el("option", { value: "", text: "Todas as áreas" }),
    ...areas.map((s) => el("option", { value: s.id, text: `${s.name}${d.target_areas.includes(s.id) ? " (seu interesse)" : ""}` })));
  areaSel.value = cvState.area;
  areaSel.addEventListener("change", async () => { cvState.area = areaSel.value; cvState.analysis = null; renderCv(); });
  const cvCountries = profileMeta().countries;
  if (cvState.country !== "ALL" && !cvCountries.some((c) => c.code === cvState.country)) cvState.country = "ALL";
  const countrySeg = el("div", { class: "segmented" }, ...[["ALL", cvCountries.map((c) => c.name).join(" + ")], ...cvCountries.map((c) => [c.code, c.name])].map(([c, l]) =>
    el("button", { type: "button", class: cvState.country === c ? "active" : "", text: l,
      onclick: () => { cvState.country = c; cvState.analysis = null; renderCv(); } })));
  const controls = el("div", { class: "cv-controls" }, field("Comparar com as vagas de", areaSel), field("País", countrySeg));

  if (!a.with_description) {
    return el("div", { class: "cv-gaps" }, controls, el("div", { class: "empty" }, icon("chart"),
      el("div", { text: "Ainda não há vagas com descrição nesse filtro. Busque vagas novas ou escolha outra área." })));
  }
  const noSkills = !d.skills.length && !d.extra_skills.length && !d.experiences.length;
  const scope = `${a.with_description} vagas com descrição${cvState.area ? ` de ${areas.find((s) => s.id === cvState.area)?.name}` : ""}`;
  const pctRow = (x, action) => el("div", { class: "gap-row" },
    el("div", { class: "gap-name" }, el("strong", { text: x.skill }), el("span", { text: x.group })),
    el("div", { class: "gap-bar" }, el("div", { class: "gap-fill", "data-w": String(x.pct) })),
    el("span", { class: "gap-pct", text: `${x.pct}%` }), action || null);

  const englishWarn = cvState.country !== "BR" && !d.languages.some((l) => /ingl|english/i.test(l.language));
  const tips = [
    ...(noSkills ? ["Comece em “Meu perfil”: marque suas habilidades e descreva suas experiências."] : []),
    ...a.not_written.slice(0, 6).map((s) => `Você marcou “${s}”, mas não citou em nenhuma experiência ou projeto. Mostre onde usou: os filtros automáticos (ATS) e os recrutadores dão mais peso ao contexto.`),
    ...(englishWarn ? ["Vagas da Europa pedem inglês. Adicione o idioma e o nível em “Meu perfil”."] : []),
  ];

  const view = el("div", { class: "cv-gaps" }, controls,
    el("div", { class: "cv-score" },
      el("div", { class: "cv-ring", "data-pct": String(a.score) }, el("strong", { text: `${a.score}%` })),
      el("div", {},
        el("h3", { text: a.score >= 70 ? "Seu perfil está bem alinhado" : a.score >= 40 ? "Você está no caminho" : "Há habilidades importantes a desenvolver" }),
        el("p", { text: `Você tem ${a.score}% do peso das 15 habilidades mais pedidas em ${scope}. Quanto mais uma habilidade aparece nas vagas, mais ela pesa.` }))),
    tips.length ? el("div", { class: "cv-tips" }, ...tips.map((t) => el("p", {}, icon("info"), el("span", { text: t })))) : null,
    el("div", { class: "cv-cols" },
      el("div", { class: "cv-card" },
        el("header", { class: "cv-card-head" }, el("span", { class: "cv-card-ic red" }, icon("target")),
          el("div", {}, el("h3", { text: "O que falta" }), el("p", { text: "Habilidades pedidas que não estão no seu perfil, da mais pedida para a menos." }))),
        a.missing.length ? el("div", { class: "gap-list" }, ...a.missing.map((x) => pctRow(x,
          el("button", { type: "button", class: "btn small", title: "Já sei usar: adicionar ao perfil",
            onclick: () => { if (!d.skills.includes(x.skill)) d.skills.push(x.skill); clearTimeout(cvSaveTimer); cvSave().then(() => { cvState.analysis = null; renderCv(); }); } },
            icon("plus"), "Já sei")))) : el("p", { class: "muted", text: "Nada importante faltando. Ótimo!" }),
        el("button", { type: "button", class: "btn dark", onclick: () => {
          state.metricsView = "profile"; state.metricsArea = cvState.area || null; setTab("metrics"); } }, icon("book"), "Ver plano de estudos para essas habilidades")),
      el("div", { class: "cv-card" },
        el("header", { class: "cv-card-head" }, el("span", { class: "cv-card-ic dark" }, icon("check")),
          el("div", {}, el("h3", { text: "O que você já tem" }), el("p", { text: "Habilidades do seu perfil que as vagas pedem. Deixe-as em destaque no currículo." }))),
        a.have.length ? el("div", { class: "gap-list" }, ...a.have.slice(0, 15).map((x) => pctRow(x)))
          : el("p", { class: "muted", text: "Nenhuma ainda. Marque suas habilidades em “Meu perfil”." }))),
    el("div", { class: "cv-card" },
      el("header", { class: "cv-card-head" }, el("span", { class: "cv-card-ic" }, icon("briefcase")),
        el("div", {}, el("h3", { text: "Vagas que mais combinam com você" }), el("p", { text: "Porcentagem das habilidades citadas na vaga que você tem. Clique para ver a vaga." }))),
      a.matches.length ? el("div", { class: "match-list" }, ...a.matches.map((m) => el("button", { type: "button", class: "match",
          onclick: () => openDrawer(state.jobs.find((j) => j.id === m.id) || { id: m.id, title: m.title, company: m.company, is_new: 0, subarea: m.subarea }) },
        el("span", { class: `match-pct ${m.pct >= 70 ? "hi" : ""}`, text: `${m.pct}%` }),
        el("span", { class: "match-body" },
          el("strong", { text: m.title }), el("small", { text: `${m.company} · ${countryName(m.country)}` }),
          el("span", { class: "tags" }, ...m.matched.slice(0, 6).map((s) => el("span", { class: "tag dark", text: s })),
            ...m.missing.slice(0, 4).map((s) => el("span", { class: "tag red", text: `falta ${s}` })))),
        icon("chevron")))) : el("p", { class: "muted", text: "Marque suas habilidades para ver as vagas mais compatíveis." })),
    el("p", { class: "method", text: "Como é calculado: o app procura as habilidades da lista em cada vaga (título e descrição) e no seu perfil (habilidades marcadas e textos que você escreveu). É uma contagem de palavras-chave, igual à das métricas, feita no seu Mac." }));

  requestAnimationFrame(() => requestAnimationFrame(() => {
    view.querySelectorAll(".gap-fill").forEach((f) => { f.style.width = `${f.dataset.w}%`; });
    view.querySelectorAll(".cv-ring").forEach((r) => r.style.setProperty("--p", r.dataset.pct));
  }));
  return view;
}

// ---------- 3. Currículo ----------
function fmtMonth(ym, en) {
  if (!ym) return "";
  const [y, m] = ym.split("-");
  return en ? `${MONTHS_EN[+m - 1]} ${y}` : `${MONTHS_PT[+m - 1]}/${y}`;
}
function period(x, en) {
  const a = fmtMonth(x.start, en);
  const b = x.current ? (en ? "Present" : "atual") : fmtMonth(x.end, en);
  return a && b ? `${a} – ${b}` : a || b;
}
const bullets = (text) => (text || "").split("\n").map((s) => s.replace(/^[\s•\-–*]+/, "").trim()).filter(Boolean);
const shortLink = (u) => u.replace(/^https:\/\/(www\.)?/, "").replace(/\/$/, "");

function orderedSkills() {
  // habilidades do perfil em ordem do que as vagas mais pedem (análise), agrupadas
  const d = cvState.data;
  const rank = {};
  (cvState.analysis ? [...cvState.analysis.have, ...cvState.analysis.missing] : []).forEach((x, i) => { rank[x.skill] = i; });
  const groupOf = Object.fromEntries(cvState.catalog.map((c) => [c.name, c.group]));
  const groups = {};
  [...d.skills].sort((a, b) => (rank[a] ?? 999) - (rank[b] ?? 999)).forEach((s) => { (groups[groupOf[s]] = groups[groupOf[s]] || []).push(s); });
  if (d.extra_skills.length) groups.Outras = [...d.extra_skills];
  return Object.entries(groups);
}

function buildPaper() {
  const d = cvState.data;
  const en = cvState.model === "IE";
  const T = en
    ? { summary: "Profile", skills: C().skillsTitle[1], exp: "Professional Experience", proj: "Projects", edu: "Education", cert: "Certifications", lang: "Languages" }
    : { summary: "Resumo profissional", skills: C().skillsTitle[0], exp: "Experiência profissional", proj: "Projetos", edu: "Formação acadêmica", cert: "Certificações e cursos", lang: "Idiomas" };
  const txt = (pt, enTxt) => (en ? enTxt : pt) || "";
  const sec = (title, ...children) => el("section", { class: "cvp-sec" }, el("h2", { text: title }), ...children);

  const contact = [d.city, d.email, d.phone, d.linkedin && shortLink(d.linkedin), d.github && shortLink(d.github), d.portfolio && shortLink(d.portfolio)].filter(Boolean);
  const parts = [el("header", { class: "cvp-head" },
    el("h1", { text: d.name || (en ? "Your Name" : "Seu nome") }),
    txt(d.headline_pt, d.headline_en) ? el("p", { class: "cvp-title", text: txt(d.headline_pt, d.headline_en) }) : null,
    contact.length ? el("p", { class: "cvp-contact", text: contact.join("  |  ") }) : null)];

  const summary = txt(d.summary_pt, d.summary_en).trim();
  if (summary) parts.push(sec(T.summary, el("p", { class: "cvp-text", text: summary })));

  const sk = orderedSkills();
  if (sk.length) parts.push(sec(T.skills, el("div", { class: "cvp-skills" }, ...sk.map(([g, list]) => el("p", {},
    el("strong", { text: `${en ? GROUP_EN[g] || g : g}: ` }), list.map((n) => (en ? SKILL_EN[n] || n : n)).join(", "))))));

  const exps = d.experiences.filter((x) => x.role || x.company);
  if (exps.length) parts.push(sec(T.exp, ...exps.map((x) => el("div", { class: "cvp-item" },
    el("div", { class: "cvp-row" }, el("strong", { text: [txt(x.role, x.role_en) || x.role, x.company].filter(Boolean).join(" — ") }), el("span", { text: period(x, en) })),
    x.city ? el("div", { class: "cvp-sub", text: x.city }) : null,
    bullets(txt(x.bullets_pt, x.bullets_en)).length ? el("ul", {}, ...bullets(txt(x.bullets_pt, x.bullets_en)).map((b) => el("li", { text: b }))) : null))));

  const projs = d.projects.filter((p) => p.name);
  if (projs.length) parts.push(sec(T.proj, ...projs.map((p) => el("div", { class: "cvp-item" },
    el("div", { class: "cvp-row" }, el("strong", { text: p.name }), p.url ? el("span", { text: shortLink(p.url) }) : null),
    txt(p.desc_pt, p.desc_en) ? el("p", { class: "cvp-text", text: txt(p.desc_pt, p.desc_en) }) : null))));

  const edus = d.education.filter((x) => x.course || x.school);
  if (edus.length) parts.push(sec(T.edu, ...edus.map((x) => el("div", { class: "cvp-item" },
    el("div", { class: "cvp-row" }, el("strong", { text: txt(x.course, x.course_en) || x.course }), el("span", { text: x.current && !x.end
      ? `${fmtMonth(x.start, en)}${x.start ? " – " : ""}${en ? "In progress" : "em andamento"}` : period(x, en) })),
    x.school ? el("div", { class: "cvp-sub", text: x.school }) : null))));

  const certs = d.certifications.filter((c) => c.name);
  if (certs.length) parts.push(sec(T.cert, el("ul", { class: "cvp-plain" }, ...certs.map((c) =>
    el("li", { text: [c.name, c.issuer, c.year].filter(Boolean).join(" — ") })))));

  const langs = d.languages.filter((l) => l.language);
  if (langs.length) parts.push(sec(T.lang, el("p", { class: "cvp-text", text: langs.map((l) => {
    const name = en ? LANG_NAME_EN[l.language.trim().toLowerCase()] || l.language : l.language;
    const lvl = en ? LANG_LEVEL_EN[l.level] : LANG_LEVELS.find(([v]) => v === l.level)?.[1];
    return l.level ? `${name} (${lvl})` : name;
  }).join("  ·  ") })));

  return el("article", { class: `cv-paper ${en ? "en" : "pt"}`, id: "cv-paper", lang: en ? "en" : "pt-BR" }, ...parts);
}

function resumeChecks() {
  const d = cvState.data;
  const en = cvState.model === "IE";
  const allBullets = d.experiences.flatMap((x) => bullets(en ? x.bullets_en : x.bullets_pt));
  const withNumbers = allBullets.filter((b) => /\d/.test(b)).length;
  const summary = (en ? d.summary_en : d.summary_pt).trim();
  const missingEn = !d.summary_en.trim() || !d.headline_en.trim()
    || d.experiences.some((x) => (x.bullets_pt.trim() && !x.bullets_en.trim()) || (x.role && !x.role_en))
    || d.education.some((x) => x.course && !x.course_en);
  const a = cvState.analysis;
  const topMissing = a ? a.missing.slice(0, 3).map((x) => x.skill) : [];
  return [
    [summary.length >= 120 && summary.length <= 700, en ? "Profile com 3 a 5 linhas" : "Resumo com 3 a 5 linhas", "Entre 120 e 700 caracteres."],
    [allBullets.length >= 3, "Experiências com conquistas", "Pelo menos 3 linhas de conquistas no total."],
    [withNumbers >= 2, "Resultados com números", "Use números (%, horas, usuários, R$) em pelo menos 2 linhas."],
    [d.skills.length >= 6, "Habilidades que as vagas pedem", "Marque pelo menos 6 da lista oficial."],
    [!!d.linkedin, "Link do LinkedIn", "Recrutadores conferem o LinkedIn."],
    [!missingEn, "Textos em inglês completos", missingEn ? "Falta preencher em English: título, resumo, cargos, cursos ou experiências." : "Título, resumo, cargos, cursos e experiências em English."],
    ...(topMissing.length ? [[false, "Pode ganhar força com", `${topMissing.join(", ")} (as mais pedidas que faltam).`]] : []),
  ];
}

function viewResume() {
  const modelSeg = el("div", { class: "segmented" }, ...[["BR", "Modelo Brasil (PT)"], ["IE", "Modelo Europa (EN)"]].map(([v, l]) =>
    el("button", { type: "button", class: cvState.model === v ? "active" : "", text: l, onclick: () => { cvState.model = v; renderCv(); } })));
  const checks = resumeChecks();
  const rules = cvState.model === "IE"
    ? ["Inglês, padrão europeu: 1 a 2 páginas.", "Sem foto, idade, estado civil ou documentos.", "Datas no formato “Mar 2024 – Present”.", "Experiência da mais recente para a mais antiga."]
    : ["Português, 1 a 2 páginas.", "Sem foto, CPF, RG ou endereço completo (cidade basta).", "Datas no formato “mar/2024 – atual”.", "Experiência da mais recente para a mais antiga."];
  return el("div", { class: "cv-resume" },
    el("div", { class: "cv-toolbar cv-noprint" }, modelSeg,
      el("button", { type: "button", class: "btn primary", onclick: printCv }, icon("download"), "Baixar PDF"),
      el("span", { class: "muted small", text: "Na janela de impressão, escolha “Salvar como PDF”." })),
    el("div", { class: "cv-resume-grid" },
      el("div", { class: "cv-paper-wrap" }, buildPaper()),
      el("aside", { class: "cv-side cv-noprint" },
        el("div", { class: "cv-side-card" },
          el("span", { class: "kpi-label", text: "Revisão do currículo" }),
          el("ul", { class: "cv-checklist" }, ...checks.map(([ok, label, hint]) => el("li", { class: ok ? "ok" : "" },
            el("span", { class: "ck" }, ok ? icon("check") : null), el("span", {}, el("b", { text: label }), el("small", { text: hint })))))),
        el("div", { class: "cv-side-card" },
          el("span", { class: "kpi-label", text: "Formato usado" }),
          el("ul", { class: "cv-rules" },
            el("li", { text: "Uma coluna, sem tabelas nem imagens: é como os sistemas de seleção (ATS) leem melhor." }),
            el("li", { text: "Fonte sem serifa, 10,5 pt no texto, 20 pt no nome, títulos em maiúsculas com linha." }),
            el("li", { text: "Margens de 16 a 18 mm, alinhamento à esquerda e datas alinhadas à direita." }),
            el("li", { text: "Habilidades em ordem do que as vagas mais pedem, com os mesmos nomes." }),
            ...rules.map((r) => el("li", { text: r })))),
        el("button", { type: "button", class: "btn block", onclick: () => { cvState.view = "profile"; renderCv(); } }, icon("edit"), "Editar informações"))));
}
function printCv() {
  const old = document.title;
  document.title = `${cvState.model === "IE" ? "CV" : "Curriculo"} - ${cvState.data.name || "Radar"}`;
  document.body.classList.add("printing-cv");
  const done = () => { document.title = old; document.body.classList.remove("printing-cv"); window.removeEventListener("afterprint", done); };
  window.addEventListener("afterprint", done);
  window.print();
}

// ---------- render ----------
async function renderCv() {
  const root = $("#cv-root");
  if (!root) return;
  if (cvState.profile !== state.profile) {
    Object.assign(cvState, { profile: state.profile, data: null, analysis: null, area: "", updated_at: null });
    renderCv.last = null;
  }
  if (!cvState.data) {
    root.replaceChildren(el("div", { class: "skeleton short" }), el("div", { class: "skeleton" }));
    try { await cvLoad(); } catch (err) { if (err.message !== "login") root.replaceChildren(el("p", { class: "error", text: err.message })); return; }
  }
  if (!cvState.analysis && (cvState.view !== "profile" || cvState.data.target_areas.length)) {
    try { await loadAnalysis(); } catch (_) { cvState.analysis = null; }
  }
  const tabs = [["profile", "Meu perfil", "user"], ["gaps", "O que falta", "target"], ["resume", "Currículo", "file"]];
  const nav = el("nav", { class: "subtabs cv-noprint", role: "tablist" }, ...tabs.map(([id, label, ic]) =>
    el("button", { type: "button", role: "tab", class: `subtab ${cvState.view === id ? "active" : ""}`, "aria-selected": cvState.view === id ? "true" : "false",
      onclick: () => { cvState.view = id; renderCv(); } }, icon(ic), label)));
  const scrollY = window.scrollY;
  const sameView = renderCv.last === cvState.view;
  renderCv.last = cvState.view;
  let view;
  if (cvState.view === "gaps") view = cvState.analysis ? viewGaps() : el("div", { class: "skeleton" });
  else if (cvState.view === "resume") view = viewResume();
  else view = viewProfile();
  root.replaceChildren(nav, view);
  if (sameView) window.scrollTo({ top: scrollY }); // redesenho na mesma tela: não pula para o topo
}
window.renderCv = renderCv;
