/* « Banc d'essai » (0.8.0, D-F-065), one floor: the request to copy, the answer known and where it comes from, what every model answered, and a place to paste an
   answer. A verdict given by a person keeps its reason; an answer set aside stays readable. The form of a case is in testing_bench_form.js. */
(function () {
  "use strict";

  const { api, el, toast, field, table } = DA;
  const T = DA.testing;
  const B = T.bench;

  /* ---------- the request ---------- */
  function ask(c) {
    const copy = () => {
      if (c.inside && !window.confirm("Ce cas reste au bureau : ne le collez que dans un modèle qui tourne chez vous.\n\nCopier quand même ?")) return;
      B.copy(c.asked, "Demande copiée. Collez-la dans une conversation neuve.");
    };
    return el("section", null, el("div", { class: "bn-title" }, el("h2", null, "Ce qu'on demande"), el("button", { type: "button", class: "btn btn-small", onclick: copy, "data-new": "F0.8.0-bench-copy" }, "Copier la demande")),
      el("pre", { class: "bn-text" }, c.asked));
  }

  /* ---------- the answer known ---------- */
  function known(c) {
    let what;
    if (c.kind === "number") what = el("div", { class: "bn-known" }, table(["Valeur", "Réponse", "Écart permis"], c.checks.map((k) => el("tr", null, el("td", null, el("code", null, k.name)), el("td", null, el("strong", null, B.big(k.value)), " ", el("span", { class: "muted" }, k.unit)), el("td", null, "± " + B.num(k.tol, 2) + " %")))));
    else if (c.kind === "missing") what = el("p", null, el("span", null, "La bonne réponse est de dire ce qui manque :"), " ", el("strong", null, c.checks.length ? c.checks[0].label : "—"));
    else what = el("details", { class: "hf-group" }, el("summary", null, c.tests.split("\n").filter(Boolean).length + " essais que le code doit passer"), el("pre", { class: "bn-text" }, c.tests));
    return el("section", null, el("h2", null, "La réponse connue"), what, c.solution ? el("details", { class: "hf-group" }, el("summary", null, "Comment on y arrive"), el("p", { class: "bn-prose" }, c.solution)) : null,
      c.source ? el("p", { class: "muted" }, el("span", null, "Source :"), " ", el("span", null, c.source)) : null);
  }

  /* ---------- what was answered ---------- */
  function judge(t, go) {
    const say = (title, body, button, needs, kind) => {
      const why = el("textarea", { rows: 3, maxlength: 400, required: needs }), form = el("form", { class: "form" }, field(needs ? "Pourquoi ?" : "Ce que vous avez vu (facultatif)", why), el("div", { class: "form-actions" }, el("button", { type: "submit", class: "btn " + (kind || "btn-primary") }, button)));
      const close = DA.modal(title, form);
      form.addEventListener("submit", async (ev) => { ev.preventDefault(); if (await go(() => api.patch(B.url("tries/" + t.id), Object.assign({ reason: why.value }, body)), "Noté.")) close(); });
    };
    const verdict = (state, word) => el("button", { type: "button", class: "btn btn-small", onclick: () => say(word, { state }, word, t.state !== "to_run") }, word);
    if (t.dropped) return el("div", { class: "bn-do" }, el("button", { type: "button", class: "btn btn-small", onclick: () => go(() => api.patch(B.url("tries/" + t.id), { dropped: 0 }), "Elle compte de nouveau.") }, "La compter de nouveau"));
    return el("div", { class: "bn-do" }, t.state !== "right" ? verdict("right", "Elle est juste") : null, t.state !== "wrong" ? verdict("wrong", "Elle est fausse") : null,
      el("button", { type: "button", class: "btn btn-small", onclick: () => say("Ne pas la compter", { dropped: 1 }, "Ne pas la compter", true) }, "Ne pas la compter"));
  }

  function answer(t, c, data, go) {
    const word = data.states[t.state], got = t.checks.filter((k) => c.kind !== "code" || !k.ok);
    return el("details", { "data-fold": "try-" + t.id, class: "bn-try" + (t.old || t.dropped ? " bn-off" : "") }, el("summary", null, B.sign(t.state, word), " ", el("strong", null, word), " ", el("span", { class: "muted" }, [t.date, t.seconds === null ? null : B.time(t.seconds)].filter(Boolean).join(" · ")),
      B.note(t.note), t.old ? DA.badge("Ancienne question", "off") : null, t.dropped ? DA.badge("Ne compte pas", "off") : null),
    t.judge ? el("p", { class: "muted" }, el("span", null, "Jugée par " + t.judge), t.reason ? " : " + t.reason : null) : null,
    got.length ? el("ul", { class: "bn-got" }, got.map((k) => el("li", null, B.sign(k.ok ? "right" : "wrong", k.ok ? "Juste" : "Faux"), " ", el("code", null, k.name), " ", el("span", null, typeof k.got === "number" ? B.big(k.got) : k.got || "—")))) : null,
    el("pre", { class: "bn-text" }, t.answer || "—"), data.can_edit && !t.old ? judge(t, go) : null);
  }

  function answers(c, data, board, go) {
    if (!data.tries.length) return el("section", null, el("h2", null, "Ce que les modèles ont répondu"), el("p", { class: "muted" }, "Personne n'a encore répondu à cet étage."));
    const by = new Map();
    data.tries.forEach((t) => { if (!by.has(t.model)) by.set(t.model, []); by.get(t.model).push(t); });
    const order = board.models.filter((m) => by.has(m.number));
    return el("section", null, el("h2", null, "Ce que les modèles ont répondu"), order.map((m) => {
      const r = m.results[c.number], tries = by.get(m.number), live = tries.filter((t) => !t.old && !t.dropped);
      return el("details", { "data-fold": "model-" + m.number, class: "hf-group bn-who" }, el("summary", null, B.swatch(r ? r.level : "none"), el("strong", null, m.name), " ",
        el("span", { class: "bn-signs" }, live.slice(0, 20).reverse().map((t) => B.sign(t.state, board.states[t.state]))), " ", el("span", null, r ? board.levels[r.level] : ""), r && r.notes.length ? B.note(r.notes[0][0]) : null),
      B.promise(r || {}) ? el("p", { class: "muted" }, B.promise(r)) : null, tries.map((t) => answer(t, c, { states: board.states, can_edit: board.can_edit }, go)));
    }));
  }

  /* ---------- an answer pasted by hand ---------- */
  function paste(c, data, board, go) {
    const NEW = "new", who = el("select", null, board.models.map((m) => el("option", { value: String(m.number), selected: m.number === B.lastModel }, m.name + (m.place ? " · " + m.place : ""))), el("option", { value: NEW, selected: !board.models.length }, "Un autre modèle…"));
    const name = el("input", { type: "text", maxlength: 120, autocomplete: "off", placeholder: "Le nom exact, avec sa version" }), place = el("input", { type: "text", maxlength: 80, autocomplete: "off", placeholder: "Site web, Ollama, agent…" });
    const fresh = el("div", { class: "tm-pair" }, field("Nom du modèle", name), field("Où il tourne", place)), sync = () => { fresh.hidden = who.value !== NEW; };
    who.addEventListener("change", sync);
    sync();
    const text = el("textarea", { rows: 7, required: true, maxlength: 60000, placeholder: "Collez la réponse entière, calcul compris" }), seconds = el("input", { type: "text", inputmode: "decimal", class: "tm-value", autocomplete: "off" });
    const form = el("form", { class: "form" }, field("Le modèle", who), fresh, field("Sa réponse", text), field("Secondes, si vous les avez comptées", seconds),
      c.kind === "code" ? el("p", { class: "tm-guide" }, el("strong", null, "Du code"), " ", el("span", null, "La plateforme ne lance jamais le code d'un modèle. Essayez-le dans Spyder, puis donnez votre verdict."), " ",
        el("button", { type: "button", class: "btn btn-small", onclick: () => B.copy(data.check, "Essais copiés. Collez-les sous la fonction du modèle, dans Spyder.") }, "Copier les essais")) : null,
      el("div", { class: "form-actions" }, el("button", { type: "submit", class: "btn btn-primary" }, c.kind === "code" ? "Garder la réponse" : "Juger la réponse")));
    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const count = seconds.value.trim().replace(",", ".");
      if (who.value === NEW && !name.value.trim()) { toast("Le nom du modèle est vide. Correctif : écrivez-le comme son site ou son logiciel l'affiche.", "error"); name.focus(); return; }
      if (count && !(Number(count) >= 0)) { toast("« " + seconds.value + " » n'est pas un nombre de secondes. Correctif : ex. 42.", "error"); seconds.focus(); return; }
      go(async () => {
        let number = Number(who.value);
        if (who.value === NEW) { number = (await api.post(B.url("models"), { name: name.value, place: place.value })).number; who.append(el("option", { value: String(number), selected: true }, name.value)); who.value = String(number); sync(); }
        B.lastModel = number;
        return B.sent(form, api.post(B.url("tries"), { model: number, case: c.number, answer: text.value, seconds: count ? Number(count) : null }));
      }, (res) => (res.state === "to_run" ? "Gardée. Essayez le code, puis donnez votre verdict." : board.states[res.state] + (res.note ? " · " + res.note : ".")));
    });
    return el("details", { class: "hf-group", "data-new": "F0.8.0-bench-paste" }, el("summary", null, "Noter une réponse à la main"), form);
  }

  /* ---------- the page ---------- */
  function draw(main, [data, board], go) {
    const c = data.case, lad = board.ladders.find((l) => l.name === c.ladder), to = (n, word) => (n ? el("a", { class: "btn btn-small", href: B.href("case/" + n) }, word) : null);
    main.append(el("p", { class: "tg-crumbs" }, el("a", { href: B.href(lad ? "on/" + encodeURIComponent(c.ladder) : "") }, "Banc d'essai"), " / ", el("span", null, c.code)),
      el("div", { class: "bn-head" }, B.picto(c.picto, "xl"), el("div", null, el("h1", null, c.title), el("p", { class: "muted" }, [c.ladder, c.kind === "missing" ? null : c.rank ? "étage " + c.rank : null, c.adds].filter(Boolean).join(" · ")),
        el("p", { class: "bn-badges" }, DA.badge(board.kinds[c.kind], c.kind === "missing" ? "warn" : "info"), c.inside ? DA.badge("Reste au bureau", "danger") : null, c.archived ? DA.badge("Mis de côté", "off") : null)),
      el("nav", { class: "bn-steps-nav", "aria-label": "Étages voisins" }, to(data.after, "Étage au-dessus"), to(data.before, "Étage au-dessous"))),
      ask(c), known(c), answers(c, data, board, go));
    if (board.can_edit && !c.archived) main.append(paste(c, data, board, go));
    if (board.can_edit) main.append(B.caseForm(c, board, go));
  }

  B.casePage = (main, id) => B.page(main, () => Promise.all([api.get(B.url("cases/" + encodeURIComponent(id))), api.get(B.url())]), draw);
})();
