/* Dynamite | Framework - shared helpers: API client, DOM builder, dialogs.
   Every element is built with textContent, never innerHTML, so user data
   can never be interpreted as HTML (protection against script injection). */
(function () {
  "use strict";

  const state = { csrf: null, pending: 0, last: null };

  class ApiError extends Error {
    constructor(status, message) {
      super(message);
      this.status = status;
    }
  }

  /* The answer does not come from the platform: no network, a machine that stopped (a codespace goes to sleep), or a relay in
     between whose own sign-in expired. Opening the address in another tab tells which one, and what is typed here stays. */
  function unreachable(status) {
    return new ApiError(status || 0, "Serveur injoignable" + (status ? " (" + status + ")" : "") + ". Correctif : ouvrez cette adresse dans un "
      + "autre onglet ; si elle ne répond pas, vérifiez le VPN ou rallumez la machine. Puis recommencez ici.");
  }

  /* Something else answered in its place: the platform sends no page here, and always says why it refuses. */
  function check(response, message) {
    if (/text\/html/.test(response.headers.get("Content-Type") || "")) throw unreachable(response.ok ? 0 : response.status);
    if (!response.ok && !message) throw unreachable(response.status);
  }

  /* A double click sends once: the same write again, while the one before has not answered, is that one. « Monter » pressed twice is two
     moves ({direction}); and a value put back (A, B, then A) is sent, since B left in between. */
  function request(method, url, body, file) {
    if (method === "GET" || file || (body && body.direction)) return send(method, url, body, file);
    const key = [method, url, JSON.stringify(body)].join(" ");
    if (state.last && state.last.key === key) return state.last.answer;
    const mine = state.last = { key, answer: send(method, url, body) }, over = () => { if (state.last === mine) state.last = null; };
    mine.answer.then(over, over);
    return mine.answer;
  }

  async function send(method, url, body, file) {
    state.pending += 1;
    const told = method !== "GET" && DA.unsaved ? DA.unsaved.sending(body) : null;  // 0.7.4: what is typed on the page and leaves with this write
    try {
      const data = await ask(method, url, body, file);
      if (told) told(true);
      return data;
    } catch (err) {
      if (told) told(false);
      throw err;
    } finally { state.pending -= 1; }
  }

  async function ask(method, url, body, file) {
    const options = { method, headers: {}, credentials: "same-origin" };
    if (file) {  // raw file upload (core lot v0.4): bytes as the body, name in a header
      options.headers["Content-Type"] = file.type || "application/octet-stream";
      options.headers["X-File-Name"] = encodeURIComponent(file.name || "");
      options.body = file;
    } else if (body !== undefined) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
    if (method !== "GET" && state.csrf) options.headers["X-CSRF-Token"] = state.csrf;
    if (DA.needsInitials && DA.needsInitials(method, url)) {  // D-B-058: no write without the 3-letter key
      if (DA.onInitialsMissing) DA.onInitialsMissing();
      throw new ApiError(428, "Initiales requises : définissez vos 3 lettres dans les Paramètres, puis refaites l'action.");
    }

    let response;
    try {
      response = await fetch(url, options);
    } catch (err) {
      throw unreachable();
    }
    if (DA.sawVersion) DA.sawVersion(response.headers.get("X-Dynamite-Version"));
    const text = await response.text();
    let data = null;
    if (text) {
      try { data = JSON.parse(text); } catch (err) { data = null; }
    }
    const message = data && data.error;
    check(response, message);
    if (!response.ok) {
      if (response.status === 401 && url !== "/api/login" && typeof DA.onUnauthorized === "function") {
        DA.onUnauthorized();
      }
      if (response.status === 428 && DA.onInitialsMissing) {
        DA.onInitialsMissing();
        throw new ApiError(428, "Initiales requises : définissez vos 3 lettres dans les Paramètres, puis refaites l'action.");
      }
      throw new ApiError(response.status, message);
    }
    /* D-A-046: who received the @mention, who did not and why -- for every page, comment and Q&A at once */
    if (data && data.mentions_notice && DA.toast) {
      DA.toast(data.mentions_notice, /Non notifié/.test(data.mentions_notice) ? "error" : "success");
      if (DA.refreshMentions) DA.refreshMentions();
    }
    return data;
  }

  /* 0.60.62 (D-O-071): POST a JSON body and save the file the server sends back (exports built from browser data). */
  async function download(url, body) {
    const headers = { "Content-Type": "application/json" };
    if (state.csrf) headers["X-CSRF-Token"] = state.csrf;
    let response;
    try {
      response = await fetch(url, { method: "POST", credentials: "same-origin", headers, body: JSON.stringify(body || {}) });
    } catch (err) {
      throw unreachable();
    }
    let message = "";
    if (!response.ok) { try { message = (await response.json()).error; } catch (err) { /* not JSON */ } }
    check(response, message);
    if (!response.ok) throw new ApiError(response.status, message);
    const disposition = response.headers.get("Content-Disposition") || "";
    const match = /filename="([^"]+)"/.exec(disposition);
    const blob = await response.blob();
    const link = URL.createObjectURL(blob);
    const a = el("a", { href: link, download: match ? match[1] : "export" });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(link), 30000);
  }

  /* el("button", {class: "btn", onclick: fn}, "Label", childNode, ...) */
  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [name, value] of Object.entries(attrs)) {
        if (value === null || value === undefined || value === false) continue;
        if (name === "class") node.className = value;
        else if (name.startsWith("on") && typeof value === "function") node.addEventListener(name.slice(2), value);
        else if (value === true) node.setAttribute(name, "");
        else node.setAttribute(name, String(value));
      }
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : String(child));
    }
    return node;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function field(label, input, hint) {
    return el("label", { class: "field" },
      el("span", { class: "field-label" }, label),
      input,
      hint ? el("span", { class: "field-hint" }, hint) : null);
  }

  const ROLE_LABELS = { admin: "Admin", manager: "Admin du Space", editor: "Éditeur", reader: "Lecteur" };

  function badge(text, kind) {
    return el("span", { class: "badge badge-" + (kind || "neutral") }, text);
  }

  function roleBadge(role) {
    return badge(ROLE_LABELS[role] || role, role);
  }

  function table(headers, rows) {
    const body = rows.length
      ? rows
      : [el("tr", null, el("td", { colspan: headers.length, class: "muted" }, "Aucune donnée."))];
    return el("div", { class: "table-wrap" },
      el("table", { class: "data" },
        el("thead", null, el("tr", null, headers.map((h) => el("th", null, h)))),
        el("tbody", null, body)));
  }

  function toast(message, kind) {
    let box = document.getElementById("toasts");
    if (!box) {
      box = el("div", { id: "toasts", class: "toasts", "aria-live": "polite" });
      document.body.append(box);
    }
    const item = el("div", { class: "toast toast-" + (kind || "info") }, message);
    box.append(item);
    setTimeout(() => item.remove(), Math.max(4500, item.textContent.length * 65));  // the time to read it: 15 characters a second
  }

  /* Opens a dialog and returns a function that closes it. 0.7.4: ×, Escape and a click beside it ask first when something is typed in it */
  function modal(title, content) {
    const previous = document.activeElement;
    const closeButton = el("button", { class: "icon-btn", type: "button", "aria-label": "Fermer", onclick: leave }, "×");
    const dialog = el("div", { class: "modal", role: "dialog", "aria-modal": "true", "aria-label": title },
      el("div", { class: "modal-head" }, el("h2", null, title), closeButton),
      el("div", { class: "modal-body" }, content));
    const backdrop = el("div", { class: "modal-backdrop" }, dialog);
    backdrop.addEventListener("mousedown", (ev) => { if (ev.target === backdrop) leave(); });

    function onKey(ev) { if (ev.key === "Escape" && backdrop === [...document.querySelectorAll(".modal-backdrop")].pop()) leave(); }
    function leave() { if (!DA.unsaved || DA.unsaved.ask(dialog)) close(); }
    function close() {
      document.removeEventListener("keydown", onKey);
      backdrop.remove();
      if (previous && typeof previous.focus === "function") previous.focus();
    }

    document.addEventListener("keydown", onKey);
    document.body.append(backdrop);
    const first = dialog.querySelector(".modal-body input, .modal-body select, .modal-body textarea, .modal-body button");
    (first || closeButton).focus();
    return close;
  }

  function formatDate(iso) {
    if (!iso) return "";
    const date = new Date(iso);
    if (isNaN(date.getTime())) return iso;
    const loc = DA.lang && DA.lang() === "en" ? "en-CA" : "fr-CA";  // 0.60.145: « 2026-12-12 21 h 37 » / « 2026-12-12, 21:37 »
    return date.toLocaleString(loc, { dateStyle: "short", timeStyle: "short", hourCycle: "h23" });
  }

  /* aaaa-mm-jj of the day the person is living: toISOString gives the day in Greenwich, already tomorrow in the evening in Canada */
  function localDay(date) {
    const d = date || new Date(), two = (n) => String(n).padStart(2, "0");
    return String(d.getFullYear()).padStart(4, "0") + "-" + two(d.getMonth() + 1) + "-" + two(d.getDate());
  }

  function initials(name) {
    return (name || "?").split(/[\s.\-_]+/).filter(Boolean).slice(0, 2)
      .map((part) => part[0].toUpperCase()).join("");
  }

  /* ---------- Module screens (core v0.2) ----------
     Each module script calls DA.registerModule(key, render). render(main,
     parts) receives the empty <main> of the shell and the URL hash parts
     after the module key (#/agile/EQP/board -> ["EQP", "board"]). */
  const views = {};
  const loadedAssets = new Map();  // url -> its load: a second caller waits for the same one, even while it is still loading

  function registerModule(key, render) { views[key] = render; }

  function loadAsset(url, isStyle) {
    if (loadedAssets.has(url)) return loadedAssets.get(url);
    const job = new Promise((resolve) => {
      const node = isStyle
        ? el("link", { rel: "stylesheet", href: url })
        : el("script", { src: url });
      if (!isStyle) node.async = false;  // keep declaration order
      node.addEventListener("load", resolve);
      node.addEventListener("error", () => { console.error("Asset not loaded: " + url); resolve(); });
      document.head.append(node);
    });
    loadedAssets.set(url, job);
    return job;
  }

  /* 0.60.100 (D-O-107): the scripts of the module being opened and of the ones it requires (theirs first), no longer
     the ~110 files of every module at once; the styles of every module (small, and shared by the left panels). Each
     file is asked for at its versioned address (url?v=token), which the browser keeps until the file changes. */
  const pinned = (m, url) => (m.v && m.v[url] ? url + "?v=" + m.v[url] : url);

  function withRequired(modules, key) {
    const byKey = new Map(modules.filter((m) => m.available).map((m) => [m.key, m]));
    const out = [];
    (function add(k) {
      const m = byKey.get(k);
      if (!m || out.includes(m)) return;
      (m.requires || []).forEach(add);
      out.push(m);
    })(key);
    return out;
  }

  function loadModuleAssets(modules, key) {
    const all = (modules || []).filter((m) => m.available);
    const wanted = key === undefined ? all.flatMap((m) => withRequired(all, m.key)) : withRequired(all, key);
    const jobs = [];
    for (const m of all) (m.styles || []).forEach((url) => jobs.push(loadAsset(pinned(m, url), true)));
    for (const m of new Set(wanted)) (m.scripts || []).forEach((url) => jobs.push(loadAsset(pinned(m, url), false)));
    return Promise.all(jobs);
  }

  /* the other modules, once the page has been drawn and the browser is idle: the next tab opens at once */
  let prefetching = false;
  function prefetchModuleAssets(modules) {
    if (prefetching) return;
    prefetching = true;
    const run = () => loadModuleAssets(modules);
    if (window.requestIdleCallback) requestIdleCallback(run, { timeout: 3000 }); else setTimeout(run, 1200);
  }

  /* The word an address shows for a module, when it is not its key (0.5.0, D-F-034): Forge keeps the key « headframe » of its files and
     routes. An address written before (#/headframe/…) opens the same page: the router (app.js) shows it the new way (movedAddress).
     Same table on the server: core/address.py. */
  const ADDRESS = { __proto__: null, headframe: "forge" };
  const addressOf = (key) => ADDRESS[key] || key;
  const keyOf = (word) => Object.keys(ADDRESS).find((key) => ADDRESS[key] === word) || word;
  function movedAddress(hash) {
    const [, word, rest] = /^#\/?([^/?]*)(.*)$/.exec(hash || "") || [];
    return word && ADDRESS[word] ? "#/" + ADDRESS[word] + rest : "";
  }

  /* CON-1: what a person changed in a form, and what those fields held when it was opened (« was »). The server refuses the change (409)
     when a colleague changed the same field since, and a field nobody touched is not sent: nobody's work is erased without a word.
       const changed = DA.edits(() => ({ title: title.value, note: note.value }), item);   // once the form is filled
       const body = changed();                                                            // null: nothing changed
     item: the record as the server gave it. together: fields that only make sense as a group, sent whole when one changes. */
  function edits(read, item, together) {
    const first = read();
    const known = (key) => (item && key in item ? item[key] : first[key]);
    return function () {
      const now = read();
      const keys = new Set(Object.keys(now).filter((key) => JSON.stringify(now[key]) !== JSON.stringify(first[key])));
      if (!keys.size) return null;
      const was = {};
      keys.forEach((key) => { was[key] = known(key) === undefined ? null : known(key); });
      (together || []).forEach((group) => { if (group.some((key) => keys.has(key))) group.forEach((key) => { if (key in now) keys.add(key); }); });
      const body = { was };
      keys.forEach((key) => { body[key] = now[key]; });
      return body;
    };
  }

  window.DA = {
    api: {
      get: (url) => request("GET", url),
      post: (url, body) => request("POST", url, body || {}),
      put: (url, body) => request("PUT", url, body || {}),
      patch: (url, body) => request("PATCH", url, body || {}),
      del: (url) => request("DELETE", url),
      upload: (url, file) => request("POST", url, undefined, file),
      download,
      pending: () => state.pending,
    },
    setCsrf(token) { state.csrf = token; },
    onUnauthorized: null,
    ApiError, unreachable, el, clear, field, badge, roleBadge, table, toast, modal, formatDate, localDay, initials,
    registerModule, loadModuleAssets, prefetchModuleAssets, views, edits, addressOf, keyOf, movedAddress,
  };
})();
