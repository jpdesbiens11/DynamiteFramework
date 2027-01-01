/* Forge · « Analyse de risques » (0.1.0, from DynamiteAgile's project risks): what may go wrong in a function of the company, and
   the test that proves it is under control. H.proof is the same block for the process DFMEA: the state is read in Testing. Drawn in 0.6.0
   (D-F-038): the shields first -- how many risks are held, by what proof -- then the map, each risk with its shield. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const VERDICT = { passed: "ok", derogation: "warn", failed: "danger", not_run: "neutral" };

  /* ---------- the proof: tests linked to a risk ---------- */
  function newTest(ui, table, item) {
    const f = { title: el("input", { type: "text", maxlength: 200 }), objective: el("textarea", { rows: 2, maxlength: 2000 }), acceptance: el("textarea", { rows: 2, maxlength: 2000 }) };
    let close = () => {};
    const form = el("form", { class: "form" }, el("p", { class: "muted" }, "L'essai naît en brouillon dans la Test Base de ce Space, lié à ", item.code, "."), DA.field("Nom de l'essai", f.title, "Vide : « Vérifier que ce risque est contrôlé »."),
      DA.field("But", f.objective), DA.field("Critère d'acceptation", f.acceptance, "À partir de quel résultat dit-on que le risque est contrôlé ? Un nombre si possible."), el("div", { class: "form-actions" }, el("button", { type: "submit", class: "btn btn-primary" }, "Créer l'essai")));
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const res = await ui.run("post", "/" + table + "/" + item.id + "/tests", { title: f.title.value, objective: f.objective.value, acceptance: f.acceptance.value }, (r) => "Essai " + r.test + " créé.");
      if (res) { H.choices = null; close(); }
    });
    close = DA.modal("Nouvel essai pour " + item.code, form);
  }

  async function pickTest(ui, table, item) {
    let all;
    try { all = H.choices && H.choices.pid === ui.ctx.pid ? H.choices.tests : (await DA.api.get(H.base(ui.ctx) + "/tests")).tests; } catch (err) { DA.toast(err.message, "error"); return; }
    H.choices = { pid: ui.ctx.pid, tests: all };
    const have = item.tests.map((t) => t.test_id), list = el("ul", { class: "hf-plain hf-choices" }), search = el("input", { type: "search", placeholder: "Chercher un essai", "aria-label": "Chercher un essai" });
    let close = () => {};
    const show = () => {
      DA.clear(list);
      const q = search.value.trim().toLowerCase();
      all.filter((t) => !have.includes(t.test_id) && (!q || (t.test_id + " " + t.title).toLowerCase().includes(q))).slice(0, 40).forEach((t) => list.append(el("li", null, el("button", { type: "button", class: "hf-line", onclick: async () => {
        if (await ui.run("put", "/" + table + "/" + item.id + "/tests", { add: t.test_id }, t.test_id + " lié à " + item.code + ".")) close();
      } }, el("span", { class: "hf-code" }, t.test_id), el("span", { class: "hf-line-name" }, t.title), el("span", { class: "muted hf-accept" }, t.acceptance || "")))));
      if (!list.children.length) list.append(el("li", { class: "muted" }, "Aucun essai ne correspond."));
    };
    search.addEventListener("input", show);
    show();
    close = DA.modal("Choisir un essai", el("div", { class: "form" }, DA.field("Chercher un essai", search), list));
    search.focus();
  }

  H.proof = function (ui, table, item) {
    const off = (t) => ui.run("put", "/" + table + "/" + item.id + "/tests", { remove: t.test_id }, t.test_id + " retiré.");
    return el("div", { class: "hf-extra" }, el("h3", null, "Est-il contrôlé ? ", H.control(ui.m, item)),
      item.tests.length ? el("ul", { class: "hf-plain hf-tests" }, item.tests.map((t) => el("li", null, el("a", { class: "hf-code", href: "#/testing/" + ui.ctx.key + "/test/" + t.test_id }, t.test_id), " ", t.title, " ", DA.badge(t.verdict_label, VERDICT[t.verdict]),
        ui.editable ? el("button", { type: "button", class: "hf-x", "aria-label": "Retirer " + t.test_id, onclick: () => off(t) }, "×") : null,
        t.elsewhere.length ? el("div", { class: "muted" }, "Mesuré ailleurs, donc rien de prouvé ici :", " ", el("span", { class: "hf-code" }, t.elsewhere.join(", ")), ". ", "Mesurez ce dont parle ce risque, ou placez l'outil mesuré dans une de ses activités.") : null))) : el("p", { class: "muted" }, "Aucun essai lié. Une action faite n'est pas une preuve : c'est l'essai qui dit si le risque est contrôlé."),
      ui.editable ? el("div", { class: "hf-wave-actions" }, el("button", { type: "button", class: "btn btn-small", onclick: () => pickTest(ui, table, item) }, "Lier un essai"), el("button", { type: "button", class: "btn btn-small", onclick: () => newTest(ui, table, item) }, "Créer un essai"),
        item.tests.length ? el("a", { class: "btn btn-small", href: "#/testing/" + ui.ctx.key + "/plans" }, "Ouvrir les Test Plans") : null) : null,
      el("div", { class: "hf-follow" }, H.ticket(ui, table, item)));
  };
  H.EXTRA.risks = (ui, r) => H.proof(ui, "risks", r);

  /* ---------- the shields: what holds the high risks today ---------- */
  const SHIELDS = ["passed", "todo", "failed", "none"];
  function shields(ui) {
    const m = ui.m, high = m.risks.filter((r) => r.high), on = ui.memo.shield;
    if (!high.length) return el("p", { class: "muted hf-sign" }, H.picto("shield_ok", "l"), el("span", null, "Aucun risque élevé noté."));
    return el("div", { class: "hf-shields", role: "group", "aria-label": "Les risques élevés, selon leur preuve" }, SHIELDS.map((k) => {
      const n = high.filter((r) => r.control === k).length;
      return el("button", { type: "button", class: "hf-shield" + (n ? "" : " hf-shield-zero"), disabled: !n, "aria-pressed": String(on === k), onclick: () => { ui.memo.shield = on === k ? null : k; ui.redraw(); } },
        H.picto(H.drawn("control", k), "xl"), el("span", null, el("strong", null, String(n)), el("span", null, m.labels.control[k])));
    }));
  }

  /* ---------- the map: probability × impact ---------- */
  function map(ui) {
    const m = ui.m, after = !!ui.memo.after, room = 4;
    const at = (r) => (after && r.residual_p && r.residual_i ? [r.residual_p, r.residual_i] : [r.probability, r.impact]).join(":");
    const grid = el("div", { class: "hf-map", role: "grid", "aria-label": "Carte des risques : probabilité × impact" });
    for (let p = 5; p >= 1; p -= 1) {
      grid.append(el("span", { class: "hf-map-tick" }, String(p)));
      for (let i = 1; i <= 5; i += 1) {
        const k = p + ":" + i, here = m.risks.filter((r) => at(r) === k), s = p * i, few = here.length > room ? here.slice(0, room - 1) : here;
        grid.append(el("button", { type: "button", class: "hf-map-cell hf-lv-" + (s >= 15 ? "critique" : s >= 10 ? "eleve" : s >= 5 ? "moyen" : "faible") + (ui.memo.cell === k ? " hf-map-on" : ""), "aria-label": "Probabilité " + p + ", impact " + i + " : " + here.length + " risque(s)",
          disabled: !here.length, onclick: () => { ui.memo.cell = ui.memo.cell === k ? null : k; ui.redraw(); } }, few.map((r) => el("span", { class: "hf-map-risk" }, H.picto(r.control === "none" && !r.high ? "risk" : H.drawn("control", r.control), "s"), r.code)),
        here.length > few.length ? el("span", { class: "hf-map-more" }, "+" + (here.length - few.length)) : null));
      }
    }
    grid.append(el("span", null), ...[1, 2, 3, 4, 5].map((i) => el("span", { class: "hf-map-tick" }, String(i))));
    const tab = (v, label) => el("button", { type: "button", class: "btn btn-small", "aria-pressed": String(after === v), onclick: () => { ui.memo.after = v; ui.memo.cell = null; ui.redraw(); } }, label);
    return el("div", { class: "hf-map-box" }, el("div", { class: "hf-wave-actions" }, tab(false, "Maintenant"), tab(true, "Après les actions")), el("div", { class: "hf-map-frame" }, el("span", { class: "hf-map-y" }, "Probabilité"), grid, el("span", { class: "hf-map-x" }, "Impact")));
  }

  H.page("risks", {
    title: "Analyse de risques",
    lead: "Ce qui peut mal tourner quand un processus change. Un risque élevé n'est contrôlé que lorsque son essai a réussi, jamais parce que son action est cochée.",
    tables: ["risks"],
    actions: (ui) => [ui.m.risks.length ? el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/risks.csv", download: "" }, "Exporter (.csv)") : null, H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => ui.open("risks") }, H.NEW.risks))],
    draw(ui) {
      const m = ui.m, compact = !!ui.sel;
      if (!m.risks.length) return DA.spaces.startHere("Les premiers risques", "Réunissez l'équipe vingt minutes : si l'IA se trompe, qui le voit ? Quelles données sortent ? Que perd-on si l'outil disparaît ? Une ligne par réponse.",
        ui.editable ? [["Ajouter un risque", () => ui.open("risks"), true], ["Le faire avec une IA", () => H.rtOpen(ui.ctx, null, "interview")]] : []);
      const at = (r) => (ui.memo.after && r.residual_p && r.residual_i ? [r.residual_p, r.residual_i] : [r.probability, r.impact]).join(":");
      const held = (r) => !ui.memo.shield || (r.high && r.control === ui.memo.shield), list = m.risks.filter((r) => (!ui.memo.cell || at(r) === ui.memo.cell) && held(r)).sort((a, b) => b.score - a.score || a.number - b.number);
      const where = (r) => { const e = m.steps.find((x) => x.id === r.step_id), p = m.processes.find((x) => x.id === r.process_id); return e ? e.code : p ? p.code : "—"; };
      const heads = ["Risque", "Score", "Contrôle", compact ? null : "Où", compact ? null : "Action", compact ? null : "Responsable", compact ? null : "Échéance"].filter(Boolean);
      return [el("div", { class: "hf-risks" + (compact ? " hf-narrow" : "") }, map(ui), el("section", null, el("h2", null, "Qu'est-ce qui tient les risques élevés ?"), el("p", { class: "muted" }, "Un clic sur un bouclier, ou sur une case de la carte, garde seulement ses risques."), shields(ui))),
        ui.memo.cell || ui.memo.shield ? el("div", { class: "hf-toolbar" }, el("button", { type: "button", class: "btn btn-small", onclick: () => { ui.memo.cell = null; ui.memo.shield = null; ui.redraw(); } }, "Voir tous les risques")) : null,
        H.table(heads, list.map((r) => H.rowOpen(el("tr", { class: ui.sel && ui.sel.id === r.id ? "hf-sel" : "" },
        el("td", null, el("span", { class: "hf-step-of" }, H.mark(H.drawn("risks", r.category), m.labels.risk_categories[r.category], "l"), el("span", null, H.code(r), " ", el("strong", null, r.title), el("div", { class: "muted" }, m.labels.risk_categories[r.category])))), el("td", null, H.score(r)), el("td", null, H.control(m, r)), compact ? null : el("td", { class: "nowrap" }, where(r)),
        compact ? null : el("td", null, r.action || el("span", { class: "hf-missing" }, "à choisir"), r.ticket ? [" ", el("a", { href: r.ticket.href, onclick: (ev) => ev.stopPropagation() }, r.ticket.key)] : null), compact ? null : el("td", null, r.owner_name || el("span", { class: "muted" }, "—")),
        compact ? null : el("td", { class: "nowrap" + (r.late ? " hf-missing" : "") }, H.date(r.due_date))), () => ui.open("risks", r.id))))];
    },
  });
})();
