/* 0.8.0 (D-F-065): the page of a model drawn with what a real first trial gives -- no note, no option in Forge, one answer wrong, one stopped by time.
   DEMO had a note and an option everywhere, and hid « null » on the page.
     node tests/js/bench_page.js   (prints "bench_page OK" or the failures) */
const fs = require("fs"), vm = require("vm"), path = require("path");
const failures = [], check = (name, ok) => { if (!ok) failures.push(name); };

/* as in the browser: el() leaves out null and false, the native append writes them */
const el = (tag, attrs, ...kids) => ({ tag, attrs: attrs || {}, kids: kids.flat().filter((k) => k !== null && k !== undefined && k !== false), addEventListener() {} });
const main = { kids: [], append(...kids) { this.kids.push(...kids.map((k) => (k && typeof k === "object" ? k : String(k)))); } };
const text = (n) => (typeof n === "object" ? [n.attrs && n.attrs["data-new"] ? "[new]" : ""].concat(n.kids.map(text)).join(" ") : String(n));
const box = { console, location: {}, document: { createElementNS: () => ({ setAttribute() {}, append() {}, classList: { add() {} } }) } };
box.DA = { api: {}, el, toast() {}, field: (label, input) => el("label", null, label, input), badge: (word) => el("span", null, word), edits: () => () => null, unsaved: {}, testing: { space: "X", href: (p) => "#/" + p, head: (t) => el("h1", null, t), views: {} } };
box.window = box; vm.createContext(box);
for (const f of ["testing_bench.js", "testing_bench_model.js"]) vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "..", "static", "js", "testing", f), "utf8"), box);
const B = box.DA.testing.bench;
B.picto = () => el("i"); B.page = async (_main, load, draw) => draw(main, await load(), () => null); B.url = () => "";

const steps = [{ number: 1, title: "Un mur", adds: "", kind: "number", picto: "wall" }, { number: 2, title: "Deux couches", adds: "+ un contact", kind: "number", picto: "contact" }, { number: 3, title: "Un piège", adds: "", kind: "missing", picto: "missing" }];
const result = (level, right, note) => ({ level, right, total: 1, seconds: 12, notes: note ? [[note, 1]] : [] });
const model = { number: 1, name: "Un vrai modèle", place: "llama.cpp", local: 1, note: "", last: "2027-01-02", option: null, right: 1, total: 3, seconds: 12, cost: null, trap: { right: 0, total: 1 },
  heights: { Simulation: 1 }, sums: { Simulation: { right: 1, total: 3 } }, results: { 1: result("holds", 1), 2: result("falls", 0, "Arrêté après 15 minutes sans avoir fini."), 3: result("falls", 0, "Il manque autre chose.") } };
const data = (aside) => ({ models: aside ? [] : [model], aside: aside ? [{ code: "MOD-1", title: "Un vrai modèle", number: 1 }] : [], ladders: [{ name: "Simulation", steps }], options: [], levels: { holds: "Il tient", review: "À relire", falls: "Il tombe", none: "Pas essayé" }, can_edit: false, currency: "$" });

(async () => {
  for (const [name, edit, aside] of [["edited", true, false], ["read only", false, false], ["put aside, read only", false, true], ["put aside", true, true]]) {
    main.kids = []; box.DA.api.get = async () => Object.assign(data(aside), { can_edit: edit });
    await B.modelPage(main, "1");
    const said = text(main);
    check(name + ": « null » or « undefined » on the page: " + said, !/null|undefined|NaN/.test(said));
    check(name + ": its name", said.includes("Un vrai modèle"));
    if (aside) continue;
    check(name + ": where it stops and why", said.includes("+ un contact") && said.includes("Arrêté après 15 minutes sans avoir fini."));
    check(name + ": a trap missed is said as it is: it may have asked for another figure", said.includes("Il ne le dit pas") && !said.includes("invente"));
    check(name + ": no [new] without a button", !said.includes("[new]"));
  }
  console.log(failures.length ? "FAILED\n" + failures.join("\n") : "bench_page OK");
  process.exit(failures.length ? 1 : 0);
})();
