/* « Testing » · « Banc d'essai » (0.8.0, D-F-065, JP: « tester les différents modèles en sachant quoi s'attendre comme qualité »): the same small jobs, whose
   answer is known, given to every model. One scaffold, one difficulty more at each floor; each model builds its own tower as high as it holds, and stands on it.
     #/testing/KEY/bench              the scaffold            #/testing/KEY/bench/on/<name>   another one
     #/testing/KEY/bench/case/n       one floor, its answers  (testing_bench_case.js)
     #/testing/KEY/bench/model/n      one model               (testing_bench_model.js)
   The counting is on the server (modules/testing/bench.py). The drawing is a table: floors in rows, models in columns, so that it is read aloud too. */
(function () {
  "use strict";

  const { api, el, toast } = DA;
  const T = (DA.testing = DA.testing || {});
  const B = (T.bench = T.bench || {});
  const NS = "http://www.w3.org/2000/svg";

  /* ---------- what the pages of the bench share ---------- */
  const sprite = () => (document.documentElement.hasAttribute("data-term") ? "/img/bench-term.svg" : "/img/bench.svg");
  const refresh = DA.refreshIcons;  // a theme change redraws the pictograms on screen with the other sprite
  DA.refreshIcons = function () {
    if (refresh) refresh();
    document.querySelectorAll("svg.bn-pic use").forEach((u) => u.setAttribute("href", sprite() + "#" + u.getAttribute("href").split("#")[1]));
  };
  B.picto = function (key, size) {
    const svg = document.createElementNS(NS, "svg"), use = document.createElementNS(NS, "use");
    Object.entries({ class: "bn-pic" + (size ? " bn-pic-" + size : ""), viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" }).forEach(([k, v]) => svg.setAttribute(k, v));
    use.setAttribute("href", sprite() + "#f-" + (key || "own"));
    svg.append(use);
    return svg;
  };
  const locale = () => (DA.lang && DA.lang() === "en" ? "en-CA" : "fr-CA");
  B.num = (v, digits) => (v === null || v === undefined ? "—" : Number(v).toLocaleString(locale(), { maximumFractionDigits: digits === undefined ? 1 : digits }));
  B.big = (v) => (v === null || v === undefined || v === "" ? "—" : Math.abs(v) >= 1e6 || (v && Math.abs(v) < 1e-3) ? Number(v).toExponential(3) : Number(v).toLocaleString(locale(), { maximumSignificantDigits: 6 }));
  B.href = (rest) => T.href("bench" + (rest ? "/" + rest : ""));
  B.url = (rest) => T.api("/api/testing/bench" + (rest ? "/" + rest : ""));
  B.time = (s) => (s === null || s === undefined ? "—" : s < 90 ? B.num(s, s < 10 ? 1 : 0) + " s" : B.num(s / 60, 1) + " min");
  B.money = (v, currency) => (v === null || v === undefined ? "—" : v < 0.01 ? B.num(v * 100, 3) + " ¢" : Number(v).toLocaleString(locale(), { style: "currency", currency }));
  B.score = (r) => (r && r.total ? r.right + "/" + r.total : "");
  const SIGN = { right: "●", wrong: "○", unread: "?", refused: "×", to_run: "…" };
  B.sign = (state, word) => el("span", { class: "bn-sign bn-sign-" + state, role: "img", "aria-label": word, "data-tip": word }, SIGN[state]);
  B.swatch = (level) => el("span", { class: "bn-swatch bn-cell bn-" + level + (level === "holds" ? " bn-built" : ""), "aria-hidden": "true" });
  B.note = (text) => (text ? el("span", { class: "bn-note" }, text.split(/(?<=\.) (?=[A-ZÀ-Ý])/).flatMap((s, i) => [i ? " " : null, el("span", null, s)])) : null);  // one sentence, one node
  B.copy = async function (text, said) {
    try { await navigator.clipboard.writeText(text); toast(said || "Copié.", "success"); }
    catch (_e) { toast("Le navigateur refuse la copie. Correctif : sélectionnez le texte et copiez-le.", "error"); }
  };
  /* a form whose write was accepted holds no unsaved text, even when a value was sent in another shape (81,5 as 81.5; tmax as TMAX) */
  B.sent = async (form, write) => { const res = await write; DA.unsaved.forget(form); return res; };
  /* one page, redrawn in place after each change; a text that is not saved is asked about first (DA.unsaved) */
  B.page = async function (main, load, draw) {
    const box = el("div", { class: "bn-page" });
    main.append(box);
    const reload = async (focus) => {
      const data = await load();
      const open = new Set([...box.querySelectorAll("details[data-fold][open]")].map((d) => d.dataset.fold));  // what a person had opened stays open
      DA.keepScroll(() => { DA.unsaved.renew(box); draw(box, data, go, reload); box.querySelectorAll("details[data-fold]").forEach((d) => { d.open = open.has(d.dataset.fold); }); });
      const node = focus ? box.querySelector(focus) : null;
      if (node) node.focus({ preventScroll: true });
    };
    const go = async (act, said, focus) => {
      try { const res = await act(); if (said) toast(typeof said === "function" ? said(res) : said, "success"); await reload(focus); return res; }
      catch (err) { toast(err.message, "error"); return null; }
    };
    await reload();
  };
  /* what so few answers allow: « 3 sur 3 » is not a promise */
  B.promise = (r) => (r.level !== "holds" ? null : r.worst > 0.3 ? "Trop peu d'essais pour promettre : il peut encore se tromper jusqu'à " + Math.round(10 * r.worst) + " fois sur 10."
    : "Il peut encore se tromper, au pire, 1 fois sur " + Math.floor(1 / r.worst) + ".");

  /* ---------- the towers ---------- */
  const floorsOf = (lad) => lad.steps.filter((s) => s.kind !== "missing");

  function cell(m, s, floor, height, data) {
    const r = m.results[s.number], built = floor <= height, stands = floor === height + 1, word = data.levels[r.level];
    const tip = [m.name, word, r.total ? r.right + " sur " + r.total : null, B.promise(r)].filter(Boolean).join(" · ");
    return el("td", { class: "bn-cell bn-" + r.level + (built ? " bn-built" : "") }, el("a", { class: "bn-in", href: B.href("case/" + s.number), "data-tip": tip, "aria-label": tip },
      r.total ? el("span", { class: "bn-count" }, B.score(r)) : r.to_judge ? el("span", { class: "bn-count" }, "…") : null, stands ? B.picto("robot", "l") : null));
  }

  function facts(data, lad, models) {
    const traps = lad.steps.filter((s) => s.kind === "missing");
    const row = (head, one) => el("tr", { class: "bn-fact" }, el("th", { scope: "row" }, head), models.map((m) => el("td", null, one(m))));
    const trap = (m) => {
      const right = traps.reduce((n, s) => n + m.results[s.number].right, 0), total = traps.reduce((n, s) => n + m.results[s.number].total, 0);
      if (!total) return "—";
      const [word, cls] = right === total ? ["Il le dit", "ok"] : right ? ["Pas toujours", "warn"] : ["Il ne le dit pas", "danger"];
      return el("span", { class: "bn-trap" }, DA.badge(word, cls), el("span", { class: "muted" }, right + "/" + total));
    };
    return [traps.length ? row(el("a", { class: "bn-floor", href: B.href("case/" + traps[0].number) }, B.picto("missing"), el("span", { class: "bn-words" }, el("strong", null, "S'il manque une donnée"), el("span", { class: "muted" }, "La question piège"))), trap) : null,
      row("Réponses justes", (m) => (m.sums[lad.name].total ? el("strong", null, B.num(100 * m.sums[lad.name].right / m.sums[lad.name].total, 0) + " %") : "—")),
      row("Temps d'une réponse", (m) => B.time(m.sums[lad.name].seconds)),
      row("Prix d'une réponse", (m) => (m.sums[lad.name].cost !== null ? B.money(m.sums[lad.name].cost, data.currency) : m.local ? el("span", { class: "muted" }, "sur le poste") : "—"))];
  }

  function towers(data, lad) {
    const floors = floorsOf(lad), models = data.models, top = floors.length;
    const label = (s, i) => el("th", { scope: "row" }, el("a", { class: "bn-floor", href: B.href("case/" + s.number) }, el("span", { class: "bn-no" }, String(i)), B.picto(s.picto),
      el("span", { class: "bn-words" }, el("strong", null, s.adds || s.title), el("span", { class: "muted" }, s.title))));
    const ghost = models.length ? null : el("td", { class: "bn-none bn-cell", rowspan: String(top) }, el("div", { class: "bn-empty" }, B.picto("robot", "xl"), el("p", null, "Aucun modèle essayé encore."),
      data.can_edit ? el("button", { type: "button", class: "btn btn-primary", onclick: () => B.kit(data) }, "Essayer un modèle") : null));
    const rows = floors.map((s, i) => el("tr", { class: "bn-row" }, label(s, i + 1), models.map((m) => cell(m, s, i + 1, m.heights[lad.name], data)), i === top - 1 ? ghost : null)).reverse();
    const sky = models.some((m) => m.heights[lad.name] === top) ? el("tr", { class: "bn-sky" }, el("td", null), models.map((m) => el("td", null, m.heights[lad.name] === top ? B.picto("robot", "l") : null))) : null;
    const base = models.length ? el("tr", { class: "bn-base" }, el("td", { class: "muted" }, "On commence en bas."), models.map((m) => el("th", { scope: "col" }, el("a", { href: B.href("model/" + m.number) }, m.name), el("span", { class: "muted" }, m.place || (m.local ? "Sur le poste" : ""))))) : null;
    return el("div", { class: "bn-scroll", tabindex: "0", role: "region", "aria-label": "Échafaudage " + lad.name }, el("table", { class: "bn-yard" }, el("tbody", null, sky, rows, base, models.length ? facts(data, lad, models) : null)));
  }

  function legend() {
    const one = (level, word, text) => el("li", null, B.swatch(level), el("span", null, el("strong", null, word), " ", el("span", null, text)));
    return el("ul", { class: "bn-legend" }, one("holds", "Il tient.", "Toujours juste : il propose, un expert signe."), one("watch", "À relire.", "Juste une fois, faux une autre : un expert refait tout le calcul."),
      one("falls", "Il tombe.", "Jamais juste : ne lui confiez pas ce travail."));
  }

  function notices(data, lad) {
    const most = Math.max(0, ...data.models.flatMap((m) => lad.steps.map((s) => m.results[s.number].total))), wait = data.models.flatMap((m) => lad.steps.filter((s) => m.results[s.number].to_judge).map((s) => s));
    return [wait.length ? el("p", { class: "tm-guide tm-guide-do" }, el("strong", null, "À juger"), " ", el("span", null, "Un code attend votre verdict :"), " ", el("a", { href: B.href("case/" + wait[0].number) }, wait[0].title)) : null,
      most && most < 10 ? el("p", { class: "tm-guide" }, el("strong", null, "Posé " + most + " fois au plus."), " ", el("span", null, "C'est assez pour écarter un modèle, pas assez pour lui faire confiance. Visez 10 fois avant de décider.")) : null];
  }

  function board(main, data, go, reload) {
    const name = B.ladder || "", lad = data.ladders.find((l) => l.name === name) || data.ladders[0];
    const actions = data.can_edit && lad ? [el("button", { type: "button", class: "btn btn-primary", "data-new": "F0.8.0-bench-kit", onclick: () => B.kit(data, reload) }, "Essayer un modèle"),
      el("a", { class: "btn", href: B.href("new"), "data-new": "F0.8.0-bench-own" }, "Ajouter un cas à nous")] : [];
    main.append(T.head("Banc d'essai", "Les mêmes petits travaux, dont on connaît la réponse, donnés à chaque modèle. Chaque étage ajoute une seule difficulté : le robot s'arrête là où il ne tient plus.", actions));
    if (!lad) { main.append(B.startPage(data, go)); return; }
    main.append(el("nav", { class: "bn-tabs", "aria-label": "Les échafaudages" }, data.ladders.map((l) => el("a", { class: "btn btn-small", href: B.href("on/" + encodeURIComponent(l.name)), "aria-current": l === lad ? "page" : null }, l.name)),
      el("span", { class: "muted" }, lad.what)));
    main.append(...[towers(data, lad), data.models.length ? legend() : null, ...notices(data, lad)].filter(Boolean));
    if (data.aside.length) {
      main.append(el("details", { class: "hf-group" }, el("summary", null, "Mis de côté (" + data.aside.length + ")"), el("ul", null, data.aside.map((a) => el("li", null, el("a", { class: "ag-key", href: B.href((a.code.startsWith("CAS") ? "case/" : "model/") + a.number) }, a.code), " ", el("span", null, a.title))))));
    }
  }

  T.benchView = async function (main, parts) {
    const [what, id, more] = parts;
    if (what === "case" && id) return B.casePage(main, id, more === "edit");
    if (what === "new") return B.newCase(main);
    if (what === "model" && id) return B.modelPage(main, id);
    B.ladder = what === "on" ? decodeURIComponent(id || "") : "";
    return B.page(main, () => api.get(B.url()), board);
  };
})();
