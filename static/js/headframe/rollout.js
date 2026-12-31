/* Headframe · « Déploiement » (0.2.0, D-F-019, JP: « gérer les preuves de concepts et le déploiement »; 0.4.0, D-F-033): where each step of a
   process stands on the building site, from the survey to the handover. Seven phases; the server reads their state on the other pages
   (modules/headframe/rollout.py), nothing is typed here: a cell is a link to the place that settles it. H.site is the same path in one line,
   for « Vue d'ensemble ». */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const MARK = { ok: "✓", doing: "…", todo: "○", stop: "✕", skip: "–" };

  const target = (ui, p) => (p.page === "measures" ? "#/testing/" + ui.ctx.key + "/measures/" + p.focus : H.href(ui.ctx, p.page, p.focus));

  function cell(ui, e, phase) {
    const p = e.phases[phase.key], state = ui.m.labels.phase_states[p.state];
    return el("td", { class: "hf-gate-cell" }, el("a", { class: "hf-gate hf-gate-" + p.state + (e.next === phase.key ? " hf-gate-next" : ""), href: target(ui, p), "aria-label": [e.code, phase.name, state, p.text].join(" · ") },
      el("span", { class: "hf-gate-mark", "aria-hidden": "true" }, MARK[p.state]), el("span", null, p.text)));
  }

  /* ---------- the phases in one line: how many steps are through each one, or what each one is as long as there is no step ---------- */
  H.site = function (ui) {
    const m = ui.m, total = m.rollout.steps.length;
    return el("nav", { class: "hf-site", "aria-label": "Les phases du chantier" }, el("ol", null, m.labels.site.map((p, i) => {
      const c = m.rollout.counts[p.key], done = c.ok + c.skip;
      const bar = el("span", { class: "hf-site-bar" }, el("span", null));
      bar.firstChild.style.width = (total ? Math.round(100 * done / total) : 0) + "%";
      return el("li", { class: c.stop ? "hf-site-stop" : total && done === total ? "hf-site-done" : "" }, el("a", { href: H.href(ui.ctx, p.pages[0]), "data-tip": total ? p.text : null },
        el("span", { class: "hf-site-n" }, String(i + 1)), el("strong", null, p.name),
        total ? [bar, el("span", { class: "muted" }, done + " sur " + total + (c.stop ? " · " + c.stop + " bloquée(s)" : ""))] : el("span", { class: "muted" }, p.text)));
    })));
  };

  function matrix(ui) {
    const m = ui.m, site = m.labels.site;
    return el("div", { class: "table-wrap" }, el("table", { class: "data hf-gates" }, el("thead", null, el("tr", null, el("th", null, "Étape"), site.map((p, i) => el("th", { "data-tip": p.text }, (i + 1) + " · " + p.short)))), el("tbody", null, m.processes.flatMap((p) => {
      const mine = m.rollout.steps.filter((e) => e.process_id === p.id);
      return mine.length ? [el("tr", { class: "hf-step-row" }, el("th", { colspan: site.length + 1 }, H.code(p), " ", el("span", null, p.name))),
        ...mine.map((e) => el("tr", null, el("td", null, el("a", { class: "hf-code", href: H.href(ui.ctx, "tree", e.code) }, e.code), " ", el("strong", null, e.name), el("div", { class: "muted" }, e.settled + " sur " + site.length)), site.map((phase) => cell(ui, e, phase))))] : [];
    }))));
  }

  H.page("rollout", {
    title: "Déploiement",
    lead: "Chaque étape traverse le chantier dans l'ordre : sept phases, du relevé à la réception. Rien ne se coche ici : une phase est faite quand ses pages le montrent.",
    tables: [],
    actions: (ui) => [ui.m.steps.length ? el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/rollout.csv", download: "" }, "Exporter (.csv)") : null],
    draw(ui) {
      if (!ui.m.steps.length) return DA.spaces.startHere("Rien à déployer encore", "Le suivi porte sur des étapes : décrivez d'abord un processus.", [["Aller à l'arbre", H.href(ui.ctx, "tree"), true]]);
      const states = ui.m.labels.phase_states;
      return [H.site(ui), el("ul", { class: "hf-gate-legend" }, Object.keys(MARK).map((s) => el("li", { class: "hf-gate-" + s }, el("span", { class: "hf-gate-mark", "aria-hidden": "true" }, MARK[s]), " ", el("span", null, states[s])))), matrix(ui),
        el("p", { class: "hf-note" }, "La phase où se trouve l'étape est encadrée. Un gain n'est « prouvé » que mesuré dans Testing, avant et après, puis conclu par une personne.")];
    },
  });
})();
