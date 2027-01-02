/* « Banc d'essai » (0.8.0, D-F-065), one model: how high it holds on each scaffold, the mistakes it makes, its time and its money -- and the way to Forge, where a
   decision is taken: its result becomes a measure of its option, which a person concludes (D-F-019). */
(function () {
  "use strict";

  const { api, el, toast, field } = DA;
  const T = DA.testing;
  const B = T.bench;

  /* in one sentence, what this model may be given */
  function verdict(m, lad) {
    const floors = lad.steps.filter((s) => s.kind !== "missing"), up = m.heights[lad.name], sum = m.sums[lad.name];
    if (!sum.total) return el("p", { class: "muted" }, "Pas essayé encore.");
    const next = floors[up], r = next ? m.results[next.number] : null;
    return el("p", { class: "bn-verdict" }, el("strong", null, up ? "Il tient " + up + (up > 1 ? " étages" : " étage") + " sur " + floors.length + "." : "Il ne tient pas le premier étage."), " ",
      next ? el("span", null, el("span", null, r.level === "none" ? "Prochain essai :" : "Il s'arrête ici :"), " ", el("a", { href: B.href("case/" + next.number) }, next.adds || next.title)) : el("span", null, "Il lui faut des cas plus difficiles."));
  }

  function floors(data, m, lad) {
    const row = (s) => {
      const r = m.results[s.number], trap = s.kind === "missing";
      return el("li", { class: "bn-line" + (trap ? " bn-apart" : "") }, B.swatch(r.level), B.picto(s.picto), el("a", { href: B.href("case/" + s.number) }, trap ? "S'il manque une donnée" : s.adds || s.title),
        el("span", null, el("strong", null, trap && r.total ? (r.level === "holds" ? "Il le dit" : r.level === "falls" ? "Il ne le dit pas" : "Pas toujours") : data.levels[r.level]), " ", el("span", { class: "muted" }, B.score(r))), el("span", { class: "muted bn-when" }, r.total ? B.time(r.seconds) : ""),
        r.notes.length ? B.note(r.notes[0][0]) : null);
    };
    const trap = (s) => s.kind === "missing";
    return el("section", null, el("h2", null, lad.name), verdict(m, lad), el("ol", { class: "bn-lines" }, lad.steps.filter((s) => !trap(s)).reverse().concat(lad.steps.filter(trap)).map(row)));
  }

  function forge(data, m, go) {
    const pick = el("select", { "aria-label": "Option de Forge" }, el("option", { value: "" }, "—"), data.options.map(([id, label]) => el("option", { value: String(id), selected: m.option && m.option.id === id }, label)));
    pick.addEventListener("change", () => go(() => api.patch(B.url("models/" + m.number), { option_id: pick.value ? Number(pick.value) : null, was: { option_id: m.option ? m.option.id : null } }), "Enregistré."));
    const carry = async () => {
      const res = await go(() => api.post(B.url("models/" + m.number + "/forge")), (r) => (r.already ? "Déjà porté : ce résultat est dans " + r.code + "." : B.num(r.value) + " % de réponses justes, dans " + r.code + "."));
      if (res) location.hash = T.href("measures/" + res.code);
    };
    return el("section", null, el("h2", null, "Porter dans Forge"), el("p", { class: "muted" }, "Forge compare les options et leur coût. Le résultat du banc y devient une mesure : une personne dit ce qui suffit, puis conclut."),
      data.options.length ? el("div", { class: "tm-add" }, field("Son option", pick), m.option ? el("button", { type: "button", class: "btn btn-primary", "data-new": "F0.8.0-bench-forge", disabled: !m.total, onclick: carry }, "Porter le résultat") : null)
        : el("p", null, el("span", null, "Ce Space n'a aucune option."), " ", el("a", { href: "#/forge/" + T.space + "/options" }, "En ajouter une dans Forge")));
  }

  function settings(m, go) {
    const f = { name: el("input", { type: "text", maxlength: 120, value: m.name, required: true, autocomplete: "off" }), place: el("input", { type: "text", maxlength: 80, value: m.place, autocomplete: "off" }), local: el("input", { type: "checkbox", checked: m.local ? true : null }), note: el("textarea", { rows: 3, maxlength: 1000 }, m.note) };
    const changed = DA.edits(() => ({ name: f.name.value, place: f.place.value, local: f.local.checked ? 1 : 0, note: f.note.value }), Object.assign({}, m, { local: m.local ? 1 : 0 }));
    const form = el("form", { class: "form" }, field("Nom du modèle", f.name), field("Où il tourne", f.place), el("label", { class: "bn-check" }, f.local, " ", el("span", null, "Sur un poste de l'entreprise : rien ne sort")), field("Note", f.note), el("div", { class: "form-actions" }, el("button", { type: "submit", class: "btn btn-small btn-primary" }, "Enregistrer")));
    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const body = changed();
      if (!body) { toast("Aucun changement.", "success"); return; }
      go(() => B.sent(form, api.patch(B.url("models/" + m.number), body)), "Enregistré.");
    });
    return el("details", { class: "hf-group" }, el("summary", null, "Modifier ce modèle"), form, el("button", { type: "button", class: "btn btn-small", onclick: () => go(() => api.patch(B.url("models/" + m.number), { archived: 1, was: { archived: 0 } }), "Mis de côté. Ses réponses restent.") }, "Le mettre de côté"));
  }

  function draw(main, [data, id], go) {
    const m = data.models.find((x) => String(x.number) === id), crumbs = el("p", { class: "tg-crumbs" }, el("a", { href: B.href() }, "Banc d'essai"), " / ", el("span", null, "MOD-" + id));
    const gone = data.aside.find((a) => a.code === "MOD-" + id);
    if (!m && !gone) throw new Error("MOD-" + id + " introuvable dans ce Space. Correctif : revenez au banc d'essai.");
    if (!m) {
      main.append(...[crumbs, T.head(gone.title, "Mis de côté : ses réponses sont gardées, mais il n'est plus dans les échafaudages."), data.can_edit ? el("button", { type: "button", class: "btn", onclick: () => go(() => api.patch(B.url("models/" + id), { archived: 0, was: { archived: 1 } }), "Remis à sa place.") }, "Le remettre") : null].filter(Boolean));
      return;
    }
    const tile = (label, value, sub) => el("div", { class: "tm-tile" }, el("span", { class: "muted" }, label), el("strong", null, value), sub ? el("span", { class: "muted" }, sub) : null);
    main.append(...[crumbs, el("div", { class: "bn-head" }, B.picto("robot", "xl"), el("div", null, el("h1", null, m.name), el("p", { class: "muted" }, [m.place, m.last ? "dernier essai le " + m.last : null].filter(Boolean).join(" · ")),
      el("p", { class: "bn-badges" }, DA.badge(m.local ? "Rien ne sort" : "En ligne, ou à préciser", m.local ? "ok" : "neutral")))),
    el("div", { class: "tm-tiles" }, tile("Réponses justes", m.total ? B.num(100 * m.right / m.total, 0) + " %" : "—", m.total ? B.score(m) : null), tile("Temps d'une réponse", B.time(m.seconds), m.seconds === null ? null : "une sur deux est plus rapide"),
      tile("Prix d'une réponse", B.money(m.cost, data.currency), m.cost !== null ? "selon son option de Forge" : m.local ? "il tourne sur le poste" : "ses prix ne sont pas dans Forge"), tile("S'il manque une donnée", m.trap.total ? B.score(m.trap) : "—", m.trap.total ? "fois où il l'a dit" : null)),
    m.note ? el("p", { class: "bn-prose" }, m.note) : null, el("div", { class: "bn-two" }, data.ladders.map((lad) => floors(data, m, lad)))].filter(Boolean));  // no note yet: nothing, never « null »
    if (data.can_edit) main.append(forge(data, m, go), settings(m, go));
  }

  B.modelPage = (main, id) => B.page(main, async () => [await api.get(B.url()), id], draw);
})();
