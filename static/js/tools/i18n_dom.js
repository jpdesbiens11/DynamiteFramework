/* FR | EN everywhere (0.60.66, D-O-073): the display dictionary. The frame of the tool is translated with DA.t()
   keys (i18n.js); the screens of the modules are written in French, so in English this file translates on screen the
   French labels it knows -- text nodes and the placeholder / title / aria-label / alt / data-tip attributes -- from the
   dictionary static/i18n/en_*.json (checked by tools/i18n_missing.py against the strings of static/js). Loaded only when the
   language is English; nothing changes for a French interface. Back to French: every node translated is restored.
   Never touched: what people type or wrote (inputs, textarea, contenteditable, code, the wiki page body), and anything
   inside [data-no-i18n]. A label not in the dictionary stays in French until the dictionary learns it. */
(function () {
  "use strict";
  const FILES = 8;  // en_1 to en_6: the kernel; en_7: Dynamite Framework's own screens; en_8: the messages of the server
  const ATTRS = ["placeholder", "title", "aria-label", "alt", "data-tip"];
  /* 0.60.67: the content shown in reading (wiki pages, tickets, processes…) is translated too when the dictionary knows it
     exactly; what is being edited (contenteditable) never is. */
  const SKIP = "script, style, textarea, code, pre, input, select option[data-raw], [contenteditable], [data-no-i18n]";
  const SKIP_ATTR = "[contenteditable], [data-no-i18n]";  // a field's placeholder is a label
  const guest = () => !!(DA.session && DA.session.user && DA.session.user.is_guest);
  const norm = (s) => s.replace(/\s+/g, " ").trim();
  let dict = null, heads = [], phrases = null, loading = null, observer = null, on = false;
  const done = new Map();  // text node -> [French original, English shown]
  const doneAttr = [];     // [element, attribute, French original]
  const french = new WeakMap();  // 0.7.4: element -> { attribute: French original }, for a script that finds a field by its label

  function load() {
    if (dict) return Promise.resolve(dict);
    if (!loading) {
      const parts = [];
      const get = (name) => fetch("/i18n/" + name, { credentials: "same-origin" }).then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
      for (let n = 1; n <= FILES; n += 1) parts.push(get("en_" + n + ".json"));
      /* 0.60.108 (D-O-120): the English of the content of the Spaces this person opens, kept in the database (never in a file) */
      parts.push(fetch("/api/i18n/spaces", { credentials: "same-origin" }).then((r) => (r.ok ? r.json() : {})).then((d) => d.pairs || {})
        .catch(() => ({})));
      loading = Promise.all(parts).then((list) => {
        dict = new Map();
        list.forEach((part) => Object.keys(part).forEach((fr) => { if (part[fr] && norm(fr)) dict.set(norm(fr), part[fr]); }));
        /* a label followed by a value in the same text node (« Semaine du 2 novembre ») is matched by its head */
        heads = Array.from(dict.keys()).filter((k) => k.length >= 4 && /[:—·]$|\s(du|de|des|le|la|les|au|à|pour|par|sur)$/i.test(k))
          .sort((a, b) => b.length - a.length);
        phrases = phraseBook(dict);
        return dict;
      });
    }
    return loading;
  }

  /* « Ajouter une ligne sous la ligne 13 »: a template of the dictionary with # for each number; 0.60.145 (D-O-158): a list
     of numbers (« Ligne(s) 1, 8, 14 : … ») may also stand for one # */
  const NUM = /\d+(?:[.,]\d+)?/g, LIST = /\d+(?:[.,]\d+)?(?:, \d+(?:[.,]\d+)?)+/g, SPACE = /\b[A-Z][A-Z0-9]{1,9}\b/;
  function template(key) {
    const space = key.match(SPACE), named = space && dict.get(key.replace(SPACE, "@"));  // 0.2.0: « Faire de DEMO mon Space par défaut », @ is its key
    if (named) return norm(named).replace("@", space[0]);
    if (!/\d/.test(key)) return null;
    for (const many of [NUM, LIST]) {
      const nums = key.match(many === NUM ? NUM : new RegExp(LIST.source + "|" + NUM.source, "g"));
      const tpl = dict.get(many === NUM ? key.replace(NUM, "#") : key.replace(new RegExp(LIST.source + "|" + NUM.source, "g"), "#"));
      if (tpl && tpl.includes("#")) { let i = 0; return norm(tpl).replace(/#/g, () => nums[i++] || "#"); }
    }
    return null;
  }

  /* 0.7.6: a message that names values, « {1} « {2} » : un nombre est attendu. »: {n} stands for any text. A value between « » is
     what somebody typed and stays as it is; outside, it may be the label of a field, which has its own English. */
  const SLOT = /\{(\d)\}/g;
  function phraseBook(words) {
    const book = new Map();  // by last character: a screen is full of texts that are no message
    words.forEach((english, french) => {
      const literal = french.split(/\{\d\}/);
      if (literal.length < 2 || literal.join("").trim().length < 8) return;
      const order = Array.from(french.matchAll(SLOT), (m) => m[1]);
      const quoted = order.filter((n, i) => /«\s*$/.test(literal[i]));
      const end = literal[literal.length - 1].slice(-1);
      if (!book.has(end)) book.set(end, []);
      book.get(end).push({ size: literal.join("").length, longest: literal.slice().sort((a, b) => b.length - a.length)[0], order, quoted,
        english: norm(english), shape: new RegExp("^" + literal.map((s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("([^]*?)") + "$") });
    });
    book.forEach((list) => list.sort((a, b) => b.size - a.size));  // the most precise first
    return book;
  }
  function phrase(key) {
    for (const end of [key.slice(-1), ""]) {
      for (const p of (phrases && phrases.get(end)) || []) {
        const m = key.includes(p.longest) && key.match(p.shape);
        if (!m) continue;
        const value = {};
        const said = (v) => norm(known(v) || phrase(norm(v)) || v);  // a value may itself be a list of messages
        p.order.forEach((n, i) => { value[n] = p.quoted.includes(n) ? m[i + 1] : m[i + 1].split(" | ").map(said).join(" | "); });
        return p.english.replace(SLOT, (slot, n) => (n in value ? value[n] : slot));
      }
    }
    return null;
  }

  const known = (s) => dict.get(norm(s)) || template(norm(s));  // 0.2.0: « 5 avant, 2 après »

  /* « F10 Mesurer les distances », « 🧪 TST-FUN-07 · Contournement… », « DEMO · la démo… », « → CB-4.4 … », « R-1, R-2 : … »,
     0.6.0: « F2, F31 : … »: a code, then a known text */
  const CODED = /^((?:[^\sA-Za-zÀ-ÿ0-9]+\s+)?(?:[A-Z]{1,5}-?\d+,\s+)*\S*?(?:[A-Z]{1,5}-?\d+(?:\.\d+)?[A-Z]?|DEMO)…?(?:\s*[·:—-])?\s+)(.+)$/;
  function coded(key) {
    const m = key.match(CODED), said = m && known(m[2]);
    return said ? m[1] + norm(said) : null;
  }
  /* a known beginning, then a value: « Semaine du 2 novembre », « Comparez les options de O-7 ». 0.2.1: « Répondre à une demande de
     soutien » goes on with a sentence: somebody wrote it, and it stays whole */
  const SENTENCE = /^\s(?:(?:une?|les?|la|des?|du|ce|cette|ces|son|sa|ses|leurs?|chaque|tous|toute?s?|plusieurs)\s|[ld]['’])/i;
  function headed(key) {
    const head = heads.find((h) => key.startsWith(h + " ") || (key.startsWith(h) && key.length > h.length && /\s/.test(key[h.length])));
    const value = head ? key.slice(head.length) : "";
    return head && (/[:—·]$/.test(head) || !SENTENCE.test(value)) ? norm(dict.get(head)) + value : null;
  }

  function translate(text) {
    const key = norm(text);
    if (!key || !/[A-Za-zÀ-ÿ]/.test(key)) return null;
    const lead = text.match(/^\s*/)[0], trail = text.match(/\s*$/)[0];
    const hit = dict.get(key);
    if (hit) return lead + norm(hit) + trail;
    const said = phrase(key);
    if (said) return lead + said + trail;
    /* « ▤ Tous les Spaces », « Exporter ▾ », « ⇩ Exporter… »: a symbol before, an ellipsis or arrow after */
    const parts = key.match(/^([^A-Za-zÀ-ÿ0-9«“]*)(.+?)(\s*[▾›»:…]*)$/);
    if (parts && (parts[1] || parts[3])) {
      const core = dict.get(norm(parts[2])) || dict.get(norm(parts[2] + parts[3])) || phrase(norm(parts[2] + parts[3]));
      if (core) return lead + parts[1] + norm(core) + (dict.get(norm(parts[2])) ? parts[3] : "") + trail;
    }
    const filled = template(key);
    if (filled) return lead + filled + trail;
    const code = coded(key);
    if (code) return lead + code + trail;
    const many = key.match(/^((?:[A-Z]{1,5}-?\d+,\s+)*[A-Z]{1,5}-?\d+) et (\d+) autres : (.+)$/);  // 0.2.0: « E-1, E-2 et 3 autres : … »
    if (many && dict.get(norm(many[3]))) return lead + many[1] + " and " + many[2] + " more: " + norm(dict.get(norm(many[3]))) + trail;
    if (/ [·—] /.test(key)) {
      let any = false;
      const joined = key.split(/( [·—] )/).map((piece) => {
        const said = known(piece) || coded(piece) || headed(piece);  // 0.60.145: « Pièces × fonctions · 23 pièces »; 0.2.0: « ME-1 : prouvé »
        if (said) any = true;
        return said ? norm(said) : piece;
      }).join("");
      if (any) return lead + joined + trail;
    }
    const begun = headed(key);
    if (begun) return lead + begun + trail;
    return null;
  }

  function skipped(node) {
    const host = node.nodeType === 1 ? node : node.parentElement;
    return !host || !!host.closest(SKIP);
  }

  function textNode(node) {
    if (done.has(node) || skipped(node)) return;
    const english = translate(node.nodeValue);
    if (english !== null && english !== node.nodeValue) { done.set(node, [node.nodeValue, english]); node.nodeValue = english; }
  }

  function element(node) {
    if (node.closest(SKIP_ATTR)) return;
    /* a guest only reads: the demo's fields show their English text too (nothing he sees can be saved) */
    if ((node.tagName === "INPUT" && /^(text|search|)$/.test(node.type || "")) || node.tagName === "TEXTAREA") {
      if (guest() && node.value && !node.hasAttribute("data-i18n-value")) {
        const english = translate(node.value);
        if (english !== null && english !== node.value) {
          doneAttr.push([node, "value", node.value]);
          node.setAttribute("data-i18n-value", "");
          node.value = english;
        }
      }
    }
    ATTRS.forEach((name) => {
      const value = node.getAttribute(name);
      if (!value || node.hasAttribute("data-i18n-" + name)) return;
      const english = translate(value);
      if (english === null || english === value) return;
      doneAttr.push([node, name, value]);
      french.set(node, Object.assign(french.get(node) || {}, { [name]: value }));
      node.setAttribute("data-i18n-" + name, "");
      node.setAttribute(name, english);
    });
  }

  function walk(root) {
    if (!root) return;
    if (root.nodeType === 3) { textNode(root); return; }
    if (root.nodeType !== 1) return;
    element(root);
    const it = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = it.nextNode(); n; n = it.nextNode()) { if (n.nodeType === 3) textNode(n); else element(n); }
  }

  function start() {
    walk(document.body);
    if (observer) return;
    observer = new MutationObserver((records) => {
      if (!on) return;
      records.forEach((r) => {
        if (r.type === "characterData") {
          const seen = done.get(r.target);
          if (seen && seen[1] === r.target.nodeValue) return;  // our own change
          done.delete(r.target); textNode(r.target);
        }
        else r.addedNodes.forEach(walk);
      });
    });
    observer.observe(document.body, { childList: true, subtree: true, characterData: true });
  }

  function stop() {
    if (observer) { observer.disconnect(); observer = null; }
    done.forEach(([fr, en], node) => { if (node.nodeValue === en) node.nodeValue = fr; });
    done.clear();
    doneAttr.splice(0).forEach(([node, name, fr]) => {
      if (name === "value") node.value = fr; else node.setAttribute(name, fr);
      node.removeAttribute("data-i18n-" + name);
    });
  }

  /** Called by DA.setLanguage (i18n.js) every time the language is applied. */
  DA.domLanguage = function (lang) {
    on = lang === "en";
    if (!on) { stop(); return; }
    load().then(() => { if (on && document.body) { start(); ready(); } });
  };
  /** For the maintenance crawl (tools): each visible text node as [French original, what is shown]. */
  DA.i18nScan = function () {
    const out = [];
    const it = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n = it.nextNode(); n; n = it.nextNode()) {
      if (skipped(n) || !n.parentElement.getClientRects().length || !n.nodeValue.trim()) continue;
      out.push([(done.get(n) || [n.nodeValue])[0].trim(), n.nodeValue.trim()]);
    }
    return out;
  };
  /** 0.60.108: a Space's translations changed -- read the dictionary again and translate the screen with it. */
  DA.i18nReload = function () {
    dict = null; loading = null;
    if (!on) return Promise.resolve();
    stop(); on = true;
    return load().then(() => { if (on && document.body) { start(); ready(); } });
  };
  /* 0.60.145 (D-O-158): the English of a package being previewed shows before it is imported (display only, until a reload) */
  DA.i18nAdd = function (pairs) {
    if (!on || !pairs) return;
    const add = () => Object.keys(pairs).forEach((fr) => { if (pairs[fr] && norm(fr)) dict.set(norm(fr), pairs[fr]); });
    if (dict) add(); else load().then(add);  // at once: the observer may already be due for the lines drawn next
  };
  /* 0.7.6: the browser's own questions and messages (confirm, alert, prompt) are no part of the page: translated before they open,
     line by line, then sentence by sentence when the whole line is unknown */
  function spoken(text) {
    if (!dict || !on || typeof text !== "string") return text;
    return translate(text) || text.split("\n").map((line) => translate(line)
      || line.split(/(?<=[.?!]) (?=[A-ZÀ-Ý«])/).map((said) => translate(said) || said).join(" ")).join("\n");
  }
  ["confirm", "alert", "prompt"].forEach((name) => {
    const open = window[name];
    if (open) window[name] = (text, ...rest) => open.call(window, spoken(text), ...rest);
  });
  DA.translateText = (text) => (dict && on ? translate(text) || text : text);  // for a script that builds text itself
  /* 0.60.144 (D-O-157): the French a text node had before this script translated it (the links [[CODE]] rebuild from it) */
  DA.originalText = (node) => { const seen = done.get(node); return seen && seen[1] === node.nodeValue ? seen[0] : node.nodeValue; };
  DA.originalAttr = (node, name) => (node.hasAttribute("data-i18n-" + name) && french.has(node) ? french.get(node)[name] : node.getAttribute(name));
  function ready() { window.dispatchEvent(new CustomEvent("da:i18n-ready")); }
})();
