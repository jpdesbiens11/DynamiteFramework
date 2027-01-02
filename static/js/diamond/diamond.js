/* « Diamond » 💎 (0.60.11, D-O-023): functional analysis and design risk of a Space's product, 1 000 m deep in the mine.
   Agile shell (Space picker, left panel): #/diamond/KEY/ftree -> Arbre fonctionnel (tree.js),
   #/diamond/KEY/fstructure -> Structure fonctionnelle (structure.js, 0.60.13), #/diamond/KEY/prisk -> Risques projet (risks.js, 0.60.14),
   #/diamond/KEY/dfmea -> DFMEA and #/diamond/KEY/dfmeaap -> its AP legend (dfmea*.js, 0.60.15).
   The next sub-modules (structure fonctionnelle, risques projet, DFMEA, Golden Nuggets) add their entry to SHELL.nav. */
(function () {
  "use strict";

  const { el } = DA;
  const mark = () => el("img", { src: DA.mark("diamond"), alt: "", class: "ag-mark-img" });

  const SHELL = {
    module: "diamond", title: "Diamond", home: "ftree", issueNav: "ftree", noCreate: true, mark,
    // 0.60.111 (D-O-124): « ↔ IA » on every page; 0.60.123 (D-O-136): « PDF » right next to it
    headTools: (ctx) => [DA.diamond.rtButton ? DA.diamond.rtButton(ctx) : null, DA.diamond.pdfButton ? DA.diamond.pdfButton(ctx) : null,
      DA.diamond.wordButton ? DA.diamond.wordButton(ctx) : null],  // Word: 0.60.124 (D-O-137)
    /* 0.60.105 (D-O-117): pages in groups that fold; the Design tools of Tools (Idéation, Pugh, Kepner-Tregoe) now live under
       « Concept / Brique technologique », right after the functional structure */
    nav: [
      { group: "analysis", label: "Analyse fonctionnelle", items: [["story", "Storyline"], ["ftree", "Arbre fonctionnel"], ["fstructure", "Structure fonctionnelle"]] },
      { group: "concepts", label: "Concept / Brique technologique", items: [["concepts", "Briques technologiques"], ["csheets", "Feuilles de concept"],
        ["ideation", "Idéation"], ["pugh", "Matrices de Pugh"], ["kt", "Kepner-Tregoe"], ["competencies", "Compétences et équipe"]] },
      { group: "risk", label: "Risques et conception", items: [["prisk", "Risques projet"], ["dfmea", "DFMEA"], ["chars", "Caractéristiques"]] },
      { group: "industrial", label: "Industrialisation", open: false, items: [["process", "Procédés"], ["pfmea", "PFMEA"], ["cplans", "Plans de contrôle"], ["prio", "Prioriser"]] },
      { group: "project", label: "Projet", open: false, items: [["costs", "Coûts et budget"], ["nuggets", "Golden Nuggets"], ["dexport", "Exporter"]] },
    ],  // 0.60.13 to 0.60.16, 0.60.33; Storyline 0.60.51; Coûts 0.60.61; Caractéristiques 0.60.102; Procédés… 0.60.103; groups 0.60.105;
    // Compétences et équipe 0.60.116
  };

  /* Redraw a page whose cells save themselves, under somebody who goes on typing: the cursor, the text not sent yet and the add
     forms (until their line is created: form.dataset.sent) come back where they were. A row is known by data-row, or its first cell. */
  function keepTyping(holder, draw) {
    const fields = () => new Map(Array.from(holder.querySelectorAll("input, select, textarea, button")).map((n) => {
      const cell = n.closest("td"), row = cell && cell.parentNode;
      return [row ? (row.dataset.row || row.cells[0].textContent) + "|" + cell.cellIndex
        : (n.closest("form") ? "form|" : "") + (n.getAttribute("aria-label") || n.textContent), n];
    }));
    const kept = [];
    fields().forEach((n, key) => {
      const active = n === document.activeElement, form = n.closest("form");
      if (active || (form && !form.dataset.sent)) kept.push({ key, active, value: n.value, typed: form ? n.tagName !== "BUTTON" : "defaultValue" in n && n.value !== n.defaultValue, form,
        caret: active && n.tagName !== "BUTTON" && n.tagName !== "SELECT" && n.type !== "number" ? [n.selectionStart, n.selectionEnd] : null });
    });
    const mute = (ev) => ev.stopImmediatePropagation();  // a cell taken away under the cursor says « change »: half a price is not a price
    ["change", "blur"].forEach((type) => holder.addEventListener(type, mute, true));
    draw();
    ["change", "blur"].forEach((type) => holder.removeEventListener(type, mute, true));
    const now = fields();
    kept.forEach((k) => {
      const n = now.get(k.key);
      if (!n) return;
      if (k.typed && n.value !== k.value) {
        n.value = k.value;
        if (!k.form) {  // the browser sends no « change » for a text it did not see typed here
          let sent = false;
          n.addEventListener("change", () => { sent = true; });
          n.addEventListener("blur", () => { if (!sent && n.isConnected) n.dispatchEvent(new Event("change")); }, { once: true });
        }
      }
      if (k.active) { n.focus({ preventScroll: true }); if (k.caret) n.setSelectionRange(k.caret[0], k.caret[1]); }
    });
  }

  DA.diamond = Object.assign(DA.diamond || {}, {
    SHELL,
    base: (ctx) => "/api/diamond/p/" + ctx.pid,
    // redraw after the event that asked for it (never inside its own handler), the page staying where it was (0.60.23)
    later: (fn) => setTimeout(() => DA.keepScroll(fn), 0),
    keepTyping,
  });

  /* 0.60.103 (D-O-111): the parts an administrator turned off leave the left menu (⚙ Admin → Modules et fonctions) */
  const PART = { process: "diamond_process", pfmea: "diamond_pfmea", cplans: "diamond_cplans", competencies: "diamond_competencies" };
  const on = (key) => !PART[key] || !DA.session.features || DA.session.features[PART[key]] !== false;
  DA.diamond.partOn = on;  // 0.60.116 (D-O-129): a page also uses it for a section it shows (the grid of the competencies in the tree)
  const nav = () => SHELL.nav.map((g) => Object.assign({}, g, { items: g.items.filter(([k]) => on(k)) })).filter((g) => g.items.length);
  DA.registerModule("diamond", (main, parts) => DA.agile.render(main, parts, Object.assign({}, SHELL, { nav: nav() })));
})();
