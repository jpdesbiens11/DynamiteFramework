/* Forge · « Priorités et vagues » (0.1.0, JP: work by functional priority, according to the possible gains, not all at once; drawn in 0.6.0, D-F-038).
   The waves are a staircase, the first one on the ground, one under way at a time; beside it, behind its fence, the team apart that does not wait.
   Then the functions of the company, best first; then every step, with what its value is made of. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const PARTS = [["time", "Temps libéré", "w_time", "hours"], ["money", "Argent gagné", "w_money", "money"], ["employees", "Employés", "w_employees", "employee"], ["customers", "Clients", "w_customers", "customer"]];
  const FIRST = 12;  // the best steps; the others wait behind a click

  /* ---------- by which function to go on ---------- */
  function areas(ui) {
    const m = ui.m, top = Math.max(...m.areas.map((a) => a.priority), 0) || 1, first = m.waves.some((w) => w.steps.length) ? "la suivante" : "à faire en premier";
    if (!m.areas.length) return el("p", { class: "muted" }, "Donnez aux étapes un effort (1 à 5), et leurs heures ou leur argent : l'ordre des fonctions apparaîtra ici.");
    return el("ol", { class: "hf-podium hf-sheet" }, m.areas.map((a, i) => {
      const bar = el("span", { class: "hf-podium-bar" });
      const unpaid = H.unpaid([...new Set(m.steps.filter((e) => a.steps.includes(e.id)).flatMap((e) => e.tools_unpriced))]);
      bar.style.width = (100 * a.priority / top).toFixed(1) + "%";
      return el("li", { class: i === 0 ? "hf-podium-first" : "" }, el("span", { class: "hf-rank-medal", "aria-hidden": "true" }, String(i + 1)), H.picto(H.areaPicto(a.area), "xl"),
        el("div", { class: "hf-podium-words" }, el("div", null, el("strong", null, a.area), i === 0 ? el("span", { class: "hf-first" }, H.picto("flag", "s"), el("span", null, first)) : null),
          el("div", { class: "hf-podium-track" }, bar, el("strong", null, H.num(a.priority))),
          el("div", { class: "hf-podium-facts muted" }, H.sign("stairs", a.steps.length + " étape(s) hors vague", "s"), a.hours_year ? H.sign("hours", H.num(a.hours_year, 0) + " h par an", "s") : null,
            a.money_year ? el("span", { class: "hf-sign", "data-tip": "Gains notés, moins le coût des outils. Le temps libéré n'y est pas compté." }, H.picto("money", "s"), el("span", null, H.money(m, a.money_year), unpaid ? " par an" : " par an, outils payés"), H.lacks(unpaid)) : null)),
        ui.editable ? el("button", { type: "button", class: "btn btn-small" + (i === 0 ? " btn-primary" : ""), onclick: () => ui.run("post", "/waves/suggest", { area: a.area }, (r) => "Vague proposée : " + r.placed.join(", ") + ".") }, "Proposer une vague") : null);
    }));
  }

  /* ---------- every step: what its value is made of ---------- */
  const parts = (e) => el("span", { class: "hf-parts", role: "img", "aria-label": PARTS.map(([k, label]) => label + " " + H.num(e.parts[k])).join(" · "), "data-tip": PARTS.map(([k, label]) => label + " " + H.num(e.parts[k])).join(" · ") }, PARTS.map(([k], i) => {
    const part = el("span", { class: "hf-o-" + (i + 1) });
    part.style.width = Math.max(0, e.parts[k]) + "%";
    return e.parts[k] > 0 ? part : null;
  }));
  const partsKey = () => el("p", { class: "hf-parts-key" }, PARTS.map(([, label, , picto], i) => el("span", { class: "hf-sign hf-o-" + (i + 1) }, el("span", { class: "hf-swatch", "aria-hidden": "true" }), H.picto(picto, "s"), el("span", null, label))));

  function wavePicker(ui, e) {
    const m = ui.m;
    if (!ui.editable || e.wave_status === "done") return H.wave(m, e) || "—";  // what a finished wave changed is history: it is read, no longer chosen
    const pick = el("select", { "aria-label": "Vague de " + e.code }, el("option", { value: "" }, "—"), m.waves.filter((w) => w.status !== "done").map((w) => el("option", { value: String(w.id), selected: w.id === e.wave_id }, w.code)));
    pick.addEventListener("click", (ev) => ev.stopPropagation());
    pick.addEventListener("change", async () => {
      if (await ui.run("put", "/steps/" + e.id + "/wave", { wave_id: pick.value ? Number(pick.value) : null }) === null) pick.value = e.wave_id ? String(e.wave_id) : "";
    });
    return pick;
  }

  function steps(ui) {
    const m = ui.m, compact = !!ui.sel;
    const list = m.steps.slice().sort((a, b) => (b.priority === null ? -1 : b.priority) - (a.priority === null ? -1 : a.priority) || a.number - b.number), few = ui.memo.every || list.length <= FIRST + 3 ? list : list.slice(0, FIRST);
    const heads = ["Rang", "Étape", "Valeur", "Effort", "Priorité", compact ? null : "Heures par an", compact ? null : "Argent par an", "Vague"].filter(Boolean);
    let rank = 0;
    const node = H.table(heads, few.map((e) => H.rowOpen(el("tr", { class: ui.sel && ui.sel.table === "steps" && ui.sel.id === e.id ? "hf-sel" : "" }, el("td", null, e.priority === null ? "—" : el("span", { class: "hf-rank-medal hf-rank-small" }, String(++rank))),
      el("td", null, el("span", { class: "hf-step-of" }, H.mark(H.areaPicto(e.area), e.area), el("span", null, H.code(e), " ", e.name))), el("td", { class: "hf-value" }, e.value === null ? el("span", { class: "hf-missing" }, "à chiffrer") : [parts(e), el("span", null, H.num(e.value, 0))]),
      el("td", null, e.effort ? H.dots(e.effort, 5, m.labels.efforts[e.effort]) : el("span", { class: "hf-missing" }, "à estimer")), el("td", { class: "hf-n" }, el("strong", null, H.num(e.priority))), compact ? null : el("td", { class: "hf-n" }, H.num(e.hours_year, 0)),
      compact ? null : el("td", { class: "hf-n" }, H.money(m, e.money_year)), el("td", null, wavePicker(ui, e))), () => ui.open("steps", e.id))));
    node.classList.add("hf-ranked");
    return [partsKey(), node, few.length < list.length ? el("button", { type: "button", class: "btn btn-small", onclick: () => { ui.memo.every = true; ui.redraw(); } }, "Voir les " + (list.length - few.length) + " autres étapes") : null];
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

  const ORDER = ["done", "active", "planned"], SIGN = { done: ["proof", "Terminée"], active: ["works", "En cours"], planned: ["delay", "Prévue"] };

  function card(ui, w) {
    const m = ui.m, inside = m.steps.filter((e) => e.wave_id === w.id), [picto, word] = SIGN[w.status];
    const set = (status, said) => ui.run("put", "/waves/" + w.id + "/status", { status }, said);
    const hours = inside.reduce((n, e) => n + (e.hours_year || 0), 0);
    return H.opens(el("article", { class: "hf-stair-card" + (ui.sel && ui.sel.table === "waves" && ui.sel.id === w.id ? " hf-sel" : "") },
      el("header", null, H.picto(picto, "l"), el("div", null, el("span", { class: "hf-stair-state" }, el("span", null, word), " ", H.code(w), w.late ? [" ", DA.badge("Date dépassée", "warn")] : null), el("button", { type: "button", class: "hf-name-btn", onclick: () => ui.open("waves", w.id) }, w.name))),
      w.goal ? el("p", { class: "muted hf-stair-goal" }, w.goal) : null,
      inside.length ? el("ul", { class: "hf-plain hf-stair-steps" }, inside.map((e) => el("li", null, H.picto(H.areaPicto(e.area), "s"), el("span", null, el("a", { class: "hf-code", href: H.href(ui.ctx, "tree", e.code) }, e.code), " ", e.name)))) : el("p", { class: "muted" }, "Aucune étape : choisissez-la dans le tableau."),
      el("p", { class: "hf-wave-facts" }, hours ? el("strong", { class: "hf-sign" }, H.picto("hours", "s"), el("span", null, H.num(hours, 0) + " h par an")) : null, w.start_date || w.end_date ? H.sign("delay", H.date(w.start_date) + " → " + H.date(w.end_date), "s", "muted") : null,
        w.open_risks.length ? H.sign("shield_no", w.open_risks.length + " risque(s) élevé(s) sans preuve", "s", "hf-missing") : null),
      w.closing_note ? el("p", { class: "hf-note" }, el("strong", null, "Terminée malgré un risque : "), w.closing_note) : null,
      ui.editable && w.status !== "done" ? el("div", { class: "hf-wave-actions" }, w.status === "planned" ? el("button", { type: "button", class: "btn btn-small btn-primary", onclick: () => set("active", w.code + " démarrée.") }, "Démarrer")
        : [el("button", { type: "button", class: "btn btn-small btn-primary", onclick: () => finish(ui, w) }, "Terminer"), el("button", { type: "button", class: "btn btn-small", onclick: () => set("planned", w.code + " remise à plus tard.") }, "Remettre à plus tard")]) : null), () => ui.open("waves", w.id));
  }

  /* a staircase: each wave one step higher than the one before it. What is done is solid, what is under way carries the colour, the next one is thin, and the
     place of a wave nobody has named yet is dashed */
  const posts = () => H.svg("svg", { class: "hf-stair-posts", viewBox: "0 0 100 40", preserveAspectRatio: "none", "aria-hidden": "true" }, H.svg("path", { d: "M1 0 V40 M99 0 V40 M1 40 L50 0 M50 40 L99 0 M1 0 L50 40 M50 0 L99 40 M50 0 V40", "vector-effect": "non-scaling-stroke" }));
  function stairs(ui) {
    const m = ui.m, list = m.waves.slice().sort((a, b) => ORDER.indexOf(a.status) - ORDER.indexOf(b.status) || a.position - b.position || a.number - b.number), places = list.length + (ui.editable ? 1 : 0);
    const stair = (i, cls, inside) => {
      const node = el("li", { class: "hf-stair hf-stair-" + cls }, inside, el("span", { class: "hf-stair-floor", "aria-hidden": "true" }), posts());
      node.style.setProperty("--k", String(Math.min(i, 6) * Math.min(1, 4 / Math.max(places - 1, 1))));
      return node;
    };
    return el("ol", { class: "hf-climb" }, list.map((w, i) => stair(i, w.status, card(ui, w))), ui.editable ? stair(list.length, "next", el("button", { type: "button", class: "hf-stair-new", onclick: () => ui.open("waves") }, el("span", { class: "hf-stair-plus", "aria-hidden": "true" }, "＋"), el("span", null, H.NEW.waves))) : null);
  }

  /* 0.3.0 (D-F-027): the teams apart do not wait for the waves; they are said here, so that nobody looks for them on the stairs */
  function apart(ui) {
    const m = ui.m, list = m.pilots.filter((p) => p.apart);
    return list.length ? el("section", null, el("h2", { "data-new": "F0.3.0-apart" }, "À côté des vagues"), el("p", { class: "muted" }, "Une équipe à part bâtit la suite sans attendre son tour. Elle a son rythme et ses clôtures."),
      H.fence(list.map((p) => el("article", { class: "hf-tent" }, H.picto("rocket", "xl"), el("div", null, el("strong", null, p.name), " ", el("a", { class: "hf-code", href: H.href(ui.ctx, "pilots", p.code) }, p.code), " ", DA.badge(m.labels.stages[p.stage], "neutral"),
        el("ul", { class: "hf-plain hf-tent-list" }, [["team", "Équipe", p.team], ["repeat", "Rythme", p.pace], ["fence", "Clôtures", p.fences]].filter(([, , v]) => v).map(([picto, word, v]) => el("li", null, H.mark(picto, word), el("span", null, v))))))))) : null;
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
      const beside = apart(ui);
      return [el("div", { class: beside ? "hf-yard" : "hf-stack" }, el("div", null, el("section", null, el("h2", null, "Les vagues"), el("p", { class: "muted" }, "Une seule en cours à la fois. La suivante part d'un peu plus haut."), stairs(ui)),
        chosen ? null : el("section", null, el("h2", null, "Par quelle fonction continuer"), areas(ui))), beside),
        el("section", null, el("h2", null, "Toutes les étapes, dans l'ordre"), steps(ui)), weights(ui)];
    },
  });
})();
