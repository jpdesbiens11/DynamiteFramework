/* A numbered procedure keeps its numbers when its steps are apart: blank lines, a block of code, sub-steps (0.7.6).
     node tests/js/steps.js */
const assert = require("assert"), fs = require("fs"), path = require("path"), vm = require("vm");
const DA = { dynamite: {}, el: () => ({}), clear: () => {}, toast: () => {}, api: {} };
const page = vm.createContext({ DA, console, document: { createElement: () => ({}) } });
for (const name of ["syntax.js", "ai_import.js"]) vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "..", "static", "js", "dynamite", name), "utf8"), page, { filename: name });
const words = (nodes) => (nodes || []).map((n) => n.text || "").join("");
/* [1. a [code] , 2. b] as a short text: "ol(a+code|b)" */
const shape = (blocks) => blocks.map((b) => (b.items ? (b.type === "ordered_list" ? "ol" : "ul") + "(" + b.items.map((i) => shape(i).join("+")).join("|") + ")" : b.type === "code" ? "code:" + b.text : words(b.content)));
const CASES = {
  "1. Ouvrir\n\n2. Attendre\n\n3. Fermer": ["ol(Ouvrir|Attendre|Fermer)"],
  "1. Lancer :\n\n```\nrun\n```\n\n2. Lire": ["ol(Lancer :+code:run|Lire)"],
  "1. Un\n\n   ```\n   run\n   ```\n\n2. Deux": ["ol(Un+code:run|Deux)"],
  "1. Un\n  - a\n  - b\n2. Deux": ["ol(Un+ul(a|b)|Deux)"],
  "1. Un\n\n1. Autre liste": ["ol(Un)", "ol(Autre liste)"],
  "1. Un\n\nTexte\n\n2. Deux": ["ol(Un)", "Texte", "ol(Deux)"],
  "- a\n\n- b": ["ul(a)", "ul(b)"],
  "1. Un\n\n```\nrun\n```\n\nFin": ["ol(Un)", "code:run", "Fin"],
};
for (const [text, want] of Object.entries(CASES)) {
  assert.deepStrictEqual(JSON.parse(JSON.stringify(shape(DA.dynamite.parse(text).content))), want, "Source : " + text);
  assert.deepStrictEqual(JSON.parse(JSON.stringify(shape(DA.dynamite.markdownToDoc(text).content))), want, "Coller depuis une IA : " + text);
}
console.log("steps OK");
