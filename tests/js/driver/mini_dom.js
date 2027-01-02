/* A page small enough to read, for the tests of what the browser gives: nodes, fields, events that go down then up, one selection. Only what
   unsaved.js, undo.js, api.js and the forms of Forge use (0.7.4, D-F-055). It is no browser: each screen was also tried in Chromium when it was written. */
const vm = require("vm"), fs = require("fs"), path = require("path");

class Target {
  constructor() { this.heard = []; }
  addEventListener(type, run, how) { this.heard.push({ type, run, capture: how === true || !!(how && how.capture), once: !!(how && how.once) }); }
  removeEventListener(type, run) { this.heard = this.heard.filter((h) => h.type !== type || h.run !== run); }
  dispatchEvent(ev) {
    const way = [];
    for (let n = this.parentNode; n; n = n.parentNode) way.push(n);
    if (this.nodeType && way.length && way[way.length - 1] === page.document) way.push(page.window);
    ev.target = this;
    const stop = (n, phase) => {
      for (const h of n.heard.slice()) {
        if (h.type !== ev.type || ev.halted || (phase !== null && h.capture !== phase)) continue;
        if (h.once) n.heard = n.heard.filter((x) => x !== h);
        h.run.call(n, ev);
      }
      return ev.halted || ev.stopped;
    };
    if (way.slice().reverse().some((n) => stop(n, true)) || stop(this, null)) return !ev.defaultPrevented;
    if (ev.bubbles) way.some((n) => stop(n, false));
    return !ev.defaultPrevented;
  }
}
class Ev {
  constructor(type, opts) { Object.assign(this, { type, bubbles: false, defaultPrevented: false }, opts); }
  preventDefault() { this.defaultPrevented = true; }
  stopPropagation() { this.stopped = true; }
  stopImmediatePropagation() { this.halted = true; }
}

const watchers = new Set();
const moved = () => watchers.forEach((w) => { if (w.due) return; w.due = true; Promise.resolve().then(() => { w.due = false; if (watchers.has(w)) w.run([]); }); });

