/* Headframe · « Déploiement » (0.2.0, D-F-019, JP: « gérer les preuves de concepts et le déploiement »): how far each step is, from the idea
   to the proven gain. Seven gates; the server reads their state on the other pages (modules/headframe/rollout.py), nothing is typed here:
   a gate is a link to the place that settles it. H.path is the same journey in one line, for « Vue d'ensemble ». */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const MARK = { ok: "✓", doing: "…", todo: "○", stop: "✕", skip: "–" };
  const VERB = { fit: "Évaluer", tool: "Choisir", pilot: "Prouver", risk: "Contrôler", people: "Former", wave: "Déployer", gain: "Mesurer" };
  const OWN = { D: "fmea", O: "tools" };  // a line of the DFMEA and a tool have a page of their own

  function target(ui, e, key, page, gate) {
    if (/^ME-/.test(gate.focus)) return "#/testing/" + ui.ctx.key + "/measures/" + gate.focus;
    if (key === "gain") return H.href(ui.ctx, "tree", e.code);  // where « Mesurer dans Testing » is
    if (key === "tool" && !gate.focus) return H.href(ui.ctx, "compare");
    return H.href(ui.ctx, gate.page || OWN[gate.focus.replace(/-.*/, "")] || page, gate.focus);
  }

  function gate(ui, e, [key, label, page]) {
    const g = e.gates[key], state = ui.m.labels.gate_states[g.state];
    return el("td", { class: "hf-gate-cell" }, el("a", { class: "hf-gate hf-gate-" + g.state + (e.next === key ? " hf-gate-next" : ""), href: target(ui, e, key, page, g), "aria-label": [e.code, label, state, g.text].join(" · ") },
      el("span", { class: "hf-gate-mark", "aria-hidden": "true" }, MARK[g.state]), el("span", null, g.text)));
  }

  /* ---------- the journey in one line ---------- */
  H.path = function (ui) {
    const m = ui.m, total = m.rollout.steps.length;
    if (!total) return null;
    const stage = (verb, sub, href, share, stop, fresh) => {
      const bar = el("span", { class: "hf-path-bar" }, el("span", null));
      bar.firstChild.style.width = share + "%";
      return el("li", null, el("a", { class: "hf-path-stage" + (stop ? " hf-path-stop" : share === 100 ? " hf-path-done" : ""), href }, el("strong", { "data-new": fresh || null }, verb), bar, el("span", { class: "muted" }, sub)));
    };
    return el("nav", { class: "hf-path", "aria-label": "Le parcours" }, el("ol", null, m.labels.gates.map(([key, , page]) => {
      const c = m.rollout.counts[key], done = c.ok + c.skip;
      return stage(VERB[key], done + " sur " + total + (c.stop ? " · " + c.stop + " bloquée(s)" : ""), H.href(ui.ctx, key === "gain" ? "rollout" : page), Math.round(100 * done / total), c.stop);
    }), stage("Présenter", "à la direction", H.href(ui.ctx, "strategy"), 0, 0, "F0.2.0-path")));
  };

  function matrix(ui) {
    const m = ui.m, gates = m.labels.gates;
    return el("div", { class: "table-wrap" }, el("table", { class: "data hf-gates" }, el("thead", null, el("tr", null, el("th", null, "Étape"), gates.map(([, label]) => el("th", null, label)))), el("tbody", null, m.processes.flatMap((p) => {
      const mine = m.rollout.steps.filter((e) => e.process_id === p.id);
      return mine.length ? [el("tr", { class: "hf-step-row" }, el("th", { colspan: gates.length + 1 }, H.code(p), " ", el("span", null, p.name))),
        ...mine.map((e) => el("tr", null, el("td", null, el("a", { class: "hf-code", href: H.href(ui.ctx, "tree", e.code) }, e.code), " ", el("strong", null, e.name), el("div", { class: "muted" }, e.settled + " sur " + gates.length)), gates.map((g) => gate(ui, e, g))))] : [];
    }))));
  }

  H.page("rollout", {
    title: "Déploiement",
    lead: "Chaque étape passe les mêmes sept portes, de l'idée au gain prouvé. Rien ne se coche ici : une porte s'ouvre quand sa page le montre.",
    tables: [],
    actions: (ui) => [ui.m.steps.length ? el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/rollout.csv", download: "" }, "Exporter (.csv)") : null],
    draw(ui) {
      if (!ui.m.steps.length) return DA.spaces.startHere("Rien à déployer encore", "Le suivi porte sur des étapes : décrivez d'abord un processus.", [["Aller à l'arbre", H.href(ui.ctx, "tree"), true]]);
      const states = ui.m.labels.gate_states;
      return [H.path(ui), el("ul", { class: "hf-gate-legend" }, Object.keys(MARK).map((s) => el("li", { class: "hf-gate-" + s }, el("span", { class: "hf-gate-mark", "aria-hidden": "true" }, MARK[s]), " ", el("span", null, states[s])))), matrix(ui),
        el("p", { class: "hf-note" }, "La prochaine porte à passer est encadrée. Un gain n'est « prouvé » que mesuré dans Testing, avant et après, puis conclu par une personne.")];
    },
  });
})();
