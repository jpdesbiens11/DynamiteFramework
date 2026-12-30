/* Headframe · « Où l'IA aide » (0.2.0, D-F-016, JP: « évaluer dans quelle section du framework d'une entreprise l'utilisation de l'IA est
   la plus avantageuse »): five answers per step say if the ground is good; crossed with the value of the step, they say where to start.
   The figures come from the server (modules/headframe/fit.py). A step keeps its place in the list while its answers are given. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const TONE = { "": "neutral", good: "ok", careful: "info", blocked: "warn", low: "off" };
  const HALF = 50;  // the value of a step, against the best one: the line between « big » and « small »

  /* ---------- by function of the company ---------- */
  function functions(ui) {
    const m = ui.m, top = Math.max(...m.functions.map((f) => f.advantage), 0) || 1, best = (f, i) => i === 0 && f.advantage && m.functions.length > 1;
    return el("section", null, el("h2", null, "Par fonction de l'entreprise"), el("p", { class: "muted" }, "Avantage sur 100. Une fonction compte pour ses meilleures étapes, la taille d'une vague (" + m.settings.wave_limit + ")."),
      el("ol", { class: "hf-rank hf-fit-rank" }, m.functions.map((f, i) => {
      const bar = el("span", { class: "hf-rank-bar" });
      bar.style.width = (100 * f.advantage / top).toFixed(1) + "%";
      return el("li", { class: best(f, i) ? "hf-first" : "" }, el("div", { class: "hf-rank-name" }, el("strong", null, f.area), best(f, i) ? el("span", { class: "hf-fact" }, "le plus d'avantage") : null),
        f.rated ? el("div", { class: "hf-rank-track" }, bar, el("span", { class: "hf-rank-n" }, H.num(f.advantage, 0))) : el("div", { class: "muted" }, "À évaluer"),
        el("div", { class: "hf-rank-sub muted" }, el("span", null, f.rated + " étape(s) évaluée(s) sur " + f.steps.length), f.ground === null ? null : el("span", null, "terrain " + f.ground + " %"), f.hours ? el("span", null, H.num(f.hours, 0) + " h par an aujourd'hui") : null,
          f.blocked ? el("span", { class: "hf-warn" }, f.blocked + " à préparer d'abord") : null));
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
    const m = ui.m, good = m.labels.fit_limits[1], rated = m.steps.filter((e) => e.ground.score !== null);
    const here = el("div", { class: "hf-fit-here", "aria-live": "polite" });
    const list = (steps) => { ui.memo.here = steps[0].id; DA.clear(here); here.append(el("p", null, el("strong", null, steps.length + " étapes à cet endroit")), el("ul", { class: "hf-plain" }, steps.map((e) => el("li", null,
      el("button", { type: "button", class: "hf-line", onclick: () => ui.open("steps", e.id) }, H.code(e), el("span", { class: "hf-line-name" }, e.name), el("span", { class: "muted" }, spot(e) + " · " + m.labels.fit_verdicts[e.ground.verdict])))))); };
    const plot = el("div", { class: "hf-plot hf-fit-map", role: "group", "aria-label": "Carte : qualité du terrain et valeur de l'étape" });
    const zone = (cls, left, share, low, label) => {  // its name stays outside the plot: a pin never covers it
      const box = el("span", { class: "hf-zone " + cls + (low ? " hf-zone-low" : "") }, el("span", null, label));
      Object.assign(box.style, { left: left + "%", width: share + "%", top: (low ? 100 - HALF : 0) + "%", height: (low ? HALF : 100 - HALF) + "%" });
      plot.append(box);
    };
    zone("", 0, good, false, "Préparer le terrain");
    zone("hf-zone-start", good, 100 - good, false, "Commencer ici");
    zone("", 0, good, true, "Laisser aux personnes");
    zone("", good, 100 - good, true, "Facile, petit gain");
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
    const left = m.steps.filter((e) => e.ground.score === null);
    return el("section", null, el("h2", null, "Par étape"), el("figure", { class: "hf-chart" }, el("div", { class: "hf-map-frame" }, el("span", { class: "hf-map-y" }, "Valeur de l'étape"), plot, el("span", { class: "hf-map-x" }, "Qualité du terrain")),
      el("p", { class: "muted hf-fit-legend" }, [["good", null, "bon terrain"], ["careful", null, "avec prudence ou peu d'avantage"], ["blocked", null, "à préparer d'abord"]]
        .concat(plot.querySelector("small") ? [["several", "+2", "plusieurs étapes au même endroit : cliquez pour les voir"]] : []).map(([kind, more, label]) => el("span", null, el("span", { class: "hf-pin hf-pin-" + kind }, "E", more ? el("small", null, more) : null), " ", el("span", null, label)))), here,
      left.length ? el("p", { class: "muted" }, el("span", null, "Pas encore évaluées : "), left.map((e) => e.code).join(", ")) : null));
  }

  /* ---------- the five questions, step by step ---------- */
  /* a click answers; a second click on the same answer takes it back */
  const keys = (ui, e, key, answers, none) => el("div", { class: "hf-fit-keys" }, answers.map(([value, label]) => el("button", { type: "button", class: "hf-fit-key hf-fit-" + value, disabled: !ui.editable,
    "aria-pressed": String(e[key] === value), "data-fit": e.id + key + value, onclick: () => {
      ui.memo.fit = e.id + key + value;  // the keyboard stays on this answer after the redraw
      ui.run("patch", "/steps/" + e.id, { [key]: e[key] === value ? none : value });
    } }, label)));

  const cell = (ui, e, [key, short, long]) => el("div", { class: "hf-fit-cell", role: "group", "aria-label": e.code + " · " + short }, el("span", { class: "hf-fit-label", "data-tip": long }, short),
    keys(ui, e, key, Object.entries(ui.m.labels.fit_answers).map(([k, label]) => [Number(k), label]), null));

  /* 0.3.0 (D-F-028, JP: « protéger leur expertise »): what may be given outside at this step, and what contradicts it */
  const leaves = (ui, e) => el("div", { class: "hf-fit-leaves", role: "group", "aria-label": e.code + " · Peut sortir" }, el("span", { class: "hf-fit-label" }, "Peut sortir"),
    keys(ui, e, "leaves", Object.entries(ui.m.labels.leaves).filter(([k]) => k), ""), e.leak ? el("span", { class: e.leak === "undecided" ? "hf-warn" : "hf-missing" }, ui.m.labels.leaks[e.leak]) : null);

  function verdict(ui, e) {
    const m = ui.m, g = e.ground;
    const next = g.blocked.length ? m.labels.fit_first[g.blocked[0]] : m.labels.fit_help[g.help];
    return el("div", { class: "hf-fit-verdict" }, DA.badge(m.labels.fit_verdicts[g.verdict], TONE[g.verdict]), g.score === null ? el("span", { class: "muted" }, g.answered + " sur 5") : el("strong", null, g.score + " %"),
      next ? el("div", { class: "muted" }, next) : null);
  }

  function questions(ui) {
    const m = ui.m, line = (e) => el("div", { class: "hf-fit-row" + (ui.sel && ui.sel.id === e.id ? " hf-sel" : "") },
      el("button", { type: "button", class: "hf-line hf-fit-name", onclick: () => ui.open("steps", e.id) }, H.code(e), el("span", { class: "hf-line-name" }, e.name)), m.labels.fit.map((q) => cell(ui, e, q)), leaves(ui, e), verdict(ui, e));
    const again = ui.memo.fit;
    if (again) {
      ui.memo.fit = null;
      setTimeout(() => { const node = document.querySelector("[data-fit=\"" + again + "\"]"); if (node) node.focus({ preventScroll: true }); }, 0);
    }
    return el("section", null, el("h2", null, "Cinq questions par étape, puis ce qui peut sortir"), el("ul", { class: "hf-plain hf-fit-help" }, m.labels.fit.map(([, short, long]) => el("li", null, el("strong", null, short), " ", el("span", null, long))),
      el("li", null, el("strong", { "data-new": "F0.3.0-leaves" }, "Peut sortir"), " ", el("span", null, "Ce que l'entreprise accepte de confier à une IA ou à un fournisseur externe."))),
      el("div", { class: "hf-fit-grid" }, m.processes.flatMap((p) => {
        const mine = m.steps.filter((e) => e.process_id === p.id);
        return mine.length ? [el("h3", null, H.code(p), " ", el("span", null, p.name)), ...mine.map(line)] : [];
      })));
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
      return [some ? el("div", { class: "hf-fit-top" }, functions(ui), map(ui)) : null, questions(ui), how(ui)];
    },
  });
})();
