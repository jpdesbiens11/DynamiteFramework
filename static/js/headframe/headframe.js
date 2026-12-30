/* « Headframe » (0.1.0, D-F-002): the processes of a company and how they change. Agile shell (Space picker, left panel):
     #/headframe/KEY/<view>[/<CODE>]   a code opens its panel (E-4, R-2…): a link to share.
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

  H.SHELL = {
    module: "headframe", title: "Headframe", home: "overview", issueNav: "overview", noCreate: true, mark,
    headTools: (ctx) => [H.rtButton ? H.rtButton(ctx) : null],
    nav: [  // 0.2.0: from the process to the strategy, in the order of a transformation
      { group: "process", label: "Processus", items: [["overview", "Vue d'ensemble"], ["tree", "Arbre des processus"], ["compare", "Avant / après"]] },
      { group: "ai", label: "IA et outils", items: [["fit", "Où l'IA aide"], ["tools", "Outils et agents"], ["options", "Modèles et coûts"]] },
      { group: "change", label: "Transformation", items: [["priorities", "Priorités et vagues"], ["pilots", "Projets pilotes"], ["training", "Formation"], ["rollout", "Déploiement"]] },
      { group: "risk", label: "Risques", items: [["risks", "Analyse de risques"], ["fmea", "DFMEA de processus"]] },
      { group: "results", label: "Résultats", items: [["gains", "Gains"], ["pulse", "Satisfaction"], ["strategy", "Stratégie"]] },
    ],
  };
  const PREFIX = { P: "processes", E: "steps", A: "activities", O: "tools", V: "waves", PP: "pilots", K: "criteria", G: "gains", S: "pulses", R: "risks", D: "fmea",
    M: "options", F: "trainings" };
  H.PAGE = { processes: "tree", steps: "tree", activities: "compare", tools: "tools", waves: "priorities", pilots: "pilots", criteria: "pilots", gains: "gains",
    pulses: "pulse", risks: "risks", fmea: "fmea", options: "options", trainings: "training" };

  H.base = (ctx) => "/api/headframe/p/" + ctx.pid;
  H.href = (ctx, view, code) => "#/headframe/" + ctx.key + "/" + view + (code ? "/" + code : "");

  /* ---------- numbers, as a person reads them ---------- */
  const locale = () => (DA.lang && DA.lang() === "en" ? "en-CA" : "fr-CA");
  H.num = (v, digits) => (v === null || v === undefined ? "—" : Number(v).toLocaleString(locale(), { maximumFractionDigits: digits === undefined ? 1 : digits }));
  H.money = (m, v, digits) => (v === null || v === undefined ? "—" : Number(v).toLocaleString(locale(), { style: "currency", currency: m.settings.currency,
    currencyDisplay: "narrowSymbol", minimumFractionDigits: 0, maximumFractionDigits: digits || 0 }));
  H.signed = (v, digits) => (v > 0 ? "+" : "") + H.num(v, digits);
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
      ui.redraw = () => setTimeout(() => DA.keepScroll(() => draw(holder, ui)), 0);
      /* open a panel: an item ({table, id}), or a new one ({table, id: null, preset}) */
      ui.open = (table, id, preset) => { ui.sel = { table, id: id || null, preset: preset || {} }; ui.redraw(); };
      ui.close = () => { ui.sel = null; drop(ctx, view); ui.redraw(); };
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
    clear(holder);
    const label = H.SHELL.nav.flatMap((g) => g.items).find(([k]) => k === ui.view)[1];
    holder.append(A.pageHead(ctx, [el("span", null, "Headframe"), el("span", null, label)], spec.actions ? spec.actions(ui) : []),
      el("div", { class: "page-head hf-intro" }, el("h1", null, spec.title), el("p", { class: "muted" }, spec.lead)));
    const mine = m.advice.filter((a) => a.page === ui.view);
    if (ui.view !== "overview" && mine.length) holder.append(H.advice(ui, mine));
    const main = el("div", { class: "hf-main" }, spec.draw(ui));
    const panel = ui.sel ? H.panel(ui) : null;
    holder.append(panel ? el("div", { class: "hf-work" }, main, panel) : main);
    if (panel && !ui.sel.id && !ui.sel.seen) { ui.sel.seen = true; const first = panel.querySelector("input, select, textarea"); if (first) first.focus(); }
  }

  H.guarded = (ui, node) => (ui.editable ? node : null);
  DA.registerModule("headframe", (main, parts) => A.render(main, parts, H.SHELL));
})();
