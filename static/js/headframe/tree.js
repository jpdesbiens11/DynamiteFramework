/* Forge · « Arbre des processus » (0.1.0; drawn as a tree in 0.6.0, D-F-038): process → steps → activities, by function of the company, as the
   functional tree of Diamond. On an activity: who acts today → who acts tomorrow, in drawings. A box opens its panel; the field at the foot of a
   branch adds the next one (Enter), so a process is typed without leaving the keyboard. A branch folds; over FOLD processes they start folded. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const FOLD = 8;
  const mine = (ui, table, id) => ui.sel && ui.sel.table === table && ui.sel.id === id;

  function quick(ui, table, preset, placeholder, name) {
    if (!ui.editable) return null;
    const key = table + ":" + JSON.stringify(preset);
    const input = el("input", { type: "text", maxlength: 200, placeholder, "aria-label": name, "data-quick": key });
    const form = el("form", { class: "hf-quick" }, input, el("button", { type: "submit", class: "btn btn-small", "aria-label": name }, "＋"));
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      if (!input.value.trim()) { input.focus(); return; }
      if (await ui.run("post", "/" + table, Object.assign({ name: input.value.trim() }, preset))) ui.memo.focus = key;
    });
    if (ui.memo.focus === key) { ui.memo.focus = null; setTimeout(() => input.focus(), 30); }
    return form;
  }

  /* one box of the tree: its name opens the panel, and so does a click anywhere on it */
  function box(ui, table, r, cls, ...inside) {
    const node = el("div", { class: "hf-node hf-node-" + cls + (mine(ui, table, r.id) ? " hf-sel" : "") }, inside);
    node.addEventListener("click", (ev) => { if (!ev.target.closest("a, button, summary")) ui.open(table, r.id); });
    return node;
  }
  const opens = (ui, table, r) => el("button", { type: "button", class: "hf-name-btn hf-node-name", onclick: () => ui.open(table, r.id) }, r.name);
  const change = (h) => (h.known ? el("span", { class: "hf-node-hours" }, H.split(h.known_before, h.known_target), el("span", null, H.num(h.known_before) + " h → " + H.num(h.known_target) + " h"), H.lacks(H.counted(h.known, h.total))) : el("span", { class: "hf-node-hours muted" }, "heures à noter"));

  function activity(ui, a) {
    const m = ui.m, hours = (v) => (v === null ? "?" : H.num(v)), tools = a.tools_after.map((id) => m.tools.find((t) => t.id === id)).filter(Boolean);
    return el("li", { class: "hf-kid" }, box(ui, "activities", a, "act", a.actor_before === a.actor_after ? el("span", { class: "hf-turn hf-turn-same" }, H.figure(m, a.actor_after)) : H.shift(m, a.actor_before, a.actor_after),
      el("span", { class: "hf-node-words" }, opens(ui, "activities", a), " ", H.code(a)),
      a.hours_before === null && a.hours_after === null ? null : el("span", { class: "hf-node-run" }, hours(a.hours_before) + " → " + hours(a.hours_after) + " h"),
      tools.length ? el("span", { class: "hf-node-tools" }, tools.map((t) => H.mark(H.drawn("kinds", t.kind), t.name, "s"))) : null));
  }

  function step(ui, e) {
    const m = ui.m, acts = m.activities.filter((a) => a.step_id === e.id);
    return el("li", { class: "hf-kid hf-branch" }, box(ui, "steps", e, "step", el("span", { class: "hf-node-top" }, H.code(e), H.wave(m, e)), opens(ui, "steps", e), change(e.hours)),
      el("ul", { class: "hf-kids" }, acts.map((a) => activity(ui, a)), ui.editable ? el("li", { class: "hf-kid hf-kid-new" }, quick(ui, "activities", { step_id: e.id }, "＋ une activité", "Ajouter une activité à " + e.code)) : null));
  }

  function process(ui, p, folded) {
    const m = ui.m, steps = m.steps.filter((e) => e.process_id === p.id), open = ui.memo["p" + p.id] === undefined ? !folded || mine(ui, "processes", p.id) || steps.some((e) => mine(ui, "steps", e.id)) : ui.memo["p" + p.id];
    const count = m.activities.filter((a) => steps.some((e) => e.id === a.step_id)).length;
    const fold = el("button", { type: "button", class: "hf-fold", "aria-expanded": String(open), "aria-label": (open ? "Replier " : "Déplier ") + p.code, onclick: () => { ui.memo["p" + p.id] = !open; ui.redraw(); } }, el("span", { "aria-hidden": "true" }, open ? "▾" : "▸"));
    const head = box(ui, "processes", p, "process", el("span", { class: "hf-node-top" }, H.mark(H.drawn("natures", p.nature), m.labels.natures[p.nature], "l"), H.code(p), (p.diamond || []).filter((d) => d.code).slice(0, 1).map((d) => el("a", { class: "hf-from hf-code", href: DA.xref.href(ui.ctx.key, d.code, "diamond"), "data-tip": "Vient de Diamond : " + d.code }, DA.icon("diamond"), d.code)),
      el("span", { class: "hf-grow" }), fold), opens(ui, "processes", p), change(p.hours),
    el("span", { class: "hf-node-facts muted" }, p.runs_per_year === null ? null : el("span", null, H.num(p.runs_per_year, 0) + " fois par an"), p.hours_year === null ? null : el("span", null, H.num(p.hours_year, 0) + " h libérées par an"),
      open ? null : el("span", null, steps.length + " étapes · " + count + " activités"), el("a", { href: H.href(ui.ctx, "compare", p.code) }, "Avant / après")));
    return el("div", { class: "hf-branch hf-trunk" + (open ? "" : " hf-folded") }, head,
      open ? el("ol", { class: "hf-kids" }, steps.map((e) => step(ui, e)), ui.editable ? el("li", { class: "hf-kid hf-kid-new" }, quick(ui, "steps", { process_id: p.id }, "＋ une étape", "Ajouter une étape à " + p.code)) : null) : null);
  }

  const REAL = "Chronométrez le même travail dans Testing, avant le changement, puis après. Sans l'avant, aucun gain ne se prouve.";
  H.EXTRA.steps = (ui, e) => el("div", { class: "hf-extra" }, el("h3", null, "Le gain réel"), el("p", { class: "muted" }, REAL), H.measure(ui, "step", e), H.ticket(ui, "steps", e));
  H.EXTRA.processes = (ui, p) => el("div", { class: "hf-extra" }, el("h3", null, "Le gain réel"), el("p", { class: "muted" }, REAL), el("div", { class: "hf-wave-actions" }, H.measure(ui, "process", p, "Mesurer ses heures"), H.measure(ui, "lead", p, "Mesurer son délai")));
  H.later = (table) => { H.pending = table; };

  H.page("tree", {
    title: "Arbre des processus",
    lead: "Un processus, ses étapes, puis ce qui se fait dans chacune. Trois à huit étapes suffisent : le détail se met dans les activités.",
    tables: ["processes", "steps", "activities"],
    actions: (ui) => [el("button", { type: "button", class: "btn btn-small", onclick: () => H.archives(ui) }, "Archives"),
      H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => ui.open("processes") }, H.NEW.processes))],
    draw(ui) {
      const m = ui.m;
      if (H.pending) { const t = H.pending; H.pending = null; ui.sel = { table: t, id: null, preset: {} }; }
      if (!m.processes.length) return DA.spaces.startHere("Le premier processus", "Donnez-lui un verbe et un résultat : « Livrer une nouvelle version », « Vérifier un calcul », « Répondre à un client ».",
        ui.editable ? [["Ajouter le premier processus", () => ui.open("processes"), true], ["Le faire avec une IA", () => H.rtOpen(ui.ctx, null, "interview")]] : []);
      const areas = Array.from(new Set(m.processes.map((p) => p.area || ""))), folded = m.processes.length > FOLD;
      const all = (open) => () => { m.processes.forEach((p) => { ui.memo["p" + p.id] = open; }); ui.redraw(); };
      return [el("div", { class: "hf-tree-key" }, el("span", { class: "hf-legend" }, ["human", "both", "ai", "auto", "none"].map((k) => H.actor(m, k))), el("span", { class: "hf-grow" }),
        el("button", { type: "button", class: "btn btn-small", onclick: all(true) }, "Tout déplier"), el("button", { type: "button", class: "btn btn-small", onclick: all(false) }, "Tout replier")),
      el("div", { class: "hf-tree" }, el("div", { class: "hf-tree-heads", "aria-hidden": "true" }, ["Processus", "Étapes", "Activités : qui agit aujourd'hui, qui agira demain"].map((t) => el("span", null, t))),
        areas.map((a) => el("section", { class: "hf-tree-area" }, el("h2", null, a ? H.picto(H.areaPicto(a), "l") : null, a || "Sans fonction"), m.processes.filter((p) => (p.area || "") === a).map((p) => process(ui, p, folded)))))];
    },
  });
})();
