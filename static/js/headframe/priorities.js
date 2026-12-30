/* Headframe · « Priorités et vagues » (0.1.0, JP: work by functional priority, according to the possible gains, not all at once).
   First the functions of the company, best first; then the steps; then the waves, one under way at a time. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const PARTS = [["time", "Temps", "w_time"], ["money", "Argent", "w_money"], ["employees", "Employés", "w_employees"], ["customers", "Clients", "w_customers"]];

  function areas(ui) {
    const m = ui.m, top = Math.max(...m.areas.map((a) => a.priority), 0) || 1, first = m.waves.some((w) => w.steps.length) ? "la suivante" : "à faire en premier";
    if (!m.areas.length) return el("p", { class: "muted" }, "Donnez un effort (1 à 5) aux étapes : l'ordre des fonctions apparaîtra ici.");
    return el("ol", { class: "hf-rank" }, m.areas.map((a, i) => {
      const bar = el("span", { class: "hf-rank-bar" });
      bar.style.width = (100 * a.priority / top).toFixed(1) + "%";
      return el("li", { class: i === 0 ? "hf-first" : "" }, el("div", { class: "hf-rank-name" }, el("strong", null, a.area), i === 0 ? el("span", { class: "hf-fact" }, first) : null),
        el("div", { class: "hf-rank-track" }, bar, el("span", { class: "hf-rank-n" }, H.num(a.priority))),
        el("div", { class: "hf-rank-sub muted" }, el("span", null, a.steps.length + " étape(s) hors vague"), a.hours_year ? el("span", null, H.num(a.hours_year, 0), " h par an") : null, a.money_year ? el("span", { "data-tip": "Gains notés, moins le coût des outils. Le temps libéré n'y est pas compté." }, H.money(m, a.money_year), " par an, outils payés") : null),
        ui.editable ? el("button", { type: "button", class: "btn btn-small" + (i === 0 ? " btn-primary" : ""), onclick: () => ui.run("post", "/waves/suggest", { area: a.area }, (r) => "Vague proposée : " + r.placed.join(", ") + ".") }, "Proposer une vague") : null);
    }));
  }

  function value(m, e) {
    const text = PARTS.map(([k, label]) => label + " " + H.num(e.parts[k])).join(" · ");
    const bar = el("span", { class: "hf-mini-bar" });
    bar.style.width = Math.max(0, Math.min(100, e.value)) + "%";
    return el("td", { class: "hf-value", "data-tip": text }, el("span", { class: "hf-mini" }, bar), el("span", null, H.num(e.value, 0)));
  }

  function wavePicker(ui, e) {
    const m = ui.m;
    if (!ui.editable) return H.wave(m, e) || "—";
    const pick = el("select", { "aria-label": "Vague de " + e.code }, el("option", { value: "" }, "—"), m.waves.filter((w) => w.status !== "done" || w.id === e.wave_id).map((w) => el("option", { value: String(w.id), selected: w.id === e.wave_id }, w.code)));
    pick.addEventListener("click", (ev) => ev.stopPropagation());
    pick.addEventListener("change", () => ui.run("put", "/steps/" + e.id + "/wave", { wave_id: pick.value ? Number(pick.value) : null }));
    return pick;
  }

  function steps(ui) {
    const m = ui.m, compact = !!ui.sel;
    const list = m.steps.slice().sort((a, b) => (b.priority === null ? -1 : b.priority) - (a.priority === null ? -1 : a.priority) || a.number - b.number);
    const heads = ["Rang", "Étape", compact ? null : "Fonction", compact ? null : "Heures par an", compact ? null : "Argent par an", "Valeur", "Effort", "Priorité", "Vague"].filter(Boolean);
    let rank = 0;
    return H.table(heads, list.map((e) => H.rowOpen(el("tr", { class: ui.sel && ui.sel.table === "steps" && ui.sel.id === e.id ? "hf-sel" : "" }, el("td", { class: "hf-n" }, e.priority === null ? "—" : String(++rank)),
      el("td", null, H.code(e), " ", e.name), compact ? null : el("td", null, e.area), compact ? null : el("td", { class: "hf-n" }, H.num(e.hours_year, 0)), compact ? null : el("td", { class: "hf-n" }, H.money(m, e.money_year)), value(m, e),
      el("td", null, e.effort ? el("span", { "data-tip": m.labels.efforts[e.effort] }, String(e.effort)) : el("span", { class: "hf-missing" }, "à estimer")), el("td", { class: "hf-n" }, el("strong", null, H.num(e.priority))), el("td", null, wavePicker(ui, e))), () => ui.open("steps", e.id))));
  }

  /* ---------- waves ---------- */
  function finish(ui, w) {
    if (!w.open_risks.length) { ui.run("put", "/waves/" + w.id + "/status", { status: "done" }, w.code + " terminée."); return; }
    const why = el("textarea", { rows: 3, maxlength: 2000 });
    let close = () => {};
    const go = async () => { if (await ui.run("put", "/waves/" + w.id + "/status", { status: "done", note: why.value }, w.code + " terminée.")) close(); };
    close = DA.modal("Terminer " + w.code, el("div", { class: "form" }, el("p", null, el("strong", null, "Risques élevés sans essai réussi : "), w.open_risks.join(", "), "."),
      el("p", { class: "muted" }, "La bonne suite est de réussir l'essai. Si vous terminez quand même, écrivez pourquoi : la raison reste avec la vague."),
      DA.field("Pourquoi terminer sans la preuve", why), el("div", { class: "form-actions" }, el("button", { type: "button", class: "btn btn-primary", onclick: go }, "Terminer avec cette raison"),
        el("a", { class: "btn", href: H.href(ui.ctx, w.open_risks[0].startsWith("R-") ? "risks" : "fmea", w.open_risks[0]), onclick: () => close() }, "Voir le risque"))));
  }

  function card(ui, w) {
    const m = ui.m, inside = m.steps.filter((e) => e.wave_id === w.id);
    const set = (status, said) => ui.run("put", "/waves/" + w.id + "/status", { status }, said);
    const hours = inside.reduce((n, e) => n + (e.hours_year || 0), 0);
    return el("article", { class: "hf-wave hf-wave-" + w.status + (ui.sel && ui.sel.table === "waves" && ui.sel.id === w.id ? " hf-sel" : "") },
      el("header", null, H.code(w), el("strong", null, w.name), w.late ? DA.badge("Date dépassée", "warn") : null),
      w.goal ? el("p", { class: "muted" }, w.goal) : null,
      inside.length ? el("ul", { class: "hf-plain" }, inside.map((e) => el("li", null, H.code(e), " ", e.name))) : el("p", { class: "muted" }, "Aucune étape : choisissez-la dans le tableau."),
      el("p", { class: "hf-wave-facts muted" }, w.start_date || w.end_date ? el("span", null, H.date(w.start_date), " → ", H.date(w.end_date)) : null, hours ? el("span", null, H.num(hours, 0), " h par an") : null,
        w.open_risks.length ? el("span", { class: "hf-missing" }, w.open_risks.length + " risque(s) élevé(s) sans preuve") : null),
      w.closing_note ? el("p", { class: "hf-note" }, el("strong", null, "Terminée malgré un risque : "), w.closing_note) : null,
      ui.editable ? el("div", { class: "hf-wave-actions" }, w.status === "planned" ? el("button", { type: "button", class: "btn btn-small btn-primary", onclick: () => set("active", w.code + " démarrée.") }, "Démarrer") : null,
        w.status === "active" ? [el("button", { type: "button", class: "btn btn-small btn-primary", onclick: () => finish(ui, w) }, "Terminer"), el("button", { type: "button", class: "btn btn-small", onclick: () => set("planned", w.code + " remise à plus tard.") }, "Remettre à plus tard")] : null,
        el("button", { type: "button", class: "btn btn-small", onclick: () => ui.open("waves", w.id) }, "Modifier")) : null);
  }

  function board(ui) {
    const m = ui.m;
    return el("div", { class: "hf-board" }, ["active", "planned", "done"].map((s) => {
      const list = m.waves.filter((w) => w.status === s);
      return el("section", { class: "hf-col" }, el("h3", null, { active: "En cours : une seule à la fois", planned: "Prévues", done: "Terminées" }[s]), list.map((w) => card(ui, w)),
        list.length ? null : el("p", { class: "muted" }, { active: "Aucune vague en cours.", planned: "Aucune vague prévue.", done: "Aucune encore." }[s]));
    }));
  }

  /* 0.3.0 (D-F-027): the teams apart do not wait for the waves; they are said here, so that nobody looks for them in the columns */
  function apart(ui) {
    const list = ui.m.pilots.filter((p) => p.apart);
    return list.length ? el("section", { class: "hf-apart" }, el("h2", { "data-new": "F0.3.0-apart" }, "À côté des vagues"), el("p", { class: "muted" }, "Une équipe à part bâtit la suite sans attendre son tour. Elle a son rythme et ses clôtures."),
      list.map((p) => el("article", { class: "hf-fence" }, el("header", null, el("a", { class: "hf-code", href: H.href(ui.ctx, "pilots", p.code) }, p.code), el("strong", null, p.name), DA.badge(ui.m.labels.stages[p.stage], "neutral")),
        el("dl", { class: "hf-facts" }, [["Équipe", p.team], ["Rythme", p.pace], ["Clôtures", p.fences]].filter(([, v]) => v).flatMap(([k, v]) => [el("dt", null, k), el("dd", null, v)]))))) : null;
  }

  function weights(ui) {
    const s = ui.m.settings;
    const input = (k) => el("input", { type: "text", inputmode: "numeric", value: String(s[k]), maxlength: 3 });
    const fields = PARTS.map(([, label, k]) => [k, label, input(k)]).concat([["wave_limit", "Étapes par vague (conseil)", input("wave_limit")]]);
    const form = el("form", { class: "form" }, el("div", { class: "hf-fields hf-fields-5" }, fields.map(([, label, node]) => DA.field(label, node))),
      ui.editable ? el("div", { class: "form-actions" }, el("button", { type: "submit", class: "btn btn-small" }, "Enregistrer les poids")) : null);
    form.addEventListener("submit", (ev) => { ev.preventDefault(); ui.run("put", "/settings", Object.fromEntries(fields.map(([k, , node]) => [k, node.value])), "Classement refait."); });
    const box = el("details", { class: "hf-group", open: !!ui.memo.weights }, el("summary", null, "Comment ce classement se calcule"),
      el("p", null, "Valeur = temps, argent, effet sur les employés et effet sur les clients, chacun rapporté à la meilleure étape, selon ces poids. Priorité = valeur ÷ effort. "
        + "C'est le principe du WSJF ; les poids sont un choix maison : changez-les pour votre entreprise."),
      el("p", null, "Une fonction est classée sur sa prochaine vague : ses meilleures étapes hors vague, leur valeur ÷ leur effort."), form);
    box.addEventListener("toggle", () => { ui.memo.weights = box.open; });
    return box;
  }

  H.page("priorities", {
    title: "Priorités et vagues",
    lead: "Une fonction à la fois, la plus rentable d'abord. Une vague change quelques étapes, se mesure, se termine ; puis on choisit la suivante.",
    tables: ["waves", "steps"],
    actions: (ui) => [ui.m.steps.length ? el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/priorities.csv", download: "" }, "Exporter (.csv)") : null, H.guarded(ui, el("button", { type: "button", class: "btn btn-small", onclick: () => ui.open("waves") }, H.NEW.waves))],
    draw(ui) {
      if (!ui.m.steps.length) return DA.spaces.startHere("Rien à classer encore", "Le classement compare des étapes : ajoutez d'abord un processus.", [["Aller à l'arbre", H.href(ui.ctx, "tree"), true]]);
      const chosen = ui.m.steps.every((e) => e.wave_id);  // nothing left to choose
      return [el("section", null, el("h2", null, "Les vagues"), board(ui)), apart(ui), chosen ? null : el("section", null, el("h2", null, "Par quelle fonction continuer"), areas(ui)),
        el("section", null, el("h2", null, "Toutes les étapes, dans l'ordre"), steps(ui)), weights(ui)];
    },
  });
})();
