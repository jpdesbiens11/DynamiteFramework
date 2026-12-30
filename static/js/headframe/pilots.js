/* Headframe · « Projets pilotes » (0.1.0): a demonstration, internal or with a customer. Five questions after The Innovator's Dilemma
   (C. M. Christensen) tell a disruptive change from an improvement: a disruptive one gets its own team, stakes and measures. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const TONE = { idea: "neutral", ready: "info", running: "warn", done: "ok" };

  function criterion(ui, c) {
    const show = (v) => H.num(v) + (c.unit && v !== null ? " " + c.unit : "");  // « — », never « — % »
    const state = c.met === null ? DA.badge("À mesurer", "neutral") : c.met ? DA.badge("Atteint", "ok") : DA.badge("Pas encore", "warn");
    return H.rowOpen(el("tr", null, el("td", null, H.code(c), " ", c.name), el("td", { class: "hf-n" }, show(c.baseline)), el("td", { class: "hf-n" }, show(c.target)), el("td", { class: "hf-n" }, H.real(ui, c, show)),
      el("td", null, state)), () => ui.open("criteria", c.id));
  }

  const mode = (m, p) => (p.mode_now ? DA.badge(m.labels.pilot_modes[p.mode_now], p.mode_now === "disruptive" ? "danger" : "info") : el("span", { class: "muted" }, el("span", null, "Disruptif ?"), " ", String(p.answered), " réponses sur 5"));

  /* 0.3.0 (D-F-027, JP: « il faut appliquer le modèle The Innovator's Dilemma »): each rule of the book, kept or not */
  const kept = (p) => p.rules.filter((r) => r.kept).length;
  const rules = (list) => el("ul", { class: "hf-plain hf-rules" }, list.map((r) => el("li", { class: r.kept ? "hf-kept" : "" }, el("span", { class: "hf-rule-mark", "aria-hidden": "true" }, r.kept ? "✓" : "○"), el("span", null, r.text),
    r.kept ? null : el("span", { class: "hf-missing" }, "à faire"))));

  function card(ui, p) {
    const m = ui.m, step = m.steps.find((e) => e.id === p.step_id);
    const facts = [["Avec", p.partner], ["Équipe", p.team], ["Protégé par", p.sponsor], ["Budget", p.budget === null ? "" : H.money(m, p.budget)], ["Dates", p.start_date || p.end_date ? H.date(p.start_date) + " → " + H.date(p.end_date) : ""],
      ["Rythme", p.pace], ["Emprunte", p.borrows], ["Ne suit pas", p.skips], ["Clôtures", p.fences]].filter(([, v]) => v);
    return el("article", { class: "hf-pilot" + (ui.sel && ui.sel.table === "pilots" && ui.sel.id === p.id ? " hf-sel" : "") },
      el("header", null, H.code(p), el("strong", null, p.name), DA.badge(m.labels.stages[p.stage], TONE[p.stage]), el("span", { class: "hf-fact" }, m.labels.pilot_kinds[p.kind]), mode(m, p)),
      p.hypothesis ? el("p", null, el("span", { class: "muted" }, "On veut vérifier : "), p.hypothesis) : null,
      el("dl", { class: "hf-facts" }, facts.flatMap(([k, v]) => [el("dt", null, k), el("dd", null, v)]), step ? [el("dt", null, "Étape"), el("dd", null, el("a", { href: H.href(ui.ctx, "tree", step.code) }, step.code), " ", step.name)] : null),
      p.criteria.length ? H.table(["Critère", "Avant", "Cible", "Mesuré", ""], p.criteria.map((c) => criterion(ui, c))) : el("p", { class: "hf-missing" }, "Aucun critère : écrivez-les avant de démarrer."),
      p.rules.length ? el("details", { class: "hf-dilemma", open: kept(p) < p.rules.length && p.stage !== "done" }, el("summary", { "data-new": "F0.3.0-dilemma" }, el("span", null, "The Innovator's Dilemma, appliqué"), " · ", el("span", null, kept(p) + " règles tenues sur " + p.rules.length)), rules(p.rules)) : null,
      p.decision ? el("p", { class: "hf-note" }, el("strong", null, "Décision : ", m.labels.decisions[p.decision]), p.learned ? " · " + p.learned : "") : p.learned ? el("p", { class: "hf-note" }, p.learned) : null,
      ui.editable ? el("div", { class: "hf-wave-actions" }, el("button", { type: "button", class: "btn btn-small", onclick: () => ui.open("pilots", p.id) }, "Modifier"), H.add(ui, "criteria", { pilot_id: p.id })) : null);
  }

  H.EXTRA.pilots = (ui, p) => el("div", { class: "hf-extra" }, el("p", { class: "muted" }, el("span", null, String(p.yes), " oui sur ", String(p.answered), " réponses."), " ",
    p.proposed ? el("span", null, "Les réponses proposent : ", ui.m.labels.pilot_modes[p.proposed], ".") : "Trois réponses au moins décident d'une proposition.", " Vous gardez le dernier mot."),
  p.rules.length ? rules(p.rules) : null);

  H.EXTRA.criteria = (ui, c) => el("div", { class: "hf-extra" }, el("h3", null, "Le résultat réel"), el("p", { class: "muted" }, "Mesuré dans Testing, il garde ses valeurs une par une, et une personne le conclut."), H.measure(ui, "criterion", c));

  H.page("pilots", {
    title: "Projets pilotes",
    lead: "Avant de changer l'entreprise, une démonstration courte : chez vous, ou avec un client qui accepte d'essayer. Ses critères s'écrivent d'avance.",
    tables: ["pilots", "criteria"],
    actions: (ui) => [H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => ui.open("pilots") }, H.NEW.pilots))],
    draw(ui) {
      const m = ui.m;
      const why = el("details", { class: "hf-group" }, el("summary", null, "Quand un changement est-il disruptif ?"), el("p", null, "Une bonne entreprise écoute ses meilleurs clients et améliore ce qu'elle vend. C'est justement ce qui lui fait manquer une "
        + "technologie d'abord moins bonne, plus simple, sur un petit marché. L'IA en ingénierie a souvent ce profil. Cinq questions aident à le voir :"), el("ol", null, m.labels.questions.map((q) => el("li", null, q))),
      el("p", null, el("strong", null, "Alors, deux voies en même temps."), " ", el("span", null, "Ce qui existe continue de s'améliorer, une vague à la fois, avec toutes les vérifications. Une petite équipe à part bâtit la suite sans attendre les vagues : elle emprunte les gens et les essais de l'entreprise, pas ses habitudes.")),
      el("p", { class: "muted" }, "D'après The Innovator's Dilemma, de Clayton M. Christensen. Le seuil de trois « oui » et les clôtures sont des choix maison."));
      if (!m.pilots.length) return [DA.spaces.startHere("Le premier pilote", "Choisissez une seule étape, quelques semaines, une petite équipe, et deux ou trois mesures.", ui.editable ? [["Ajouter un projet pilote", () => ui.open("pilots"), true]] : []), why];
      return [el("div", { class: "hf-pilots" }, m.pilots.map((p) => card(ui, p))), why];
    },
  });
})();
