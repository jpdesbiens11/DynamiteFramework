/* Diamond, somebody typing: a save refused by the server never redraws the form (what was typed stays), and a page whose cells
   save themselves gives the cursor and the unfinished text back after its redraw, without sending half a number.
     node tests/js/diamond_typing.js   (prints "diamond_typing OK" or the failures) */
const fs = require("fs"), vm = require("vm"), path = require("path");

let redraws = 0, answer = null;
const later = [];
const node = (tag, attrs, ...kids) => ({ tag, attrs: attrs || {}, kids: kids.flat(9), value: "", style: {}, dataset: {}, classList: { add() {}, remove() {} },
  append() {}, addEventListener() {}, querySelectorAll: () => [], querySelector: () => null, closest: () => null });
const lists = new Proxy({ labels: { part_kinds: {}, views: {}, statuses: {}, categories: {}, levels: [] }, views: { general: [], detail: [] }, settings: { volumes: [] } },
  { get: (t, k) => (k in t ? t[k] : k === "created" || typeof k === "symbol" || k === "then" ? undefined : []) });
const captured = {};
const agile = { views: {}, canEdit: () => true, href: () => "", pageHead: () => node("div") };
const DA = { el: node, clear() { redraws += 1; }, toast() {}, field: () => node("label"), modal: () => () => {}, agile, keepScroll: (fn) => fn(), mark: () => "",
  session: {}, registerModule() {}, spaces: { startHere: () => node("div") },
  api: { get: async () => lists, post: async () => answer(), patch: async () => answer(), put: async () => answer() } };
const sandbox = { console, DA, document: { activeElement: null }, Event: class { constructor(type) { this.type = type; } }, setTimeout: (fn) => later.push(fn), clearTimeout() {} };
sandbox.window = sandbox;
vm.createContext(sandbox);
const load = (n) => vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "..", "static/js/diamond/" + n + ".js"), "utf8"), sandbox);
load("diamond");
const D = DA.diamond;
const flush = async () => { for (let i = 0; i < 5; i += 1) await new Promise((r) => setImmediate(r)); while (later.length) later.shift()(); };
const failures = [];
const check = (what, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) failures.push(what + ": " + JSON.stringify(got) + ", expected " + JSON.stringify(want)); };

async function refused() {
  Object.assign(D, { competencyFilter: () => "", exportMenu: () => node("div"), riskPanel: (_s, _r, run) => { captured.risks = run; return node("div"); },
    partsView: (_s, run) => { captured.structure = run; return node("div"); }, panel: () => node("div"), TREE: {} });
  // each page is drawn until its save function is known, then the server says no
  const pages = { risks: ["prisk", "/risks"], story: ["story", "/story/scenes/1/move"], structure: ["fstructure", "/parts"] };
  for (const [file, [view, url]] of Object.entries(pages)) {
    const src = fs.readFileSync(path.join(__dirname, "..", "..", "static/js/diamond/" + file + ".js"), "utf8");
    // the page's own save, reached from its first drawing: the rest of the drawing is not needed
    const cut = src.replace(/\n {2}function draw\(holder, ctx, state(, run)?\) \{[\s\S]*?\n {2}\}\n/, "\n  function draw(holder, ctx, state, run) { clear(holder); DA.found = run || state.run; }\n");
    vm.runInContext(cut, sandbox);
    await agile.views[view](node("div"), { pid: 1, meta: { project: {} } });
    for (const [says, want] of [[() => { throw new Error("non"); }, 0], [() => lists, 1]]) {
      redraws = 0;
      answer = says;
      await DA.found(url, {}, "post");
      await flush();
      check(file + (want ? " accepted, redraws" : " refused, redraws"), redraws, want);
    }
  }
}

/* a row of three price cells, an add form under it: rebuilt at each draw, as the page does */
function table() {
  const listeners = [], sent = [];
  const holder = { addEventListener: (t, fn) => listeners.push([t, fn]), removeEventListener: (t, fn) => listeners.splice(listeners.findIndex((l) => l[0] === t && l[1] === fn), 1) };
  const fire = (n, type) => {
    let stop = false;
    const ev = { type, target: n, stopImmediatePropagation() { stop = true; } };
    listeners.filter((l) => l[0] === type).forEach((l) => { if (!stop) l[1](ev); });
    if (!stop) n.on.filter((l) => l[0] === type).forEach((l) => l[1](ev));
  };
  const input = (value, cell, form, name) => {
    const n = { tagName: "INPUT", type: "text", value, defaultValue: value, on: [], isConnected: true, textContent: "", getAttribute: () => name, closest: (w) => (w === "td" ? cell : form),
      addEventListener(t, fn) { this.on.push([t, fn]); }, dispatchEvent(ev) { fire(this, ev.type); }, focus() { sandbox.document.activeElement = this; }, setSelectionRange(a) { this.caret = a; }, selectionStart: value.length, selectionEnd: value.length };
    return n;
  };
  const draw = (prices) => {
    const old = sandbox.document.activeElement;
    if (old) { fire(old, "change"); fire(old, "blur"); }  // what Chromium does when the cell under the cursor is taken away
    sandbox.document.activeElement = null;
    const row = { dataset: { row: "part-1" }, cells: [] }, form = { dataset: {} };
    holder.form = form;
    holder.cells = prices.map((p, i) => input(p, { cellIndex: i, parentNode: row }, null, "Prix"));
    holder.cells.forEach((n, i) => n.on.push(["change", () => sent.push(i + "=" + n.value)]));
    holder.add = input("", null, form, "Nouvel NRE");
    holder.querySelectorAll = () => holder.cells.concat([holder.add]);
  };
  return { holder, draw, sent, fire };
}

function typing() {
  const { holder, draw, sent, fire } = table();
  draw(["", "", ""]);
  holder.add.value = "Moule";
  holder.cells[1].focus();
  holder.cells[1].value = holder.cells[1].value + "10,";
  D.keepTyping(holder, () => draw(["12,5", "", ""]));  // the first price is saved while the second one is being typed
  check("nothing sent by the redraw", sent, []);
  check("the cursor is back in its cell", sandbox.document.activeElement === holder.cells[1], true);
  check("the unfinished text is back", [holder.cells[1].value, holder.add.value], ["10,", "Moule"]);
  holder.cells[1].value = "10,25";
  fire(holder.cells[1], "blur");  // the browser saw no typing in the new cell: the page sends it itself
  check("sent once, whole", sent, ["1=10,25"]);
  holder.cells[2].focus();
  D.keepTyping(holder, () => draw(["12,5", "10,25", "7"]));  // somebody else's price, in a cell where nothing was typed
  check("a cell not typed in takes the saved value", holder.cells[2].value, "7");
  holder.form.dataset.sent = "1";
  D.keepTyping(holder, () => draw(["12,5", "10,25", "7"]));
  check("the add form is emptied once its line is created", holder.add.value, "");
}

(async () => {
  await refused();
  typing();
  console.log(failures.length ? "diamond_typing FAILED\n" + failures.join("\n") : "diamond_typing OK");
  process.exit(failures.length ? 1 : 0);
})();
