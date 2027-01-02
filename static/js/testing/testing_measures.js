/* « Testing » · « Mesures » (0.2.0, D-F-019, JP: « mesurer les gains réels avec la partie Testing »): the same work timed before and after
   a change, run by run; then a person concludes. The arithmetic is on the server (modules/testing/measures.py), Forge reads the
   result: a gain is « prouvé » only from here.
     #/testing/KEY/measures         the list
     #/testing/KEY/measures/ME-n    one measure: what is missing, the runs on one scale, the runs one by one, the conclusion */
(function () {
  "use strict";

  const { api, el, clear, toast, field } = DA;
  const T = (DA.testing = DA.testing || {});
  const locale = () => (DA.lang && DA.lang() === "en" ? "en-CA" : "fr-CA");
  const num = (v, digits) => (v === null || v === undefined ? "—" : Number(v).toLocaleString(locale(), { maximumFractionDigits: digits === undefined ? 1 : digits }));
  const withUnit = (v, unit) => (v === null || v === undefined ? "—" : num(v) + (unit ? " " + unit : ""));
  const read = (text) => String(text === null || text === undefined ? "" : text).replace(/\s/g, "").replace(",", ".");
  const href = (code) => T.href("measures" + (code ? "/" + code : ""));
  const today = () => { const d = new Date(); return new Date(d.getTime() - 60000 * d.getTimezoneOffset()).toISOString().slice(0, 10); };
  const down = (m) => m.direction === "down";
  const table = (heads, rows) => {  // the title of a column of numbers is on the right too
    const node = DA.table(heads, rows);
    node.querySelectorAll("thead th").forEach((th, i) => { if (rows[0].children[i].classList.contains("tm-n")) th.classList.add("tm-n"); });
    return node;
  };

  /* what the figures say, in the order a person asks: is it over, is it enough, what is missing */
  function state(m) {
    if (m.state === "closed") return m.verdict === "passed" ? ["Prouvé", "ok"] : ["Sous la promesse", "danger"];
    return m.figures.verdict === "todo" ? ["En cours", "warn"] : ["À conclure", "info"];
  }
  const stateBadge = (m) => DA.badge(...state(m));

  function missing(m) {  // [[side, how many]]
    return ["before", "after"].filter((s) => m.compare || s === "after").map((s) => [s, m.need - m.figures[s].n]).filter(([, n]) => n > 0);
  }

  /* the value « after » that is enough: the promise, less what the rule allows */
  function threshold(m) {
    if (m.goal === null) return null;
    if (!m.compare) return down(m) ? m.goal : m.goal * m.share / 100;
    if (m.figures.before.mean === null) return null;
    return m.figures.before.mean - (down(m) ? 1 : -1) * m.goal * m.share / 100;
  }

  function change(m) {
    const f = m.figures;
    if (!m.compare) return f.after.mean === null ? "—" : withUnit(f.after.mean, m.unit);
    if (f.change === null) return "—";
    const better = f.change >= 0;
    return withUnit(Math.abs(f.change), m.unit) + " " + (better === down(m) ? "de moins" : "de plus");
  }

  /* ---------- the list ---------- */
  async function start(data) {
    const kinds = Object.entries(data.kinds).filter(([k]) => data.targets[k].length);
    if (!kinds.length) { toast("Rien à mesurer encore. Correctif : décrivez d'abord un processus dans Forge.", "error"); return; }
    const kind = el("select", null, kinds.map(([k, label]) => el("option", { value: k }, label)));
    const target = el("select", null);
    const fill = () => { clear(target); data.targets[kind.value].forEach(([id, name]) => target.append(el("option", { value: String(id) }, name))); };
    kind.addEventListener("change", fill);
    fill();
    let close = () => {};
    const form = el("form", { class: "form" }, el("p", { class: "muted" }, "L'unité, la promesse et l'essai viennent de Forge. Tout se change ensuite."), field("Ce qui se mesure", kind), field("Lequel", target),
      el("div", { class: "form-actions" }, el("button", { type: "submit", class: "btn btn-primary" }, "Commencer la mesure")));
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      try {
        const res = await api.post(T.api("/api/testing/measures"), { kind: kind.value, target: Number(target.value) });
        close();
        if (res.existing) toast("Cette mesure est déjà ouverte : la voici.", "info");
        location.hash = href(res.code);
      } catch (err) { toast(err.message, "error"); }
    });
    close = DA.modal("Nouvelle mesure", form);
  }

  function list(main, data) {
    const add = data.can_edit ? el("button", { type: "button", class: "btn btn-primary", "data-new": "F0.2.0-measures", onclick: () => start(data) }, "Nouvelle mesure") : null;
    main.append(T.head("Mesures", "Une estimation est un espoir. Un gain est prouvé quand le même travail est mesuré avant et après, puis qu'une personne conclut.", [add]));
    if (!data.measures.length) {
      main.append(DA.spaces.startHere("La première mesure", "Prenez une étape que vous allez changer, et chronométrez-la avant : après le changement, il sera trop tard pour savoir d'où vous partiez.",
        data.can_edit ? [["Nouvelle mesure", () => start(data), true], ["Voir Forge", "#/forge/" + T.space + "/overview"]] : []));
      return;
    }
    const waiting = data.measures.filter((m) => m.state === "open").length;
    main.append(el("p", { class: "tv-summary" }, el("span", null, el("strong", null, String(data.measures.length - waiting)), " ", el("span", null, "conclue(s)")), el("span", null, el("strong", null, String(waiting)), " ", el("span", null, "en cours"))),
      table(["Mesure", "Ce qui se mesure", "Avant", "Après", "Écart", "Promis", "Essai", "Résultat"], data.measures.map((m) => {
        const f = m.figures, runs = (s) => el("div", { class: "muted" }, f[s].n + " valeur(s) sur " + m.need);
        return el("tr", null, el("td", null, el("a", { class: "ag-key", href: href(m.code) }, m.code), " ", el("strong", null, m.title)), el("td", { class: "muted" }, data.kinds[m.kind]),
          el("td", { class: "tm-n" }, m.compare ? [withUnit(f.before.mean, m.unit), runs("before")] : "—"), el("td", { class: "tm-n" }, withUnit(f.after.mean, m.unit), runs("after")),
          el("td", { class: "tm-n" }, m.compare ? [change(m), f.percent === null ? null : el("div", { class: "muted" }, num(Math.abs(f.percent), 0) + " %")] : "—"),
          el("td", { class: "tm-n" }, m.goal === null ? "—" : withUnit(m.goal, m.unit), f.reach === null ? null : el("div", { class: "muted" }, "atteint à " + f.reach + " %")),
          el("td", { class: "nowrap" }, m.test_id ? el("a", { class: "ag-key", href: T.href("test/" + m.test_id) }, m.test_id) : "—"), el("td", null, stateBadge(m)));
      })));
  }

  /* ---------- the runs, on one scale ---------- */
  function marks(top) {
    const raw = top / 4, power = Math.pow(10, Math.floor(Math.log10(raw))), step = [1, 2, 2.5, 5, 10].map((k) => k * power).find((s) => s >= raw * 0.999);
    const out = [];
    for (let v = 0; v < top + step * 0.999; v += step) out.push(Math.round(v * 1e6) / 1e6);
    return out;
  }

  function plot(m, data) {
    const enough = threshold(m), values = m.samples.map((s) => s.value).concat(enough === null ? [] : [enough]);
    if (!m.samples.length) return null;
    const low = Math.min(0, ...values), ticks = marks(Math.max(...values, 0) - low || 1).map((v) => v + low), top = ticks[ticks.length - 1];
    const x = (v) => 100 * (v - low) / (top - low || 1);
    const row = (side) => {
      const runs = m.samples.filter((s) => s.side === side).sort((a, b) => a.value - b.value), mean = m.figures[side].mean;
      const track = el("div", { class: "tm-track" });
      if (enough !== null) { const line = el("span", { class: "tm-enough", "aria-hidden": "true" }); line.style.left = x(enough) + "%"; track.append(line); }
      let last = -9, up = 0;
      runs.forEach((s) => {
        const at = x(s.value);
        up = at - last < 1.2 ? up + 1 : 0;  // two runs that would cover each other: one above the other
        last = at;
        const tip = [s.date, withUnit(s.value, m.unit), s.label].filter(Boolean).join(" · ");
        const dot = el("span", { class: "tm-dot", tabindex: "0", role: "img", "data-tip": tip, "aria-label": data.sides[side] + " · " + tip });
        dot.style.left = at + "%";
        dot.style.top = 50 + (up % 2 ? 1 : -1) * Math.ceil(up / 2) * 17 + "%";
        track.append(dot);
      });
      if (mean !== null) {
        const tag = el("span", { class: "tm-mean" }, withUnit(mean, m.unit));
        tag.style.left = x(mean) + "%";
        track.append(tag);
      }
      return el("div", { class: "tm-row tm-" + side }, el("span", { class: "tm-side" }, m.compare ? data.sides[side] : "Mesuré"), track);
    };
    const axis = el("div", { class: "tm-axis", "aria-hidden": "true" }, ticks.map((v) => { const t = el("span", null, num(v)); t.style.left = x(v) + "%"; return t; }));
    return el("figure", { class: "tm-plot" }, m.compare ? row("before") : null, row("after"), el("div", { class: "tm-row" }, el("span", { class: "tm-side muted" }, m.unit), axis),
      el("figcaption", { class: "muted" }, el("span", null, "Un point par valeur, un trait pour la moyenne."), enough === null ? null : el("span", null, el("span", { class: "tm-enough-key", "aria-hidden": "true" }), el("span", null, "Assez, selon la promesse : "),
        el("strong", null, withUnit(enough, m.unit)))));
  }

  /* ---------- one measure ---------- */
  function guide(m, data) {
    const f = m.figures, todo = missing(m);
    if (m.state === "closed") return null;
    const line = (level, word, text) => el("p", { class: "tm-guide tm-guide-" + level }, el("strong", null, word), " ", text);
    if (m.timed && !m.compare) return line("do", "À faire", el("span", null, "Sans l'avant, rien n'est prouvé. Choisissez « Avant et après » dans « Réglages de la mesure », et revoyez le changement promis."));
    if (todo.some(([s]) => s === "before") && !f.after.n) return line("do", "À faire", el("span", null, "Mesurez " + todo[0][1] + " fois avant de changer quoi que ce soit : le même travail, du début à la fin."));
    if (todo.length) return line("do", "À faire", el("span", null, el("span", null, "Il manque :"), " ", todo.flatMap(([s, n], i) => [i ? ", " : null, el("span", null, n + " valeur(s) " + (s === "before" ? "avant" : "après") + " le changement")]), "."));
    if (f.verdict === "todo") return line("do", "À faire", el("span", null, "Donnez la valeur à atteindre, dans « Réglages de la mesure »."));
    return line("ok", "Prête", el("span", null, f.verdict === "passed" ? "Le résultat promis est atteint. Relisez les mesures, puis concluez." : "Le résultat promis n'est pas atteint. Dites pourquoi, puis concluez : c'est aussi un résultat."));
  }

  /* rare work: the runs asked for take months, said before anyone waits for them */
  function patience(m) {
    const left = missing(m).reduce((n, [, k]) => n + k, 0), months = m.state === "open" && m.per_year ? 12 * left / m.per_year : 0;
    return months > 3 ? el("p", { class: "muted", "data-new": "F0.2.0-patience" }, "Ce travail revient " + num(m.per_year, 0) + " fois par an : il faudra environ " + num(months, 0)
      + " mois. Pour conclure plus tôt, demandez moins de valeurs dans « Réglages de la mesure », ou refaites d'anciens cas.") : null;
  }

  function figures(m) {
    const f = m.figures, tile = (label, value, sub) => el("div", { class: "tm-tile" }, el("span", { class: "muted" }, label), el("strong", null, value), sub ? el("span", { class: "muted" }, sub) : null);
    if (!m.compare) return el("div", { class: "tm-tiles" }, tile("Mesuré", withUnit(f.after.mean, m.unit), f.after.n + " fois"), tile("À atteindre", withUnit(m.goal, m.unit), m.share < 100 && !down(m) ? "à " + m.share + " % près" : null));
    return el("div", { class: "tm-tiles" }, tile("Avant, en moyenne", withUnit(f.before.mean, m.unit), f.before.n + " fois"), tile("Après, en moyenne", withUnit(f.after.mean, m.unit), f.after.n + " fois"),
      tile("Écart", change(m), f.percent === null ? null : num(Math.abs(f.percent), 0) + " %"), tile("Promis", m.goal === null ? "—" : withUnit(m.goal, m.unit), f.reach === null ? "aucune estimation dans Forge" : "atteint à " + f.reach + " %"));
  }

  function adder(m, data, go) {
    const wanted = missing(m)[0];
    let side = T.measureSide && m.compare ? T.measureSide : wanted ? wanted[0] : "after";
    if (wanted && !missing(m).some(([s]) => s === side)) side = wanted[0];
    const box = el("div", { class: "tm-sides", role: "group", "aria-label": "Avant ou après le changement" }, (m.compare ? ["before", "after"] : ["after"]).map((s) => el("button", { type: "button", class: "btn", "aria-pressed": String(s === side), onclick: (ev) => {
      side = T.measureSide = s;
      box.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === ev.currentTarget)));
    } }, data.sides[s])));
    const value = el("input", { type: "text", inputmode: "decimal", class: "tm-value", autocomplete: "off", required: true }), date = el("input", { type: "date", value: T.measureDate || today(), required: true });
    const label = el("input", { type: "text", maxlength: 200, autocomplete: "off", placeholder: "Quel cas, dans quelles conditions" });
    const form = el("form", { class: "tm-add" }, m.compare ? el("div", { class: "field" }, el("span", { class: "field-label" }, "Côté"), box) : null, field("Date", date), field("Valeur" + (m.unit ? " (" + m.unit + ")" : ""), value), field("Note", label),
      el("button", { type: "submit", class: "btn btn-primary" }, "Ajouter"));
    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      T.measureDate = date.value;
      go(() => api.post(T.api("/api/testing/measures/" + m.code + "/samples"), { side, date: date.value, value: read(value.value), label: label.value }), null, ".tm-value");
    });
    return form;
  }

  function runs(m, data, open, go) {
    if (!m.samples.length) return el("p", { class: "muted" }, "Aucune valeur encore.");
    return table(["Date", "Côté", "Valeur", "Note", ""], m.samples.map((s) => el("tr", null, el("td", { class: "nowrap" }, s.date), el("td", null, m.compare ? data.sides[s.side] : "Mesuré"), el("td", { class: "tm-n" }, withUnit(s.value, m.unit)), el("td", null, s.label || "—"),
      el("td", null, open ? el("button", { type: "button", class: "btn btn-small", "aria-label": "Retirer la valeur du " + s.date, onclick: () => {
        go(() => api.del(T.api("/api/testing/measures/" + m.code + "/samples/" + s.id)), null);
        T.measureUndo = { code: m.code, sample: s };  // one step back, as long as the page is open
      } }, "Retirer") : null))));
  }

  function settings(m, data, open, go) {
    const text = (key, attrs) => el("input", Object.assign({ type: "text", autocomplete: "off", value: m[key] === null ? "" : typeof m[key] === "number" ? String(m[key]).replace(".", ",") : m[key] }, attrs));
    const pick = (value, options) => el("select", null, options.map(([k, label]) => el("option", { value: String(k), selected: String(k) === String(value) }, label)));
    const f = { title: text("title", { maxlength: 200 }), unit: text("unit", { maxlength: 30 }), direction: pick(m.direction, [["down", "Plus bas"], ["up", "Plus haut"]]), compare: pick(m.compare, [[1, "Avant et après"]].concat(m.timed && m.compare ? [] : [[0, "Une seule valeur, contre un objectif"]])),
      need: text("need", { inputmode: "numeric" }), goal: text("goal", { inputmode: "decimal" }), share: text("share", { inputmode: "numeric" }), test_id: pick(m.test_id, [["", "—"]].concat(data.tests.concat(m.test_id && !data.tests.includes(m.test_id) ? [m.test_id] : []).map((t) => [t, t]))),
      notes: el("textarea", { rows: 2, maxlength: 2000 }, m.notes) };
    const form = el("form", { class: "form tm-settings" }, field("Titre", f.title), el("div", { class: "tm-pair" }, field("Unité", f.unit), field("Le mieux, c'est", f.direction), field("Comment on mesure", f.compare)),
      el("div", { class: "tm-pair" }, field("Valeurs, de chaque côté", f.need, "Cinq : le hasard d'un jour pèse moins."), field(m.compare ? "Changement promis" : "Valeur à atteindre", f.goal, "Repris de Forge. Vide : tout écart dans le bon sens compte."), field("Part de la promesse qui suffit (%)", f.share, "70 % est un choix maison.")),
      field("Essai de la Test Base", f.test_id), field("Notes", f.notes), open ? el("div", { class: "form-actions" }, el("button", { type: "submit", class: "btn btn-small btn-primary" }, "Enregistrer")) : null);
    if (!open) form.querySelectorAll("input, select, textarea").forEach((n) => { n.disabled = true; });
    const changed = DA.edits(() => Object.fromEntries(Object.entries(f).map(([key, node]) => [key,
      ["need", "goal", "share"].includes(key) ? read(node.value) : key === "compare" ? Number(node.value) : node.value])), m);
    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const body = changed();
      if (!body) { toast("Aucun changement.", "success"); return; }
      go(() => api.patch(T.api("/api/testing/measures/" + m.code), body), "Enregistré.");
    });
    return el("details", { class: "hf-group tm-more" }, el("summary", null, "Réglages de la mesure"), form);
  }

  function conclusion(m, data, go) {
    const f = m.figures, post = (body, said) => go(() => api.post(T.api("/api/testing/measures/" + m.code + "/state"), body), said);
    if (m.state === "closed") {
      return el("section", { class: "tm-closed" }, el("h2", null, "Conclusion"), el("p", null, stateBadge(m), " ", el("strong", null, change(m))), m.conclusion ? el("p", null, m.conclusion) : null,
        el("p", { class: "muted" }, el("span", null, m.closed_name || "—"), " · ", DA.formatDate(m.closed_at)), data.can_edit ? el("button", { type: "button", class: "btn btn-small", onclick: () => post({ state: "open" }, "Rouverte : son résultat ne compte plus.") }, "Rouvrir") : null);
    }
    if (!data.can_edit) return null;
    const text = el("textarea", { rows: 3, maxlength: 1000, placeholder: "Ce que les mesures montrent, et ce qui a pu les fausser" }), ready = f.verdict !== "todo" && !(m.timed && !m.compare);
    return el("section", null, el("h2", null, "Conclusion"), f.overlap ? el("p", { class: "hf-warn" }, "Les deux séries se chevauchent : quelques valeurs de plus rendraient l'écart plus sûr.") : null, field("En une phrase ou deux", text),
      el("button", { type: "button", class: "btn btn-primary", disabled: !ready, onclick: () => post({ state: "closed", conclusion: text.value }, "Conclue. Forge lit le résultat.") }, !ready ? "Conclure" : f.verdict === "failed" ? "Conclure : sous la promesse" : "Conclure : prouvé"),
      ready ? null : el("p", { class: "muted" }, "Le bouton s'ouvre quand toutes les valeurs demandées sont là."));
  }

  function one(main, data, m, reload) {
    const open = data.can_edit && m.state === "open";
    const go = async (act, said, focus) => {
      T.measureUndo = null;
      try { await act(); if (said) toast(said, "success"); await reload(focus); } catch (err) { toast(err.message, "error"); }
    };
    const undo = T.measureUndo && T.measureUndo.code === m.code && open ? T.measureUndo.sample : null;
    main.append(el("p", { class: "tg-crumbs" }, el("a", { href: href() }, "Mesures"), " / ", el("span", null, m.code)),
      T.head(m.title, null, [stateBadge(m)]),
      el("p", { class: "tm-facts" }, el("span", null, data.kinds[m.kind]), m.href ? el("a", { href: m.href }, "Voir dans Forge") : el("span", { class: "muted" }, "n'est plus dans Forge"), m.test_id ? el("a", { class: "ag-key", href: T.href("test/" + m.test_id) }, m.test_id) : null),
      ...[guide(m, data), m.backwards ? el("p", { class: "hf-warn" }, "Une valeur « après » est datée avant une valeur « avant » : vérifiez les dates et les côtés.") : null, patience(m), figures(m), plot(m, data)].filter(Boolean));
    if (open) main.append(el("section", null, el("h2", null, "Ajouter une valeur"), adder(m, data, go)));
    main.append(el("section", null, el("h2", null, "Les valeurs, une par une"), undo ? el("p", { class: "tm-guide" }, el("span", null, "Valeur du " + undo.date + " retirée."), " ", el("button", { type: "button", class: "btn btn-small", onclick: () => go(() => api.post(T.api("/api/testing/measures/" + m.code + "/samples"),
      { side: undo.side, date: undo.date, value: undo.value, label: undo.label })) }, "Annuler")) : null, runs(m, data, open, go)));
    const end = conclusion(m, data, go);
    if (end) main.append(end);
    main.append(settings(m, data, open, go));
  }

  T.measuresView = async function (main, code) {
    const box = el("div", { class: "tm-page" });
    main.append(box);
    const reload = async (focus) => {
      const data = await api.get(T.api("/api/testing/measures"));
      const m = code ? data.measures.find((x) => x.code === code.toUpperCase()) : null;
      if (code && !m) throw new Error("Mesure « " + code + " » introuvable dans ce Space. Correctif : retournez à la liste des mesures.");
      DA.keepScroll(() => { DA.unsaved.renew(box); if (m) one(box, data, m, reload); else list(box, data); });
      const node = focus ? box.querySelector(focus) : null;
      if (node) node.focus({ preventScroll: true });
    };
    await reload();
  };
})();
