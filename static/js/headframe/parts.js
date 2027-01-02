/* Forge · the parts every page shares (0.1.0): advice, badges, the form of an artefact and its panel. A form is drawn from
   m.fields -- the definition that checks what it sends (modules/headframe/tables.py) -- and from LAYOUT below, which only says the
   order. What is typed and not saved yet stays in ui.draft when the page is drawn again. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;

  /* [legend or null, [[fields of a row], …], closed?] */
  const LAYOUT = {
    settings: [[null, [["client"], ["builds"], ["hourly_rate", "currency"]]], ["Pour présenter la stratégie", [["audience"], ["message"], ["decision"]]]],
    processes: [[null, [["name"], ["area", "domain"], ["nature"], ["purpose"], ["customer"], ["runs_per_year", "hourly_rate"]]],
      ["Délai, de la demande à la livraison", [["lead_before", "lead_target", "lead_measured"]]], ["Suivi", [["owner_id"], ["notes"]], true]],
    steps: [[null, [["name"], ["process_id"], ["description"]]], ["Pour classer l'étape", [["effort"], ["employee_effect", "customer_effect"]]],
      ["Une IA peut-elle aider ici ?", [["fit_repeat"], ["fit_digital"], ["fit_data"], ["fit_check"], ["fit_error"]]], ["Garder l'expertise", [["leaves"]]], ["Notes", [["notes"]], true]],
    activities: [[null, [["name"], ["step_id"]]], ["Aujourd'hui", [["actor_before", "hours_before"], ["tools_before"]]],
      ["Dans la cible", [["actor_after", "hours_after"], ["tools_after"], ["checkpoint"]]], ["Après le changement", [["hours_measured"], ["notes"]]]],
    tools: [[null, [["name"], ["kind", "status"], ["vendor"], ["use"]]], ["Règles d'usage", [["autonomy"], ["data_rule"], ["connection"]]],
      ["Coût", [["annual_cost", "setup_cost"]]], ["Suivi", [["owner_id"], ["notes"]], true]],
    waves: [[null, [["name"], ["goal"], ["start_date", "end_date"]]]],
    pilots: [[null, [["name"], ["kind", "stage"], ["partner"], ["process_id"], ["step_id"], ["hypothesis"], ["benefits"]]],
      ["Est-ce un changement disruptif ?", [["q1"], ["q2"], ["q3"], ["q4"], ["q5"], ["mode"]]],
      ["Mode d'implantation", [["tooling"], ["hardware"], ["team"], ["separate_team"], ["sponsor"], ["budget"], ["start_date", "end_date"], ["owner_id"]]],
      ["L'équipe à part n'attend pas les vagues", [["pace"], ["borrows"], ["skips"], ["fences"]]],
      ["La suite", [["learned"], ["decision"]]]],
    criteria: [[null, [["name"], ["pilot_id"], ["unit", "direction"], ["baseline", "target", "measured"]]]],
    gains: [[null, [["title"], ["kind"], ["customer"], ["amount", "confidence"], ["evidence"], ["measured"]]], ["D'où il vient", [["step_id"], ["pilot_id"], ["notes"]]]],
    pulses: [[null, [["audience", "phase"], ["date"], ["score", "responses"], ["comment"]]], ["Au sujet de", [["process_id"], ["pilot_id"]], true]],
    risks: [[null, [["title"], ["cause"], ["consequence"], ["category"], ["probability", "impact"]]], ["Ce qu'on fait", [["response"], ["action"], ["action_status", "due_date"], ["owner_id"], ["residual_p", "residual_i"]]],
      ["Où", [["process_id"], ["step_id"], ["notes"]], true]],
    fmea: [[null, [["activity_id"], ["failure_mode"], ["effect"], ["severity"], ["cause"], ["occurrence"], ["prevention"], ["current_control"], ["detection"]]],
      ["Ce qu'on fait", [["action"], ["action_status", "due_date"], ["owner_id"], ["after_o", "after_d"], ["notes"]]]],
    options: [[null, [["name"], ["tool_id"], ["place"], ["model"], ["provider"]]],
      ["Prix à l'usage (jetons)", [["requests_month"], ["tokens_in", "tokens_out"], ["price_in", "price_out"]]], ["Prix par personne", [["seats", "seat_month"]]],
      ["Prix du serveur ou de la machine", [["fixed_month"], ["hour_price", "hours_month"], ["purchase", "life_years"], ["power_w", "power_price"]]],
      ["Travail des gens", [["setup_hours", "admin_hours"]]], ["Convient-elle ?", [["data_place", "data_ok"], ["memory_gb", "memory_need"], ["quality"]]],
      ["D'où viennent les prix", [["source"], ["price_date", "fx"], ["notes"]]]],
    trainings: [[null, [["title"], ["audience"], ["skill"], ["format", "status"], ["people", "hours"], ["trained", "date"]]],
      ["Pour quel changement", [["process_id"], ["step_id"], ["tool_id"]]], ["Suivi", [["owner_id"], ["notes"]], true]],
    challenges: [[null, [["title"], ["family"], ["force"], ["horizon"], ["story"]]], ["Les deux côtés du vent", [["if_nothing"], ["opening"]]],
      ["Ce qui y répond dans ce chantier", [["processes"], ["steps"], ["pilots"], ["tools"], ["trainings"]]], ["Notes", [["notes"]], true]],
    facts: [[null, [["challenge_id"], ["question"], ["text"], ["level"], ["source"], ["url"], ["seen_on"]]]],
  };
  /* the lists of links of a form: the tools of an activity, the answers of a challenge (0.6.0) */
  const LISTS = { tools: ["Outils et agents", "Ajouter un outil…", "Aucun autre outil : créez-le dans « Outils et agents »"], processes: ["Processus", "Ajouter un processus…", "Aucun autre processus"],
    steps: ["Étapes", "Ajouter une étape…", "Aucune autre étape"], pilots: ["Projets pilotes", "Ajouter un projet pilote…", "Aucun autre projet pilote"], trainings: ["Formations", "Ajouter une formation…", "Aucune autre formation"] };
  /* 0.2.0: only the prices of the place chosen are open; the others stay one click away (a server can also have a price by the token) */
  const PRICES = { web: 2, api: 1, vps: 3, gpu_rent: 3, gpu_local: 3 };
  H.open = { options: (i, start) => (i >= 1 && i <= 3 ? PRICES[start.place || "web"] === i : true),
    pilots: (i, start) => i !== 3 || !!start.separate_team };  // 0.3.0: its pace and its fences are asked of a team apart
  const NEW = { processes: "Nouveau processus", steps: "Nouvelle étape", activities: "Nouvelle activité", tools: "Nouvel outil", waves: "Nouvelle vague",
    pilots: "Nouveau projet pilote", criteria: "Nouveau critère", gains: "Nouveau gain", pulses: "Nouvelle mesure", risks: "Nouveau risque", fmea: "Nouvelle ligne du DFMEA",
    options: "Nouvelle option", trainings: "Nouvelle formation", challenges: "Nouveau défi", facts: "Nouveau fait ou nouvelle question" };
  H.NEW = NEW;
  const HINTS = {
    nature: "Soutenir, changer, améliorer, créer, innover : tout ce travail compte, pas seulement le plus rentable.",
    runs_per_year: "Il traduit les heures d'une fois en heures par an.", hourly_rate: "Vide : l'outil n'en invente pas, il montre les heures seulement.",
    hours_before: "Travail des personnes, pour une fois.", hours_after: "Votre estimation.", hours_measured: "Une mesure, jamais une estimation.",
    checkpoint: "Ce qu'une personne vérifie avant que le résultat serve.", effort: "Le travail du changement, pas celui de l'étape.",
    data_rule: "Ce qu'on peut lui donner, et ce qu'on ne lui donne jamais.", connection: "API et MCP : place réservée, aucun agent n'est encore branché.",
    amount: "Ce que rapporte ou coûte une année.", confidence: "Une estimation à 50 % ne compte que pour la moitié.",
    evidence: "Une demande refusée, un devis, un chiffre de l'an dernier…", score: "La moyenne des réponses.", responses: "Sous 5 réponses, une personne peut se reconnaître.",
    comment: "Sans nom de personne.", mode: "Vide : la réponse aux cinq questions décide.", sponsor: "Quelqu'un que le quotidien ne peut pas convaincre d'arrêter.",
    audience: "", message: "Ce que la direction doit retenir, en une phrase.", "settings.decision": "Ce que vous demandez : un accord, un budget, une date. Une demande par ligne.",
    seat_month: "Le prix affiché par le fournisseur, dans sa devise.", requests_month: "Combien de fois par mois l'outil interroge le modèle.",
    tokens_in: "Environ 750 mots pour 1 000 jetons en anglais ; un peu moins en français.", price_in: "Le prix du fournisseur, dans sa devise.", fixed_month: "Serveur ou GPU loué au mois.",
    hours_month: "Un mois compte 730 heures.", purchase: "Carte ou machine complète.", life_years: "Après, il faut la remplacer.", power_w: "Consommation mesurée en marche.",
    power_price: "Dans votre devise.", setup_hours: "Installation, essais, réglages.", admin_hours: "Mises à jour, pannes, surveillance.",
    data_ok: "À lire sur la fiche de l'outil, « Règle sur les données ».", memory_need: "Celle que demande le modèle, avec sa taille de contexte.",
    quality: "Sur vos cas à vous, jamais sur un classement public.", source: "L'adresse de la page où vous avez lu le prix.", price_date: "Un prix de plus de 90 jours est à revérifier.",
    fx: "Combien vaut une unité de la devise du fournisseur, dans la vôtre. Vide : même devise.", skill: "Un geste qu'on peut voir, pas un sujet.",
    trained: "Celles qui font l'étape seules, sans aide.", title: "",
    leaves: "Un morceau ne sort que s'il ne sert à rien seul : ni équation, ni plan d'ensemble, ni client.", pace: "Une version montrée au client chaque semaine, par exemple.",
    borrows: "Des gens, des essais passés, vos produits comme référence.", skips: "Les vagues, les marges et les habitudes du reste de l'entreprise.",
    fences: "Ce que même cette équipe ne fait pas : donner les données d'un client, livrer un résultat non prouvé…",
    benefits: "Pour les employés, pour les clients, en temps, en argent. Un montant se note dans « Gains », lié à ce projet pilote.",
    horizon: "Quand il se fait vraiment sentir chez vous.", if_nothing: "Dans un an, dans trois ans : qui part, que perd-on ?", opening: "Le même vent pousse aussi : ce que l'entreprise peut y gagner.",
    question: "Une question ouverte attend sa réponse : laissez « Ce qu'on sait » vide.", text: "Un fait par ligne de la liste, avec son chiffre s'il y en a un.", level: "Dit ou mesuré chez vous, lu à la source, ou seulement supposé.",
    "facts.source": "Un titre, un organisme, un rôle ; pas le nom d'une personne sans son accord.", url: "Pour que quelqu'un d'autre puisse la relire.",
    tooling: "Logiciels, modèles d'IA, scripts : d'abord ceux que l'entreprise a déjà.", hardware: "Poste, serveur ou GPU : déjà là, à louer ou à acheter." };
  const MARKS = { benefits: "F0.5.0-benefits", tooling: "F0.5.0-tooling", hardware: "F0.5.0-hardware" };  // the repère [new] of a field
  const SCALE = { employee_effect: "effects", customer_effect: "effects", effort: "efforts" };
  const FIT = /^fit_/;
  const WORDS = { probability: ["Rare", "Peu probable", "Possible", "Probable", "Presque certain"], impact: ["Négligeable", "Faible", "Modéré", "Grave", "Critique"] };
  WORDS.residual_p = WORDS.probability;
  WORDS.residual_i = WORDS.impact;
  const LEGEND = { severity: "severity", occurrence: "occurrence", detection: "detection", after_o: "occurrence", after_d: "detection" };

  const name = (r) => r.name || r.title || r.failure_mode || r.comment || r.question || r.text || r.date || "";
  H.name = name;
  H.item = (ui) => (ui.sel && ui.sel.id ? ui.m[ui.sel.table].find((r) => r.id === ui.sel.id) : null);

  /* ---------- advice ---------- */
  const LEVELS = { stop: ["À régler", "risk"], do: ["À faire", "wrench"], tip: ["À regarder", "innovate"], ok: ["Tout va bien", "happy"] };
  H.advice = function (ui, list) {
    return el("ul", { class: "hf-advice", "aria-label": "Conseils" }, list.map((a) => el("li", { class: "hf-tip hf-tip-" + a.level },
      el("span", { class: "hf-tip-level" }, H.picto(LEVELS[a.level][1]), el("span", null, LEVELS[a.level][0])),
      ui.view === "overview" && a.phase ? el("span", { class: "hf-tip-phase" }, H.picto(ui.m.labels.site[a.phase - 1].key, "s"), el("span", null, a.phase + " · " + ui.m.labels.site[a.phase - 1].short)) : null, el("span", { class: "hf-tip-text" }, a.text),
      a.level === "ok" || (!a.focus && a.page === ui.view && !(H.settle[a.page])) ? null : el("button", { type: "button", class: "btn btn-small", onclick: () => {
        if (a.focus) ui.go(a.focus);
        else if (a.page !== ui.view) location.hash = H.href(ui.ctx, a.page);
        else H.settle[a.page](ui);
      } }, "Y aller"))));
  };
  H.settle = { strategy: (ui) => ui.open("settings"), options: (ui) => ui.open("options"), training: (ui) => ui.open("trainings"), overview: (ui) => ui.open("settings"), gains: (ui) => ui.open("settings"), pulse: (ui) => ui.open("pulses"), pilots: (ui) => ui.open("pilots"),
    risks: (ui) => ui.open("risks"), tree: (ui) => ui.open("processes"),
    challenges: (ui) => ui.open("challenges") };

  /* ---------- small marks ---------- */
  H.isAi = (tool) => ["assistant", "agent"].includes(tool.kind);
  H.code = (r) => el("span", { class: "hf-code", "data-focus": r.code }, r.code);
  H.toolChips = (m, ids, ui) => ids.map((id) => m.tools.find((t) => t.id === id)).filter(Boolean).map((t) => H.token(ui, t));
  const CONTROL = { none: "neutral", todo: "warn", failed: "danger", passed: "ok" };
  H.control = (m, r) => (r.control === "none" && !r.high ? el("span", { class: "muted" }, "—") : el("span", { class: "hf-guard" }, H.picto(H.drawn("control", r.control)), DA.badge(m.labels.control[r.control], r.control === "none" ? "danger" : CONTROL[r.control])));
  H.score = (r) => (r.score ? el("span", { class: "hf-score hf-lv-" + r.level.key }, String(r.score), " · ", el("span", null, r.level.label)) : el("span", { class: "muted" }, "—"));
  H.ap = (v) => (v ? el("span", { class: "hf-score hf-ap-" + v }, v) : el("span", { class: "muted" }, "—"));
  H.wave = (m, step) => { const w = m.waves.find((x) => x.id === step.wave_id); return w ? el("span", { class: "badge badge-" + ({ active: "info", done: "ok" }[w.status] || "neutral"), "data-tip": m.labels.wave_statuses[w.status] }, w.code) : null; };
  H.tile = (label, value, sub, tone, tip, picto) => el("div", { class: "hf-tile" + (tone ? " hf-tone-" + tone : "") + (picto ? " hf-tile-drawn" : ""), "data-tip": tip || null }, picto ? H.picto(picto, "xl") : null,
    el("div", { class: "hf-tile-words" }, el("span", { class: "hf-tile-label" }, label), el("strong", { class: "hf-tile-value" }, value), el("span", { class: "hf-tile-sub" }, sub)));
  /* 0.7.3 (D-F-054): a total says what it leaves out, under its figure -- « 1 activité chiffrée sur 4 », « sans le coût de O-2 », « 12 h sans taux horaire » */
  H.counted = (known, total) => (known >= total ? null : known + (known > 1 ? " activités chiffrées sur " : " activité chiffrée sur ") + total);
  H.unpaid = (codes) => (codes.length ? "sans le coût de " + codes.slice(0, 4).join(", ") + (codes.length > 4 ? "…" : "") : null);
  H.lacks = (...texts) => texts.filter(Boolean).map((text) => el("span", { class: "hf-lack" }, text));
  H.table = function (heads, rows) {  // a column of numbers has its title on the right too
    const node = DA.table(heads, rows);
    const first = rows.find((r) => r.children.length === heads.length);
    if (first) node.querySelectorAll("thead th").forEach((th, i) => { if (first.children[i].classList.contains("hf-n")) th.classList.add("hf-n"); });
    return node;
  };
  H.rowOpen = function (node, go) {  // a table row that opens something: mouse and keyboard
    node.classList.add("hf-row");
    node.tabIndex = 0;
    node.addEventListener("click", go);
    node.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && ev.target === node) go(); });
    return node;
  };
  H.add = (ui, table, preset, label) => (ui.editable ? el("button", { type: "button", class: "btn btn-small", onclick: () => ui.open(table, null, preset) }, "＋ ", el("span", null, label || NEW[table])) : null);

  /* ---------- the fields ---------- */
  function choose(list, value, empty) {
    const node = el("select", null, empty === null ? null : el("option", { value: "" }, empty || "—"),
      list.map(([k, label]) => el("option", { value: String(k), selected: String(k) === String(value === null || value === undefined ? "" : value) }, label)));
    return { node, get: () => node.value };
  }

  function picker(ui, table, value) {
    let ids = (value || []).slice();
    const coded = (r) => (table === "tools" ? r.name : r.code + " · " + name(r)), [, more, none] = LISTS[table];
    const box = el("div", { class: "hf-picker" });
    const show = () => {
      DA.clear(box);
      ids.forEach((id) => {
        const t = ui.m[table].find((x) => x.id === id);
        if (t) box.append(el("span", { class: "hf-chip" }, coded(t), el("button", { type: "button", class: "hf-x", "aria-label": "Retirer : " + name(t), onclick: () => { ids = ids.filter((x) => x !== id); show(); changed(); } }, "×")));
      });
      const rest = ui.m[table].filter((t) => !ids.includes(t.id) && t.status !== "dropped");
      const add = el("select", { "aria-label": more.replace("…", "") }, el("option", { value: "" }, rest.length ? more : none), rest.map((t) => el("option", { value: String(t.id) }, coded(t))));
      add.addEventListener("change", () => { if (add.value) { ids.push(Number(add.value)); show(); changed(); } });
      box.append(add);
    };
    const changed = () => box.dispatchEvent(new Event("input", { bubbles: true }));
    show();
    return { node: box, get: () => ids };
  }

  function yesNo(value, answers) {
    let v = value;
    const box = el("div", { class: "hf-yesno", role: "group" });
    (answers || [[1, "Oui"], [0, "Non"], [null, "?"]]).forEach(([k, label]) => box.append(el("button", { type: "button", class: "btn btn-small", "aria-pressed": String(v === k), onclick: (ev) => {
      v = k;
      box.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === ev.currentTarget)));
      box.dispatchEvent(new Event("input", { bubbles: true }));
    } }, label)));
    return { node: box, get: () => v };
  }

  /* the person in charge who is no longer a member stays named and chosen, until somebody takes the work: an unrelated change never wipes them out */
  function person(members, value, known) {
    const c = choose(members.map((u) => [u.id, u.display_name]), value, "Personne encore");
    if (value && !members.some((u) => String(u.id) === String(value))) c.node.append(el("option", { value: String(value), selected: true }, known || "#" + value, " · ", "n'est plus membre"));
    return c;
  }

  function control(ui, table, key, value, start) {
    const m = ui.m, f = m.fields[table][key];
    if (!f) return picker(ui, LISTS[key] ? key : "tools", value);
    if (/^q[1-5]$/.test(key)) return yesNo(value === undefined ? null : value);
    if (FIT.test(key)) return yesNo(value === undefined ? null : value, H.fitAnswers(m));
    if (f.kind === "enum") return choose(f.options.filter(([k]) => k !== ""), value, f.options.some(([k]) => k === "") ? (f.options.find(([k]) => k === "")[1]) : null);
    if (SCALE[key]) return choose(Object.entries(m.labels[SCALE[key]]).sort((a, b) => a[0] - b[0]), value, "Pas encore estimé");
    if (key === "force") return choose(Object.entries(m.labels.forces).sort((a, b) => b[0] - a[0]).map(([k, word]) => [k, k + " · " + word + " : " + m.labels.force_means[k]]), value, "Pas encore jugée");
    if (WORDS[key]) return choose(WORDS[key].map((w, i) => [i + 1, (i + 1) + " · " + w]), value, "—");
    if (LEGEND[key]) {
      const bands = m.legend.scales[LEGEND[key]];
      return choose(Array.from({ length: 10 }, (_, i) => 10 - i).map((n) => [n, n + " · " + bands.find((b) => n >= b.range[0] && n <= b.range[1]).text]), value, "—");
    }
    if (f.kind === "user") return person(m.members, value, start.owner_name);
    if (f.kind === "ref") return choose(m[f.ref].map((r) => [r.id, r.code + " · " + name(r)]), value, f.required ? "— choisir —" : "—");
    if (f.kind === "bool") {
      const box = el("input", { type: "checkbox", checked: !!value });
      return { node: box, get: () => (box.checked ? 1 : 0), inline: true };
    }
    if (f.kind === "long") {
      const area = el("textarea", { rows: 3, maxlength: f.limit }, value || "");
      return { node: area, get: () => area.value };
    }
    const number = f.kind === "num" || f.kind === "int";
    const input = el("input", { type: f.kind === "date" ? "date" : "text", inputmode: number ? "decimal" : null, maxlength: f.limit || null, autocomplete: "off",
      value: value === null || value === undefined ? "" : number ? String(value).replace(".", ",") : String(value) });
    if (key === "area") {
      const id = "hf-areas";
      input.setAttribute("list", id);
      const seen = Array.from(new Set(m.labels.areas.concat(m.processes.map((p) => p.area)).filter(Boolean)));
      return { node: el("span", null, input, el("datalist", { id }, seen.map((a) => el("option", { value: a })))), get: () => input.value };
    }
    return { node: input, get: () => input.value.trim() };
  }

  const same = (a, b) => JSON.stringify(a === null || a === undefined ? "" : Array.isArray(a) ? a : String(a)) === JSON.stringify(b === null || b === undefined ? "" : Array.isArray(b) ? b : String(b));

  /* « 2,50 » in the form is the 2.5 of the server: an untouched figure never leaves, it would wipe out the correction of a colleague (0.7.3, FGB-8) */
  const figure = (v) => { const text = String(v === null || v === undefined ? "" : v).replace(/\s/g, "").replace(",", "."); return text === "" || Number.isNaN(Number(text)) ? text : Number(text); };
  H.unchanged = (kind, typed, kept) => (kind === "num" || kind === "int" ? figure(typed) === figure(kept) : same(typed, kept));

  /* 0.7.4: what the open card holds that the server does not have yet, in words */
  H.typed = function (ui) {
    if (!ui.sel || !ui.draft) return [];
    const { table, id, preset } = ui.sel, known = (key) => ui.m.fields[table][key] || {};
    const start = Object.assign({}, preset, table === "settings" ? ui.m.settings : id ? H.item(ui) : null);
    return Object.entries(ui.draft.values).filter(([key, v]) => !H.unchanged(known(key).kind, v, start[key]))
      .map(([key, v]) => (typeof v === "string" && v && !["enum", "ref", "user"].includes(known(key).kind) ? v : known(key).label || "Avec quels outils"));
  };

  /* the form of an artefact: only what changed leaves for the server */
  H.form = function (ui, table, item, preset) {
    const start = Object.assign({}, preset, item || {});
    const id = item ? item.id : null;
    if (!ui.draft || ui.draft.table !== table || ui.draft.id !== id) ui.draft = { table, id, values: {} };
    const draft = ui.draft.values;
    const gets = {};
    const label = (key) => (ui.m.fields[table][key] ? ui.m.fields[table][key].label : LISTS[key] ? LISTS[key][0] : "Avec quels outils");
    const row = (keys) => el("div", { class: "hf-fields" }, keys.map((key) => {
      const c = control(ui, table, key, key in draft ? draft[key] : start[key], start);
      gets[key] = c.get;
      if (c.node.matches("select")) c.node.dataset.key = key;
      c.node.addEventListener(c.node.matches("select, input[type=checkbox]") ? "change" : "input", () => { draft[key] = c.get(); });
      const q = /^q([1-5])$/.exec(key);
      const text = q ? ui.m.labels.questions[Number(q[1]) - 1] : FIT.test(key) ? ui.m.labels.fit.find((f) => f[0] === key)[2] : label(key);
      if (c.inline) return el("label", { class: "check" }, c.node, " ", el("span", null, text));
      if (c.node.tagName === "DIV") return el("div", { class: "field", role: "group", "aria-label": text }, el("span", { class: "field-label" }, text), c.node);
      if (MARKS[key]) c.node.dataset.new = MARKS[key];
      return DA.field(text, c.node, HINTS[table + "." + key] || HINTS[key] || null);
    }));
    const groups = LAYOUT[table].map(([legend, rows, closed], i) => {
      const inside = rows.map(row);
      if (!legend) return el("div", { class: "hf-group" }, inside);
      return el("details", { class: "hf-group", open: !closed && (!H.open[table] || H.open[table](i, Object.assign({}, start, draft))) }, el("summary", null, legend), inside);
    });
    const place = table === "options" ? groups[0].querySelector("select[data-key=place]") : null;  // the place chosen opens its own prices
    if (place) place.addEventListener("change", () => groups.forEach((g, i) => { if (i >= 1 && i <= 3) g.open = H.open.options(i, { place: place.value }); }));
    const apart = table === "pilots" ? groups[2].querySelector("input[type=checkbox]") : null;
    if (apart) apart.addEventListener("change", () => { groups[3].open = apart.checked; });
    const form = el("form", { class: "form hf-form", novalidate: "" }, groups,
      ui.editable ? el("div", { class: "form-actions" }, el("button", { type: "submit", class: "btn btn-primary btn-small" }, id || table === "settings" ? "Enregistrer" : "Ajouter")) : null);
    if (!ui.editable) form.querySelectorAll("input, select, textarea, button").forEach((n) => { n.disabled = true; });
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const body = {};
      Object.entries(gets).forEach(([key, get]) => { const v = get(); if (!item || !H.unchanged((ui.m.fields[table][key] || {}).kind, v, item[key])) body[key] = v; });
      if (item && !Object.keys(body).length) { DA.toast("Rien n'a changé.", "info"); return; }
      const res = table === "settings" ? await ui.run("put", "/settings", body, "Enregistré.")
        : id ? await ui.run("patch", "/" + table + "/" + id, body, "Enregistré.") : await ui.run("post", "/" + table, body, "Ajouté.");
      if (!res) return;
      ui.draft = null;
      if (table === "settings") ui.sel = null;
      else if (res.created) ui.sel = { table, id: res.created, preset: {} };
    });
    return form;
  };

  /* 0.6.0 (D-F-037): what this comes from in Diamond, when it was born there -- one line for every kind of card */
  const origin = (ui, item) => (item && item.diamond && item.diamond.length ? el("p", { class: "hf-origin muted", "data-new": "F0.6.0-origin" }, el("span", null, "Vient de Diamond : "), item.diamond.map((d, i) => [i ? " · " : null,
    d.code ? el("a", { class: "hf-code", href: DA.xref.href(ui.ctx.key, d.code, "diamond") }, d.code) : null, d.text && d.text !== name(item) ? " " + d.text : null]).flat(2)) : null);

  /* ---------- the panel ---------- */
  H.EXTRA = {};  // table -> (ui, item) => nodes under the form: risks.js, pilots.js, tree.js add theirs
  H.panel = function (ui) {
    const { table, id, preset } = ui.sel;
    const item = table === "settings" ? ui.m.settings : H.item(ui);
    if (id && !item) { ui.sel = null; return null; }
    if (!id && table !== "settings" && !ui.editable) return null;
    const title = table === "settings" ? "Réglages" : item ? null : NEW[table];
    const tools = [];
    if (id && ui.editable) {
      const act = (path, said, body) => ui.run("post", "/" + table + "/" + id + path, body, said);
      if (["processes", "steps", "activities"].includes(table)) {
        tools.push(el("button", { type: "button", class: "btn btn-small", "aria-label": "Monter", "data-tip": "Monter", onclick: () => act("/move", null, { direction: "up" }) }, "↑"),
          el("button", { type: "button", class: "btn btn-small", "aria-label": "Descendre", "data-tip": "Descendre", onclick: () => act("/move", null, { direction: "down" }) }, "↓"));
      }
      if (table === "processes") tools.push(el("button", { type: "button", class: "btn btn-small", "data-tip": "Copie ses étapes, ses activités et ses outils : un cadre de départ", onclick: async () => {
        if (!ui.leave()) return;
        const res = await act("/duplicate", "Processus dupliqué.");
        if (res) ui.sel = { table, id: res.created, preset: {} };
      } }, "Dupliquer"));
      tools.push(el("button", { type: "button", class: "btn btn-small", onclick: async () => {
        if (!ui.leave()) return;
        const code = item.code;
        const res = await act("/archive", () => code + " archivé. Il se restaure dans « Archives ».");
        if (res) ui.sel = null;
      } }, "Archiver"));
    }
    const panel = el("aside", { class: "hf-panel", "aria-label": "Fiche" },
      el("div", { class: "hf-panel-head" }, item && item.code ? H.code(item) : null, title ? el("strong", null, title) : null, el("span", { class: "hf-grow" }), tools,
        el("button", { type: "button", class: "icon-btn", "aria-label": "Fermer la fiche", onclick: () => ui.close() }, "×")),
      origin(ui, item),
      H.form(ui, table, table === "settings" || id ? item : null, preset),
      id && H.EXTRA[table] ? H.EXTRA[table](ui, item) : null);
    panel.addEventListener("keydown", (ev) => { if (ev.key === "Escape") { ev.stopPropagation(); ui.close(); } });
    return panel;
  };

  /* 0.2.0 (D-F-019): a figure is « prouvé » in Testing only -- its measure there, or the button that opens one ready to fill */
  H.measure = function (ui, kind, item, label) {
    const p = kind === "lead" ? item.lead_proof : item.proof;
    const to = (code) => "#/testing/" + ui.ctx.key + "/measures/" + code;
    if (p) {
      const closed = p.state === "closed", unit = p.unit ? " " + p.unit : "";
      return el("p", { class: "hf-proof" }, el("a", { class: "hf-code", href: to(p.code) }, p.code), " ", DA.badge(closed && !p.proves ? "Sans avant" : closed ? (p.verdict === "passed" ? "Prouvé" : "Sous la promesse") : "Mesure en cours", closed && p.proves ? (p.verdict === "passed" ? "ok" : "danger") : "warn"), " ",
        closed ? el("span", null, p.compare ? H.num(p.before) + " → " : "", H.num(p.after) + unit) : el("span", { class: "muted" }, p.compare ? el("span", null, String(p.runs[0]), " fois avant, ", String(p.runs[1]), " après") : el("span", null, String(p.runs[1]), " fois")));
    }
    return H.guarded(ui, el("button", { type: "button", class: "btn btn-small", "data-new": "F0.2.0-measure", onclick: async () => {
      try { location.hash = to((await DA.api.post("/api/testing/measures?space=" + ui.ctx.key, { kind, target: item.id })).code); } catch (err) { DA.toast(err.message, "error"); }
    } }, label || "Mesurer dans Testing"));
  };
  /* the value in force of a figure that Testing can prove: the proven one when a person has concluded, else the one noted here */
  H.real = (ui, r, show) => (r.real === null || r.real === undefined ? el("span", { class: "muted" }, "—") : el("span", null, show(r.real), r.proof && r.proof.state === "closed"
    ? el("a", { class: "hf-real", href: "#/testing/" + ui.ctx.key + "/measures/" + r.proof.code, onclick: (ev) => ev.stopPropagation() }, r.proof.code) : null));
  H.fitAnswers = (m) => Object.entries(m.labels.fit_answers).map(([k, label]) => [Number(k), label]).sort((a, b) => b[0] - a[0]).concat([[null, "?"]]);

  /* the follow-up of an artefact in Agile: a real ticket, its status read back here */
  H.ticket = function (ui, table, item) {
    if (item.ticket) return el("p", { class: "hf-ticket" }, el("span", null, "Suivi dans Agile : "), el("a", { href: item.ticket.href }, item.ticket.key), " · ", el("span", null, item.ticket.status));
    return H.guarded(ui, el("button", { type: "button", class: "btn btn-small", onclick: () => ui.run("post", "/" + table + "/" + item.id + "/track", {}, "Ticket créé dans Agile.") }, "Suivre dans Agile"));
  };

  H.archives = async function (ui) {
    let res;
    try { res = await DA.api.get(H.base(ui.ctx) + "/archives"); } catch (err) { DA.toast(err.message, "error"); return; }
    let close = () => {};
    const rows = res.archives.map((r) => el("tr", null, el("td", { class: "hf-code" }, r.code), el("td", null, r.what), el("td", null, r.title || "—"),
      el("td", null, H.guarded(ui, el("button", { type: "button", class: "btn btn-small", onclick: async () => { if (await ui.run("post", "/" + r.table + "/" + r.id + "/restore", {}, r.code + " restauré.")) close(); } }, "Restaurer")))));
    close = DA.modal("Archives", el("div", null, el("p", { class: "muted" }, "Rien ne se supprime : tout ce qui est archivé se restaure, avec son code."),
      rows.length ? DA.table(["Code", "Quoi", "Nom", ""], rows) : el("p", null, "Rien d'archivé.")));
  };
})();
