/* Forge · « ↔ IA » (from DynamiteAgile's round trip, D-F-004): the exchange of every page with an AI assistant, top right.
   « Vers l'IA »            the page (or all of Forge) as one JSON document inside a prompt -- Révision, Entrevue guidée or
                            Atelier -- copied, or as a .json file.
   « Importer la réponse »  the answer pasted or chosen: the server rehearses it and shows, section by section, what comes in, what
                            changes, what leaves and what is refused with its reason; the team unticks what it does not want, then
                            applies -- a backup of the Space first.
   Nothing leaves the platform by itself. A connected agent (API, MCP) will come through the same preview (roadmap). */
(function () {
  "use strict";

  const { api, el, toast, modal } = DA;
  const D = DA.headframe;
  const MODES = {
    review: ["Révision", "L'IA lit les artéfacts, corrige, complète et retire ce qui est en double ; elle rend le document en une fois."],
    interview: ["Entrevue guidée", "Une question à la fois dans l'ordre de la méthode ; le document quand vous écrivez « GÉNÈRE »."],
    challenges: ["Recherche des défis", "Ce qui menace l'entreprise, et ce qu'elle peut y gagner : chaque fait avec sa source, et le reste en questions à poser."],
    survey: ["Survol de l'entreprise", "Fonction par fonction : où l'IA aide le plus, avec quels outils et à quel prix. Une question à la fois."],
    workshop: ["Atelier (tableau blanc)", "L'équipe écrit ou dicte ses post-it ; l'IA dessine le tableau global en couleurs, propose des "
      + "groupes à « REGROUPE », et ne rend le document qu'à « GÉNÈRE »."]};
  const ALL = ["survey", "challenges"];  // they look at the whole company, so they carry every section
  let cache = null;  // {pid, sections}

  async function sections(ctx) {
    if (!cache || cache.pid !== ctx.pid) cache = { pid: ctx.pid, sections: (await api.get(D.base(ctx) + "/rt/sections")).sections };
    return cache.sections;
  }

  async function toClipboard(text) {
    try { await navigator.clipboard.writeText(text); return true; } catch (err) { return false; }
  }

  /* The scope: the sections of this page, ticked; the others below, unticked; « Tout Forge » ticks them all. */
  function scopePicker(all, view) {
    const mine = all.filter((s) => s.pages.includes(view));
    const boxes = all.map((s) => {
      const box = el("input", { type: "checkbox", value: s.key, checked: mine.length ? mine.includes(s) : true });
      return [s, box, el("label", { class: "hf-rt-sec", title: s.writes || null }, box, el("span", null, s.label), el("span", { class: "muted" }, " · " + s.count),
        s.read_only ? el("span", { class: "muted" }, " · lecture seule") : null)];
    });
    const setAll = (on) => boxes.forEach(([, b]) => { b.checked = on; });
    const page = () => boxes.forEach(([s, b]) => { b.checked = mine.includes(s); });
    const head = el("div", { class: "hf-rt-scope-head" },
      mine.length ? el("button", { type: "button", class: "btn btn-small", onclick: page }, "Cette page") : null,
      el("button", { type: "button", class: "btn btn-small", onclick: () => setAll(true) }, "Tout Forge"),
      el("button", { type: "button", class: "btn btn-small", onclick: () => setAll(false) }, "Aucune"));
    return { all: () => setAll(true), node: el("fieldset", { class: "hf-rt-scope" }, el("legend", null, "Ce qui part vers l'IA"), head,
      el("div", { class: "hf-rt-secs" }, boxes.map(([, , l]) => l))),
      keys: () => boxes.filter(([, b]) => b.checked).map(([s]) => s.key) };
  }

  function outPane(ctx, all, start) {
    const scope = scopePicker(all, ctx.view);
    let mode = ctx.ideation ? "workshop" : start || "review";
    const radios = Object.keys(MODES).map((m) => {
      const r = el("input", { type: "radio", name: "hf-rt-mode", value: m, checked: m === mode });
      r.addEventListener("change", () => { mode = m; if (ALL.includes(m)) scope.all(); });  // the whole company: every section
      return el("label", { class: "hf-ai-mode" }, r, el("span", null, el("strong", null, MODES[m][0]), el("span", { class: "muted" }, " — " + MODES[m][1])));
    });
    if (ALL.includes(mode)) scope.all();
    const sid = ctx.ideation || null;
    const board = sid ? el("input", { type: "checkbox", checked: true }) : null;
    const goal = el("input", { type: "text", maxlength: 300, placeholder: "Ex. : trouver où l'IA aide vraiment avant la réunion de vendredi", "aria-label": "Objectif de la séance" });
    const out = el("div");
    const query = () => "sections=" + encodeURIComponent(scope.keys().join(",")) + (board && board.checked ? "&ideation=" + sid : "");
    const prompt = async () => {
      DA.clear(out);
      if (!scope.keys().length) { toast("Cochez au moins une section.", "error"); return; }
      let res;
      try { res = await api.get(D.base(ctx) + "/rt/prompt?" + query() + "&mode=" + mode + "&goal=" + encodeURIComponent(goal.value)); }
      catch (err) { toast(err.message, "error"); return; }
      const field = el("textarea", { rows: 10, readonly: true, class: "hf-ai-text", "aria-label": "Prompt" }, res.prompt);
      const copied = await toClipboard(res.prompt);
      const again = el("button", { type: "button", class: "btn btn-small", onclick: () => {
        field.select();
        toast(document.execCommand && document.execCommand("copy") ? "Prompt copié." : "Copiez le texte sélectionné (Ctrl + C).", "success");
      } }, "Copier");
      out.append(el("p", { class: copied ? "up-ok" : "muted" }, (copied ? "✓ Prompt copié" : "Copiez ce prompt") + " (" + res.prompt.length
        + " caractères) : collez-le dans Claude, Gemini ou un autre assistant. Sa réponse revient par « Importer la réponse »."), field, again);
      field.select();
    };
    return el("div", { class: "hf-rt-pane" }, scope.node,
      board ? el("label", { class: "check" }, board, " Joindre les post-it de cette séance d'Idéation "
        + "(par groupe, avec leurs étoiles) comme matière première") : null,
      el("fieldset", null, el("legend", null, "Mode"), radios),
      DA.field("Objectif de la séance (facultatif)", goal),
      el("div", { class: "form-actions" },
        el("button", { type: "button", class: "btn btn-primary", onclick: prompt }, "Préparer et copier le prompt"),
        el("button", { type: "button", class: "btn", onclick: () => {
          if (!scope.keys().length) { toast("Cochez au moins une section.", "error"); return; }
          window.location.href = D.base(ctx) + "/rt/export?" + query();
        } }, "Télécharger le .json")),
      el("p", { class: "muted" }, "Rien ne quitte la plateforme par elle-même : vous copiez, vous collez. Le document porte les codes "
        + "(P-1, E-4, R-2…) qui ramènent chaque changement au bon artéfact."), out);
  }

  /* Each reason, and « Refusé par la page : » before it, is a text of its own on screen: each one finds its English */
  const REFUSED = "Refusé par la page : ";
  function reason(text) {
    return text.split("\n").map((line, i) => {
      const at = line.indexOf(REFUSED);
      return [i ? " " : null].concat(at < 0 ? line : [line.slice(0, at), REFUSED, line.slice(at + REFUSED.length)]);
    }).flat();
  }

  function entryRow(e, boxes) {
    const tick = ["new", "update", "remove"].includes(e.kind);
    const box = tick ? el("input", { type: "checkbox", checked: e.default, "aria-label": "Appliquer " + (e.code || e.label) }) : null;
    if (box) boxes.push([e, box]);
    return el("tr", { class: "hf-ai-" + e.kind }, el("td", null, box), el("td", { class: "hf-code nowrap" }, e.code || "—"),
      el("td", null, el("span", { class: "hf-ai-kind" }, e.kind_label)), el("td", null, el("div", { class: "aip-label" }, e.label || "")),
      el("td", null, e.note ? el("div", { class: "hf-ai-note" }, "⚠ " + e.note) : null,
        e.reason ? el("span", { class: e.kind === "refused" ? "hf-ch-miss" : "muted" }, reason(e.reason))
          : el("ul", { class: "hf-ai-changes" }, e.changes.map(([f, a, b]) => el("li", null, el("strong", null, f), " : ",
            a ? el("del", null, a) : null, a ? " → " : null, b || "—")))));
  }

  function preview(res, boxes) {
    const c = res.counts;
    const bySection = {};
    res.entries.forEach((e) => { (bySection[e.section] = bySection[e.section] || []).push(e); });
    const blocks = Object.keys(bySection).map((key) => {
      const list = bySection[key];
      const moving = list.filter((e) => e.kind !== "same" || e.note);  // 0.60.135: a code found again is shown
      const n = (k) => list.filter((e) => e.kind === k).length;
      const head = el("summary", null, el("strong", null, res.labels[key] || key), " — ",
        [n("new") + " nouveau(x)", n("update") + " modifié(s)", n("remove") + " retiré(s)", n("refused") + " refusé(s)", n("same") + " identique(s)"].join(" · "));
      const rows = (moving.length ? moving : []).map((e) => entryRow(e, boxes));
      return el("details", { class: "hf-rt-block", open: moving.length > 0 }, head,
        rows.length ? el("div", { class: "hf-scroll" }, DA.table(["", "Code", "Résultat", "Élément", "Changements ou raison"], rows))
          : el("p", { class: "muted" }, "Rien ne change dans cette section."));
    });
    return el("div", { class: "hf-import-preview" },
      el("p", null, el("strong", null, "Aperçu : "), [c.new + " nouveau(x)", c.update + " modifié(s)", c.remove + " retiré(s)", c.refused + " refusé(s)",
        c.same + " identique(s)"].join(" · ")),
      res.warnings.map((w) => el("p", { class: "hf-ai-note", role: "status" }, w)), blocks,
      el("p", { class: "muted" }, "Chaque ligne a été essayée à blanc par la page elle-même : une ligne refusée l'est pour la raison donnée. "
        + "Décochez ce que vous ne voulez pas ; une sauvegarde du Space est prise avant d'appliquer."));
  }

  function inPane(ctx, close) {
    const text = el("textarea", { rows: 7, class: "hf-ai-text", "aria-label": "Réponse de l'IA",
      placeholder: "Collez ici la réponse de l'assistant IA (son bloc ```json) ou choisissez le .json." });
    const file = el("input", { type: "file", accept: ".json,.txt,application/json,text/plain", "aria-label": "Fichier .json" });
    const result = el("div");
    const apply = el("button", { type: "button", class: "btn btn-primary", disabled: true }, "Appliquer la sélection");
    let boxes = [], run = 0, reading = null;
    let seen = null;  // the preview on screen: « Appliquer » writes that one, or nothing (FGB-3)
    const skip = () => boxes.filter(([, b]) => !b.checked).map(([e]) => e.id);
    async function check() {
      if (reading === text.value) return;  // leaving the text to click « Vérifier » asks twice for the same reading
      const mine = ++run;
      reading = null;
      DA.clear(result);
      boxes = [];
      apply.disabled = true;
      if (!text.value.trim()) return;
      result.append(el("p", { class: "muted" }, "Vérification contre le Space…"));
      reading = text.value;
      try {
        const res = await api.post(D.base(ctx) + "/rt/import", { file: text.value, mode: "preview" });
        if (mine !== run) return;
        DA.clear(result);
        seen = res.seen;
        result.append(preview(res, boxes));
        apply.disabled = !boxes.length;
      } catch (err) { if (mine === run) { DA.clear(result); result.append(el("p", { class: "form-error", role: "alert" }, err.message)); } }
      if (mine === run) reading = null;
    }
    file.addEventListener("change", async () => { if (file.files[0]) { text.value = await file.files[0].text(); check(); } });
    text.addEventListener("change", check);
    apply.addEventListener("click", async () => {
      const n = boxes.filter(([, b]) => b.checked).length;
      const out = boxes.filter(([e, b]) => b.checked && e.kind === "remove").length;
      if (out && !window.confirm(DA.translateText(n + " changement(s) dont " + out + " retrait(s) seront appliqués. Une sauvegarde du Space est prise avant. Continuer ?"))) return;
      apply.disabled = true;
      try {
        // ticked by hand: a removal of a truncated section, a probable duplicate (0.60.135, D-O-148)
        const confirm = boxes.filter(([e, b]) => b.checked && !e.default).map(([e]) => e.id);
        const res = await api.post(D.base(ctx) + "/rt/import", { file: text.value, mode: "apply", skip: skip(), confirm, seen });
        const a = res.applied;
        toast(a.new + " ajout(s), " + a.update + " modification(s), " + a.remove + " retrait(s). Sauvegarde : " + res.backup, "success");
        cache = null;
        close();
        if (res.refused) {  // FGB-4: a line that cited an unticked one is not written, and it is said
          DA.modal("Lignes non écrites", el("div", { class: "form" }, el("p", { class: "form-error" }, res.refused + " ligne(s) n'ont pas été écrites, souvent parce qu'elles citent une ligne décochée."),
            el("ul", null, res.reasons.map((r) => el("li", null, reason(r))))));
        }
        window.dispatchEvent(new HashChangeEvent("hashchange"));  // every page of Forge reads the Space again
      } catch (err) { apply.disabled = false; toast(err.message, "error"); }
    });
    return el("div", { class: "hf-rt-pane" },
      el("p", { class: "muted" }, "La réponse de l'IA : un objet JSON {section: [éléments]}, chaque section rendue complète. Un code "
        + "connu modifie son élément, un élément sans code (ou « +… ») est créé, un élément absent d'une section rendue est retiré."),
      el("p", { class: "muted" }, "Un cadre exporté d'un autre Space se dépose ici aussi : il arrive comme nouveau."),
      DA.field("Fichier", file), DA.field("Ou le texte", text),
      el("div", { class: "form-actions" }, el("button", { type: "button", class: "btn", onclick: check }, "Vérifier"), apply), result);
  }

  async function open(ctx, tab, start) {
    let all;
    try { all = await sections(ctx); } catch (err) { toast(err.message, "error"); return; }
    const editable = DA.agile.canEdit(ctx);
    const body = el("div");
    const tabs = el("div", { class: "hf-rt-tabs", role: "tablist" });
    let close = () => {};
    const show = (which) => {
      DA.clear(body);
      tabs.querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === which)));
      body.append(which === "in" ? inPane(ctx, () => close()) : outPane(ctx, all, start));
    };
    tabs.append(el("button", { type: "button", role: "tab", "data-tab": "out", class: "btn btn-small", onclick: () => show("out") }, "1 · Vers l'IA"),
      editable ? el("button", { type: "button", role: "tab", "data-tab": "in", class: "btn btn-small", onclick: () => show("in") }, "2 · Importer la réponse") : null);
    close = modal("↔ IA · aller-retour de Forge", el("div", { class: "form hf-ai-dialog hf-rt" }, tabs, body));
    const m = body.closest(".modal");
    if (m) m.classList.add("hf-cls-modal");
    show(tab === "in" && editable ? "in" : "out");
  }

  /** The button of every page head (SHELL.headTools). */
  D.rtButton = function (ctx) {
    return el("button", { type: "button", class: "btn btn-small hf-rt-btn", "data-tip": "Aller-retour avec un assistant IA : cette page part, sa réponse revient, "
      + "vous relisez chaque changement", onclick: () => open(ctx) }, "↔ IA");
  };
  D.rtOpen = open;
  /** From Tools → Idéation (#/forge/KEY/tree/idea-12): the panel opens with the post-its of that session. */
  D.rtFromIdeation = function (ctx) {
    const hit = /^idea-(\d+)$/.exec(ctx.arg || "");
    if (!hit || ctx.ideation) return;
    ctx.ideation = hit[1];
    history.replaceState(null, "", D.href(ctx, ctx.view));
    open(ctx, "out");
  };
})();
