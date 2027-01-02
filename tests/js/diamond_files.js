/* The « Fichier » field of the Diamond imports: a CSV saved by Excel in Windows-1252 reaches the server with its accents, and a
   UTF-8 one too.
     node tests/js/diamond_files.js   (prints "diamond_files OK" or the failures) */
const fs = require("fs"), vm = require("vm"), path = require("path");

const made = [], posted = [];
const el = (tag, attrs, ...kids) => {
  const node = { tag, attrs: attrs || {}, kids: kids.flat(9).filter(Boolean), value: "", files: [], listeners: {}, disabled: false, classList: { add() {} },
    addEventListener(type, fn) { this.listeners[type] = fn; }, append() {}, replaceChildren() {}, closest: () => null };
  made.push(node);
  return node;
};
const DA = { el, clear() {}, toast() {}, field: () => el("label"), table: () => el("table"), modal: () => () => {}, agile: {}, diamond: { base: () => "/p" },
  api: { get: async () => ({ parts: [], bom: [], counts: {}, stats: { n: 0 }, measurements: [] }),
    post: async (url, body) => { posted.push(body); return { entries: [], counts: {}, plan: [], problems: [], preview: { problems: [] } }; } } };
const sandbox = { console, DA, TextDecoder, setTimeout, clearTimeout };
sandbox.window = sandbox;
vm.createContext(sandbox);
const read = (f) => fs.readFileSync(path.join(__dirname, "..", "..", f), "utf8");
// the reader of the Agile imports, alone
vm.runInContext(read("static/js/agile/board.js").match(/ {2}async function readCsvFile[\s\S]*?\n {2}}\n/)[0] + "DA.agile.readCsvFile = readCsvFile;", sandbox);
for (const name of ["ai_io", "costs_io", "pn", "char_measures"]) vm.runInContext(read("static/js/diamond/" + name + ".js"), sandbox);
const D = sandbox.DA.diamond;
const tick = () => new Promise((r) => setTimeout(r, 5));

const openers = {
  ai_io: () => D.aiTools({ base: "/x", title: "X", exportHref: "", editable: true }).find((b) => /Importer/.test(b.kids[0])).attrs.onclick(),
  costs_io: () => D.costTools({}, true).find((b) => b && /^Importer/.test(b.kids[0])).attrs.onclick(),
  pn: () => D.pnView(el("div"), { ctx: {}, editable: true }),
  char_measures: () => D.charMeasures({ ctx: {}, editable: true }, { id: 1 }),
};

(async () => {
  const failures = [];
  const text = "Pièce;Désignation\nX-1;Équerre à 45°";
  for (const [name, open] of Object.entries(openers)) for (const coding of ["latin1", "utf8"]) {
    made.length = 0;
    await open();
    await tick();
    const file = made.find((n) => n.tag === "input" && n.attrs.type === "file"), area = made.find((n) => n.tag === "textarea");
    const bytes = Buffer.from(text, coding);
    file.files = [{ name: "x.csv", text: async () => bytes.toString("utf8"), arrayBuffer: async () => Uint8Array.from(bytes).buffer }];
    await file.listeners.change();
    await tick();
    if (area.value !== text) failures.push(name + " " + coding + " -> " + JSON.stringify(area.value));
  }
  console.log(failures.length ? "diamond_files FAILED\n" + failures.join("\n") : "diamond_files OK");
  process.exit(failures.length ? 1 : 0);
})();
