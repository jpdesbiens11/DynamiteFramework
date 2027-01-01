/* Forge · « Déploiement » (0.2.0, D-F-019, JP: « gérer les preuves de concepts et le déploiement »; 0.4.0, D-F-033): where each step of a
   process stands on the building site, from the survey to the handover. Seven phases; the server reads their state on the other pages
   (modules/headframe/rollout.py), nothing is typed here. Drawn in 0.6.0 (D-F-038) as a line with seven stations: each one is a link to the place that
   settles it, the words of the one where the step stands are at the end of its line. H.site is the same path in one line, for « Vue d'ensemble ». */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const MARK = { ok: "✓", doing: "…", todo: "○", stop: "✕", skip: "–" };

  const target = (ui, p) => (p.page === "measures" ? "#/testing/" + ui.ctx.key + "/measures/" + p.focus : H.href(ui.ctx, p.page, p.focus));

  const station = (ui, e, phase) => {
    const p = e.phases[phase.key], state = ui.m.labels.phase_states[p.state], words = [phase.name, state, p.text].join(" · ");
    return el("td", { class: "hf-stop hf-gate-" + p.state + (e.next === phase.key ? " hf-stop-here" : "") }, el("a", { href: target(ui, p), "aria-label": e.code + " · " + words, "data-tip": words }, el("span", { class: "hf-stop-dot", "aria-hidden": "true" }, MARK[p.state])));
  };

  /* where the step stands now: the only words of its line */
  function now(ui, e) {
    const phase = ui.m.labels.site.find((s) => s.key === e.next);
    if (!phase) return el("td", { class: "hf-stop-now" }, el("span", { class: "hf-sign" }, H.picto("proof"), el("strong", null, "Reçue")));
    const p = e.phases[phase.key];
    return el("td", { class: "hf-stop-now" }, el("a", { class: "hf-sign", href: target(ui, p) }, H.picto(phase.key), el("span", null, el("strong", null, phase.name), " ", el("span", { class: "muted" }, p.text))));
  }

  /* ---------- the phases in one line: how many steps are through each one, or what each one is as long as there is no step ---------- */
  H.site = function (ui) {
    const m = ui.m, total = m.rollout.steps.length;
    return el("nav", { class: "hf-site", "aria-label": "Les phases du chantier" }, el("ol", null, m.labels.site.map((p, i) => {
      const c = m.rollout.counts[p.key], done = c.ok + c.skip;
      const bar = el("span", { class: "hf-site-bar" }, el("span", null));
      bar.firstChild.style.width = (total ? Math.round(100 * done / total) : 0) + "%";
      return el("li", { class: c.stop ? "hf-site-stop" : total && done === total ? "hf-site-done" : "" }, el("a", { href: H.href(ui.ctx, p.pages[0]), "data-tip": total ? p.text : null },
        el("span", { class: "hf-site-top" }, el("span", { class: "hf-site-n" }, String(i + 1)), H.picto(p.key, "l")), el("strong", null, p.name),
        total ? [bar, el("span", { class: "muted" }, done + " sur " + total + (c.stop ? " · " + c.stop + " bloquée(s)" : ""))] : el("span", { class: "muted" }, p.text)));
    })));
  };

  function matrix(ui) {
    const m = ui.m, site = m.labels.site;
    return el("div", { class: "table-wrap" }, el("table", { class: "data hf-stops" }, el("thead", null, el("tr", null, el("th", null, "Étape"), site.map((p, i) => el("th", { class: "hf-stop-head", "data-tip": (i + 1) + " · " + p.text }, H.picto(p.key, "l"), el("span", null, p.short))), el("th", null, "Où elle en est"))),
      el("tbody", null, m.processes.flatMap((p) => {
        const mine = m.rollout.steps.filter((e) => e.process_id === p.id);
        return mine.length ? [el("tr", { class: "hf-step-row" }, el("th", { colspan: site.length + 2 }, H.code(p), " ", el("span", null, p.name))),
          ...mine.map((e) => el("tr", null, el("td", null, el("a", { class: "hf-code", href: H.href(ui.ctx, "tree", e.code) }, e.code), " ", el("strong", null, e.name)), site.map((phase) => station(ui, e, phase)), now(ui, e)))] : [];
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
        el("p", { class: "hf-note" }, "La phase où se trouve l'étape est la plus grosse de sa ligne. Un gain n'est « prouvé » que mesuré dans Testing, avant et après, puis conclu par une personne.")];
    },
  });
})();
