/* Text being typed is never lost without a word (0.7.4, D-F-055). One mechanism, and every screen inherits it.
   - What is unsaved: a field a person typed in, whose value is neither the one they found nor one the server accepted since. Nothing to
     declare: api.js shows each write to sending(), and a field whose very value was in it counts as saved.
   - A page drawn again (a save elsewhere on it, FR | EN, « Mes éléments »…) gives the text back: renew(root) in place of clear(root), and
     each text returns to its field as soon as it is drawn; the router does it for a redraw of the same address. A field is found again by
     its label, or by data-keep where several look alike, never by guess: text whose field is gone, or whose value a colleague changed
     meanwhile, is shown apart, to copy.
   - Leaving (a link, ←, closing the tab, × or Escape on a dialog) asks first. Search boxes never ask.
   - A part whose text lives in the script (an editor, a list of lines) declares itself: hold(key, node, { dirty, says, get }). says: the
     words the question shows; without them, the fields inside tell. With get, what it returns waits for held(key) in the next drawing
     (whole: it holds the text too); without get, a redraw asks first.
   Diamond stays as it is (D-F-032): nothing here looks at its pages. */
(function () {
  "use strict";
  const { el } = DA;
  const NOT_TEXT = ["checkbox", "radio", "file", "button", "submit", "reset", "image", "hidden", "range", "color"];
  const START = new WeakMap();   // field -> its value when the person reached it, or as the server last accepted it
  const TYPED = new Set();       // the fields a person changed
  const OWED = new WeakSet();    // typed in, and the browser has not said « change » yet: a field saved on leaving it is not saved
  const SENDING = new Map();     // field -> how many writes now on their way carry its value
  const PARTS = new Set();       // hold()
  const WAITING = [];            // text taken from a page, whose field is not drawn yet
  let states = new Map(), redrawing = false, agreed = false, quiet = null, ours = false;

  const isField = (n) => !!n && n.nodeType === 1 && /^(INPUT|TEXTAREA|SELECT)$/.test(n.tagName);
  const isText = (f) => f.tagName === "TEXTAREA" || (f.tagName === "INPUT" && !NOT_TEXT.includes(f.type));
  const valueOf = (f) => (f.type === "checkbox" || f.type === "radio" ? f.checked : f.value);
  const asItIs = () => document.documentElement.getAttribute("data-module") === "diamond";
  const ignored = (f) => f.disabled || f.readOnly || ["search", "password", "file"].includes(f.type) || !!f.closest(".auth-card, [data-unsaved=no]");

  /* ---------- what was typed ---------- */
  function reached(ev) { if (isField(ev.target) && !START.has(ev.target)) START.set(ev.target, valueOf(ev.target)); }
  ["focusin", "pointerdown", "beforeinput"].forEach((name) => document.addEventListener(name, reached, true));
  function typed(ev) {
    const f = ev.target;
    if (ours || !isField(f) || !START.has(f)) return;  // a value the page wrote by itself is not typed text
    if (TYPED.size > 200) TYPED.forEach((x) => { if (!x.isConnected) TYPED.delete(x); });
    TYPED.add(f);
    if (ev.type === "input") OWED.add(f); else OWED.delete(f);
  }
  document.addEventListener("input", typed, true);
  document.addEventListener("change", typed, true);

  function settle(f) { START.set(f, valueOf(f)); TYPED.delete(f); OWED.delete(f); }
  function fields(root) {
    if (!TYPED.size || asItIs()) return [];
    return [...TYPED].filter((f) => f.isConnected && (!root || root.contains(f)) && valueOf(f) !== START.get(f) && !SENDING.has(f) && !ignored(f))
      .sort((a, b) => (a.compareDocumentPosition(b) & 4 ? -1 : 1));
  }
  const parts = (root) => (asItIs() ? [] : [...PARTS].filter((p) => p.node.isConnected && (!root || root.contains(p.node)) && p.dirty()));
  /* text that leaving would lose: a long text, or a line of a form, a dialog, a card. A lone line outside them saves itself when one leaves it */
  const texts = (root) => fields(root).filter((f) => isText(f) && (f.tagName === "TEXTAREA" || f.closest("form, .modal, [data-guard]")));

  /* ---------- what the server took ---------- */
  const plain = (v) => {
    const s = String(v === null || v === undefined ? "" : v).replace(/\r\n/g, "\n").trim(), n = s.replace(/\s/g, "").replace(",", ".");
    return n !== "" && Number.isFinite(Number(n)) ? String(Number(n)) : s;
  };
  function leaves(body, out) {
    if (body && typeof body === "object") Object.keys(body).forEach((k) => { if (k !== "was") leaves(body[k], out); });
    else out.add(plain(body));
    return out;
  }
  const inside = (value, sent) => sent.has(plain(value)) || (typeof value === "string" && value.includes("\n")
    && value.split("\n").map(plain).every((line) => !line || sent.has(line)));

  /* api.js, at each write: returns what to call with its outcome */
  function sending(body) {
    if (!TYPED.size || !body) return null;
    const sent = leaves(body, new Set());
    const mine = [...TYPED].filter((f) => f.isConnected && valueOf(f) !== START.get(f) && inside(valueOf(f), sent)).map((f) => [f, valueOf(f)]);
    if (!mine.length) return null;
    mine.forEach(([f]) => SENDING.set(f, (SENDING.get(f) || 0) + 1));
    return (ok) => mine.forEach(([f, value]) => {
      const left = SENDING.get(f) - 1;
      if (left > 0) SENDING.set(f, left); else SENDING.delete(f);
      if (ok && valueOf(f) === value) settle(f); else if (ok) START.set(f, value);
      else if (!f.isConnected && isText(f) && !ignored(f)) apart({ value });  // refused, and the page has changed since
    });
  }

  /* ---------- parts whose text lives in the script ---------- */
  function hold(key, node, opts) {
    PARTS.forEach((p) => { if (p.key === key || (!p.node.isConnected && p.seen)) PARTS.delete(p); else if (p.node.isConnected) p.seen = true; });
    PARTS.add({ key, node, get: opts.get, whole: !!opts.whole, dirty: () => !!(opts.dirty && opts.dirty()) || fields(node).length > 0,
      says: () => (opts.dirty && opts.dirty() && opts.says ? opts.says() : said(fields(node)[0])) });
  }
  /* what a field says, for the question */
  const said = (f) => (!f ? "" : f.tagName === "SELECT" ? (f.selectedOptions[0] || {}).textContent : isText(f) ? f.value : (f.closest("label") || f).textContent);
  function held(key) { const state = states.get(key); states.delete(key); return state === undefined ? null : state; }

  /* ---------- a page drawn again ---------- */
  function words(node) {  // what the page wrote in French, whatever the language shown
    const it = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
    let out = "";
    for (let n = it.nextNode(); n; n = it.nextNode()) if (!n.parentElement.closest("select, textarea, button, .new-tag")) out += DA.originalText ? DA.originalText(n) : n.nodeValue;
    return out.trim();
  }
  const attr = (f, name) => (DA.originalAttr ? DA.originalAttr(f, name) : f.getAttribute(name)) || "";
  function sign(f) {
    if (f.hasAttribute("data-keep")) return f.getAttribute("data-keep");
    const box = f.closest("[data-keep]"), label = f.closest("label"), title = label && label.querySelector(".field-label");
    return [box ? box.getAttribute("data-keep") : "", f.tagName, f.type,
      attr(f, "aria-label") || (title ? words(title) : label ? words(label) : "") || f.name || attr(f, "placeholder")].join("|");
  }
  const twins = (mark, root) => [...root.querySelectorAll("input, textarea, select")].filter((f) => sign(f) === mark);

  function take(root) {
    parts(root).forEach((p) => { if (p.get) states.set(p.key, p.get()); });
    const covered = [...PARTS].filter((p) => p.whole && p.node.isConnected).map((p) => p.node);
    const list = fields(root), typed = new Set(list), here = document.activeElement;
    // the field one has just reached, still untouched: the first letters must not fall beside it
    if (isField(here) && root.contains(here) && !list.includes(here) && !asItIs()) list.push(here);
    return list.map((f) => {
      const mark = sign(f), same = twins(mark, root), focus = document.activeElement === f;
      return { mark, at: same.indexOf(f), of: same.length, typed: typed.has(f), start: START.get(f), value: valueOf(f), text: isText(f), focus, owed: OWED.has(f),
        from: focus && isText(f) ? caret(f) : null, covered: covered.some((n) => n.contains(f)) };
    });
  }
  function caret(f) { try { return [f.selectionStart, f.selectionEnd]; } catch (err) { return null; } }  // a date or a number has none

  function look(f, item) {
    if (!item.focus || (isField(document.activeElement) && document.activeElement !== f)) return;  // the person has gone elsewhere since
    f.focus({ preventScroll: true });
    if (item.from) try { f.setSelectionRange(item.from[0], item.from[1]); } catch (err) { /* no caret in this kind of field */ }
  }
  function put(f, item) {
    if (!item.typed) { look(f, item); return true; }
    const check = typeof item.value === "boolean", now = valueOf(f);
    if (now !== item.start && now !== item.value) return false;  // changed meanwhile, by a colleague or by the person
    START.set(f, item.start);
    if (check) f.checked = item.value; else f.value = item.value;
    if (valueOf(f) !== item.value) { f.value = now; return false; }  // a choice that no longer exists
    TYPED.add(f);
    ours = true;
    try {
      f.dispatchEvent(new Event("input", { bubbles: true }));  // the page may keep its own copy of the value
      if (!item.text && f.closest("form")) f.dispatchEvent(new Event("change", { bubbles: true }));
    } finally { ours = false; }
    for (let box = f.closest("details"); box; box = box.parentElement.closest("details")) box.open = true;
    look(f, item);
    if (item.owed) {  // written by the script, the value gives no « change » when one leaves the field: a field that saves itself needs it
      OWED.add(f);
      f.addEventListener("blur", () => { if (OWED.has(f) && valueOf(f) !== START.get(f)) f.dispatchEvent(new Event("change", { bubbles: true })); }, { once: true });
    }
    return true;
  }

  const counts = (i) => i.typed && i.text && !i.covered && !!String(i.value).trim();
  const waiting = () => [].concat(...WAITING.map((b) => b.items)).filter(counts);
  function drop() { WAITING.length = 0; place(); }  // text taken from one page never lands in another
  const sight = new MutationObserver(place);
  let clock = null;
  function place() {
    for (const batch of WAITING) {
      batch.items = batch.items.filter((item) => {
        const same = twins(item.mark, document), f = same.length === item.of ? same[item.at] : null;
        return !(f && put(f, item));
      });
    }
    for (let i = WAITING.length - 1; i >= 0; i -= 1) if (!WAITING[i].items.length) WAITING.splice(i, 1);
    if (WAITING.length) return;
    sight.disconnect();
    clearInterval(clock);
    clock = null;
  }
  function give(items) {
    if (!items.length) return;
    WAITING.push({ items, since: Date.now() });
    place();
    if (!WAITING.length || clock) return;
    sight.observe(document.body, { childList: true, subtree: true });
    clock = setInterval(() => {  // the parts of a page that come later: once nothing is on its way any more, what is left has no field
      if (DA.api.pending() || (DA.over && DA.over.on())) { WAITING.forEach((b) => { b.since = Date.now(); }); return; }
      const late = WAITING.filter((b) => Date.now() - b.since > 1500);
      late.forEach((b) => { WAITING.splice(WAITING.indexOf(b), 1); b.items.filter(counts).forEach(apart); });
      place();
    }, 300);
  }

  /* the text whose field is gone: shown, never thrown away */
  function apart(item) {
    const text = el("textarea", { class: "kept-text-area", rows: 4, readonly: true, "aria-label": "Texte gardé" });
    text.value = item.value;
    const card = el("section", { class: "kept-text", role: "status" },
      el("strong", null, "Votre texte est gardé ici"),
      el("p", { class: "muted" }, "La page a changé pendant que vous tapiez, et ce champ n'est plus le même. Copiez le texte, puis collez-le où il faut."),
      text, el("div", { class: "form-actions" },
        el("button", { type: "button", class: "btn btn-small", onclick: () => card.remove() }, "Fermer"),
        el("button", { type: "button", class: "btn btn-primary btn-small", onclick: async () => {
          text.select();
          try { await navigator.clipboard.writeText(text.value); } catch (err) { document.execCommand("copy"); }
          DA.toast("Texte copié.", "success");
        } }, "Copier")));
    document.body.append(card);
  }

  /* removing the field being typed in makes the browser say « blur »: a half-typed value would be saved */
  function silence(root, work) { quiet = root; try { return work(); } finally { quiet = null; } }
  ["blur", "focusout", "change"].forEach((name) => window.addEventListener(name, (ev) => {
    if (quiet && ev.target !== window && quiet.contains(ev.target)) ev.stopImmediatePropagation();
  }, true));

  /* clear(root), for a new drawing of the same page */
  function renew(root) {
    const items = take(root);
    silence(root, () => DA.clear(root));
    give(items);
  }

  /* ---------- leaving ---------- */
  const short = (s) => { const t = String(s).replace(/\s+/g, " ").trim(); return t.length > 90 ? t.slice(0, 90) + "…" : t; };
  function sure(text) {
    const said = (s) => (DA.translateText ? DA.translateText(s) : s);
    return window.confirm(said("Ce texte n'est pas enregistré :") + "\n\n« " + (short(text) || said("(texte effacé)")) + " »\n\n" + said("Partir et le perdre ?"));
  }
  function forget(root) { if (!root) drop(); fields(root).forEach(settle); PARTS.forEach((p) => { if (!root || root.contains(p.node)) PARTS.delete(p); }); }
  /* true: nothing would be lost, or the person agrees to lose it */
  function ask(root) {
    const left = texts(root), own = parts(root), late = root ? [] : waiting();
    if (!left.length && !own.length && !late.length) return true;
    if (!sure(left.length ? left[0].value : own.length ? own[0].says() : late[0].value)) {
      if (left.length) left[0].focus();
      return false;
    }
    forget(root);
    return true;
  }
  /* before a gesture that draws the page again: only a part that cannot be given back asks */
  function mayRedraw() {
    const lost = parts(null).filter((p) => !p.get);
    if (!agreed) agreed = !lost.length || sure(lost[0].says());
    return agreed;
  }
  const any = () => !!(texts(null).length || parts(null).length || waiting().length);

  /* first on the list: the router and the others hear of the new address only if the person really leaves */
  window.addEventListener("hashchange", (ev) => {
    redrawing = !ev.oldURL;  // an event made by a page: the same address, drawn again
    const go = redrawing ? mayRedraw() : ask(null);
    agreed = false;
    if (go) { if (!redrawing) { states = new Map(); drop(); } return; }
    ev.stopImmediatePropagation();
    if (ev.oldURL) history.pushState(null, "", ev.oldURL);
  }, true);
  window.addEventListener("beforeunload", (ev) => { if (any()) { ev.preventDefault(); ev.returnValue = ""; } });

  /* the router, as it empties the page: the same address drawn again, or another page */
  function wipe(root) {
    if (redrawing) renew(root); else DA.clear(root);
    redrawing = false;
  }

  DA.unsaved = { renew, wipe, hold, held, ask, sure, any, forget, mayRedraw, sending };
})();
