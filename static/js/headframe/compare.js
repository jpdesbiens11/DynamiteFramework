/* Forge · « Avant / après » (0.1.0; drawn in 0.6.0, D-F-038): one process, activity by activity -- who does it today and with what, who will in the
   target, the hours of each. Two lanes on the same scale: who works, for how long, and the time that is freed as an empty place at the end of the
   second one. An activity is then one line: a person, an arrow, and the person with a jetpack, a robot or a gear. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const ORDER = ["human", "both", "ai", "auto"];

  /* the hours of one run, by who does the work: the lane of today, the lane of the target, and what the change frees. Both lanes hold the same
     activities, those whose two hours are known: an hour that nobody gave is not an hour freed (JSA-9) */
  function lanes(m, all) {
    const both = (a) => (a.actor_before === "none" || a.hours_before !== null) && (a.actor_after === "none" || a.hours_after !== null), acts = all.filter(both);
    const sum = (who, hours) => ORDER.map((k) => [k, acts.filter((a) => a[who] === k).reduce((n, a) => n + (a[hours] || 0), 0)]);
    const rows = [["Aujourd'hui", sum("actor_before", "hours_before")], ["Dans la cible", sum("actor_after", "hours_after")]];
    const totals = rows.map(([, r]) => r.reduce((n, [, h]) => n + h, 0)), max = Math.max(...totals);
    if (!max) return null;
    const used = ORDER.filter((k) => rows.some(([, r]) => r.find((x) => x[0] === k)[1] > 0)), freed = totals[0] - totals[1];
    const wide = (node, h) => { node.style.width = (100 * h / max).toFixed(2) + "%"; return node; };
    return el("figure", { class: "hf-sheet hf-lanes" }, el("figcaption", null, el("strong", null, "Heures de travail pour une fois, selon qui agit"), H.lacks(H.counted(acts.length, all.length)), el("span", { class: "hf-legend" }, used.map((k) => H.actor(m, k)))),
      rows.map(([label, r], i) => el("div", { class: "hf-lane" }, el("span", { class: "hf-lane-name" }, label), el("div", { class: "hf-lane-track" }, r.filter(([, h]) => h > 0).map(([k, h]) => {
        const words = m.labels.actors[k] + " : " + H.num(h) + " h";
        return wide(el("span", { class: "hf-lane-part hf-a-" + k, role: "img", "aria-label": words, "data-tip": words }, H.picto(k), el("span", { "aria-hidden": "true" }, H.num(h) + " h")), h);
      }), i === 1 && freed > 0 ? wide(el("span", { class: "hf-lane-freed" }, el("span", null, H.num(freed) + " h libérées")), freed) : null), el("strong", { class: "hf-lane-total" }, H.num(totals[i]) + " h"))));
  }

  /* one side of an activity: who, with what, and the human control that goes with an AI */
  function side(ui, a, when) {
    const m = ui.m, who = a["actor_" + when], guard = when === "after" && ["both", "ai", "auto"].includes(who);
    return el("td", { class: "hf-side" }, el("div", { class: "hf-side-in" }, H.figure(m, who, "l"), el("div", null, el("strong", null, m.labels.actors[who]), who === "none" ? null : el("div", { class: "hf-with" }, H.toolChips(m, a["tools_" + when], ui)),
      !guard ? null : a.checkpoint ? el("div", { class: "hf-sign hf-check", "data-tip": "Contrôle humain" }, H.picto("verify"), el("span", null, a.checkpoint)) : a.ai_acts ? H.sign("risk", "Contrôle humain à écrire", "s", "hf-missing") : null)));
  }

  function hours(a) {
    const before = a.actor_before === "none" ? 0 : a.hours_before, after = a.actor_after === "none" ? 0 : a.hours_after, show = (v) => (v === null ? "?" : H.num(v));
    if (before === null && after === null) return el("td", { class: "hf-time" }, el("span", { class: "hf-missing" }, "heures à noter"));
    return el("td", { class: "hf-time" }, before !== null && after !== null && before > 0 ? H.split(before, after) : null, el("span", { class: "nowrap" }, show(before) + " → " + show(after) + " h"), " ",
      before === null || after === null ? null : el("strong", { class: "nowrap" }, H.signed(after - before) + " h"),
      a.real === null ? null : el("div", null, H.stamp(a.proof && a.proof.state === "closed" && a.proof.proves ? "proven" : "measured", el("b", null, H.num(a.real) + " h"))));
  }

  function table(ui, steps) {
    const m = ui.m, rows = [];
    steps.forEach((e) => {
      rows.push(el("tr", { class: "hf-step-row" }, el("th", { colspan: "3", scope: "rowgroup" }, H.code(e), " ", e.name, " ", H.wave(m, e)),
        el("td", { class: "hf-diff" }, e.hours.known ? H.signed(-e.hours.saved) + " h" : "—", e.hours.measured ? el("span", { class: "muted" }, " · ", H.signed(-e.hours.saved_measured) + " h mesurées") : null)));
      m.activities.filter((a) => a.step_id === e.id).forEach((a) => rows.push(H.rowOpen(el("tr", { class: ui.sel && ui.sel.table === "activities" && ui.sel.id === a.id ? "hf-sel" : "" }, el("td", { class: "hf-act-name" }, H.code(a), " ", a.name),
        side(ui, a, "before"), side(ui, a, "after"), hours(a)), () => ui.open("activities", a.id))));
      if (ui.editable) rows.push(el("tr", { class: "hf-add-row" }, el("td", { colspan: "4" }, H.add(ui, "activities", { step_id: e.id }, "Activité dans " + e.code))));
    });
    const node = H.table(["Activité", "Aujourd'hui", "Dans la cible", "Heures, pour une fois"], rows);
    node.classList.add("hf-turns");
    return node;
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
      pick.addEventListener("change", () => { if (!ui.leave()) { pick.value = String(p.id); return; } ui.memo.process = Number(pick.value); ui.sel = null; ui.redraw(); });
      const steps = m.steps.filter((e) => e.process_id === p.id), ids = steps.map((e) => e.id);
      const acts = m.activities.filter((a) => ids.includes(a.step_id));
      const wait = p.lead_before === null && p.lead_target === null ? null : H.tile("Délai, de la demande à la livraison", el("span", null, p.lead_before === null ? "?" : H.num(p.lead_before), " → ", p.lead_target === null ? "?" : H.num(p.lead_target), " jours"),
        p.lead_real === null ? "rien de mesuré encore" : el("span", null, p.lead_proof && p.lead_proof.state === "closed" && p.lead_proof.proves ? "prouvé : " : "mesuré : ", H.num(p.lead_real), " jours"), "", null, "delay");
      return [el("div", { class: "hf-toolbar" }, pick, el("a", { class: "btn btn-small", href: H.href(ui.ctx, "tree", p.code) }, "Modifier le processus")),
        el("div", { class: "hf-tiles" }, H.tile("Pour une fois", p.hours.known ? H.signed(-p.hours.saved) + " h" : "—", H.counted(p.hours.known, p.hours.total) || "toutes les activités sont chiffrées", "", null, "hours"),
          H.tile("Par an", p.hours_year === null ? "—" : H.num(p.hours_year, 0) + " h libérées", p.runs_per_year === null ? "nombre de fois par an à donner" : el("span", null, H.num(p.runs_per_year, 0), " fois par an"), "", null, "repeat"), wait),
        lanes(m, acts), steps.length ? table(ui, steps) : el("p", { class: "muted" }, "Ce processus n'a pas encore d'étape.")];
    },
  });
})();
