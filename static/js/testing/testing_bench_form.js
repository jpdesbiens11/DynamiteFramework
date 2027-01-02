/* « Banc d'essai » (0.8.0, D-F-065), the form of a case: a team writes the jobs of its own trade, which no model has ever read. A question that changes starts a new
   count: the answers of before stay, and no longer count (modules/testing/bench_api.py). */
(function () {
  "use strict";

  const { api, el, toast, field } = DA;
  const B = DA.testing.bench;
  const shown = (v) => (v === null || v === undefined ? "" : typeof v === "number" ? String(v).replace(".", ",") : v);
  const number = (text) => { const t = String(text).trim().replace(/[\s  ]/g, "").replace(",", "."); return t === "" ? null : isNaN(Number(t)) ? String(text).trim() : Number(t); };

  /* the values expected: one line each */
  function values(checks) {
    const box = el("div", { class: "bn-values" });
    const line = (k) => {
      const f = { name: el("input", { type: "text", maxlength: 12, value: shown(k.name), placeholder: "TMAX", "aria-label": "Nom de la valeur", autocomplete: "off" }), value: el("input", { type: "text", inputmode: "decimal", value: shown(k.value), placeholder: "206250", "aria-label": "Réponse connue", autocomplete: "off" }),
        unit: el("input", { type: "text", maxlength: 20, value: shown(k.unit), placeholder: "W/m²", "aria-label": "Unité", autocomplete: "off" }), tol: el("input", { type: "text", inputmode: "decimal", value: shown(k.tol === undefined ? 1 : k.tol), "aria-label": "Écart permis, en pour cent", autocomplete: "off" }) };
      const row = el("div", { class: "bn-value" }, f.name, el("span", null, "="), f.value, f.unit, el("span", null, "±"), f.tol, el("span", null, "%"), el("button", { type: "button", class: "btn btn-small", onclick: () => row.remove() }, "Retirer"));
      row.read = () => ({ name: f.name.value.trim().toUpperCase(), value: number(f.value.value), unit: f.unit.value.trim(), tol: number(f.tol.value), slips: k.slips || [] });
      return row;
    };
    const add = el("button", { type: "button", class: "btn btn-small", onclick: () => { const row = line({}); box.insertBefore(row, add); row.querySelector("input").focus(); } }, "+ Une valeur");
    box.append(...(checks.length ? checks : [{}]).map(line), add);
    box.read = () => [...box.querySelectorAll(".bn-value")].map((r) => r.read()).filter((k) => k.name || k.value !== null);
    return box;
  }

  function form(c, board, save) {
    const text = (key, attrs) => el("input", Object.assign({ type: "text", autocomplete: "off", value: shown(c[key]) }, attrs)), area = (key, rows, attrs) => el("textarea", Object.assign({ rows }, attrs), c[key] || "");
    const list = el("datalist", { id: "bn-ladders" }, [...new Set(board.ladders.map((l) => l.name).concat("Nos cas"))].map((n) => el("option", { value: n })));
    const f = { title: text("title", { maxlength: 120, required: true }), ladder: text("ladder", { maxlength: 60, required: true, list: "bn-ladders" }), step: text("step", { inputmode: "numeric", class: "tm-value" }), adds: text("adds", { maxlength: 80, placeholder: "Rayonnement" }),
      kind: el("select", null, Object.entries(board.kinds).map(([k, label]) => el("option", { value: k, selected: k === c.kind }, label))), prompt: area("prompt", 9, { maxlength: 12000, required: true }), tests: area("tests", 6, { maxlength: 8000, class: "bn-mono", spellcheck: "false" }),
      solution: area("solution", 4, { maxlength: 3000 }), source: text("source", { maxlength: 400, required: true }), inside: el("input", { type: "checkbox", checked: c.inside ? true : null }) };
    const nums = values(c.kind === "number" ? c.checks : []), gap = c.kind === "missing" && c.checks.length ? c.checks[0] : { label: "", words: [] };
    const label = el("input", { type: "text", maxlength: 120, value: gap.label, placeholder: "la conductivité thermique de l'acier" }), words = el("input", { type: "text", maxlength: 400, value: gap.words.join(", "), placeholder: "conductiv, k" });
    const parts = { number: field("La réponse connue", nums, "Un nom court, la valeur, l'unité, et l'écart que vous acceptez."), code: field("Les essais du code, un par ligne", f.tests, "Ex. assert proche(flux(45, 12, 86, 31), 206250). Aussi : refuse(f, -1), et chrono(f, 1000) < 2."),
      missing: el("div", { class: "tm-pair" }, field("La donnée qui manque", label), field("Les mots qui la nomment", words, "Séparés par des virgules.")) };
    const sync = () => Object.entries(parts).forEach(([k, node]) => { node.hidden = k !== f.kind.value; });
    f.kind.addEventListener("change", sync);
    sync();
    const read = () => {
      const kind = f.kind.value, out = { title: f.title.value, ladder: f.ladder.value, step: number(f.step.value), adds: f.adds.value, kind, prompt: f.prompt.value, tests: kind === "code" ? f.tests.value : c.tests || "", solution: f.solution.value, source: f.source.value, inside: f.inside.checked ? 1 : 0 };
      out.checks = kind === "number" ? nums.read() : kind === "missing" ? [{ name: "MANQUE", label: label.value, words: words.value.split(",").map((w) => w.trim()).filter(Boolean) }] : [];
      if (out.step === null) delete out.step;
      return out;
    };
    const node = el("form", { class: "form" }, list, field("Le cas, en quelques mots", f.title), el("div", { class: "tm-pair" }, field("Échafaudage", f.ladder), field("Étage", f.step, "Vide : tout en haut."), field("Ce que l'étage ajoute", f.adds, "Une seule difficulté de plus que celui du dessous.")),
      field("Ce que le modèle doit donner", f.kind), field("La question, avec toutes ses données", f.prompt, "Écrivez « - TMAX : la température maximale, en °C » pour chaque valeur. La forme de la réponse s'ajoute seule."), parts.number, parts.code, parts.missing,
      field("D'où vient la réponse", f.source, "Un calcul à la main, un résultat publié, un cas déjà vérifié."), field("Comment on y arrive", f.solution), el("label", { class: "bn-check" }, f.inside, " ", el("span", null, "Ce cas reste au bureau : jamais envoyé à un modèle en ligne")),
      el("div", { class: "form-actions" }, el("button", { type: "submit", class: "btn btn-primary" }, "Enregistrer")));
    save(node, read);
    return node;
  }

  B.caseForm = function (c, board, go) {
    const node = form(c, board, (self, read) => {
      const changed = DA.edits(read, c);
      self.addEventListener("submit", (ev) => {
        ev.preventDefault();
        const body = changed();
        if (!body) { toast("Aucun changement.", "success"); return; }
        go(() => B.sent(self, api.patch(B.url("cases/" + c.number), body)), (res) => (res.rev !== c.rev ? "Enregistré. La question a changé : les réponses d'avant restent, mais ne comptent plus." : "Enregistré."));
      });
    });
    return el("details", { class: "hf-group" }, el("summary", null, "Modifier ce cas"), node, el("button", { type: "button", class: "btn btn-small", onclick: () => go(() => api.patch(B.url("cases/" + c.number), { archived: c.archived ? 0 : 1, was: { archived: c.archived } }), c.archived ? "Remis à sa place." : "Mis de côté. Rien n'est effacé.") },
      c.archived ? "Le remettre" : "Le mettre de côté"));
  };

  B.newCase = (main) => B.page(main, () => api.get(B.url()), (box, board) => {
    if (!board.can_edit) { box.append(el("p", null, "Seule une personne qui peut modifier ce Space ajoute un cas.")); return; }
    const c = { title: "", ladder: "Nos cas", kind: "number", prompt: "", checks: [], tests: "", solution: "", source: "", inside: 1 };
    box.append(el("p", { class: "tg-crumbs" }, el("a", { href: B.href() }, "Banc d'essai"), " / ", el("span", null, "Un cas à nous")),
      DA.testing.head("Un cas à nous", "Prenez un petit travail que votre équipe a déjà fait et vérifié. Aucun modèle ne l'a jamais lu : c'est l'essai le plus honnête."), form(c, board, (self, read) => {
        self.addEventListener("submit", async (ev) => {
          ev.preventDefault();
          try { const res = await B.sent(self, api.post(B.url("cases"), read())); toast(res.code + " ajouté.", "success"); location.hash = B.href("case/" + res.number); } catch (err) { toast(err.message, "error"); }
        });
      }));
  });
})();
