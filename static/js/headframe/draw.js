/* Forge · the drawings every page shares (0.6.0, D-F-038, JP: « que le contenu de Forge ne tombe pas en version textuelle seulement… pense toujours que
   ça doit être clair pour un humain sans concentration, en manque de caféine »). One rule: a drawing answers the question of the page, the word
   stands beside it, the detail waits behind a click. No figure is drawn that the data does not say: what nobody knows stays an empty place.
     H.picto(key, size)            a pictogram of tools/forge_pictos.py, in the sprite of the current theme
     H.drawn(list, value)          the name of the pictogram of one answer of a list (actors, natures, places…)
     H.figure(m, actor)            who acts, as a medal; H.actor: the medal and its word; H.shift: before → after
     H.token(ui, tool)             a tool one can take: its pictogram, its name
     H.ball(value, word)           an answer on three levels: empty, half, full
     H.gauge(from, now, target)    where a figure stands between today and the target
     H.crowd(some, all)            people, one drawing each
     H.bricks(all, freed, unit)    hours as a wall of bricks, the freed ones in the colour of the module; H.unit(max, n): what one brick is worth
     H.split(before, after)        the same in one line: what is left, what is freed
     H.stamp(kind), H.amount(…)    estimated, measured, proven; a sum of money with its coin
     H.dots(n, of, word)           a level from 1 to 5, one square each
     H.face(mark)                  the face of a mark out of ten: happy from 7, fine from 5, sad below -- a home choice, said on « Satisfaction »
     H.opens(node, go)             a drawn card opens its sheet wherever one clicks; its name is a button, for the keyboard
     H.fence(…kids)                the yard of a team apart: pickets on top, the colour of a warning all around
   Every drawing is decorative for a screen reader: the words that go with it are real text, translated like the rest. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const NS = "http://www.w3.org/2000/svg";

  /* ---------- the pictograms ---------- */
  const sprite = () => (document.documentElement.hasAttribute("data-term") ? "/img/forge-term.svg" : "/img/forge.svg");
  const refresh = DA.refreshIcons;  // a theme change redraws the pictograms already on screen with the other sprite
  DA.refreshIcons = function () {
    if (refresh) refresh();
    document.querySelectorAll("svg.hf-pic use").forEach((u) => u.setAttribute("href", sprite() + "#" + u.getAttribute("href").split("#")[1]));
  };
  H.svg = function (tag, attrs, ...kids) {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, String(v)));
    node.append(...kids);
    return node;
  };
  H.picto = (key, size) => H.svg("svg", { class: "hf-pic" + (size ? " hf-pic-" + size : ""), viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" }, H.svg("use", { href: sprite() + "#f-" + key }));

  /* the lists of modules/headframe/labels.py and their drawings; a value that is not here is drawn under its own name.
     tests/test_forge_pictos.py checks that no word of these lists is left without a drawing. */
  H.DRAWN = {
    site: {}, actors: {}, places: {},
    kinds: { automation: "auto" },
    natures: { "": "unknown" },
    leaves: { "": "unknown", nothing: "keep" },
    fit: { fit_repeat: "repeat", fit_digital: "digital", fit_data: "data", fit_check: "verify", fit_error: "undo" },
    verdicts: { good: "happy", careful: "fine", blocked: "keep", low: "human", "": "unknown" },
    control: { none: "shield_none", todo: "shield_todo", failed: "shield_no", passed: "shield_ok" },
    trials: { proven: "proof", extended: "flag", running: "research", planned: "delay", stopped: "none", none: "unknown" },
    gains: { client_revenue: "sales", client_kept: "kept", client_price: "tag", cost_avoided: "saved", recurring_cost: "money", investment: "invest", client_value: "customer" },
    risks: { qualite: "verify", donnees: "data", humain: "team", client: "customer", securite: "keep", conformite: "quality", fournisseur: "link", couts: "money", delais: "delay" },
    data_places: { "": "unknown", vendor: "web", rented: "vps", inside: "run" },
    stages: { idea: "innovate", ready: "flag", running: "research", done: "proof" },
    modes: { "": "unknown", sustaining: "improve", disruptive: "rocket" },
    partners: { internal: "team", external: "customer" },
    formats: { demo: "screen_show", workshop: "workbench", pair: "team", self: "lesson", course: "learn" },
    audiences: { employees: "employee", customers: "customer" },
    families: { customers: "customer", rivals: "speedboat", technology: "ai", people: "team", products: "support", partners: "link", rules: "rule", money: "money" },
    horizons: { now: "storm", soon: "cloud", later: "horizon" },
    evidence: { guess: "estimate", extract: "screen_show", read: "lesson", told: "headset", measured: "measure" },
    replies: { none: "unknown", planned: "plans", doing: "works", proven: "proof" },
    pages: { overview: "flag", challenges: "wind4", tree: "tree", fit: "target", compare: "balance", tools: "wrench", options: "calculator", branches: "branch", priorities: "stairs", strategy: "strategy", risks: "risk",
      fmea: "shield_todo", pilots: "rocket", training: "learn", rollout: "works", gains: "money", pulse: "happy" },
  };
  H.drawn = (list, value) => { const names = H.DRAWN[list], v = value === null || value === undefined ? "" : value; return v in names ? names[v] : v || "unknown"; };
  /* a pictogram that says a word by itself: the word in the tooltip and for a screen reader */
  H.mark = (key, word, size, cls) => el("span", { class: "hf-mark-pic" + (cls ? " " + cls : ""), role: "img", "aria-label": word, "data-tip": word }, H.picto(key, size));
  H.sign = (key, word, size, cls) => el("span", { class: "hf-sign" + (cls ? " " + cls : "") }, H.picto(key, size), el("span", null, word));

  /* the functions of a company: free words, so the drawing is found by what they say; none fits -> no drawing */
  const AREAS = [[/strat|direction|manage/i, "strategy"], [/vente|sales|offre|commerc|market/i, "sales"], [/recherche|ing[ée]nierie|engineering|research|conception|design/i, "research"],
    [/software|logiciel|code|d[ée]velop/i, "code"], [/validation|essai|test/i, "tests"], [/qualit|conform|quality|compliance/i, "quality"], [/production|fabric|manufact|atelier/i, "factory"],
    [/support|livraison|service|delivery|client/i, "headset"], [/achat|fournisseur|purchas|supplier/i, "link"], [/rh|ressources humaines|people|human|formation/i, "team"], [/financ|compta|admin|account/i, "calculator"],
    [/\bti\b|informatique|\bit\b|infra/i, "vps"]];
  H.areaPicto = (name) => (AREAS.find(([re]) => re.test(name || "")) || [null, "run"])[1];

  /* ---------- who acts ---------- */
  const inside = (key) => (key === "none" ? null : H.picto(key));  // « Absent »: nobody there, an empty place
  H.figure = (m, key, size) => el("span", { class: "hf-figure hf-a-" + key + (size ? " hf-figure-" + size : ""), role: "img", "aria-label": m.labels.actors[key], "data-tip": m.labels.actors[key] }, inside(key));
  H.actor = (m, key) => el("span", { class: "hf-actor hf-a-" + key }, el("span", { class: "hf-figure", "aria-hidden": "true" }, inside(key)), el("span", null, m.labels.actors[key]));
  H.arrow = () => el("span", { class: "hf-arrow", "aria-hidden": "true" });
  H.shift = (m, before, after, size) => el("span", { class: "hf-turn" }, H.figure(m, before, size), H.arrow(), H.figure(m, after, size));

  /* ---------- the tools ---------- */
  H.token = (ui, t, more) => el("button", { type: "button", class: "hf-token" + (H.isAi(t) ? " hf-token-ai" : "") + (t.status === "dropped" ? " hf-token-off" : ""), "data-tip": ui.m.labels.tool_kinds[t.kind],
    onclick: (ev) => { ev.stopPropagation(); ui.go(t.code); } }, H.picto(H.drawn("kinds", t.kind), "s"), el("span", null, t.name), more || null);

  /* ---------- an answer on three levels ---------- */
  H.ball = function (value, word, tip) {
    const known = value === 0 || value === 1 || value === 2, box = H.svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" });
    if (value === 2) box.append(H.svg("circle", { class: "hf-ball-fill", cx: 12, cy: 12, r: 9 }));
    if (value === 1) box.append(H.svg("path", { class: "hf-ball-fill", d: "M12 3 A9 9 0 0 1 12 21 Z" }));
    box.append(H.svg("circle", { class: "hf-ball-edge", cx: 12, cy: 12, r: 9 }));
    return el("span", { class: "hf-ball hf-ball-" + (known ? value : "x"), role: "img", "aria-label": word, "data-tip": tip || word }, box);
  };

  /* ---------- between today and the target ---------- */
  /* from: today; target; now: measured (null when nobody has measured). The flag stands at the target, the pointer where the measure is. */
  H.gauge = function (from, now, target, show, words) {
    const known = from !== null && from !== undefined, aimed = target !== null && target !== undefined, seen = now !== null && now !== undefined;
    const end = 88, span = known && aimed ? target - from : 0;
    const at = seen && span ? Math.max(0, Math.min(100, end * (now - from) / span)) : null, there = at !== null && at >= end - 0.01;
    const done = el("span", { class: "hf-gauge-done" }), pin = at === null ? null : el("span", { class: "hf-gauge-pin" + (at > 70 ? " hf-gauge-late" : "") }, el("strong", null, show(now)), el("span", null, (words && words.now) || "mesuré"));
    if (at !== null) { done.style.width = at.toFixed(1) + "%"; pin.style.left = at.toFixed(1) + "%"; }
    return el("div", { class: "hf-gauge" + (there ? " hf-gauge-there" : "") + (at === null ? " hf-gauge-empty" : "") },
      el("div", { class: "hf-gauge-track" }, done, el("span", { class: "hf-gauge-flag" }, H.picto("flag")), pin),
      el("div", { class: "hf-gauge-ends" }, el("span", null, known ? show(from) : "?", " ", el("span", { class: "muted" }, "aujourd'hui")),
        el("span", null, aimed ? show(target) : "?", " ", el("span", { class: "muted" }, "cible"))));
  };

  /* ---------- people ---------- */
  /* one drawing a person up to twelve, then one for several: the sentence says how many it stands for */
  H.crowd = function (some, all, role) {
    const each = all > 60 ? 10 : all > 12 ? 5 : 1, n = Math.ceil(all / each), on = Math.floor((some || 0) / each);
    return el("span", { class: "hf-crowd" }, Array.from({ length: n }, (_, i) => el("span", { class: i < on ? "hf-crowd-on" : "hf-crowd-off" }, H.picto(role || "employee"))),
      each > 1 ? el("span", { class: "muted hf-crowd-key" }, "un dessin = " + each + " personnes") : null);
  };

  /* ---------- hours: a wall of bricks ---------- */
  H.unit = function (max, most) {  // 1, 2, 5, 10, 20, 50…: the smallest that keeps the highest wall under « most » bricks
    for (let k = 1; ; k *= 10) for (const n of [1, 2, 5]) if (max / (n * k) <= most) return n * k;
  };
  H.bricks = function (all, freed, unit, per) {
    const count = (v) => (v > 0 ? Math.max(1, Math.round(v / unit)) : 0), n = count(all), won = Math.min(n, count(Math.min(freed || 0, all || 0))), W = 15, B = 8, gap = 2;
    const rows = Math.ceil(n / per), width = Math.min(n, per) * (W + gap) + (rows > 1 ? (W + gap) / 2 : 0), height = Math.max(1, rows) * (B + gap);
    const box = H.svg("svg", { class: "hf-bricks", width, height, viewBox: "0 0 " + width + " " + height, "aria-hidden": "true" });
    for (let i = 0; i < n; i += 1) {  // from the ground up; the ones that go are on top
      const row = Math.floor(i / per), x = (i % per) * (W + gap) + (row % 2 ? (W + gap) / 2 : 0) + gap / 2;
      box.append(H.svg("rect", { class: i >= n - won ? "hf-brick-won" : "hf-brick", x, y: height - (row + 1) * (B + gap) + gap / 2, width: W, height: B, rx: 1.5 }));
    }
    return box;
  };
  /* the same idea in one line: what is left of the hours of today, and what is freed */
  H.split = function (before, after) {
    const box = el("span", { class: "hf-split", "aria-hidden": "true" }), left = before > 0 ? Math.max(0, Math.min(100, 100 * (after || 0) / before)) : 0;
    const part = el("span", { class: "hf-split-left" });
    part.style.width = left.toFixed(1) + "%";
    box.append(part);
    return box;
  };
  H.brickKey = (unit, what) => el("p", { class: "hf-brick-key muted" }, H.bricks(1, 0, 1, 1), el("span", null, "une brique = " + H.num(unit, 0) + " " + what), H.bricks(1, 1, 1, 1), el("span", null, "ce que la nouvelle façon de faire libère"));

  /* ---------- estimated, measured, proven: three words that never mix ---------- */
  const STAMPS = { estimated: ["estimate", "estimé"], measured: ["measure", "mesuré"], proven: ["proof", "prouvé"] };
  H.stamp = (kind, more) => el("span", { class: "hf-stamp hf-stamp-" + kind }, H.picto(STAMPS[kind][0], "s"), el("span", null, STAMPS[kind][1]), more ? [" ", more] : null);
  H.amount = (m, v, sub, picto) => el("span", { class: "hf-amount" }, H.picto(picto || "money"), el("span", null, el("strong", null, H.money(m, v)), sub ? el("span", { class: "muted" }, sub) : null));

  H.dots = (n, of, word) => el("span", { class: "hf-dots", role: "img", "aria-label": word, "data-tip": word }, Array.from({ length: of }, (_, i) => el("span", { class: i < n ? "hf-on" : "" })));
  H.face = (v) => (v === null || v === undefined ? "unknown" : v >= 7 ? "happy" : v >= 5 ? "fine" : "sad");
  H.opens = (node, go) => { node.classList.add("hf-opens"); node.addEventListener("click", (ev) => { if (!ev.target.closest("a, button, input, select, summary, textarea, label")) go(); }); return node; };
  H.fence = (...kids) => el("div", { class: "hf-yard-fence" }, el("div", { class: "hf-pickets", "aria-hidden": "true" }), ...kids);

  /* how far a tool goes alone: one stair a level */
  const ALONE = ["propose", "approve", "auto"];
  H.stairs = function (key, word) {
    const n = ALONE.indexOf(key) + 1;
    return el("span", { class: "hf-alone", "data-tip": word }, el("span", { class: "hf-alone-bars", "aria-hidden": "true" }, ALONE.map((_, i) => el("span", { class: i < n ? "hf-on" : "" }))), el("span", null, word));
  };
})();
