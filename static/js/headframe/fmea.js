/* Forge · « DFMEA de processus » (0.1.0): for each activity, how it may fail, what the customer would see, S / O / D and the Action
   Priority, the action, and the test that proves it. The ratings and the AP table come from the server (fmea_ap.py). The medal says who does the
   activity in the target: the same failure is not seen the same way when a robot works alone. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  H.EXTRA.fmea = (ui, d) => H.proof(ui, "fmea", d);

  function legend(ui) {
    const g = ui.m.legend;
    const scale = (key, title) => el("div", null, el("h3", null, title), el("ul", { class: "hf-plain" }, g.scales[key].map((b) => el("li", null, el("strong", null, b.range[0] === b.range[1] ? String(b.range[0]) : b.range.join(" à ")), " ", b.text))));
    const box = el("details", { class: "hf-group", open: !!ui.memo.legend }, el("summary", null, "Les échelles et la priorité d'action (AP)"),
      el("div", { class: "hf-scales" }, scale("severity", "Gravité S"), scale("occurrence", "Occurrence O"), scale("detection", "Détection D")),
      el("ul", { class: "hf-plain" }, Object.keys(g.meaning).map((k) => el("li", null, H.ap(k), " ", g.meaning[k]))),
      el("p", { class: "muted" }, "Principe de l'AP d'après le manuel AIAG & VDA FMEA (2019). Les échelles sont réécrites pour un processus d'entreprise : vérifiez la table dans votre exemplaire avant une revue officielle."));
    box.addEventListener("toggle", () => { ui.memo.legend = box.open; });
    return box;
  }

  H.page("fmea", {
    title: "DFMEA de processus",
    lead: "Activité par activité : comment elle peut rater, ce que le client verrait, et l'essai qui prouve que c'est sous contrôle.",
    tables: ["fmea"],
    actions: (ui) => [ui.m.fmea.length ? el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/fmea.csv", download: "" }, "Exporter (.csv)") : null, ui.m.activities.length ? H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => ui.open("fmea") }, H.NEW.fmea)) : null],
    draw(ui) {
      const m = ui.m, compact = !!ui.sel;
      if (!m.activities.length) return DA.spaces.startHere("Rien à analyser encore", "Une ligne part d'une activité : ajoutez d'abord un processus, ses étapes et leurs activités.", [["Aller à l'arbre", H.href(ui.ctx, "tree"), true]]);
      if (!m.fmea.length) return [DA.spaces.startHere("La première ligne", "Commencez par l'activité que l'IA fera seule : comment pourrait-elle rater sans que personne ne le voie ?", ui.editable ? [["Ajouter une ligne", () => ui.open("fmea"), true]] : []), legend(ui)];
      const rank = { H: 3, M: 2, L: 1 };
      const list = m.fmea.slice().sort((a, b) => (rank[b.ap] || 0) - (rank[a.ap] || 0) || (b.rpn || 0) - (a.rpn || 0));
      const heads = ["Code", "Activité", "Défaillance", compact ? null : "Effet", compact ? null : "Cause", "S", "O", "D", "AP", "Contrôle", compact ? null : "Action", compact ? null : "AP après"].filter(Boolean);
      const n = (v) => el("td", { class: "hf-n" }, v === null ? "—" : String(v));
      return [H.table(heads, list.map((d) => {
        const a = m.activities.find((x) => x.id === d.activity_id);
        return H.rowOpen(el("tr", { class: ui.sel && ui.sel.id === d.id ? "hf-sel" : "" }, el("td", null, H.code(d)), el("td", null, el("span", { class: "hf-step-of" }, H.figure(m, a.actor_after), el("span", null, H.code(a), " ", a.name))), el("td", null, el("strong", null, d.failure_mode)), compact ? null : el("td", null, d.effect || "—"), compact ? null : el("td", null, d.cause || "—"),
          n(d.severity), n(d.occurrence), n(d.detection), el("td", null, H.ap(d.ap)), el("td", null, H.control(m, d)), compact ? null : el("td", null, d.action || el("span", { class: d.high ? "hf-missing" : "muted" }, d.high ? "à choisir" : "—")), compact ? null : el("td", null, H.ap(d.after_ap))), () => ui.open("fmea", d.id));
      })), legend(ui)];
    },
  });
})();
