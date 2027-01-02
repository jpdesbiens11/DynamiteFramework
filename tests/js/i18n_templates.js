/* 0.60.145 (D-O-158): the number templates of the English display (static/js/tools/i18n_dom.js) -- one # per number, or one #
   for a list of numbers (« Ligne(s) 1, 8, 14 : … »).
     node tests/js/i18n_templates.js   (prints "i18n_templates OK" or the failures) */
const fs = require("fs"), path = require("path");
const src = fs.readFileSync(path.join(__dirname, "..", "..", "static", "js", "tools", "i18n_dom.js"), "utf8");
const body = src.match(/const NUM = [\s\S]*?\n  }\n/)[0];
const norm = (s) => s.replace(/\s+/g, " ").trim();
const dict = new Map([
  ["Ligne(s) # : action en retard sur son échéance.", "Row(s) #: action past its due date."],
  ["# pièces", "# parts"], ["Exécutions (#)", "Runs (#)"], ["# lignes · # nouveautés", "# lines · # new"],
  ["Pression de # bar à # °C", "Pressure of # bar at # °C"], ["Faire de @ mon Space par défaut", "Make @ my default Space"]]);
const template = new Function("dict", "norm", body + "\nreturn template;")(dict, norm);
const cases = [
  ["Ligne(s) 1, 8, 14, 20 : action en retard sur son échéance.", "Row(s) 1, 8, 14, 20: action past its due date."],
  ["Ligne(s) 3 : action en retard sur son échéance.", "Row(s) 3: action past its due date."],
  ["23 pièces", "23 parts"], ["Exécutions (0)", "Runs (0)"], ["311 lignes · 12 nouveautés", "311 lines · 12 new"],
  ["Pression de 2,5 bar à 40 °C", "Pressure of 2,5 bar at 40 °C"],  // a decimal comma is one number, not a list
  ["Faire de V2X mon Space par défaut", "Make V2X my default Space"], ["Faire de vv mon Space par défaut", null],
  ["Rien de connu ici", null], ["Ligne(s) 4 : autre chose.", null]];
const bad = cases.filter(([fr, en]) => template(fr) !== en).map(([fr, en]) => fr + " → " + template(fr) + " (expected " + en + ")");
/* a label and its value; 0.2.1: a sentence that only begins like a label is not translated by halves */
const labels = new Map([["Répondre à", "Reply to"], ["Semaine du", "Week of"], ["Note :", "Note:"]]);
const headed = new Function("dict", "heads", "norm", src.match(/const SENTENCE = [\s\S]*?\n  }\n/)[0] + "\nreturn headed;")(labels, Array.from(labels.keys()), norm);
[["Semaine du 2 novembre", "Week of 2 novembre"], ["Répondre à Alex", "Reply to Alex"], ["Note : la suite demain", "Note: la suite demain"],
  ["Répondre à une demande de soutien", null], ["Répondre à l'équipe", null], ["Répondre à", null]]
  .forEach(([fr, en]) => { if (headed(fr) !== en) bad.push(fr + " → " + headed(fr) + " (expected " + en + ")"); });
/* 0.7.6: a message that names values; what somebody typed between « » stays as it is, a field's label has its own English */
const words = new Map([["{1} « {2} » : un nombre est attendu.", "{1} “{2}”: a number is expected."], ["Fois par an", "Times a year"],
  ["La clé {1} a servi. Correctif : choisissez {2}.", "Choose {2}: the key {1} was used."], ["{1} est déjà pris.", "{1} is already taken."],
  ["Fichier de plus de {1} Mo.", "File over {1} MB."], ["{1} à {2}", "{1} to {2}"]]);
const source = src.match(/const SLOT = [\s\S]*?const known = [^\n]*\n/)[0];
const phrase = new Function("dict", "norm", "template", "let phrases = null;\n" + source + "\nphrases = phraseBook(dict);\nreturn phrase;")(words, norm, () => null);
[["Fois par an « abc » : un nombre est attendu.", "Times a year “abc”: a number is expected."],
  ["Délai « Fois par an » : un nombre est attendu.", "Délai “Fois par an”: a number is expected."],
  ["La clé A-1 a servi. Correctif : choisissez A-2.", "Choose A-2: the key A-1 was used."], ["Fichier de plus de 2,5 Mo.", "File over 2,5 MB."],
  ["(a+b) [c] est déjà pris.", "(a+b) [c] is already taken."], ["Fichier de plus de 2 Mo", null], ["Lyon à Paris", null],
  ["La clé A-1 a servi. Correctif : choisissez B-2 est déjà pris. | Fois par an.", "Choose B-2 is already taken. | Times a year: the key A-1 was used."]]
  .forEach(([fr, en]) => { if (phrase(fr) !== en) bad.push(fr + " → " + phrase(fr) + " (expected " + en + ")"); });
/* 0.7.6: the browser's own questions open in English too, line by line, then sentence by sentence */
const asked = [], win = { confirm: (text, more) => { asked.push(text + "/" + more); return true; } };
const said = new Map([["Partir ?", "Leave?"], ["Rien n'est perdu.", "Nothing is lost."]]);
new Function("window", "dict", "on", "translate", src.match(/function spoken[\s\S]*?\n  }\);\n/)[0])(win, said, true, (s) => said.get(s) || null);
win.confirm("Partir ?\n\n« Alex » Rien n'est perdu. Partir ?", 2);
if (asked[0] !== "Leave?\n\n« Alex » Rien n'est perdu. Leave?/2") bad.push("confirm → " + asked[0]);
if (bad.length) { console.log("i18n_templates FAILED\n" + bad.join("\n")); process.exit(1); }
console.log("i18n_templates OK");
