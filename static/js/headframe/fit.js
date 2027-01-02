/* Forge · « Où l'IA aide » (0.2.0, D-F-016, JP: « évaluer dans quelle section du framework d'une entreprise l'utilisation de l'IA est
   la plus avantageuse »): five answers per step say if the ground is good; crossed with the value of the step, they say where to start.
   Drawn in 0.6.0 (D-F-038): one ball an answer -- full, half, empty, dashed when nobody answered -- and a face for the verdict; the questions open
   under the line of a step. The figures come from the server (modules/headframe/fit.py). A step keeps its place in the list while it is answered. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const HALF = 50;  // the value of a step, against the best one: the line between « big » and « small »

  /* ---------- by function of the company ---------- */
  function functions(ui) {
    const m = ui.m, top = Math.max(...m.functions.map((f) => f.advantage), 0) || 1, best = (f, i) => i === 0 && f.advantage && m.functions.length > 1;
    return el("section", null, el("h2", null, "Par fonction de l'entreprise"), el("p", { class: "muted" }, "Avantage sur 100. Une fonction compte pour ses meilleures étapes, la taille d'une vague (" + m.settings.wave_limit + ")."),
      el("ol", { class: "hf-podium hf-sheet" }, m.functions.map((f, i) => {
        const bar = el("span", { class: "hf-podium-bar" });
        bar.style.width = (100 * f.advantage / top).toFixed(1) + "%";
        return el("li", { class: best(f, i) ? "hf-podium-first" : "" }, el("span", { class: "hf-rank-medal", "aria-hidden": "true" }, f.rated ? String(i + 1) : "?"), H.picto(H.areaPicto(f.area), "xl"),
          el("div", { class: "hf-podium-words" }, el("div", null, el("strong", null, f.area), best(f, i) ? el("span", { class: "hf-first" }, H.picto("flag", "s"), el("span", null, "le plus d'avantage")) : null),
            f.rated && f.advantage === null ? el("div", { class: "hf-missing" }, "à chiffrer") : f.rated ? el("div", { class: "hf-podium-track" }, bar, el("strong", null, H.num(f.advantage, 0))) : el("div", { class: "hf-missing" }, "À évaluer"),
            el("div", { class: "hf-podium-facts muted" }, f.rated < f.steps.length ? H.sign("verify", f.rated + " étape(s) évaluée(s) sur " + f.steps.length, "s") : null, f.ground === null ? null : H.sign("target", "terrain " + f.ground + " %", "s"), f.hours ? H.sign("hours", H.num(f.hours, 0) + " h par an aujourd'hui", "s") : null,
              f.blocked ? H.sign("keep", f.blocked + " à préparer d'abord", "s", "hf-warn") : null)));
      })));
  }

  /* ---------- the map: ground × value ---------- */
  /* one pin per place: the steps noted alike stand at the same point (0.2.1: a whole company has far more steps than places). A pin that would
     cover another one moves a little, down or up, never into another zone; no room, and it joins the other one. */
  function places(steps) {
    const alike = new Map(), out = [], within = (v, low, high) => Math.max(low, Math.min(high, v));
    steps.slice().sort((a, b) => b.relative - a.relative || (b.priority || 0) - (a.priority || 0) || a.number - b.number).forEach((e) => {
      const key = [e.ground.score, e.relative, e.ground.verdict].join("/");
      alike.set(key, (alike.get(key) || []).concat(e));
    });
    alike.forEach((list) => {
      const x = within(list[0].ground.score, 4, 96), top = within(100 - list[0].relative, 5, 95), [first, last] = top > HALF ? [HALF, 95] : [5, HALF];
      const under = (y) => out.find((p) => Math.abs(p.x - x) < 9 && Math.abs(p.y - y) < 9);
      const y = [0, 3, 6, 9, 12, -3, -6, -9, -12].map((move) => top + move).find((at) => at >= first && at <= last && !under(at));
      if (y === undefined) under(top).steps.push(...list); else out.push({ x, y, steps: list });
    });
    const late = (e) => (e.ground.verdict === "blocked" ? 0 : 1);
    out.forEach((p) => p.steps.sort((a, b) => late(a) - late(b)));  // a step to prepare first is never hidden behind another one
    return out;
  }

  const spot = (e) => "terrain " + e.ground.score + " % · valeur " + e.relative + " %";

  function map(ui) {
    const m = ui.m, good = m.labels.fit_limits[1], rated = m.steps.filter((e) => e.ground.score !== null && e.relative !== null);
    const here = el("div", { class: "hf-fit-here", "aria-live": "polite" });
    const list = (steps) => { ui.memo.here = steps[0].id; DA.clear(here); here.append(el("p", null, el("strong", null, steps.length + " étapes à cet endroit")), el("ul", { class: "hf-plain" }, steps.map((e) => el("li", null,
      el("button", { type: "button", class: "hf-line", onclick: () => ui.open("steps", e.id) }, H.code(e), el("span", { class: "hf-line-name" }, e.name), el("span", { class: "muted" }, spot(e) + " · " + m.labels.fit_verdicts[e.ground.verdict])))))); };
    const plot = el("div", { class: "hf-plot hf-fit-map", role: "group", "aria-label": "Carte : qualité du terrain et valeur de l'étape" });
    const zone = (cls, left, share, low, label, picto) => {  // its name stays outside the plot: a pin never covers it
      const box = el("span", { class: "hf-zone " + cls + (low ? " hf-zone-low" : "") }, el("span", { class: "hf-sign" }, H.picto(picto, "s"), el("span", null, label)));
      Object.assign(box.style, { left: left + "%", width: share + "%", top: (low ? 100 - HALF : 0) + "%", height: (low ? HALF : 100 - HALF) + "%" });
      plot.append(box);
    };
    zone("", 0, good, false, "Préparer le terrain", "wrench");
    zone("hf-zone-start", good, 100 - good, false, "Commencer ici", "flag");
    zone("", 0, good, true, "Laisser aux personnes", "human");
    zone("", good, 100 - good, true, "Facile, petit gain", "happy");
    const pins = places(rated), again = pins.find((p) => p.steps.length > 1 && p.steps[0].id === ui.memo.here);
    if (again) list(again.steps);  // a step was opened from this list: it is still there when its sheet closes
    pins.forEach((p) => {
      const e = p.steps[0], alone = p.steps.length === 1, codes = p.steps.map((s) => s.code).join(", ");
      const tip = (alone ? e.name : codes) + " · " + spot(e), label = (alone ? e.code + " · " : "") + tip + " · " + m.labels.fit_verdicts[e.ground.verdict];
      const dot = el("button", { type: "button", class: "hf-pin hf-pin-" + e.ground.verdict, "data-tip": tip, "aria-label": label, onclick: () => (alone ? ui.open("steps", e.id) : list(p.steps)) }, e.code, alone ? null : el("small", null, "+" + (p.steps.length - 1)));
      dot.style.left = p.x + "%";
      dot.style.top = p.y + "%";
      plot.append(dot);
    });
    const codes = (words, steps) => (steps.length ? el("p", { class: "muted" }, el("span", null, words), steps.map((e) => e.code).join(", ")) : null);
    return el("section", null, el("h2", null, "Par étape"), el("figure", { class: "hf-chart" }, el("div", { class: "hf-map-frame" }, el("span", { class: "hf-map-y" }, "Valeur de l'étape"), plot, el("span", { class: "hf-map-x" }, "Qualité du terrain")),
      el("p", { class: "muted hf-fit-legend" }, [["good", null, "bon terrain"], ["careful", null, "avec prudence ou peu d'avantage"], ["blocked", null, "à préparer d'abord"]]
        .concat(plot.querySelector("small") ? [["several", "+2", "plusieurs étapes au même endroit : cliquez pour les voir"]] : []).map(([kind, more, label]) => el("span", null, el("span", { class: "hf-pin hf-pin-" + kind }, "E", more ? el("small", null, more) : null), " ", el("span", null, label)))), here,
      codes("Pas encore évaluées : ", m.steps.filter((e) => e.ground.score === null)), codes("Valeur à chiffrer, donc pas sur la carte : ", m.steps.filter((e) => e.ground.score !== null && e.relative === null))));
  }

  /* ---------- the five questions, step by step ---------- */
  const DONE = -1;  // « ui.memo.asked » once its questions are closed by hand
  const words = (ui) => ui.m.labels.fit_answers;
  const said = (ui, v) => (v === null || v === undefined ? "sans réponse" : words(ui)[v]);

  /* a click answers; a second click on the same answer takes it back */
  const keys = (ui, e, key, answers, none) => el("div", { class: "hf-fit-keys" }, answers.map(([value, label, drawing]) => el("button", { type: "button", class: "hf-fit-key", disabled: !ui.editable,
    "aria-pressed": String(e[key] === value), "data-fit": e.id + key + value, onclick: () => {
      ui.memo.fit = e.id + key + value;  // the keyboard stays on this answer after the redraw
      ui.run("patch", "/steps/" + e.id, { [key]: e[key] === value ? none : value });
    } }, drawing, el("span", null, label))));

  /* the questions of one step, under its line; 0.3.0 (D-F-028, JP: « protéger leur expertise »): then what may be given outside, and what contradicts it */
  function questions(ui, e) {
    const m = ui.m, answers = Object.entries(words(ui)).map(([k, label]) => [Number(k), label]).sort((a, b) => b[0] - a[0]);
    const line = (picto, short, long, inside) => el("li", { role: "group", "aria-label": e.code + " · " + short }, H.picto(picto, "l"), el("div", { class: "hf-ask-words" }, el("strong", null, short), el("span", { class: "muted" }, long)), inside);
    return el("ul", { class: "hf-plain hf-asks" }, m.labels.fit.map(([key, short, long]) => line(H.drawn("fit", key), short, long, keys(ui, e, key, answers.map(([v, label]) => [v, label, H.ball(v, label)]), null))),
      line("keep", "Peut sortir", "Ce que l'entreprise accepte de confier à une IA ou à un fournisseur externe.", el("div", null, keys(ui, e, "leaves", Object.entries(m.labels.leaves).filter(([k]) => k).map(([k, label]) => [k, label, H.picto(H.drawn("leaves", k))]), ""),
        e.leak ? el("p", { class: e.leak === "undecided" ? "hf-warn" : "hf-missing" }, m.labels.leaks[e.leak]) : null)));
  }

  function verdict(ui, e) {
    const m = ui.m, g = e.ground, next = g.blocked.length ? m.labels.fit_first[g.blocked[0]] : m.labels.fit_help[g.help];
    return el("div", { class: "hf-fit-verdict" }, H.picto(H.drawn("verdicts", g.verdict), "l"), el("div", null, el("strong", { class: g.verdict === "blocked" ? "hf-warn" : "" }, m.labels.fit_verdicts[g.verdict]), " ",
      g.score === null ? el("span", { class: "muted" }, g.answered + " sur 5") : el("span", { class: "hf-fit-score" }, g.score + " %"), next ? el("div", { class: "muted hf-fit-next" }, next) : null));
  }

  function line(ui, e, open) {
    const m = ui.m, toggle = () => { ui.memo.asked = open ? DONE : e.id; ui.redraw(); }, full = e.ground.answered === 5 && e.leaves;
    const row = el("tr", { class: (ui.sel && ui.sel.id === e.id ? "hf-sel" : "") + (open ? " hf-asked" : "") }, el("td", null, el("span", { class: "hf-step-of" }, H.mark(H.areaPicto(e.area), e.area), el("span", null, H.code(e), " ",
      el("button", { type: "button", class: "hf-name-btn", onclick: () => ui.open("steps", e.id) }, e.name), e.leak ? el("span", { class: "hf-sign " + (e.leak === "undecided" ? "hf-warn" : "hf-missing") }, H.picto("risk", "s"), el("span", null, m.labels.leaks[e.leak])) : null))),
      m.labels.fit.map(([key, short]) => el("td", { class: "hf-balls" }, H.ball(e[key], short + " : " + said(ui, e[key])))),
      el("td", { class: "hf-balls" }, H.mark(H.drawn("leaves", e.leaves), m.labels.leaves[e.leaves || ""])), el("td", null, verdict(ui, e)),
      el("td", null, el("button", { type: "button", class: "btn btn-small", "aria-expanded": String(open), "aria-label": (open ? "Fermer" : full ? "Revoir" : "Répondre") + " · " + e.code, onclick: toggle }, open ? "Fermer" : full ? "Revoir" : "Répondre")));
    row.addEventListener("click", (ev) => { if (!ev.target.closest("button, a")) toggle(); });
    return [row, open ? el("tr", { class: "hf-asks-row" }, el("td", { colspan: 9 }, questions(ui, e))) : null];
  }

  /* the line of a process: it folds, and then shows the faces of its steps -- a whole company holds on one screen */
  const ALL = 12;  // up to this many steps, everything is open
  function process(ui, p, mine, asked) {
    const m = ui.m, key = "fp" + p.id, inside = mine.some((e) => e.id === asked || (ui.sel && ui.sel.table === "steps" && ui.sel.id === e.id));
    const open = inside || (ui.memo[key] === undefined ? m.steps.length <= ALL : ui.memo[key]);
    return [el("tr", { class: "hf-step-row" }, el("th", { colspan: open ? 9 : 7 }, el("button", { type: "button", class: "hf-fold-btn", "aria-expanded": String(open), onclick: () => { ui.memo[key] = !open; if (open && inside) ui.memo.asked = DONE; ui.redraw(); } },
      el("span", { "aria-hidden": "true" }, open ? "▾" : "▸"), " ", H.code(p), " ", el("span", null, p.name))), open ? null : el("td", { colspan: 2 }, el("span", { class: "hf-faces-line" }, mine.map((e) => {
      const words = e.code + " · " + m.labels.fit_verdicts[e.ground.verdict] + (e.ground.score === null ? "" : " · " + e.ground.score + " %");
      return H.mark(H.drawn("verdicts", e.ground.verdict), words);
    })))), ...(open ? mine.flatMap((e) => line(ui, e, asked === e.id)) : [])];
  }

  function board(ui) {
    const m = ui.m, again = ui.memo.fit, none = m.steps.every((e) => !e.ground.answered);
    if (again) {
      ui.memo.fit = null;
      setTimeout(() => { const node = document.querySelector("[data-fit=\"" + again + "\"]"); if (node) node.focus({ preventScroll: true }); }, 0);
    }
    const asked = ui.memo.asked || (none && ui.editable ? m.steps[0].id : 0);  // nothing answered yet: the first step opens by itself
    const head = (picto, short, long, mark) => el("th", { class: "hf-stop-head", "data-tip": long }, H.picto(picto, "l"), el("span", { "data-new": mark || null }, short));
    return el("section", null, el("h2", null, "Cinq questions par étape, puis ce qui peut sortir"),
      el("p", { class: "hf-ball-key" }, [2, 1, 0, null].map((v) => el("span", { class: "hf-sign" }, H.ball(v, said(ui, v)), el("span", null, said(ui, v))))),
      el("div", { class: "table-wrap" }, el("table", { class: "data hf-stops hf-board-fit" }, el("thead", null, el("tr", null, el("th", null, "Étape"), m.labels.fit.map(([key, short, long]) => head(H.drawn("fit", key), short, long)),
        head("keep", "Peut sortir", "Ce que l'entreprise accepte de confier à une IA ou à un fournisseur externe.", "F0.3.0-leaves"), el("th", null, "Le terrain"), el("th", { "aria-label": "Répondre" }))),
      el("tbody", null, m.processes.flatMap((p) => {
        const mine = m.steps.filter((e) => e.process_id === p.id);
        return mine.length ? process(ui, p, mine, asked) : [];
      })))));
  }

  function how(ui) {
    const [careful, good] = ui.m.labels.fit_limits;
    return el("details", { class: "hf-group" }, el("summary", null, "Comment c'est calculé"),
      el("p", null, "Terrain : les cinq réponses, sur 100. Un « non » aux données, à la vérification ou au rattrapage arrête tout, quel que soit le total."),
      el("p", null, "Avantage : la valeur de l'étape, celle de « Priorités et vagues », multipliée par le terrain. Une fonction compte pour ses meilleures étapes, la taille d'une vague : la décrire plus finement ne la fait pas monter."),
      el("p", null, el("strong", null, "Un morceau peut sortir à trois conditions"), " ", ui.m.labels.piece_rules.flatMap((r) => [el("span", null, r), " "])),
      el("p", null, "Cette page dit où l'IA aide. « Priorités et vagues » dit par quoi commencer, effort compris."),
      el("p", { class: "muted" }, "Les questions résument les critères de Brynjolfsson et Mitchell (Science, 2017). Les notes et les limites, " + careful + " et " + good + ", sont un choix maison."));
  }

  H.page("fit", {
    title: "Où l'IA aide",
    lead: "Une étape mérite une IA quand elle pèse lourd et que le terrain s'y prête : un travail qui se répète, des données permises, un résultat qui se vérifie.",
    tables: ["steps"],
    actions: (ui) => [H.guarded(ui, el("button", { type: "button", class: "btn btn-small", onclick: () => H.rtOpen(ui.ctx, null, "survey") }, "Survol avec une IA")),
      ui.m.steps.length ? el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/fit.csv", download: "" }, "Exporter (.csv)") : null],
    draw(ui) {
      const m = ui.m;
      if (!m.steps.length) return DA.spaces.startHere("Rien à évaluer encore", "L'évaluation porte sur des étapes : décrivez d'abord un processus.", [["Aller à l'arbre", H.href(ui.ctx, "tree"), true], ui.editable ? ["Survoler l'entreprise avec une IA", () => H.rtOpen(ui.ctx, null, "survey")] : null]);
      const some = m.steps.some((e) => e.ground.score !== null);
      return [some ? el("div", { class: "hf-fit-top" }, functions(ui), map(ui)) : null, board(ui), how(ui)];
    },
  });
})();
