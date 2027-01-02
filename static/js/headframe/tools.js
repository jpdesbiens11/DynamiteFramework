/* Forge · « Outils et agents » (0.1.0; drawn in 0.6.0, D-F-038): what works beside the people, hung on two racks. An AI shows first how far it goes
   alone (one stair a level) and its rule on the data; then its price, and where it serves today and tomorrow. The direct connection (API, MCP) is
   a place kept for later (D-F-004): nothing connects today. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const TONE = { idea: "neutral", pilot: "info", adopted: "ok", dropped: "off" };

  const uses = (m, t) => ["before", "after"].map((state) => m.activities.filter((a) => a["tools_" + state].includes(t.id)).length);

  function hung(ui, t) {
    const m = ui.m, ai = H.isAi(t), [before, after] = uses(m, t);
    return H.opens(el("li", { class: "hf-hung hf-tool" + (ui.sel && ui.sel.id === t.id ? " hf-sel" : "") + (t.status === "dropped" ? " hf-tool-off" : "") }, H.picto(H.drawn("kinds", t.kind), "xl"),
      el("button", { type: "button", class: "hf-name-btn", onclick: () => ui.open("tools", t.id) }, t.name),
      el("span", { class: "hf-tool-kind" }, H.code(t), el("span", { class: "muted" }, m.labels.tool_kinds[t.kind]), DA.badge(m.labels.tool_statuses[t.status], TONE[t.status])),
      t.use ? el("p", { class: "hf-tool-use muted" }, t.use) : null,
      ai ? el("div", { class: "hf-tool-ai" }, t.autonomy ? H.stairs(t.autonomy, m.labels.autonomy[t.autonomy]) : H.sign("unknown", "Autonomie à décider", "s", "hf-missing"),
        t.data_rule ? el("span", { class: "hf-sign hf-tool-rule", "data-tip": t.data_rule }, H.picto("rule"), el("span", null, t.data_rule)) : H.sign("risk", "Règle sur les données à écrire avant l'usage", "s", "hf-missing")) : null,
      el("div", { class: "hf-tool-foot" }, t.annual === null ? el("span", { class: "muted" }, t.cost_of ? "coût de l'option à compléter" : "prix à noter") : el("span", { class: "hf-price" }, el("strong", null, H.money(m, t.annual)), el("span", null, "par an")),
        el("span", { class: "hf-serves", "data-tip": "Nombre d'activités qui l'utilisent aujourd'hui, puis dans la cible" }, H.picto("link", "s"), el("span", null, before + " → " + after + " activités")))), () => ui.open("tools", t.id));
  }

  H.EXTRA.tools = (ui, t) => {
    const where = ui.m.activities.filter((a) => a.tools_before.includes(t.id) || a.tools_after.includes(t.id));
    const options = ui.m.options.filter((o) => o.tool_id === t.id), months = (o) => (o.cost.month === null ? "coût à compléter" : H.money(ui.m, o.cost.month + o.cost.people_month, 0) + " par mois");
    return el("div", { class: "hf-extra" }, el("h3", null, "Ses options"), options.length ? el("ul", { class: "hf-plain" }, options.map((o) => el("li", null, el("a", { href: H.href(ui.ctx, "options", o.code) }, o.code), " ", el("span", null, o.name), " · ",
      el("span", { class: "muted" }, months(o)), o.status === "chosen" ? [" ", DA.badge(ui.m.labels.option_statuses.chosen, "ok")] : null))) : el("p", { class: "muted" }, "Un modèle, un endroit où il tourne, un prix : comparez-en au moins deux."),
    t.cost_of ? el("p", { class: "hf-sign", "data-new": "F0.7.3-cost" }, H.picto("tag", "s"), el("span", null, el("span", null, "Son coût est celui de l'option retenue : "), el("strong", null, t.annual === null ? "à compléter" : H.money(ui.m, t.annual) + " par an"), ". ",
      el("span", null, "Les montants tapés plus haut sont gardés ; ils compteront si aucune option n'est retenue."))) : null,
    el("p", null, el("a", { class: "btn btn-small", href: H.href(ui.ctx, "options") }, "Comparer les coûts")), el("h3", null, "Où il sert"), where.length ? el("ul", { class: "hf-plain" }, where.map((a) => el("li", null, el("a", { href: H.href(ui.ctx, "compare", a.code) }, a.code), " ", a.name, " ",
      el("span", { class: "muted" }, a.tools_before.includes(t.id) ? (a.tools_after.includes(t.id) ? "avant et après" : "avant") : "après")))) : el("p", { class: "muted" }, "Dans aucune activité encore : choisissez-le dans « Avant / après »."));
  };

  H.page("tools", {
    title: "Outils et agents",
    lead: "Tout ce qui travaille avec vos équipes. Une IA n'entre dans un processus qu'avec sa règle sur les données et son niveau d'autonomie.",
    tables: ["tools"],
    actions: (ui) => [H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => ui.open("tools") }, H.NEW.tools))],
    draw(ui) {
      const m = ui.m;
      if (!m.tools.length) return DA.spaces.startHere("Vos outils", "Notez d'abord ceux d'aujourd'hui, puis ceux que vous voulez essayer : un assistant, un agent, une automatisation.",
        ui.editable ? [["Ajouter un outil", () => ui.open("tools"), true]] : []);
      const group = (title, kinds) => {
        const list = m.tools.filter((t) => kinds.includes(t.kind));
        return list.length ? el("section", null, el("h2", null, title), el("ul", { class: "hf-rack hf-rack-tools" + (kinds.includes("agent") ? " hf-rack-ai" : "") }, list.map((t) => hung(ui, t)))) : null;
      };
      return [group("Assistants et agents IA", ["assistant", "agent"]), group("Software, automatisations et équipement", ["software", "automation", "hardware"]),
        el("p", { class: "hf-note" }, el("strong", null, "Agents connectés : place réservée. "), "Aujourd'hui, l'échange avec une IA se fait par « ↔ IA » : vous copiez, elle répond, vous relisez, vous appliquez. "
          + "La connexion directe (API, MCP) viendra ensuite, avec la même relecture.")];
    },
  });
})();
