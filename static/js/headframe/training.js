/* Headframe · « Formation » (0.2.0, D-F-018, JP: « aider les gens à se former »): who must learn what for a step to change, and the lesson
   itself. The lesson and its test live in Training, for the whole Space; a person adds it to their own plan. Here, how many people can do
   the step alone, never who. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const TONE = { planned: "neutral", running: "warn", done: "ok" };
  const EXAMPLE = "# Quiz : Juger la réponse d'une IA\npass: 80\n\n## L'IA donne un résultat sans dire comment. Que faites-vous ?\n- [ ] Je le garde, il a l'air juste\n- [x] Je le compare à un cas dont je connais la réponse\n- [ ] Je lui demande si elle est sûre\n> Une IA se dit souvent sûre. Seule une comparaison le prouve.\n";

  const sum = (list) => { const known = list.filter((v) => v !== null); return known.length ? known.reduce((a, b) => a + b, 0) : null; };

  function tiles(ui) {
    const m = ui.m, all = m.trainings, left = sum(all.map((f) => f.left)), hours = sum(all.map((f) => f.hours_total)), cost = sum(all.map((f) => f.cost));
    const written = all.filter((f) => f.topic).length;
    return el("div", { class: "hf-tiles" }, H.tile("Places à combler", left === null ? "—" : H.num(left, 0), "une personne compte une fois par formation"), H.tile("Heures de formation", hours === null ? "—" : H.num(hours, 0) + " h", "pour tous"),
      H.tile("Coût de ces heures", H.money(m, cost), cost === null ? "le taux horaire reste à donner" : "au taux horaire"), H.tile("Leçons écrites", written + " / " + all.length, "à lire dans Training", written === all.length ? "good" : ""));
  }

  function where(ui, f) {
    const m = ui.m, of = (table, id) => m[table].find((r) => r.id === id);
    return [of("steps", f.step_id) || of("processes", f.process_id), of("tools", f.tool_id)].filter(Boolean);
  }

  function people(f) {
    if (f.people === null) return el("span", { class: "hf-missing" }, "à compter");
    const bar = el("span", { class: "hf-mini-bar" });
    bar.style.width = (f.people ? Math.min(100, 100 * (f.trained || 0) / f.people) : 0) + "%";
    return [el("span", { class: "hf-mini" }, bar), el("span", null, (f.trained || 0) + " / " + f.people)];
  }

  function lesson(f) {
    if (!f.topic) return el("span", { class: "hf-missing" }, "à écrire");
    return [el("span", { class: "nowrap" }, f.topic.questions ? f.topic.questions + " question(s)" : "sans test"), f.topic.passed === null ? null : el("div", { class: "muted" }, f.topic.passed + " ont réussi")];
  }

  function row(ui, f, compact) {
    const m = ui.m;
    return H.rowOpen(el("tr", { class: ui.sel && ui.sel.id === f.id ? "hf-sel" : "" }, el("td", null, H.code(f)), el("td", null, el("strong", null, f.title), el("div", { class: "muted" }, f.audience || "Pour qui ?")),
      compact ? null : el("td", null, where(ui, f).map((r) => el("div", null, H.code(r), " ", H.name(r)))), compact ? null : el("td", null, m.labels.formats[f.format]), el("td", { class: "nowrap" }, people(f)),
      compact ? null : el("td", { class: "hf-n" }, f.hours === null ? "—" : H.num(f.hours) + " h"), el("td", null, lesson(f)), el("td", null, DA.badge(m.labels.training_statuses[f.status], TONE[f.status]))), () => ui.open("trainings", f.id));
  }

  /* ---------- the lesson, in the panel ---------- */
  H.EXTRA.trainings = (ui, f) => {
    const t = f.topic || { content: "", reference: "", quiz_md: "" };
    if (!ui.lesson || ui.lesson.id !== f.id) ui.lesson = { id: f.id, values: {} };
    const draft = ui.lesson.values, values = Object.assign({ content: t.content, reference: t.reference, quiz_md: t.quiz_md }, draft);
    const keep = (key, node) => { node.addEventListener("input", () => { draft[key] = node.value; }); node.disabled = !ui.editable; return node; };
    const content = keep("content", el("textarea", { rows: 8, maxlength: 6000 }, values.content)), reference = keep("reference", el("input", { type: "text", maxlength: 400, value: values.reference || "", placeholder: "https://… ou #/dynamite/…" }));
    const quiz = keep("quiz_md", el("textarea", { rows: 9, maxlength: 60000, class: "hf-ai-text", spellcheck: "false" }, values.quiz_md));
    const said = el("p", { class: "muted", role: "status" });
    const check = async () => {
      if (!quiz.value.trim()) { said.textContent = "Pas de test : la leçon se lit, sans plus."; return; }
      try {
        const r = await DA.api.post("/api/training/quiz-check", { quiz_md: quiz.value });
        said.textContent = r.problems.length ? r.problems.join(" ") : r.questions + " question(s), réussite à " + r.pass + " %.";
        said.className = r.problems.length ? "hf-missing" : "muted";
      } catch (err) { DA.toast(err.message, "error"); }
    };
    const save = async () => { if (await ui.run("post", "/trainings/" + f.id + "/topic", { content: content.value, reference: reference.value, quiz_md: quiz.value }, "Leçon enregistrée dans Training.")) ui.lesson = null; };
    const mine = async () => {
      try { await DA.api.post(H.base(ui.ctx) + "/trainings/" + f.id + "/plan", {}); DA.toast("Ajoutée à votre plan de formation.", "success"); } catch (err) { DA.toast(err.message, "error"); }
    };
    return el("div", { class: "hf-extra" }, el("h3", null, "La leçon"), el("p", { class: "muted" }, "Une page suffit : pourquoi ce geste, comment le faire, l'erreur à éviter. Le test se passe dans Training."),
      DA.field("Contenu", content), DA.field("Pour aller plus loin (lien)", reference), ui.editable ? DA.field("Test, en Markdown", quiz, "« ## » une question, « - [x] » la bonne réponse, « - [ ] » une mauvaise, « > » l'explication.")
        : el("p", { class: "muted" }, t.questions ? "Le test de cette leçon se passe dans Training ; ses réponses ne s'affichent pas ici." : "Cette leçon n'a pas de test."), said,
      ui.editable ? el("div", { class: "hf-wave-actions" }, el("button", { type: "button", class: "btn btn-small btn-primary", onclick: save }, "Enregistrer la leçon"), el("button", { type: "button", class: "btn btn-small", onclick: check }, "Vérifier le test"),
        values.quiz_md ? null : el("button", { type: "button", class: "btn btn-small", onclick: () => { quiz.value = EXAMPLE; draft.quiz_md = EXAMPLE; check(); } }, "Partir d'un exemple")) : null,
      f.topic ? [el("div", { class: "hf-wave-actions" }, el("button", { type: "button", class: "btn btn-small", onclick: mine }, "Ajouter à mon plan"), el("a", { class: "btn btn-small", href: "#/training" }, "Ouvrir Training")),
        el("p", { class: "muted" }, f.topic.started === null ? "Moins de trois personnes l'ont commencée : leur nombre reste caché." : el("span", null, f.topic.started + " l'ont commencée, " + f.topic.passed + " ont réussi."))] : null);
  };

  H.page("training", {
    title: "Formation",
    lead: "Un outil ne rapporte que si les gens s'en servent bien, et lui disent non quand il le faut. Une formation par geste nouveau, sur un vrai cas.",
    tables: ["trainings"],
    actions: (ui) => [ui.m.trainings.length ? el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/training.csv", download: "" }, "Exporter (.csv)") : null,
      H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => ui.open("trainings") }, H.NEW.trainings))],
    draw(ui) {
      const m = ui.m, compact = !!ui.sel;
      if (!m.trainings.length) return DA.spaces.startHere("La première formation", "Une étape qui change demande un geste nouveau : juger ce que l'IA propose, bien lui demander, savoir dire non. Nommez ce geste, puis écrivez une leçon d'une page.",
        ui.editable ? [["Ajouter une formation", () => ui.open("trainings"), true], ["Le faire avec une IA", () => H.rtOpen(ui.ctx, null, "interview")]] : []);
      const heads = ["Code", "Ce qu'on apprend", compact ? null : "Pour quel changement", compact ? null : "Forme", "Personnes formées", compact ? null : "Heures", "Leçon", "Avancement"].filter(Boolean);
      return [tiles(ui), H.table(heads, m.trainings.map((f) => row(ui, f, compact))),
        el("p", { class: "hf-note" }, "« Personnes formées » compte celles qui font l'étape seules, sans aide. Le test réussi aide à le voir ; il ne le remplace pas.")];
    },
  });
})();
