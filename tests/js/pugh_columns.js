/* Diamond, a new Pugh matrix: a column longer than 80 characters is cut between two characters, never inside an emoji (0.7.6).
     node tests/js/pugh_columns.js */
const assert = require("assert"), fs = require("fs"), path = require("path"), vm = require("vm");
const made = [], sent = [];
const el = (tag, attrs, ...kids) => { const n = { tag, value: "", checked: !!(attrs || {}).checked, attrs: attrs || {}, kids, focus() {} }; if (attrs && attrs.value !== undefined) n.value = attrs.value; made.push(n); return n; };
const DA = { el, field: (label, node) => { node.label = label; return node; }, modal: () => () => {}, api: { post: async (url, body) => { sent.push(body); return { matrix: { id: 1 } }; } },
  agile: { href: () => "#" }, diamond: { base: () => "" } };
vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "..", "static", "js", "diamond", "concept_pugh_new.js"), "utf8"),
  vm.createContext({ DA, location: {}, document: { querySelectorAll: () => [] } }), { filename: "concept_pugh_new.js" });
const open = Object.values(DA.diamond).find((f) => f.name === "openPughCreate");
open({}, { concepts: [{ id: 7, kind: "to_define", code: "CB-1", name: "Brique", sheets: 0 }] }, [], [7]);
made.find((n) => String(n.label).startsWith("Colonnes")).value = "a".repeat(79) + "🔥 suite\nCB-1.1";
made.find((n) => n.tag === "form").attrs.onsubmit({ preventDefault() {} }).then(() => {
  assert.deepStrictEqual(Array.from(sent[0].concepts), ["a".repeat(79) + "🔥", "CB-1.1"]);
  console.log("pugh columns OK");
});
