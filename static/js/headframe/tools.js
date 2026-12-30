/* Headframe · « Outils et agents » (0.1.0): the software, assistants, agents and automations of the processes, where each one works,
   its autonomy and its data rule. The direct connection (API, MCP) is a place kept for later (D-F-004): nothing connects today. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const TONE = { idea: "neutral", pilot: "info", adopted: "ok", dropped: "off" };

  function uses(m, t) {
    const at = (state) => m.activities.filter((a) => a["tools_" + state].includes(t.id)).length;
    return [at("before"), at("after")];
  }

  H.EXTRA.tools = (ui, t) => {
    const where = ui.m.activities.filter((a) => a.tools_before.includes(t.id) || a.tools_after.includes(t.id));
    const options = ui.m.options.filter((o) => o.tool_id === t.id), months = (o) => (o.cost.month === null ? "coût à compléter" : H.money(ui.m, o.cost.month + o.cost.people_month, 0) + " par mois");
    return el("div", { class: "hf-extra" }, el("h3", null, "Ses options"), options.length ? el("ul", { class: "hf-plain" }, options.map((o) => el("li", null, el("a", { href: H.href(ui.ctx, "options", o.code) }, o.code), " ", el("span", null, o.name), " · ",
      el("span", { class: "muted" }, months(o)), o.status === "chosen" ? [" ", DA.badge(ui.m.labels.option_statuses.chosen, "ok")] : null))) : el("p", { class: "muted" }, "Un modèle, un endroit où il tourne, un prix : comparez-en au moins deux."),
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
        if (!list.length) return null;
        const ai = kinds.includes("agent");
        const compact = !!ui.sel;
        const heads = ["Code", "Outil", "Nature", ai ? "Autonomie" : null, ai ? "Règle sur les données" : null, compact ? null : "Coût par an", compact ? null : "Avant → après", "Statut"].filter(Boolean);
        return el("section", null, el("h2", null, title), H.table(heads, list.map((t) => {
          const [b, a] = uses(m, t);
          return H.rowOpen(el("tr", { class: ui.sel && ui.sel.id === t.id ? "hf-sel" : "" }, el("td", null, H.code(t)), el("td", null, el("strong", null, t.name), t.use ? el("div", { class: "muted" }, t.use) : null),
            el("td", null, m.labels.tool_kinds[t.kind]), ai ? el("td", null, m.labels.autonomy[t.autonomy]) : null,
            ai ? el("td", null, t.data_rule || el("span", { class: "hf-missing" }, "À écrire avant l'usage")) : null, compact ? null : el("td", { class: "hf-n" }, H.money(m, t.annual_cost)),
            compact ? null : el("td", { class: "hf-n", "data-tip": "Nombre d'activités qui l'utilisent aujourd'hui, puis dans la cible" }, b + " → " + a), el("td", null, DA.badge(m.labels.tool_statuses[t.status], TONE[t.status]))), () => ui.open("tools", t.id));
        })));
      };
      return [group("Assistants et agents IA", ["assistant", "agent"]), group("Software, automatisations et équipement", ["software", "automation", "hardware"]),
        el("p", { class: "hf-note" }, el("strong", null, "Agents connectés : place réservée. "), "Aujourd'hui, l'échange avec une IA se fait par « ↔ IA » : vous copiez, elle répond, vous relisez, vous appliquez. "
          + "La connexion directe (API, MCP) viendra ensuite, avec la même relecture.")];
    },
  });
})();
