/* Forge · « Vue d'ensemble » (0.1.0; 0.4.0: the board at the gate of the building site): the scaffolding, the phases of the site in order
   (rollout.js), six figures, and what to do next. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;

  function tiles(ui) {
    const m = ui.m, t = m.totals, s = m.satisfaction;
    const people = (key) => {
      const x = s[key];
      const sub = x.change !== null ? [el("span", null, H.signed(x.change)), " ", el("span", null, "depuis l'avant")] : x.last !== null ? el("span", null, "Reprendre la mesure") : el("span", null, "Pas encore mesurée");
      return [x.last === null ? "—" : H.num(x.last) + " / 10", sub, x.change === null ? "" : x.change <= -1 ? "bad" : x.change > 0 ? "good" : ""];
    };
    const e = people("employees"), c = people("customers");
    const wave = m.waves.find((w) => w.status === "active"), next = m.waves.find((w) => w.status === "planned");
    return el("div", { class: "hf-tiles" },
      H.tile("Temps libéré par an", t.hours_year === null ? "—" : H.num(t.hours_year, 0) + " h", t.hours_year === null && t.measured_year === null && t.proven_year === null ? "à mesurer" : el("span", null, t.proven_year !== null ? el("span", null, "prouvé : " + H.num(t.proven_year, 0) + " h")
        : ["estimé ; ", el("span", null, t.measured_year === null ? "rien de mesuré encore" : H.num(t.measured_year, 0) + " h mesurées")], t.hours_year === null ? null : H.lacks(H.counted(t.activities_counted, t.activities))), "", null, "hours"),
      H.tile("Gains face aux clients, par an", H.money(m, t.client_year), el("span", null, H.clientNote(m)), "", null, "sales"),
      H.tile("Satisfaction des employés", e[0], e[1], e[2], null, "employee"), H.tile("Satisfaction des clients", c[0], c[1], c[2], null, "customer"),
      H.tile("Risques élevés à contrôler", String(t.open_high_risks), el("span", null, t.high_risks ? el("span", null, "sur ", String(t.high_risks), " risques élevés") : "aucun risque élevé noté"), t.open_high_risks ? "bad" : "good", null, t.open_high_risks ? "shield_no" : "shield_ok"),
      H.tile("Vague en cours", wave ? wave.code : "—", wave ? el("a", { href: H.href(ui.ctx, "priorities", wave.code) }, wave.name)
        : next ? el("a", { href: H.href(ui.ctx, "priorities", next.code) }, el("span", null, "Prochaine :"), " ", next.code) : el("a", { href: H.href(ui.ctx, "priorities") }, "Choisir la première"), "", null, "stairs"));
  }

  function start(ui) {
    return DA.spaces.startHere("Le premier processus", "Choisissez un processus de votre entreprise : celui qui fait le plus attendre un client. "
      + "Vous le découperez en étapes, puis vous direz qui fait quoi aujourd'hui et ce que l'IA pourrait y changer.",
      ui.editable ? [["Ajouter le premier processus", () => { location.hash = H.href(ui.ctx, "tree"); setTimeout(() => H.later && H.later("processes"), 0); }, true],
        ["Le faire avec une IA", () => H.rtOpen(ui.ctx, null, "interview")], ["Importer un cadre", () => H.rtOpen(ui.ctx, "in")], ["Voir l'exemple dans DEMO", "#/forge/DEMO/overview"]] : [["Voir l'exemple dans DEMO", "#/forge/DEMO/overview"]]);
  }

  H.page("overview", {
    title: "Vue d'ensemble",
    lead: "L'échafaudage, c'est votre entreprise en rénovation ; au milieu monte ce que vous construisez pour votre client. Forge est l'atelier à son pied : on y refait les processus, les outils et les façons de faire en co-intelligence, une phase après l'autre.",
    tables: ["settings"],
    actions: (ui) => [H.guarded(ui, el("button", { type: "button", class: "btn btn-small", onclick: () => ui.open("settings") }, "Réglages")),
      el("button", { type: "button", class: "btn btn-small", onclick: () => H.archives(ui) }, "Archives")],
    draw(ui) {
      const m = ui.m;
      const figure = DA.scaffold(m.scaffold, { onBay: (b) => ui.go(b.code) });
      const site = el("section", null, el("h2", { "data-new": "F0.4.0-site" }, "Les phases du chantier"), H.site(ui));
      if (!m.processes.length) return [start(ui), site, figure];
      const shown = ui.memo.all ? m.advice : m.advice.slice(0, 6);
      return [figure, site, tiles(ui), el("section", null, el("h2", null, "Ce qui vient ensuite"), H.advice(ui, shown),
        m.advice.length > shown.length ? el("button", { type: "button", class: "btn btn-small", onclick: () => { ui.memo.all = true; ui.redraw(); } }, "Voir les " + (m.advice.length - shown.length) + " autres") : null)];
    },
  });
})();
