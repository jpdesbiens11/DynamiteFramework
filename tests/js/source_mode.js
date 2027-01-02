/* A page goes through the Source mode and comes back the same (0.7.4, D-F-055, JSA-7): the cases of every day, then pages made at random.
     node tests/js/source_mode.js [how many pages] [seed] */
const assert = require("assert"), fs = require("fs"), path = require("path"), vm = require("vm");
const DA = { dynamite: {} };
vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "..", "static", "js", "dynamite", "syntax.js"), "utf8"), vm.createContext({ DA }), { filename: "syntax.js" });
const { parse, serialize, sourceLoses } = DA.dynamite;

const T = (text, ...marks) => (marks.length ? { type: "text", text, marks } : { type: "text", text });
const P = (...c) => ({ type: "paragraph", content: c.map((x) => (typeof x === "string" ? T(x) : x)) });
const D = (...content) => ({ type: "doc", content });
const list = (type, ...items) => ({ type, items }), code = (lang, text) => ({ type: "code", lang, text }), table = (header, ...rows) => ({ type: "table", header, rows });
const link = (href) => ({ type: "link", href });

/* what the 0.7.3 lost or changed */
const same = {
  "lines of one paragraph": [D(P("Adresse :\n12, rue des Forges\nMontréal")), "Adresse :\\\n12, rue des Forges\\\nMontréal"],
  "signs of every day": [D(P("Le fichier __init__.py reste vide, et 2 * 3 * 4 = 24.")), "Le fichier \\_\\_init\\_\\_.py reste vide, et 2 \\* 3 \\* 4 = 24."],
  "a list in a list": [D(list("bullet_list", [P("Préparer"), list("bullet_list", [P("Couper")], [P("Attendre")])], [P("Monter")])), "- Préparer\n  - Couper\n  - Attendre\n- Monter"],
  "a link with brackets": [D(P(T("Forge", link("https://fr.wikipedia.org/wiki/Forge_(atelier)")))), "[Forge](https://fr.wikipedia.org/wiki/Forge_(atelier))"],
  "a cell with a bar and two lines": [D(table(true, [[T("A|B")], [T("x\ny")]], [[T("1")], []])), null],
  "a path of Windows": [D(P("C:\\dossier\\*.txt et \\\\serveur\\partage\\")), null],
  "paragraphs that look like something else": [D(P("- pas une liste"), P("# pas un titre"), P("1. non"), P("> non"), P("a\n- b\n# c"), P("| x |"), P(":::info"), P("```"), P("---"), P("[[toc]]")), null],
  "code that holds a fence": [D(code("", "```js\nx\n```")), null],
  "a second paragraph and code in an item": [D(list("ordered_list", [P("Un"), P("suite"), code("py", "def f():\n    return 1\n\nx")], [P("Deux")])), null],
  "a panel in a panel": [D({ type: "panel", kind: "info", content: [P("a"), { type: "panel", kind: "note", content: [P("b")] }, code("", ":::\nx")] }), null],
  "bold, then bold and italic": [D(P(T("a ", "bold"), T("b", "bold", "italic"), T(" c", "italic"))), null],
  "italic up to the end of a line": [D(P(T("Attention\n", "italic"), T(" - au feu"))), "*Attention*\\\n\\- au feu"],
  "a first row of dashes": [D(table(true, [[T("A")], [T("B")]], [[T("---")], []])), "| A | B |\n| --- | --- |\n| --- |  |"],
  "bars and backslashes in the code of a cell": [D(table(false, [[T("a|b", "code")], [T("a\\|b", "code")], [T("a\\\\|b\\", "code")]])), null],
  "a name between code and bold": [D(P(T("config.json", "bold", "code"), " ", { type: "status", text: "EN COURS", color: "blue" })), null],
};
const plain = (x) => JSON.parse(JSON.stringify(x));
for (const [what, [doc, text]] of Object.entries(same)) {
  assert.strictEqual(sourceLoses(doc), null, what + " : " + serialize(doc));
  if (text !== null) assert.strictEqual(serialize(doc), text, what);
}
assert.deepStrictEqual(plain(parse(same["a list in a list"][1]).content), plain(same["a list in a list"][0].content));
assert.deepStrictEqual(plain(parse(same["lines of one paragraph"][1]).content), plain(same["lines of one paragraph"][0].content));
// the only thing it cannot write is said, with the passage: a « ` » inside code
assert.match(String(sourceLoses(D(P("avant"), P(T("a`b", "code"))))), /a`b/);

/* pages made at random, from the signs that mean something */
const HOW_MANY = Number(process.argv[2]) || 1500;
let seed = Number(process.argv[3]) || 55;
const R = (n) => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) % n; };
const many = (n, make) => Array.from({ length: 1 + R(n) }, make);
const BITS = ["a", "mot", " ", "*", "**", "_", "__", "~~", "`", "[", "]", "(", ")", "{{", "}}", "|", "\\", "\n", "- ", "1. ", "#", "# ", ">", ":::", "---", "!", "<br>", "é", "x y", "https://a.b", "."];
const HREFS = ["https://a.b/c_(d)", "#/dynamite/AAA", "https://x.y/a*b_c__d"];
const marks = () => [[4, "bold"], [5, "italic"], [7, "underline"], [9, "strike"], [8, { type: "color", color: "red" }], [8, link(HREFS[R(3)])], [9, "code"]].filter(([n]) => !R(n)).map(([, m]) => m);
const piece = (n) => {
  if (!R(12)) return { type: "status", text: "OK", color: "green" };
  const m = marks(), text = many(n, () => BITS[R(BITS.length)]).join("");
  return T(m.includes("code") ? text.replace(/`/g, "") || "c" : text, ...m);
};
const run = (n) => many(3, () => piece(n));
const block = (deep) => {
  const k = R(deep > 2 ? 3 : 9);
  if (k < 3) return P(...run(6));
  if (k === 3) return { type: "heading", level: 1 + R(3), content: run(5) };
  if (k < 6) return list(k === 4 ? "bullet_list" : "ordered_list", ...many(3, () => [P(...run(4))].concat(R(2) ? [block(deep + 1)] : [])));
  if (k === 6) return { type: "quote", content: [block(deep + 1), block(deep + 1)] };
  if (k === 7) return { type: "panel", kind: "note", content: [block(deep + 1)] };
  const wide = 1 + R(3);
  return table(!!R(2), ...many(3, () => Array.from({ length: wide }, () => (R(5) ? run(4) : []))));
};
for (let i = 0; i < HOW_MANY; i += 1) {
  const doc = D(block(0));
  assert.strictEqual(sourceLoses(doc), null, "page " + i + " : " + JSON.stringify(doc) + "\n" + serialize(doc));
}
console.log("source mode OK");
