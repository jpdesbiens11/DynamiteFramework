/* « Forge » (0.1.0, D-F-002; 0.4.0, D-F-033): the building site where the processes, the tools and the ways of working of a company are
   renovated in co-intelligence. Agile shell (Space picker, left panel):
     #/forge/KEY/<view>[/<CODE>]   a code opens its panel (E-4, R-2…): a link to share.
   This file: the shell, the page every view is drawn on, the numbers. The parts of a page (form, panel, advice, badges) are in
   parts.js; one file per page. A page is declared with H.page(view, spec):
     spec.title, spec.lead        what the page is for
     spec.actions(ui) -> [nodes]  the buttons of the page head
     spec.draw(ui) -> [nodes]     the content, from ui.m (the model the server worked out)
     spec.tables                  the tables whose codes the page can open */
(function () {
  "use strict";

  const { api, el, clear, toast } = DA;
  const A = DA.agile;
  const H = DA.headframe = {};
  const mark = () => el("img", { src: DA.mark("headframe"), alt: "", class: "ag-mark-img" });

  /* The phases of the site, in the order of the work (JP: « les étapes de l'espace/module doivent être chronologique comme les étapes d'un chantier
     de construction »). The same list as SITE in modules/headframe/labels.py: tests/test_headframe_site.py compares them. Diamond, which studies
     what exists, opens the survey. */
  const SITE = [
    ["survey", "Relevé de l'existant", [["", "Étude dans Diamond", "#/diamond/{KEY}/ftree"], ["tree", "Arbre des processus"]]],
    ["plans", "Plans", [["fit", "Où l'IA aide"], ["compare", "Avant / après"], ["tools", "Outils et agents"]]],
    ["budget", "Budget et échéancier", [["options", "Modèles et coûts"], ["branches", "Comparer les branches"], ["priorities", "Priorités et vagues"], ["strategy", "Stratégie"]]],
    ["safety", "Sécurité du chantier", [["risks", "Analyse de risques"], ["fmea", "DFMEA de processus"]]],
    ["sample", "Pièce témoin", [["pilots", "Projets pilotes"]]],
    ["works", "Travaux", [["training", "Formation"], ["rollout", "Déploiement"]]],
    ["handover", "Réception", [["gains", "Gains"], ["pulse", "Satisfaction"]]],
  ];
  /* before the phases: the whole site, then why it exists (0.6.0, D-F-039); BEFORE in labels.py */
  const BEFORE = [["overview", "Vue d'ensemble"], ["challenges", "Défis"]];
  const PAGES = BEFORE.map(([view, label]) => ({ view, label, phase: "" })).concat(SITE.flatMap(([, name, items], i) => items.filter(([view]) => view)
    .map(([view, label]) => ({ view, label, phase: (i + 1) + " · " + name }))));
  H.pageName = (view) => PAGES.find((p) => p.view === view).label;

  H.SHELL = {
    module: "headframe", title: "Forge", home: "overview", issueNav: "overview", noCreate: true, mark,
    headTools: (ctx) => [H.rtButton ? H.rtButton(ctx) : null],
    nav: BEFORE.concat(SITE.map(([group, name, items], i) => ({ group, label: (i + 1) + " · " + name, items, mark: () => H.picto(group, "s") }))),
  };
  const PREFIX = { P: "processes", E: "steps", A: "activities", O: "tools", V: "waves", PP: "pilots", K: "criteria", G: "gains", S: "pulses", R: "risks", D: "fmea",
    M: "options", F: "trainings", CH: "challenges", Q: "facts" };
  H.PAGE = { processes: "tree", steps: "tree", activities: "compare", tools: "tools", waves: "priorities", pilots: "pilots", criteria: "pilots", gains: "gains",
    pulses: "pulse", risks: "risks", fmea: "fmea", options: "options", trainings: "training", challenges: "challenges", facts: "challenges" };

  H.base = (ctx) => "/api/headframe/p/" + ctx.pid;
  H.href = (ctx, view, code) => "#/forge/" + ctx.key + "/" + view + (code ? "/" + code : "");

  /* ---------- numbers, as a person reads them ---------- */
  const locale = () => (DA.lang && DA.lang() === "en" ? "en-CA" : "fr-CA");
  const settled = (v, digits) => (Math.abs(v) * Math.pow(10, digits) < 0.5 ? 0 : Number(v));  // what rounds to nothing has no sign: never « -0 »
  H.num = (v, digits) => (v === null || v === undefined ? "—" : settled(v, digits === undefined ? 1 : digits).toLocaleString(locale(), { maximumFractionDigits: digits === undefined ? 1 : digits }));
  H.money = (m, v, digits) => (v === null || v === undefined ? "—" : settled(v, digits || 0).toLocaleString(locale(), { style: "currency", currency: m.settings.currency,
    currencyDisplay: "narrowSymbol", minimumFractionDigits: 0, maximumFractionDigits: digits || 0 }));
  H.signed = (v, digits) => (v > 0 && settled(v, digits === undefined ? 1 : digits) ? "+" : "") + H.num(v, digits);
  H.date = (iso) => iso || "—";

  /* ---------- one page ---------- */
  function find(m, code) {
    const hit = /^([A-Z]+)-(\d+)$/.exec(code || "");
    const table = hit && PREFIX[hit[1]];
    const item = table && m[table].find((r) => r.code === code);
    return item ? { table, id: item.id } : null;
  }

  H.page = function (view, spec) {
    A.views[view] = async function (page, ctx) {
      const holder = el("div", { class: "hf-page" });
      page.append(holder);
      const ui = { ctx, view, spec, m: await api.get(H.base(ctx)), sel: null, memo: {}, editable: A.canEdit(ctx) };
      /* 0.7.4 (D-F-055): what is typed in the open card. Closing it or opening another one asks first; a page drawn again opens it as it was */
      ui.key = "forge:" + ctx.key + ":" + view;
      ui.leave = () => { const card = holder.querySelector(".hf-panel"); if (card && !DA.unsaved.ask(card)) return false; ui.draft = ui.lesson = null; return true; };
      ui.redraw = () => setTimeout(() => DA.keepScroll(() => draw(holder, ui)), 0);
      /* open a panel: an item ({table, id}), or a new one ({table, id: null, preset}) */
      ui.open = (table, id, preset) => { if (!(ui.sel && ui.sel.table === table && ui.sel.id === (id || null)) && !ui.leave()) return; ui.sel = { table, id: id || null, preset: preset || {} }; ui.redraw(); };
      ui.close = () => { if (!ui.leave()) return; ui.sel = null; drop(ctx, view); ui.redraw(); };
      ui.go = (code) => {  // to the page that shows this code
        const hit = find(ui.m, code);
        const to = hit ? H.PAGE[hit.table] : view;
        if (hit && (to === view || (spec.tables || []).includes(hit.table))) ui.open(hit.table, hit.id);
        else location.hash = H.href(ctx, to, code);
      };
      ui.run = async (method, path, body, said) => {
        try {
          const res = await api[method](H.base(ctx) + path, body || {});
          ui.m = res;
          if (said) toast(typeof said === "function" ? said(res) : said, "success");
          ui.redraw();
          return res;
        } catch (err) { toast(err.message, "error"); return null; }
      };
      const wanted = find(ui.m, ctx.arg);
      if (wanted && ((spec.tables || []).includes(wanted.table) || H.PAGE[wanted.table] === view)) ui.sel = { table: wanted.table, id: wanted.id, preset: {} };
      Object.assign(ui, DA.unsaved.held(ui.key));
      draw(holder, ui);
      if (ui.sel) { const hot = holder.querySelector(".hf-sel"); if (hot) hot.scrollIntoView({ block: "center" }); }
      if (H.rtFromIdeation) H.rtFromIdeation(ctx);
    };
  };

  function drop(ctx, view) {  // the address no longer names a closed panel
    if (ctx.arg) { ctx.arg = ""; history.replaceState(null, "", H.href(ctx, view)); }
  }

  function draw(holder, ui) {
    const { spec, ctx, m } = ui;
    DA.unsaved.renew(holder);
    DA.unsaved.held(ui.key);  // the card being drawn is already open
    const at = PAGES.find((p) => p.view === ui.view);
    holder.append(A.pageHead(ctx, [el("span", null, "Forge"), at.phase ? el("span", null, at.phase) : null, el("span", null, at.label)].filter(Boolean), spec.actions ? spec.actions(ui) : []),
      el("div", { class: "page-head hf-intro" }, H.picto(H.drawn("pages", ui.view), "xl"), el("div", null, el("h1", null, spec.title), el("p", { class: "muted" }, spec.lead))));
    const mine = m.advice.filter((a) => a.page === ui.view);
    if (ui.view !== "overview" && mine.length) holder.append(H.advice(ui, mine));
    const main = el("div", { class: "hf-main" }, spec.draw(ui));
    const panel = ui.sel ? H.panel(ui) : null;
    holder.append(panel ? el("div", { class: "hf-work" }, main, panel) : main);
    if (panel) DA.unsaved.hold(ui.key, panel, { get: () => ({ sel: ui.sel, draft: ui.draft, memo: ui.memo }), dirty: () => H.typed(ui).length > 0, says: () => H.typed(ui)[0] });
    if (ui.view !== "overview") holder.append(walk(ctx, PAGES.indexOf(at)));
    if (panel && !ui.sel.id && !ui.sel.seen) { ui.sel.seen = true; const first = panel.querySelector("input, select, textarea"); if (first) first.focus(); }
  }

  /* the foot of a page: the page before and the page after, in the order of the site. After the handover, the next wave. */
  function walk(ctx, i) {
    const here = PAGES[i], last = i === PAGES.length - 1, next = last ? PAGES.find((p) => p.view === "priorities") : PAGES[i + 1];
    const side = (p, cls, word) => el("a", { class: "hf-walk-" + cls, href: H.href(ctx, p.view) }, H.picto(H.drawn("pages", p.view), "l"), el("span", { class: "hf-walk-words" }, el("span", { class: "muted" }, word),
      p.phase && p.phase !== here.phase ? el("span", { class: "hf-walk-phase" }, p.phase) : null, el("strong", null, p.label)));
    return el("nav", { class: "hf-walk", "aria-label": "Dans l'ordre du chantier" }, side(PAGES[i - 1], "back", "Précédent"), side(next, "next", last ? "La vague suivante" : "Suivant"));
  }

  H.guarded = (ui, node) => (ui.editable ? node : null);
  DA.registerModule("headframe", (main, parts) => A.render(main, parts, H.SHELL));
})();