class N extends Target {
  constructor(nodeType) { super(); this.nodeType = nodeType; this.childNodes = []; this.parentNode = null; }
  get parentElement() { return this.parentNode && this.parentNode.nodeType === 1 ? this.parentNode : null; }
  get firstChild() { return this.childNodes[0] || null; }
  get children() { return this.childNodes.filter((n) => n.nodeType === 1); }
  get isConnected() { let n = this; while (n.parentNode) n = n.parentNode; return n === page.document; }
  contains(other) { for (let n = other; n; n = n.parentNode) if (n === this) return true; return false; }
  removeChild(n) {
    const here = page.document.activeElement;
    if (here && n.contains(here)) { page.document.activeElement = page.document.body; here.dispatchEvent(new Ev("blur")); }  // as Chromium does
    this.childNodes.splice(this.childNodes.indexOf(n), 1); n.parentNode = null; moved(); return n;
  }
  remove() { if (this.parentNode) this.parentNode.removeChild(this); }
  append(...list) { list.forEach((n) => { const node = n instanceof N ? n : new Text(String(n)); node.remove(); node.parentNode = this; this.childNodes.push(node); }); moved(); }
  prepend(node) { node.remove(); node.parentNode = this; this.childNodes.unshift(node); moved(); }
  replaceChildren(...list) { while (this.firstChild) this.removeChild(this.firstChild); this.append(...list); }
  get textContent() { return this.nodeType === 3 ? this.nodeValue : this.childNodes.map((n) => n.textContent).join(""); }
  set textContent(v) { this.replaceChildren(...(v === "" ? [] : [v])); }
  all(out = []) { this.childNodes.forEach((n) => { out.push(n); n.all(out); }); return out; }
  compareDocumentPosition(o) { const list = page.document.all(); return list.indexOf(this) < list.indexOf(o) ? 4 : 2; }
  querySelectorAll(what) { return this.all().filter((n) => n.nodeType === 1 && n.matches(what)); }
  querySelector(what) { return this.querySelectorAll(what)[0] || null; }
  getElementsByTagName() { return this.all().filter((n) => n.nodeType === 1); }
  closest(what) { for (let n = this; n && n.nodeType === 1; n = n.parentNode) if (n.matches(what)) return n; return null; }
}
class Text extends N { constructor(value) { super(3); this.nodeValue = value; } cloneNode() { return new Text(this.nodeValue); } }
class Element extends N {
  constructor(tag) { super(1); this.tagName = tag.toUpperCase(); this.attrs = new Map(); this.typed = null; this.selectionStart = 0; this.selectionEnd = 0; }
  getAttribute(k) { return this.attrs.has(k) ? this.attrs.get(k) : null; }
  hasAttribute(k) { return this.attrs.has(k); }
  setAttribute(k, v) { this.attrs.set(k, String(v)); }
  removeAttribute(k) { this.attrs.delete(k); }
  get className() { return this.getAttribute("class") || ""; }
  set className(v) { this.setAttribute("class", v); }
  get classList() {
    const list = this.className.split(/\s+/).filter(Boolean), put = (l) => { this.className = l.join(" "); };
    return { contains: (c) => list.includes(c), add: (c) => put([...new Set([...list, c])]), remove: (c) => put(list.filter((x) => x !== c)) };
  }
  get dataset() {
    const name = (k) => "data-" + String(k).replace(/[A-Z]/g, (c) => "-" + c.toLowerCase());
    return new Proxy({}, { get: (_, k) => (this.hasAttribute(name(k)) ? this.getAttribute(name(k)) : undefined), set: (_, k, v) => { this.setAttribute(name(k), v); return true; } });
  }
  get type() { return this.tagName === "TEXTAREA" ? "textarea" : this.tagName === "SELECT" ? "select-one" : this.getAttribute("type") || (this.tagName === "INPUT" ? "text" : ""); }
  get name() { return this.getAttribute("name") || ""; }
  get options() { return this.querySelectorAll("option"); }
  get selectedOptions() { return this.options.filter((o) => o.getAttribute("value") === this.value); }
  get value() {
    if (this.tagName === "SELECT") return this.typed !== null ? this.typed : ((this.options.find((o) => o.hasAttribute("selected")) || this.options[0] || this).getAttribute("value") || "");
    return this.typed !== null ? this.typed : this.tagName === "TEXTAREA" ? this.textContent : this.getAttribute("value") || "";
  }
  set value(v) { this.typed = this.tagName === "SELECT" && !this.options.some((o) => o.getAttribute("value") === v) ? "" : String(v); }
  matches(what) {
    return what.split(",").map((s) => s.trim()).some((s) => {
      const m = s.match(/^([a-z]*[1-6]?)((?:\.[\w-]+)*)((?:\[[^\]]+\])*)((?:\.[\w-]+)*)$/);
      if (!m) throw new Error("mini_dom: selector not read: " + s);
      return (!m[1] || this.tagName === m[1].toUpperCase()) && (m[2] + m[4]).split(".").filter(Boolean).every((c) => this.classList.contains(c))
        && (m[3].match(/\[[^\]]+\]/g) || []).every((a) => { const [k, v] = a.slice(1, -1).split("="); return this.hasAttribute(k) && (v === undefined || this.getAttribute(k) === v.replace(/"/g, "")); });
    });
  }
  focus() { if (page.document.activeElement === this) return; page.document.activeElement = this; this.dispatchEvent(new Ev("focusin", { bubbles: true })); }
  setSelectionRange(a, b) { this.selectionStart = a; this.selectionEnd = b; }
  cloneNode() { const n = new Element(this.tagName); this.attrs.forEach((v, k) => n.attrs.set(k, v)); n.append(...this.childNodes.map((c) => c.cloneNode(true))); return n; }
}
["disabled", "readOnly", "checked", "open", "hidden"].forEach((k) => Object.defineProperty(Element.prototype, k, {
  get() { return this.hasAttribute(k.toLowerCase()); }, set(v) { if (v) this.setAttribute(k.toLowerCase(), ""); else this.removeAttribute(k.toLowerCase()); } }));

class Range {
  setStart(n, o) { this.startContainer = n; this.startOffset = o; this.endContainer = n; this.endOffset = o; }
  setEnd(n, o) { this.endContainer = n; this.endOffset = o; }
}
const selection = { range: null, get rangeCount() { return this.range ? 1 : 0; }, get anchorNode() { return this.range && this.range.startContainer; }, getRangeAt() { return this.range; },
  get isCollapsed() { const r = this.range; return !r || (r.startContainer === r.endContainer && r.startOffset === r.endOffset); }, removeAllRanges() { this.range = null; }, addRange(r) { this.range = r; } };

const document = new N(9), window = new Target();
const page = { document, window, console, setTimeout, clearTimeout, setInterval, clearInterval, Node: N, Event: Ev, CustomEvent: Ev, NodeFilter: { SHOW_TEXT: 4 },
  MutationObserver: class { constructor(run) { this.run = run; } observe() { watchers.add(this); } disconnect() { watchers.delete(this); } } };
document.createElement = (tag) => new Element(tag);
document.createElementNS = (_ns, tag) => new Element(tag);
document.createRange = () => new Range();
document.createTreeWalker = (root) => { const list = root.all().filter((n) => n.nodeType === 3); return { nextNode: () => list.shift() || null }; };
document.documentElement = new Element("html"); document.body = new Element("body"); document.activeElement = document.body;
document.append(document.documentElement); document.documentElement.append(document.body);
window.getSelection = () => selection;

/* the page, with these scripts of static/js read in it */
function open(files, more) {
  const sandbox = vm.createContext(Object.assign(window, page, more));
  files.forEach((f) => vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "..", "..", "static", "js", f), "utf8"), sandbox, { filename: f }));
  return sandbox.DA;
}
/* what a person does */
const type = (f, text) => { f.focus(); f.dispatchEvent(new Ev("beforeinput", { bubbles: true, inputType: "insertText" })); f.value = text; f.selectionStart = f.selectionEnd = text.length; f.dispatchEvent(new Ev("input", { bubbles: true })); };
const leave = (f) => { document.activeElement = document.body; f.dispatchEvent(new Ev("change", { bubbles: true })); f.dispatchEvent(new Ev("blur")); };

module.exports = { page, document, window, selection, open, type, leave, Event: Ev, Text, wait: (ms) => new Promise((r) => setTimeout(r, ms)) };
