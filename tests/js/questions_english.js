/* 0.7.6: every question the browser asks (confirm, alert, prompt) opens in English on an English screen. Each call of static/js is
   read, its values are replaced by « Zz1 », and the text goes through the real translator.
     node tests/js/questions_english.js   (prints "questions_english OK" or the questions left in French) */
const fs = require("fs"), path = require("path");
const root = path.join(__dirname, "..", ".."), js = path.join(root, "static", "js");
const files = fs.readdirSync(js, { recursive: true }).filter((f) => f.endsWith(".js")).map((f) => path.join(js, f));

/* calls visit(character, depth, index) for each character outside a string; a true answer stops the reading */
function outside(text, from, visit) {
  let quote = null, depth = 0;
  for (let i = from; i < text.length; i += 1) {
    const c = text[i];
    if (c === "\\") { i += 1; continue; }
    if (quote) { if (c === quote) quote = null; continue; }
    if (c === '"' || c === "'" || c === "`") { quote = c; continue; }
    if (")]}".includes(c)) depth -= 1;
    if (visit(c, depth, i)) return i;
    if ("([{".includes(c)) depth += 1;
  }
  return text.length;
}
const argument = (text, from) => text.slice(from, outside(text, from, (c, depth) => depth < 0 || (!depth && c === ",")));
function pieces(text) {  // the terms of « a + b + c »
  const cuts = [-1];
  outside(text, 0, (c, depth, i) => { if (!depth && c === "+") cuts.push(i); });
  return cuts.map((cut, n) => text.slice(cut + 1, cuts[n + 1]).trim());
}
/* the text of an expression; branch 0 or 1 chooses the side of « a ? b : c » */
function said(text, branch, count) {
  const code = text.trim();
  let ask = -1, other = -1;
  outside(code, 0, (c, depth, i) => { if (!depth && c === "?" && ask < 0) ask = i; if (!depth && c === ":" && ask >= 0 && other < 0) other = i; });
  if (other > 0) return said(branch ? code.slice(other + 1) : code.slice(ask + 1, other), branch, count);
  const terms = pieces(code);
  if (terms.length > 1) return terms.map((term) => said(term, branch, count)).join("");
  if (/^\([^]*\)$/.test(code)) return said(code.slice(1, -1), branch, count);
  return /^(["'])[^]*\1$/.test(code) ? new Function("return " + code)() : "Zz" + (count.n += 1);
}

const words = {};
fs.readdirSync(path.join(root, "static", "i18n")).filter((f) => /^en_\d+\.json$/.test(f))
  .forEach((f) => Object.assign(words, JSON.parse(fs.readFileSync(path.join(root, "static", "i18n", f), "utf8"))));
let shown = "";
const DA = {}, win = { confirm: (text) => { shown = text; }, dispatchEvent: () => {} };
const answer = (url) => Promise.resolve({ ok: true, json: () => Promise.resolve(url.includes("en_1.json") ? words : {}) });
new Function("DA", "window", "document", "fetch", fs.readFileSync(path.join(js, "tools", "i18n_dom.js"), "utf8"))(DA, win, {}, answer);
DA.domLanguage("en");
setTimeout(() => {
  const left = new Set();
  let asked = 0;
  files.forEach((file) => {
    const text = fs.readFileSync(file, "utf8");
    for (const call of text.matchAll(/(?<![\w.])(?:window\.)?(?:confirm|alert|prompt)\(/g)) {
      const code = argument(text, call.index + call[0].length).replace(/^DA\.translateText\(([^]*)\)$/, "$1");
      if (!/["']/.test(code) || /\bsaid\(/.test(code)) continue;  // a text made elsewhere, or already translated piece by piece
      asked += 1;
      [0, 1].forEach((branch) => {
        const french = said(code, branch, { n: 0 });
        const stays = (text) => { win.confirm(text); return text.split("\n").some((line) => line.trim().length > 6 && shown.includes(line.trim())); };
        if (stays(french) && stays(french.replace(/Zz\d/g, "3"))) left.add(french);  // a value may be a name or a number
      });
    }
  });
  if (left.size || asked < 20) { console.log("questions_english FAILED (" + asked + " read)\n" + Array.from(left).join("\n")); process.exit(1); }
  console.log("questions_english OK");
}, 50);
