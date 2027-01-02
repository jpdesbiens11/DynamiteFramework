/* Forge · « Gains » (0.1.0, JP: « en plus du temps sauvé, les gains monétaires face à des clients »): what the change brings in a year,
   estimated and measured apart; what the customer earns is shown on its own, never added to the company's balance. 0.6.0 (D-F-038): a drawing
   for each kind of gain, and the three stamps of « estimated, measured, proven » beside their bars. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;

  function balance(ui) {
    const m = ui.m, t = m.totals, k = t.kinds;
    const of = (kinds) => m.gains.filter((g) => kinds.includes(g.kind)).reduce((n, g) => n + (g.value || 0), 0);
    const rows = [["Temps libéré, au taux horaire", t.time_money_year || 0, "hours"], ["Gains face aux clients", of(["client_revenue", "client_kept", "client_price"]), "sales"], ["Coûts évités", of(["cost_avoided"]), "saved"],
      ["Nouveaux outils et agents", -t.tool_cost_year, "agent"], ["Autres coûts récurrents", of(["recurring_cost"]), "money"]].filter(([, v]) => v);
    if (!rows.length) return null;
    const max = Math.max(...rows.map(([, v]) => Math.abs(v)));
    const low = rows.some(([, v]) => v < 0);
    return el("figure", { class: "hf-balance" + (low ? "" : " hf-balance-up") }, el("figcaption", null, el("strong", null, "Par an, une fois tout déployé"), H.lacks(H.unpaid(t.tools_unpriced))), rows.map(([label, v, picto]) => {
      const bar = el("span", { class: "hf-bal-bar " + (v < 0 ? "hf-bal-neg" : "hf-bal-pos") });
      bar.style.width = (100 * Math.abs(v) / max).toFixed(1) + "%";
      const value = el("span", { class: "hf-bal-n" }, H.money(m, v));
      return el("div", { class: "hf-bal-row" }, H.sign(picto, label, "", "hf-bal-label"), low ? el("div", { class: "hf-bal-side hf-bal-left" }, v < 0 ? [value, bar] : null) : null, el("div", { class: "hf-bal-side" }, v > 0 ? [bar, value] : null));
    }), k.client_value.count ? el("p", { class: "muted" }, "Chez le client, à part : ", el("strong", null, H.money(m, t.client_value)), " par an.") : null);
  }

  /* what the tile of the gains towards the customers says under its figure: a gain noted without an amount is not « no gain » */
  H.clientNote = (m) => (m.totals.client_year !== null ? "pondérés par la confiance" : m.gains.some((g) => g.sign && g.kind.startsWith("client_")) ? "montant à chiffrer" : "aucun gain noté");

  /* 0.2.0 (D-F-019): three words that are never mixed */
  function truth(ui) {
    const m = ui.m, t = m.totals, add = (a, b) => (a === null && b === null ? null : (a || 0) + (b || 0));
    const group = (title, picto, show, values, lack) => {
      const top = Math.max(...values.map((v) => Math.abs(v || 0)));
      return top ? el("div", { class: "hf-s-bars" }, el("h4", { class: "hf-sign" }, H.picto(picto), el("span", null, title), H.lacks(lack)), [["estimate", "Estimé"], ["measure", "Mesuré"], ["proof", "Prouvé dans Testing"]].map(([sign, label], i) => {
        const bar = el("span");
        bar.style.width = (100 * Math.max(0, values[i] || 0) / top).toFixed(1) + "%";
        return el("div", { class: "hf-s-bar" }, H.sign(sign, label), el("span", { class: "hf-s-track" }, values[i] ? bar : null), el("strong", null, show(values[i])));
      })) : null;
    };
    const parts = [group("Heures par an", "hours", (v) => (v === null ? "—" : H.num(v, 0) + " h"), [t.hours_year, t.measured_year, t.proven_year], H.counted(t.activities_counted, t.activities)),
      group("Argent par an", "money", (v) => H.money(m, v), [t.estimated_money, t.measured_money, add(t.proven_money, t.proven_gains)], t.tool_cost_year || t.tools_unpriced.length ? "avant le coût des outils" : null)].filter(Boolean);
    return parts.length ? el("section", null, el("h2", { "data-new": "F0.2.0-truth" }, "De l'estimation à la preuve"), el("div", { class: "hf-balance hf-truth" }, parts),
      el("p", { class: "muted" }, "Estimé : un espoir. Mesuré : une valeur notée ici. Prouvé : mesuré avant et après dans Testing, puis conclu par une personne.")) : null;
  }

  H.EXTRA.gains = (ui, g) => el("div", { class: "hf-extra" }, el("h3", null, "Le gain réel"), el("p", { class: "muted" }, "Facturé, évité, gardé : notez dans Testing ce qui s'est vraiment produit, ramené à un an."), H.measure(ui, "gain", g));

  H.page("gains", {
    title: "Gains",
    lead: "Ce que la transformation rapporte par an, en temps et en argent. Une estimation compte selon votre confiance ; une mesure la remplace.",
    tables: ["gains", "settings"],
    actions: (ui) => [H.guarded(ui, el("button", { type: "button", class: "btn btn-small", onclick: () => ui.open("settings") }, "Taux horaire")), ui.m.gains.length ? el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/gains.csv", download: "" }, "Exporter (.csv)") : null,
      H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => ui.open("gains") }, H.NEW.gains))],
    draw(ui) {
      const m = ui.m, t = m.totals, compact = !!ui.sel;
      const heads = ["Gain", "Nature", "Par an", compact ? null : "Confiance", "Compte pour", "Mesuré", compact ? null : "D'où"].filter(Boolean);
      const from = (g) => { const e = m.steps.find((x) => x.id === g.step_id), p = m.pilots.find((x) => x.id === g.pilot_id); return [e && e.code, p && p.code].filter(Boolean).join(", ") || "—"; };
      return [el("div", { class: "hf-tiles" }, H.tile("Solde par an", H.money(m, t.balance_year), t.balance_year === null ? "aucun chiffre noté" : el("span", null, t.time_money_year !== null ? ["temps libéré compris ; ", el("span", null, H.money(m, t.money_year)), " sans lui"] : t.hours_year === null ? "les heures restent à mesurer" : "le taux horaire reste à donner", H.lacks(H.unpaid(t.tools_unpriced), t.time_money_year !== null && t.hours_unrated ? H.num(t.hours_unrated, 0) + " h sans taux horaire" : null)), "", null, "balance"),
        H.tile("Temps libéré", t.hours_year === null ? "—" : H.num(t.hours_year, 0) + " h", t.hours_year === null ? "à mesurer" : el("span", null, t.time_money_year === null ? "taux horaire à donner" : H.money(m, t.time_money_year), H.lacks(H.counted(t.activities_counted, t.activities))), "", null, "hours"),
        H.tile("Gains face aux clients", H.money(m, t.client_year), H.clientNote(m), "", null, "sales"), H.tile("À investir, une fois", H.money(m, t.investment), t.investment === null ? "aucun montant noté" : t.payback_months === null ? "" : el("span", null, "remboursé en ", H.num(t.payback_months), " mois, si tout se réalise"), "", null, "invest")),
      truth(ui), balance(ui), el("p", { class: "hf-note" }, "Une heure libérée ne devient de l'argent que si elle sert à autre chose : décidez à quoi, avec l'équipe."),
      m.gains.length ? el("section", null, el("h2", null, "Les gains notés"), H.table(heads, m.gains.map((g) => H.rowOpen(el("tr", { class: ui.sel && ui.sel.id === g.id ? "hf-sel" : "" }, el("td", null, el("span", { class: "hf-step-of" }, H.mark(H.drawn("gains", g.kind), m.labels.gain_kinds[g.kind], "l"), el("span", null, H.code(g), " ", el("strong", null, g.title), g.evidence ? el("div", { class: "muted" }, g.evidence) : null))),
        el("td", null, m.labels.gain_kinds[g.kind]), el("td", { class: "hf-n" }, H.money(m, g.amount)), compact ? null : el("td", { class: "hf-n" }, g.confidence + " %"), el("td", { class: "hf-n" }, !g.sign ? el("span", { class: "muted" }, "à part") : g.value === null ? el("span", { class: "muted" }, "à chiffrer") : H.money(m, g.value)),
        el("td", { class: "hf-n" }, H.real(ui, g, (v) => H.money(m, v))), compact ? null : el("td", { class: "nowrap" }, from(g))), () => ui.open("gains", g.id)))))
        : DA.spaces.startHere("Et face aux clients ?", "Le temps se calcule avec « Avant / après ». Ajoutez ici le reste : une étude de plus vendue, un contrat gardé, un coût évité, ce que le client y gagne.", ui.editable ? [["Ajouter un gain", () => ui.open("gains"), true]] : [])];
    },
  });
})();
