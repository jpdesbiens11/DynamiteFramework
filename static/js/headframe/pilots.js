/* Forge · « Projets pilotes » (0.1.0; drawn in 0.6.0, D-F-038): a demonstration, internal or with a customer, on the sheet of a creativity session -- the
   template the team liked in DynamiteAgile (D-O-138): a page of a notebook, its red margin, the title highlighted, the red ellipse for the stage, the
   drawing on the left (here, where each measure stands between today and its target), + − ? on the right, and the title block at the bottom.
   Five questions after The Innovator's Dilemma (C. M. Christensen) tell a disruptive change from an improvement: a disruptive one gets its own team,
   stakes and measures, behind a fence. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const OPEN = 3;  // up to three sheets are open at once; more, and each one waits folded
  const COSTS = ["investment", "recurring_cost"];

  /* ---------- the drawing of the sheet: each measure between today and its target ---------- */
  function criterion(ui, c) {
    const show = (v) => H.num(v) + (c.unit && v !== null ? " " + c.unit : ""), proven = c.proof && c.proof.state === "closed";  // « — », never « — % »
    return H.opens(el("li", { class: "hf-measure" + (ui.sel && ui.sel.table === "criteria" && ui.sel.id === c.id ? " hf-sel" : "") },
      el("div", { class: "hf-measure-name" }, H.picto(c.met === null ? "measure" : c.met ? "happy" : "fine"), el("div", null, el("button", { type: "button", class: "hf-name-btn", onclick: () => ui.open("criteria", c.id) }, c.name), H.code(c),
        c.met === null ? el("span", { class: "muted" }, "à mesurer") : DA.badge(c.met ? "Atteint" : "Pas encore", c.met ? "ok" : "warn"), proven ? H.real(ui, c, () => "") : null)),
      H.gauge(c.baseline, c.real, c.target, show, { now: proven ? "prouvé" : "mesuré" })), () => ui.open("criteria", c.id));
  }

  /* ---------- + − ? ---------- */
  function sums(ui, p, cost) {
    const m = ui.m, list = m.gains.filter((g) => g.pilot_id === p.id && COSTS.includes(g.kind) === cost);
    return list.length ? el("ul", { class: "hf-plain hf-sums" }, list.map((g) => el("li", null, H.picto(H.drawn("gains", g.kind), "s"), el("span", null, el("span", null, g.title), " ", el("a", { class: "hf-code", href: H.href(ui.ctx, "gains", g.code) }, g.code)),
      g.amount === null ? el("span", { class: "hf-missing" }, "à chiffrer") : el("span", { class: "hf-sum" }, el("strong", null, H.money(m, g.amount)), el("span", { class: "muted" }, g.kind === "investment" ? "une fois" : "par an"))))) : null;
  }
  const sign = (cls, mark, title, ...inside) => el("section", { class: "hf-sign-" + cls }, el("h3", null, el("span", { class: "hf-big-sign", "aria-hidden": "true" }, mark), el("span", null, title)), ...inside);

  function signs(ui, p) {
    const m = ui.m, gains = sums(ui, p, false), costs = sums(ui, p, true);
    return el("div", { class: "hf-signs" },
      sign("ask", "?", "On veut vérifier", p.hypothesis ? el("p", null, p.hypothesis) : el("p", { class: "hf-missing" }, "La question reste à écrire.")),
      sign("plus", "+", "Retombées attendues", p.benefits ? el("p", { class: "hf-text" }, p.benefits) : gains ? null : el("p", { class: "hf-missing" }, "À écrire : ce que l'idée rapporterait, et à qui."), gains),
      sign("minus", "−", "Ce que ça coûte", p.budget === null && !costs ? el("p", { class: "hf-missing" }, "Budget à noter.") : null, p.budget === null ? null : H.amount(m, p.budget, "budget du projet pilote", "money"), costs));
  }

  /* what it is set up with: a drawing for each means, its words beside it */
  const MEANS = [["tooling", "wrench", "Outils et modèles"], ["hardware", "hardware", "Matériel (HW)"], ["team", "team", "Équipe"]];
  const means = (p) => el("ul", { class: "hf-plain hf-means" }, MEANS.map(([key, picto, word]) => el("li", { class: p[key] ? "" : "hf-means-none" }, H.picto(picto, "l"), el("div", null, el("strong", null, word), el("div", { class: p[key] ? "hf-text" : "hf-missing" }, p[key] || "à écrire")))));

  /* 0.3.0 (D-F-027, JP: « il faut appliquer le modèle The Innovator's Dilemma »): each rule of the book, kept or not */
  const kept = (p) => p.rules.filter((r) => r.kept).length;
  const rules = (list) => el("ul", { class: "hf-plain hf-rules" }, list.map((r) => el("li", { class: r.kept ? "hf-kept" : "" }, el("span", { class: "hf-rule-mark", "aria-hidden": "true" }, r.kept ? "✓" : "○"), el("span", null, r.text),
    r.kept ? null : el("span", { class: "hf-missing" }, "à faire"))));

  /* a team apart lives behind its fence: what it borrows, what it does not follow, what even this team never does */
  function yard(p) {
    const facts = [["repeat", "Rythme", p.pace], ["link", "Emprunte", p.borrows], ["undo", "Ne suit pas", p.skips], ["fence", "Clôtures", p.fences]].filter(([, , v]) => v);
    const told = p.rules.length ? el("details", { class: "hf-dilemma", open: kept(p) < p.rules.length && p.stage !== "done" }, el("summary", { "data-new": "F0.3.0-dilemma" }, el("span", null, "The Innovator's Dilemma, appliqué"), " ",
      H.dots(kept(p), p.rules.length, kept(p) + " règles tenues sur " + p.rules.length), " ", el("span", null, kept(p) + " règles tenues sur " + p.rules.length)), rules(p.rules)) : null;
    if (!facts.length && !told) return null;
    const list = facts.length ? el("ul", { class: "hf-plain hf-means" }, facts.map(([picto, word, v]) => el("li", null, H.picto(picto, "l"), el("div", null, el("strong", null, word), el("div", { class: "hf-text" }, v))))) : null;
    return p.apart ? H.fence(list, told) : el("div", { class: "hf-yard-open" }, list, told);
  }

  function title(ui, p) {
    const m = ui.m, disruptive = p.mode_now === "disruptive", open = ui.memo["pp" + p.id];
    return el("header", { class: "hf-note-head" }, H.picto(p.mode_now ? H.drawn("modes", p.mode_now) : "innovate", "xl"),
      el("div", { class: "hf-note-title" }, el("button", { type: "button", class: "hf-name-btn", onclick: () => ui.open("pilots", p.id) }, el("mark", null, p.name)), " ", H.code(p),
        el("div", { class: "hf-note-kind" }, H.sign(H.drawn("partners", p.kind), m.labels.pilot_kinds[p.kind], "s"), p.mode_now ? el("strong", { class: disruptive ? "hf-disruptive" : "" }, m.labels.pilot_modes[p.mode_now]) : el("span", { class: "muted" }, el("span", null, "Disruptif ?"), " ", String(p.answered), " réponses sur 5"))),
      el("span", { class: "hf-ellipse hf-ellipse-" + p.stage }, m.labels.stages[p.stage]),
      el("button", { type: "button", class: "hf-fold", "aria-expanded": String(open), "aria-label": (open ? "Replier " : "Déplier ") + p.code, onclick: () => { ui.memo["pp" + p.id] = !open; ui.redraw(); } }, open ? "▾" : "▸"));
  }

  function block(ui, p) {  // the title block of a drawing: who, where, when
    const m = ui.m, step = m.steps.find((e) => e.id === p.step_id), process = step ? null : m.processes.find((x) => x.id === p.process_id), place = step || process;
    const rows = [[step ? "Étape" : "Processus", place ? [el("a", { class: "hf-code", href: H.href(ui.ctx, "tree", place.code) }, place.code), " ", place.name] : null], ["Avec", p.partner], ["Protégé par", p.sponsor],
      ["Dates", p.start_date || p.end_date ? H.date(p.start_date) + " → " + H.date(p.end_date) : null]].filter(([, v]) => v);
    return rows.length ? el("dl", { class: "hf-title-block" }, rows.map(([k, v]) => el("div", null, el("dt", null, k), el("dd", null, v)))) : null;
  }

  function sheet(ui, p) {
    const m = ui.m, open = ui.memo["pp" + p.id], cls = "hf-note-sheet" + (ui.sel && ui.sel.table === "pilots" && ui.sel.id === p.id ? " hf-sel" : "") + (open ? "" : " hf-note-folded");
    const gauges = p.criteria.length ? el("ul", { class: "hf-plain hf-measures" }, p.criteria.map((c) => criterion(ui, c))) : el("p", { class: "hf-missing" }, H.picto("measure"), " ", el("span", null, "Aucun critère : écrivez-les avant de démarrer."));
    const end = p.decision || p.learned ? el("p", { class: "hf-note" }, p.decision ? el("strong", null, "Décision : ", m.labels.decisions[p.decision]) : null, p.decision && p.learned ? " · " : null, p.learned || null) : null;
    if (!open) return el("article", { class: cls }, title(ui, p), p.hypothesis ? el("p", { class: "hf-question" }, el("span", { class: "hf-big-sign hf-ask", "aria-hidden": "true" }, "?"), " ", p.hypothesis) : null, gauges, end);
    return el("article", { class: cls }, title(ui, p), el("div", { class: "hf-note-body" }, el("div", { class: "hf-note-drawing" }, el("h3", null, "Ce qui tranchera"), gauges, H.guarded(ui, H.add(ui, "criteria", { pilot_id: p.id }))), signs(ui, p)),
      el("section", null, el("h3", { "data-new": "F0.5.0-idea" }, "Mode d'implantation"), means(p)), yard(p), end, block(ui, p));
  }

  H.EXTRA.pilots = (ui, p) => el("div", { class: "hf-extra" }, el("p", { class: "muted" }, el("span", null, String(p.yes), " oui sur ", String(p.answered), " réponses."), " ",
    p.proposed ? el("span", null, "Les réponses proposent : ", ui.m.labels.pilot_modes[p.proposed], ".") : "Trois réponses au moins décident d'une proposition.", " Vous gardez le dernier mot."),
  p.rules.length ? rules(p.rules) : null);

  H.EXTRA.criteria = (ui, c) => el("div", { class: "hf-extra" }, el("h3", null, "Le résultat réel"), el("p", { class: "muted" }, "Mesuré dans Testing, il garde ses valeurs une par une, et une personne le conclut."), H.measure(ui, "criterion", c));

  /* the two roads, drawn: what exists goes up step by step, what is disruptive leaves on its own */
  const why = (m) => el("details", { class: "hf-group" }, el("summary", null, "Quand un changement est-il disruptif ?"), el("p", null, "Une bonne entreprise écoute ses meilleurs clients et améliore ce qu'elle vend. C'est justement ce qui lui fait manquer une "
    + "technologie d'abord moins bonne, plus simple, sur un petit marché. L'IA en ingénierie a souvent ce profil. Cinq questions aident à le voir :"), el("ol", null, m.labels.questions.map((q) => el("li", null, q))),
  el("p", null, el("strong", null, "Alors, deux voies en même temps."), " ", el("span", null, "Ce qui existe continue de s'améliorer, une vague à la fois, avec toutes les vérifications. Une petite équipe à part bâtit la suite sans attendre les vagues : elle emprunte les gens et les essais de l'entreprise, pas ses habitudes.")),
  el("p", { class: "muted" }, "D'après The Innovator's Dilemma, de Clayton M. Christensen. Le seuil de trois « oui » et les clôtures sont des choix maison."));

  H.page("pilots", {
    title: "Projets pilotes",
    lead: "Une idée proposée devient une preuve de concept : une démonstration courte, chez vous ou avec un client qui accepte d'essayer. On écrit d'avance ce qu'elle rapporterait, comment on la met en place et ce qui tranchera.",
    tables: ["pilots", "criteria"],
    actions: (ui) => [H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => ui.open("pilots") }, H.NEW.pilots))],
    draw(ui) {
      const m = ui.m;
      if (!m.pilots.length) return [DA.spaces.startHere("Le premier pilote", "Choisissez une seule étape, quelques semaines, une petite équipe, et deux ou trois mesures.", ui.editable ? [["Ajouter un projet pilote", () => ui.open("pilots"), true]] : []), why(m)];
      const hot = ui.sel && (ui.sel.table === "pilots" ? ui.sel.id : (m.criteria.find((c) => ui.sel.table === "criteria" && c.id === ui.sel.id) || {}).pilot_id);
      m.pilots.forEach((p) => { if (!(("pp" + p.id) in ui.memo)) ui.memo["pp" + p.id] = m.pilots.length <= OPEN; });
      if (hot && ui.memo.hot !== hot) { ui.memo.hot = hot; ui.memo["pp" + hot] = true; }  // the sheet one comes for is open
      const all = m.pilots.every((p) => ui.memo["pp" + p.id]);
      return [m.pilots.length > 1 ? el("div", { class: "hf-toolbar" }, el("button", { type: "button", class: "btn btn-small", onclick: () => { m.pilots.forEach((p) => { ui.memo["pp" + p.id] = !all; }); ui.redraw(); } }, all ? "Tout replier" : "Tout déplier")) : null,
        el("div", { class: "hf-pilots" }, m.pilots.map((p) => sheet(ui, p))), why(m)];
    },
  });
})();
