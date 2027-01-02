/* Dynamite - editor of a page: the visual editor (visual.js) or « Source », the short syntax (syntax.js) typed in a text area with a live
   preview. Both give the same JSON page body (D-A-035).
   Nothing typed is lost without a word (0.7.4, D-F-055): leaving asks, a page drawn again opens the editor as it was, and « Source » says
   when it cannot write a passage of the page as it is. */
(function () {
  "use strict";

  const { api, el, clear, toast } = DA;
  const DY = DA.dynamite;
  const { parse, serialize } = DY;

  const HELP = [
    ["# Titre / ## Sous-titre / ### Niveau 3", "Titres"],
    ["**gras**  *italique*  __souligné__  ~~barré~~  `code`", "Mise en forme"],
    ["[texte](https://…)", "Lien (s'ouvre dans un nouvel onglet)"],
    ["- élément   ou   1. élément", "Listes (deux espaces devant « - » : une liste dans la liste)"],
    ["fin de ligne \\", "Retour à la ligne dans le même paragraphe (dans un tableau : <br>)"],
    ["\\*   \\_   \\[   …", "Le signe tel quel, sans mise en forme"],
    ["> citation", "Citation"],
    ["```langage … ```", "Bloc de code"],
    ["```mermaid … ```", "Diagramme Mermaid dessiné (flowchart, sequenceDiagram, stateDiagram)"],
    [":::info … :::   (info, note, warning, success)", "Panneau"],
    ["[[EQP-4]]   seul sur sa ligne", "Bloc Ticket Agile (vivant)"],
    ["![légende](image:12)   seul sur sa ligne", "Image : collez (Ctrl+V), glissez un fichier ou bouton 🖼 Image"],
    ["{{red:texte}}   (red, orange, green, blue, purple, gray)", "Couleur du texte"],
    ["{{status:green:TERMINÉ}}   (gray, blue, green, yellow, red)", "Status"],
    ["| A | B |  puis  | --- | --- |  puis  | 1 | 2 |", "Tableau (la 2e ligne --- marque l'en-tête)"],
    ["[[toc]]   /   [[sous-pages]]", "Table des matières / liste des sous-pages"],
    ["---", "Séparateur"],
  ];

  /* ---------- Editor screen ---------- */
  function wrap(area, before, after, placeholder) {
    const start = area.selectionStart, end = area.selectionEnd;
    const selected = area.value.slice(start, end) || placeholder || "";
    area.setRangeText(before + selected + after, start, end, "select");
    area.focus();
    area.dispatchEvent(new Event("input"));
  }

  function insertLine(area, text) {
    const pos = area.selectionStart;
    const needsBreak = pos > 0 && area.value[pos - 1] !== "\n";
    area.setRangeText((needsBreak ? "\n\n" : "") + text + "\n", pos, area.selectionEnd, "end");
    area.focus();
    area.dispatchEvent(new Event("input"));
  }

  /* ---------- Images: paste, drop, file picker (D-B-004) ---------- */
  const IMAGE_TYPES = ["image/png", "image/jpeg", "image/gif", "image/webp"];
  const MAX_IMAGE_MB = 10;

  function altFromName(name) {
    const base = String(name || "").replace(/\.[a-z0-9]{2,5}$/i, "").replace(/[\]\[_]+/g, " ").trim();
    return /^image$/i.test(base) || !base ? "Image collée" : base.slice(0, 120);
  }

  /* Upload each image, then hand it to `insert(id, alt)` (visual or source). */
  function imageUploader(ctx, status, insert) {
    const url = "/api/dynamite/p/" + ctx.pid + "/images";
    return async function uploadFiles(files) {
      for (const file of files) {
        if (!IMAGE_TYPES.includes(file.type)) {
          toast("« " + file.name + " » n'est pas une image PNG, JPEG, GIF ou WebP.", "error");
          continue;
        }
        if (file.size > MAX_IMAGE_MB * 1048576) {
          toast("« " + file.name + " » dépasse " + MAX_IMAGE_MB + " Mo : réduisez-la ou exportez-la en JPEG.", "error");
          continue;
        }
        status.textContent = "Envoi de « " + (file.name || "l'image") + " »…";
        try {
          const saved = await api.upload(url, file);
          insert(saved.id, altFromName(file.name));
        } catch (err) { toast(err.message, "error"); }
      }
      status.textContent = "";
    };
  }

  function wireImages(area, uploadFiles) {
    const imagesIn = (list) => Array.from(list || []).filter((f) => f.type && f.type.startsWith("image/"));
    area.addEventListener("paste", (ev) => {
      const data = ev.clipboardData;
      const files = imagesIn(data && data.files);
      // Excel/Word put both text and a picture on the clipboard: keep the text then.
      if (!files.length || (data.getData("text/plain") || "").trim()) return;
      ev.preventDefault();
      uploadFiles(files);
    });
    area.addEventListener("dragover", (ev) => {
      if (Array.from(ev.dataTransfer.types || []).includes("Files")) { ev.preventDefault(); area.classList.add("dy-dropping"); }
    });
    area.addEventListener("dragleave", () => area.classList.remove("dy-dropping"));
    area.addEventListener("drop", (ev) => {
      area.classList.remove("dy-dropping");
      const files = imagesIn(ev.dataTransfer && ev.dataTransfer.files);
      if (!files.length) return;
      ev.preventDefault();
      uploadFiles(files);
    });
  }

  /* ---------- Source mode (short syntax + live preview) ---------- */
  function sourcePane(ctx, area, onSave, uploadFiles, pickImage) {
    const preview = el("div", { class: "dy-preview" });
    const refresh = () => { clear(preview); preview.append(DY.render(parse(area.value))); };
    let timer = null;
    area.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(refresh, 250); });
    area.addEventListener("keydown", (ev) => {
      if (!(ev.ctrlKey || ev.metaKey)) return;
      const k = ev.key.toLowerCase();
      if (k === "b") { ev.preventDefault(); wrap(area, "**", "**", "gras"); }
      if (k === "i") { ev.preventDefault(); wrap(area, "*", "*", "italique"); }
      if (k === "u") { ev.preventDefault(); wrap(area, "__", "__", "souligné"); }
      if (k === "k") { ev.preventDefault(); wrap(area, "[", "](https://)", "texte du lien"); }
      if (k === "s") { ev.preventDefault(); onSave(); }
    });
    wireImages(area, uploadFiles);

    const btn = (label, title, action) => el("button", { type: "button", class: "dy-tool", title, onclick: action }, label);
    const panelSelect = el("select", { class: "dy-tool-select", "aria-label": "Insérer un panneau" },
      el("option", { value: "" }, "Panneau…"),
      Object.entries(DY.PANEL_LABELS).map(([k, v]) => el("option", { value: k }, v)));
    panelSelect.addEventListener("change", () => {
      if (panelSelect.value) insertLine(area, ":::" + panelSelect.value + "\nTexte du panneau\n:::");
      panelSelect.value = "";
    });
    async function insertTicket() {
      const vals = await DY.ask("Insérer un ticket Agile", [{ label: "Clé du ticket", placeholder: "EQP-4", max: 30 }], "Insérer");
      const key = vals ? vals[0].trim().toUpperCase() : "";
      if (!key) return;
      try {
        const t = await api.get("/api/dynamite/ticket/" + encodeURIComponent(key));
        insertLine(area, "[[" + t.key + "]]");
      } catch (err) {
        toast(err.status === 404 ? key + " introuvable ou non accessible. Vérifiez la clé dans Agile → Tickets."
          : err.message, "error");
      }
    }
    const toolbar = el("div", { class: "dy-toolbar", role: "toolbar", "aria-label": "Mise en forme (source)" },
      btn("H1", "Titre", () => insertLine(area, "# Titre")),
      btn("H2", "Sous-titre", () => insertLine(area, "## Sous-titre")),
      btn("H3", "Titre niveau 3", () => insertLine(area, "### Titre")),
      el("span", { class: "dy-tool-sep" }),
      btn("G", "Gras (Ctrl+B)", () => wrap(area, "**", "**", "gras")),
      btn("I", "Italique (Ctrl+I)", () => wrap(area, "*", "*", "italique")),
      btn("S", "Souligné (Ctrl+U)", () => wrap(area, "__", "__", "souligné")),
      btn("B̶", "Barré", () => wrap(area, "~~", "~~", "barré")),
      btn("</>", "Code en ligne", () => wrap(area, "`", "`", "code")),
      btn("🔗", "Lien (Ctrl+K)", () => wrap(area, "[", "](https://)", "texte du lien")),
      el("span", { class: "dy-tool-sep" }),
      btn("• Liste", "Liste à puces", () => insertLine(area, "- élément\n- élément")),
      btn("1. Liste", "Liste numérotée", () => insertLine(area, "1. élément\n2. élément")),
      btn("⊞", "Tableau", () => insertLine(area, "| Colonne 1 | Colonne 2 |\n| --- | --- |\n| | |")),
      btn("{ }", "Bloc de code", () => insertLine(area, "```\ncode\n```")),
      btn("―", "Séparateur", () => insertLine(area, "---")),
      panelSelect,
      btn("🎫 Ticket", "Insérer un bloc Ticket Agile", insertTicket),
      btn("🖼 Image", "Insérer une image (ou collez-la avec Ctrl+V)", pickImage));
    const help = el("details", { class: "dy-help" }, el("summary", null, "Aide-mémoire de la syntaxe"),
      DA.table(["Écrire", "Pour"], HELP.map(([a, b]) => el("tr", null, el("td", null, el("code", null, a)), el("td", null, b)))));
    const element = el("div", null, toolbar, help,
      el("div", { class: "dy-split" },
        el("div", { class: "dy-split-pane" }, el("div", { class: "dy-pane-label" }, "Source"), area),
        el("div", { class: "dy-split-pane" }, el("div", { class: "dy-pane-label" }, "Aperçu"), preview)));
    return { element, refresh };
  }

  const MODE_KEY = "dynamite.editorMode";
  function preferredMode() { try { return localStorage.getItem(MODE_KEY) === "source" ? "source" : "visual"; } catch (e) { return "visual"; } }
  function rememberMode(mode) { try { localStorage.setItem(MODE_KEY, mode); } catch (e) { /* private window */ } }

  async function openEditor(page, ctx, existing) {
    const url = "/api/dynamite/p/" + ctx.pid + "/pages";
    let lockTimer = null;
    if (existing) {
      try {
        await api.post(url + "/" + existing.id + "/lock");
        lockTimer = setInterval(() => api.post(url + "/" + existing.id + "/lock").catch(() => {}), 10 * 60 * 1000);
      } catch (err) {
        toast(err.message, "error");
        location.replace("#/dynamite/" + ctx.key + "/page/" + existing.id);  // the editor leaves no history entry
        return;
      }
    }
    const key = "page:" + ctx.key + ":" + (existing ? existing.id : "new");
    const kept = DA.unsaved.held(key);  // what this page held before it was drawn again
    let visual = null, open = true, saving = false;
    const relock = () => { error.textContent = ""; if (existing) api.post(url + "/" + existing.id + "/lock").catch((err) => toast(err.message, "error")); };
    const stopLock = () => {
      if (!open) return;
      open = false;
      window.removeEventListener("da:signed-in", relock);
      window.removeEventListener("hashchange", leave);
      if (lockTimer) clearInterval(lockTimer);
      if (existing) api.del(url + "/" + existing.id + "/lock").catch(() => {});
      if (visual) visual.destroy();
    };
    const leave = (ev) => { if (ev.oldURL) stopLock(); };  // without an address left behind, the same page is drawn again

    const title = el("input", { type: "text", class: "dy-title-input", maxlength: 200,
      placeholder: "Titre de la page", value: kept ? kept.title : existing ? existing.title : "" });
    const area = el("textarea", { class: "dy-source", spellcheck: "true", "aria-label": "Contenu de la page (source)" });
    const note = el("input", { type: "text", maxlength: 200, placeholder: "Note de version (optionnel)", class: "dy-note-input", value: kept ? kept.note : "" });
    const error = el("p", { class: "form-error", role: "alert" });
    const uploadStatus = el("span", { class: "dy-upload-status", role: "status" });
    let mode = kept ? kept.mode : preferredMode();

    const insertImage = (id, alt) => (mode === "visual" ? visual.insertImage(id, alt)
      : insertLine(area, "![" + alt + "](image:" + id + ")"));
    const uploadFiles = imageUploader(ctx, uploadStatus, insertImage);
    const picker = el("input", { type: "file", accept: IMAGE_TYPES.join(","), multiple: true, hidden: true,
      onchange: () => { uploadFiles(Array.from(picker.files)); picker.value = ""; } });
    const pickImage = () => picker.click();

    const initial = kept ? kept.doc : existing ? existing.body : { type: "doc", content: [] };
    /* what « Source » shows, and the page it comes from: left untouched, the text is that page, to the last detail */
    let shown = { doc: initial, text: serialize(initial) };
    area.value = kept && mode === "source" ? kept.text : shown.text;
    const sourceDoc = () => (area.value === shown.text ? shown.doc : parse(area.value));
    const source = sourcePane(ctx, area, save, uploadFiles, pickImage);
    function aiImport() {
      DY.openAiImport({ ctx, pageTitle: title.value.trim(), onInsert: (doc, how) => {
        if (how.title) title.value = how.title;
        if (mode === "visual") {
          if (how.replace) visual.setDoc(doc, { undo: true }); else visual.insertDoc(doc);
        } else {
          if (how.replace) area.value = serialize(doc); else insertLine(area, serialize(doc));
          source.refresh();
        }
      } });
    }
    visual = DY.visualEditor({ ctx, onSave: save, uploadFiles, pickImage, aiImport });
    visual.setDoc(initial);
    const visualBox = el("div", { class: "dy-visual-mode" }, visual.toolbar, visual.element);

    const currentDoc = () => (mode === "visual" ? visual.getDoc() : sourceDoc());
    const sourceNote = el("div", { class: "dy-source-note", role: "status", hidden: true });
    function warnSource() {
      const lost = mode === "source" ? DY.sourceLoses(shown.doc) : null;
      clear(sourceNote);
      sourceNote.hidden = lost === null;
      if (lost === null) return;
      sourceNote.append(el("p", null, el("strong", null, "Le mode Source ne sait pas écrire ce passage tel quel :")), el("blockquote", null, lost),
        el("p", null, "Si vous modifiez la page ici, sa mise en forme changera. Correctif : restez en mode Visuel pour cette page."),
        el("button", { type: "button", class: "btn btn-small", onclick: () => switchMode("visual") }, "Revenir au mode Visuel"));
    }
    const modeBtn = (value, label) => el("button", { type: "button", class: "dy-mode-btn", "data-mode": value,
      onclick: () => switchMode(value) }, label);
    const modes = el("div", { class: "dy-modes", role: "group", "aria-label": "Mode d'édition" },
      modeBtn("visual", "Visuel"), modeBtn("source", "Source"));
    function showMode() {
      visualBox.hidden = mode !== "visual";
      source.element.hidden = mode !== "source";
      modes.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === mode)));
    }
    function switchMode(next) {
      if (next === mode) return;
      const changed = dirty();
      if (next === "source") {
        const doc = visual.getDoc();
        shown = { doc, text: serialize(doc) };
        area.value = shown.text;
        source.refresh();
      } else if (area.value !== shown.text) visual.setDoc(sourceDoc(), { undo: true });
      mode = next;
      rememberMode(mode);
      showMode();
      warnSource();
      if (!changed) start = state();
      if (mode === "visual") visual.focus(); else area.focus();
    }

    /* what the editor holds, to know whether something would be lost */
    let start = "";
    const state = () => JSON.stringify([title.value, note.value, mode === "visual" ? visual.getDoc() : area.value]);
    const dirty = () => open && state() !== start;
    const says = () => [title.value.trim(), DY.pageWords(currentDoc())].filter(Boolean).join(" — ");

    async function save() {
      if (saving) return;  // Ctrl+S twice is one page, not two
      saving = true;
      error.textContent = "";
      const body = currentDoc();
      try {
        if (existing) {
          await api.put(url + "/" + existing.id, { title: title.value, body, note: note.value,
            base_version: kept ? kept.version : existing.version });
          DA.unsaved.forget(page);
          stopLock();
          toast("Page enregistrée (version " + (existing.version + 1) + ").", "success");
          location.replace("#/dynamite/" + ctx.key + "/page/" + existing.id);  // the editor leaves no history entry
        } else {
          const created = await api.post(url, { title: title.value, body, parent_id: ctx.parentId || null });
          DA.unsaved.forget(page);
          stopLock();
          toast("Page créée.", "success");
          location.replace("#/dynamite/" + ctx.key + "/page/" + created.id);
        }
      } catch (err) { error.textContent = err.message; saving = false; }
    }

    page.append(
      el("div", { class: "dy-edit-head" }, title,
        el("div", { class: "dy-edit-actions" },
          el("button", { type: "button", class: "btn dy-ai-btn", title: "Coller la réponse d'un agent IA : texte, "
            + "tableaux, liens, images", onclick: aiImport }, "✨ Importer d'une IA"), modes, note,
          el("button", { type: "button", class: "btn", onclick: () => {
            if (!DA.unsaved.ask(page)) return;
            stopLock();
            location.replace(existing ? "#/dynamite/" + ctx.key + "/page/" + existing.id : "#/dynamite/" + ctx.key);
          } }, "Annuler"),
          el("button", { type: "button", class: "btn btn-primary", onclick: save }, "Enregistrer (Ctrl+S)"))),
      error, picker, uploadStatus, sourceNote, visualBox, source.element);
    showMode();
    source.refresh();
    warnSource();
    start = kept ? "" : state();
    DA.unsaved.hold(key, page, { dirty, says, whole: true,
      get: () => ({ title: title.value, note: note.value, mode, doc: currentDoc(), text: area.value, version: existing ? (kept || existing).version : 0 }) });
    if (!existing) title.focus(); else if (mode === "visual") visual.focus(); else area.focus();
    window.addEventListener("hashchange", leave);
    window.addEventListener("da:signed-in", relock);
  }

  Object.assign(DY, { openEditor });
})();
