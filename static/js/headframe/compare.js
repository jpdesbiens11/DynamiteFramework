/* Headframe · « Avant / après » (0.1.0): one process, activity by activity -- who does it today and with what, who will in the
   target, the hours of each. The two bars read the same scale: the hours of one run, by who does the work. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const ORDER = ["human", "both", "ai", "auto"];

  /* hours of one run by who does the work; a bar is as long as its total, against the longer of the two */
  H.actorBars = function (m, acts) {
    const sum = (who, hours) => ORDER.map((k) => [k, acts.filter((a) => a[who] === k).reduce((n, a) => n + (a[hours] || 0), 0)]);
    const rows = [["Aujourd'hui", sum("actor_before", "hours_before")], ["Dans la cible", sum("actor_after", "hours_after")]];
    const totals = rows.map(([, r]) => r.reduce((n, [, h]) => n + h, 0));
    const max = Math.max(...totals);
    if (!max) return null;
    const used = ORDER.filter((k) => rows.some(([, r]) => r.find((x) => x[0] === k)[1] > 0));
    return el("figure", { class: "hf-bars" }, el("figcaption", null, el("strong", null, "Heures de travail pour une fois, selon qui agit"),
      el("span", { class: "hf-legend" }, used.map((k) => H.actor(m, k)))),
      rows.map(([label, r], i) => {
        const track = el("div", { class: "hf-bar" }, r.filter(([, h]) => h > 0).map(([k, h]) => {
          const part = el("span", { class: "hf-seg hf-a-" + k, tabindex: "0", role: "img", "aria-label": m.labels.actors[k] + " : " + H.num(h) + " h", "data-tip": m.labels.actors[k] + " : " + H.num(h) + " h" });
          part.style.flexGrow = String(h);
          return part;
        }));
        track.style.width = (100 * totals[i] / max).toFixed(2) + "%";
        return el("div", { class: "hf-bar-row" }, el("span", { class: "hf-bar-label" }, label), el("div", { class: "hf-bar-track" }, track), el("strong", { class: "hf-bar-total" }, H.num(totals[i]) + " h"));
      }));
  };

  function cell(ui, a, side) {
    const m = ui.m, who = a["actor_" + side], hours = a["hours_" + side];
    return el("td", { class: "hf-side-" + side }, H.actor(m, who), who === "none" ? null : el("div", { class: "hf-with" }, H.toolChips(m, a["tools_" + side], ui)),
      side === "after" && ["both", "ai", "auto"].includes(who) ? el("div", { class: "hf-check" }, a.checkpoint ? [el("span", { class: "hf-check-mark", "aria-hidden": "true" }, "✓ "), a.checkpoint]
        : el("span", { class: "hf-missing" }, "Contrôle humain à écrire")) : null, el("div", { class: "hf-h" }, who === "none" ? "" : hours === null ? el("span", { class: "hf-missing" }, "heures ?") : H.num(hours) + " h"));
  }

  function table(ui, steps) {
    const m = ui.m, rows = [];
    steps.forEach((e) => {
      rows.push(el("tr", { class: "hf-step-row" }, el("th", { colspan: "3", scope: "rowgroup" }, H.code(e), " ", e.name, " ", H.wave(m, e)),
        el("td", { class: "hf-diff" }, e.hours.known ? H.signed(-e.hours.saved) + " h" : "—"), el("td", null, e.hours.measured ? H.signed(-e.hours.saved_measured) + " h" : "")));
      m.activities.filter((a) => a.step_id === e.id).forEach((a) => {
        const before = a.actor_before === "none" ? 0 : a.hours_before, after = a.actor_after === "none" ? 0 : a.hours_after;
        rows.push(H.rowOpen(el("tr", { class: ui.sel && ui.sel.table === "activities" && ui.sel.id === a.id ? "hf-sel" : "" }, el("td", null, H.code(a), " ", a.name),
          cell(ui, a, "before"), cell(ui, a, "after"), el("td", { class: "hf-diff" }, before === null || after === null ? "—" : H.signed(after - before) + " h"),
          el("td", null, H.real(ui, a, (v) => H.num(v) + " h"), a.real === null || before === null ? null : el("div", { class: "muted" }, H.signed(a.real - before) + " h"))), () => ui.open("activities", a.id)));
      });
      if (ui.editable) rows.push(el("tr", { class: "hf-add-row" }, el("td", { colspan: "5" }, H.add(ui, "activities", { step_id: e.id }, "Activité dans " + e.code))));
    });
    return H.table(["Activité", "Aujourd'hui", "Dans la cible", "Écart", "Mesuré"], rows);
  }

  H.EXTRA.activities = (ui, a) => el("div", { class: "hf-extra" }, el("h3", null, "Le gain réel"), el("p", { class: "muted" }, "Chronométrez-la dans Testing, avant et après : une mesure conclue remplace l'estimation."), H.measure(ui, "activity", a));

  H.page("compare", {
    title: "Avant / après",
    lead: "Qui fait quoi aujourd'hui, et qui le fera demain. Dès qu'une IA participe, une personne garde un contrôle écrit.",
    tables: ["activities"],
    actions: (ui) => [ui.m.processes.length ? el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/compare.csv", download: "" }, "Exporter (.csv)") : null],
    draw(ui) {
      const m = ui.m;
      if (!m.processes.length) return DA.spaces.startHere("Rien à comparer encore", "Ajoutez d'abord un processus et ses étapes.", [["Aller à l'arbre", H.href(ui.ctx, "tree"), true]]);
      if (!ui.memo.process) {
        const code = ui.ctx.arg || "", act = m.activities.find((a) => a.code === code), step = act ? m.steps.find((e) => e.id === act.step_id) : m.steps.find((e) => e.code === code);
        const wave = m.waves.find((w) => w.status === "active");
        const first = step || (wave && m.steps.find((e) => e.wave_id === wave.id));
        ui.memo.process = (m.processes.find((p) => p.code === code) || (first && m.processes.find((p) => p.id === first.process_id)) || m.processes[0]).id;
        if (ui.sel && ui.sel.table === "processes") ui.sel = null;
      }
      const p = m.processes.find((x) => x.id === ui.memo.process) || m.processes[0];
      const pick = el("select", { "aria-label": "Processus" }, m.processes.map((x) => el("option", { value: String(x.id), selected: x.id === p.id }, x.code + " · " + x.name)));
      pick.addEventListener("change", () => { ui.memo.process = Number(pick.value); ui.sel = null; ui.redraw(); });
      const steps = m.steps.filter((e) => e.process_id === p.id), ids = steps.map((e) => e.id);
      const acts = m.activities.filter((a) => ids.includes(a.step_id));
      const lead = (label, v) => H.tile(label, v === null ? "—" : H.num(v) + " j", "");
      return [el("div", { class: "hf-toolbar" }, pick, el("a", { class: "btn btn-small", href: H.href(ui.ctx, "tree", p.code) }, "Modifier le processus")),
        el("div", { class: "hf-tiles" }, H.tile("Pour une fois", p.hours.known ? H.signed(-p.hours.saved) + " h" : "—", el("span", null, String(p.hours.known), " activités chiffrées sur ", String(p.hours.total))),
          H.tile("Par an", p.hours_year === null ? "—" : H.num(p.hours_year, 0) + " h libérées", p.runs_per_year === null ? "nombre de fois par an à donner" : el("span", null, H.num(p.runs_per_year, 0), " fois par an")),
          p.lead_before === null && p.lead_target === null ? null : [lead("Délai actuel", p.lead_before), lead("Délai cible", p.lead_target), p.lead_measured === null ? null : lead("Délai mesuré", p.lead_measured)]),
        H.actorBars(m, acts), steps.length ? table(ui, steps) : el("p", { class: "muted" }, "Ce processus n'a pas encore d'étape.")];
    },
  });
})();
