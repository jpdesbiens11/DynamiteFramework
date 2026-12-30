/* Headframe · « Arbre des processus » (0.1.0): process -> steps -> activities, by function of the company. A line opens its panel;
   the field at the foot of a list adds the next one (Enter), so a process is typed without leaving the keyboard. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const mine = (ui, table, id) => ui.sel && ui.sel.table === table && ui.sel.id === id;

  function quick(ui, table, preset, placeholder) {
    if (!ui.editable) return null;
    const key = table + ":" + JSON.stringify(preset);
    const input = el("input", { type: "text", maxlength: 200, placeholder, "aria-label": placeholder, "data-quick": key });
    const form = el("form", { class: "hf-quick" }, input, el("button", { type: "submit", class: "btn btn-small", "aria-label": placeholder }, "＋"));
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      if (!input.value.trim()) { input.focus(); return; }
      if (await ui.run("post", "/" + table, Object.assign({ name: input.value.trim() }, preset))) ui.memo.focus = key;
    });
    if (ui.memo.focus === key) { ui.memo.focus = null; setTimeout(() => input.focus(), 30); }
    return form;
  }

  function line(ui, table, r, extra) {
    return el("button", { type: "button", class: "hf-line hf-line-" + table + (mine(ui, table, r.id) ? " hf-sel" : ""), onclick: () => ui.open(table, r.id) },
      H.code(r), el("span", { class: "hf-line-name" }, r.name), extra);
  }

  function step(ui, e) {
    const m = ui.m, acts = m.activities.filter((a) => a.step_id === e.id);
    return el("li", { class: "hf-step" },
      line(ui, "steps", e, [H.wave(m, e), e.hours.known ? el("span", { class: "hf-hours" }, H.num(e.hours.before) + " h → " + H.num(e.hours.target) + " h") : null]),
      el("ul", { class: "hf-acts" }, acts.map((a) => el("li", null, line(ui, "activities", a, el("span", { class: "hf-shift" }, H.actor(m, a.actor_before),
        a.actor_before === a.actor_after ? null : [el("span", { "aria-hidden": "true" }, "→"), H.actor(m, a.actor_after)])))),
        ui.editable ? el("li", null, quick(ui, "activities", { step_id: e.id }, "Ajouter une activité à " + e.code)) : null));
  }

  function process(ui, p) {
    const m = ui.m, steps = m.steps.filter((e) => e.process_id === p.id);
    const facts = [m.labels.domains[p.domain], p.runs_per_year === null ? null : H.num(p.runs_per_year, 0) + " fois par an",
      p.hours_year === null ? null : H.num(p.hours_year, 0) + " h libérées par an"].filter(Boolean);
    const box = el("details", { class: "hf-process", open: ui.memo["p" + p.id] !== false },
      el("summary", null, H.code(p), el("span", { class: "hf-process-name" }, p.name), facts.map((f) => el("span", { class: "hf-fact" }, f))),
      el("div", { class: "hf-process-tools" }, el("button", { type: "button", class: "btn btn-small", onclick: () => ui.open("processes", p.id) }, "Ouvrir la fiche"),
        el("a", { class: "btn btn-small", href: H.href(ui.ctx, "compare", p.code) }, "Avant / après")),
      p.purpose ? el("p", { class: "muted" }, p.purpose) : null,
      el("ol", { class: "hf-steps" }, steps.map((e) => step(ui, e)), ui.editable ? el("li", { class: "hf-step" }, quick(ui, "steps", { process_id: p.id }, "Ajouter une étape à " + p.code)) : null));
    box.addEventListener("toggle", () => { ui.memo["p" + p.id] = box.open; });
    if (mine(ui, "processes", p.id)) box.classList.add("hf-sel");
    return box;
  }

  const REAL = "Chronométrez le même travail dans Testing, avant le changement, puis après. Sans l'avant, aucun gain ne se prouve.";
  H.EXTRA.steps = (ui, e) => el("div", { class: "hf-extra" }, el("h3", null, "Le gain réel"), el("p", { class: "muted" }, REAL), H.measure(ui, "step", e), H.ticket(ui, "steps", e));
  H.EXTRA.processes = (ui, p) => el("div", { class: "hf-extra" }, el("h3", null, "Le gain réel"), el("p", { class: "muted" }, REAL), el("div", { class: "hf-wave-actions" }, H.measure(ui, "process", p, "Mesurer ses heures"), H.measure(ui, "lead", p, "Mesurer son délai")));
  H.later = (table) => { H.pending = table; };

  H.page("tree", {
    title: "Arbre des processus",
    lead: "Un processus, ses étapes, puis ce qui se fait dans chacune. Trois à huit étapes suffisent : le détail se met dans les activités.",
    tables: ["processes", "steps", "activities"],
    actions: (ui) => [el("button", { type: "button", class: "btn btn-small", onclick: () => H.archives(ui) }, "Archives"),
      H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => ui.open("processes") }, H.NEW.processes))],
    draw(ui) {
      const m = ui.m;
      if (H.pending) { const t = H.pending; H.pending = null; ui.sel = { table: t, id: null, preset: {} }; }
      if (!m.processes.length) return DA.spaces.startHere("Le premier processus", "Donnez-lui un verbe et un résultat : « Livrer une nouvelle version », « Vérifier un calcul », « Répondre à un client ».",
        ui.editable ? [["Ajouter le premier processus", () => ui.open("processes"), true], ["Le faire avec une IA", () => H.rtOpen(ui.ctx, null, "interview")]] : []);
      const areas = Array.from(new Set(m.processes.map((p) => p.area || "")));
      return areas.map((a) => el("section", { class: "hf-area" }, el("h2", null, a || "Sans fonction"), m.processes.filter((p) => (p.area || "") === a).map((p) => process(ui, p))));
    },
  });
})();
