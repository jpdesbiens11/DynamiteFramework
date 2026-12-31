/* The scaffolding (0.1.0, D-F-006, JP's idea): the processes of the company are the scaffold that rises around what is being built,
   for the customer it is built for. A headframe on top (the sheave wheel) lifts the work: the mine and the building site are one image.

     DA.scaffold({client, builds, levels: [{area, state, bays: [{code, name, state, steps, done, open_risks, area, note}]}], steps, done}, opts)
       area: of a bay, in place of the one of its level; note: a sentence in place of the state
       opts.onBay(bay)   a bay is then a button
       opts.small        no legend, two floors at least, each floor read from left to right (« Débuter »)

   One floor holds the bays of one function of the company, first function at the bottom; states: done, active, planned, todo.
   The drawing shows nothing that the data does not say, and it holds no text: every word is HTML over or beside it. */
(function () {
  "use strict";

  const { el } = DA;
  const NS = "http://www.w3.org/2000/svg";
  const STATES = { done: "En place", active: "En cours", planned: "Prévu", todo: "À venir" };
  const PER_SIDE = 2;

  function svg(tag, attrs, ...kids) {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, String(v)));
    node.append(...kids);
    return node;
  }
  const line = (cls, ...pts) => svg("path", { class: cls, d: "M" + pts.map((p) => p.join(" ")).join(" L"), "vector-effect": "non-scaling-stroke" });

  /* the steel of one bay: posts, a guard rail, the platform; the braces fill the narrow panel at the outer side, clear of the words */
  function steel(state, flip) {
    const outer = flip ? [82, 98] : [2, 18];
    const box = svg("svg", { class: "sc-steel", viewBox: "0 0 100 60", preserveAspectRatio: "none", "aria-hidden": "true" });
    box.append(line("sc-brace", [outer[0], 57], [outer[1], 15]), line("sc-brace", [outer[0], 15], [outer[1], 57]));
    [2, 98, flip ? 82 : 18].forEach((x) => box.append(line("sc-post", [x, 0], [x, 60])));
    box.append(line("sc-rail", [0, 14], [100, 14]), line("sc-plank", [0, 58], [100, 58]));
    box.classList.add("sc-st-" + state);
    return box;
  }

  function bay(b, area, flip, opts) {
    const words = STATES[b.state];
    const inside = [steel(b.state, flip), el("span", { class: "sc-text" },
      el("span", { class: "sc-area" }, b.area || area), el("strong", { class: "sc-name" }, b.name),
      b.note ? el("span", { class: "sc-state sc-note" }, b.note) : el("span", { class: "sc-state" }, el("span", { class: "sc-lamp", "aria-hidden": "true" }), el("span", null, words),
        b.steps ? el("span", { class: "sc-steps" }, " · " + b.done + "/" + b.steps) : null,
        b.open_risks ? el("span", { class: "sc-risk", "data-tip": "Risques élevés sans essai réussi" }, "⚠ " + b.open_risks) : null))];
    const cls = "sc-bay sc-" + b.state + (flip ? " sc-flip" : "");
    return opts.onBay ? el("button", { type: "button", class: cls, onclick: () => opts.onBay(b) }, inside) : el("div", { class: cls }, inside);
  }
  const empty = (flip) => el("div", { class: "sc-bay sc-empty", "aria-hidden": "true" }, steel("empty", flip));

  /* floors: a function with many processes takes several floors */
  function floors(levels, small) {
    const out = [];
    levels.forEach((level) => {
      for (let i = 0; i < level.bays.length; i += 2 * PER_SIDE) {
        const part = level.bays.slice(i, i + 2 * PER_SIDE), turn = small ? 0 : out.length % 2;  // the first bay changes side from floor to floor
        out.push({ area: level.area, left: part.filter((_, k) => k % 2 === turn), right: part.filter((_, k) => k % 2 !== turn) });
      }
    });
    return out;
  }

  /* what is being built: a tower of three blocks -- mechanics, hardware, software --, filled from the ground as the steps are done */
  function tower(count, done, floorHeight) {
    const top = 96, W = 200, H = top + count * floorHeight, ground = H - 4;
    const box = svg("svg", { class: "sc-tower", viewBox: "0 0 " + W + " " + H, preserveAspectRatio: "xMidYMax meet", "aria-hidden": "true" });
    const crown = top + 16, height = ground - crown, block = height / 3;
    // the headframe: two legs, the wheel, the cable
    box.append(line("sc-leg", [14, ground], [88, 30]), line("sc-leg", [186, ground], [112, 30]), line("sc-leg-thin", [58, top], [142, top]),
      svg("circle", { class: "sc-wheel", cx: 100, cy: 30, r: 21 }), svg("circle", { class: "sc-hub", cx: 100, cy: 30, r: 4 }));
    for (let k = 0; k < 6; k += 1) {
      const t = (Math.PI * k) / 3;
      box.append(line("sc-spoke", [100, 30], [100 + 21 * Math.cos(t), 30 + 21 * Math.sin(t)].map((v) => Number(v.toFixed(1)))));
    }
    box.append(line("sc-cable", [100, 51], [100, crown - 9]), svg("path", { class: "sc-hook", d: "M100 " + (crown - 9) + " l-12 9 h24 z" }));
    // the part already built
    const level = ground - height * done;
    box.append(svg("rect", { class: "sc-block", x: 52, y: crown, width: 96, height: height }));
    if (done > 0) box.append(svg("rect", { class: "sc-built", x: 52, y: level.toFixed(1), width: 96, height: (ground - level).toFixed(1) }));
    box.append(svg("rect", { class: "sc-edge", x: 52, y: crown, width: 96, height: height }), line("sc-joint", [52, crown + block], [148, crown + block]), line("sc-joint", [52, crown + 2 * block], [148, crown + 2 * block]));
    const s = Math.min(1.15, block / 56);
    const at = (n) => "translate(100 " + (crown + block * (n + 0.5)).toFixed(1) + ") scale(" + s.toFixed(2) + ")";
    // software, hardware, mechanics: pictograms, never letters
    box.append(svg("g", { class: "sc-pict", transform: at(0) }, svg("path", { d: "M-16 -12 L-28 0 L-16 12 M16 -12 L28 0 L16 12 M6 -16 L-6 16" })));
    const chip = svg("g", { class: "sc-pict", transform: at(1) }, svg("rect", { x: -13, y: -13, width: 26, height: 26, rx: 3 }));
    [-7, 0, 7].forEach((d) => chip.append(svg("path", { d: "M" + d + " -13 V-21 M" + d + " 13 V21 M-13 " + d + " H-21 M13 " + d + " H21" })));
    const gear = svg("g", { class: "sc-pict", transform: at(2) }, svg("circle", { r: 12 }), svg("circle", { r: 4.5 }));
    for (let k = 0; k < 8; k += 1) {
      const t = (Math.PI * k) / 4;
      gear.append(svg("path", { d: "M" + [12, 19].map((r) => (r * Math.cos(t)).toFixed(1) + " " + (r * Math.sin(t)).toFixed(1)).join(" L") }));
    }
    box.append(chip, gear);
    return box;
  }

  function customer() {
    return svg("svg", { class: "sc-people", viewBox: "0 0 84 56", "aria-hidden": "true" },
      svg("circle", { cx: 26, cy: 14, r: 8 }), svg("path", { d: "M10 52 V40 a16 14 0 0 1 32 0 V52" }),
      svg("circle", { cx: 58, cy: 18, r: 7 }), svg("path", { d: "M46 52 V43 a12 12 0 0 1 26 0 V52" }));
  }

  DA.scaffold = function (data, opts) {
    opts = opts || {};
    const list = floors(data.levels, opts.small);
    while (list.length < (opts.small ? 2 : 3)) list.push({ area: "", left: [], right: [] });
    const done = data.steps ? data.done / data.steps : 0;
    const height = 96;
    const site = el("div", { class: "sc-site" });
    site.append(el("div", { class: "sc-sign sc-sign-build" }, el("span", { class: "sc-kicker" }, "Ce qu'on construit"), el("strong", null, data.builds || "À dire en une phrase")),
      el("div", { class: "sc-sign sc-sign-client" }, customer(), el("span", null, el("span", { class: "sc-kicker" }, "Pour le client"), el("strong", null, data.client || "À nommer"))));
    const mast = el("div", { class: "sc-mast" }, tower(list.length, done, height));
    site.append(mast);
    list.forEach((floor, n) => {  // from the ground up: the order of the Tab key and of a phone
      const side = (bays, name, flip) => {
        const node = el("div", { class: "sc-side sc-" + name }, bays.length ? bays.map((b) => bay(b, floor.area, flip, opts)) : empty(flip));
        node.style.gridRow = String(list.length + 1 - n);
        return node;
      };
      site.append(side(floor.left, "left", false), side(floor.right, "right", true));
    });
    mast.style.gridRow = "1 / span " + (list.length + 1);
    const words = data.steps ? data.done + " étape(s) sur " + data.steps + " en place" : "";
    const figure = el("figure", { class: "sc-figure" + (opts.small ? " sc-small" : ""), "aria-label": "Échafaudage des processus de l'entreprise autour de ce qu'elle construit pour son client" },
      site, el("div", { class: "sc-ground", "aria-hidden": "true" }),
      opts.small ? null : el("figcaption", { class: "sc-legend" }, Object.entries(STATES).map(([k, label]) => el("span", { class: "sc-key sc-" + k }, el("span", { class: "sc-lamp", "aria-hidden": "true" }), label)),
        words ? el("span", { class: "sc-count" }, words) : null));
    figure.style.setProperty("--floors", list.length);  // a slide has a fixed height: more floors, smaller words
    return figure;
  };
})();
