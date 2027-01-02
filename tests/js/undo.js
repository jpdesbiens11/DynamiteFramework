/* Ctrl+Z after a paste, a table or a panel takes back that change, and nothing else (0.7.4, D-F-055, JSA-8): undo.js on a small page. */
const assert = require("assert");
const { document, window, selection, open, Event, Text } = require("./driver/mini_dom.js");
const DA = open(["api.js"]);
DA.dynamite = {};
open(["dynamite/undo.js"]);
const { el } = DA, page = el("div");
document.body.append(page);
let told = 0;
const stack = DA.dynamite.undoStack(page, () => { told += 1; });

const caret = (node, offset) => { const r = document.createRange(); r.setStart(node, offset); selection.addRange(r); };
const text = () => page.childNodes.map((n) => n.textContent);
const key = (k, more) => { const ev = new Event("keydown", Object.assign({ key: k, ctrlKey: true, bubbles: true }, more)); page.dispatchEvent(ev); return ev.defaultPrevented; };
const letter = (p, c) => { page.dispatchEvent(new Event("beforeinput", { inputType: "insertText" })); const t = p.firstChild; t.nodeValue += c; caret(t, t.nodeValue.length); };

page.append(el("p", null, "Un"), el("p", null, "Deux"));
caret(page.childNodes[1].firstChild, 4);
[..." mots"].forEach((c) => letter(page.childNodes[1], c));  // one run of typing: one step
stack.step();  // what the editor does before it pastes
page.append(el("p", null, "Collé 1"), el("p", null, "Collé 2"));
[...page.childNodes[3].textContent].forEach(() => 0);
caret(page.childNodes[3].firstChild, 7);
letter(page.childNodes[3], "!");

assert.deepStrictEqual(text(), ["Un", "Deux mots", "Collé 1", "Collé 2!"]);
assert.strictEqual(key("z"), true);
assert.deepStrictEqual(text(), ["Un", "Deux mots", "Collé 1", "Collé 2"]);
key("z");
assert.deepStrictEqual(text(), ["Un", "Deux mots"]);
assert.deepStrictEqual([selection.range.startContainer.nodeValue, selection.range.startOffset], ["Deux mots", 9]);
key("z");
assert.deepStrictEqual(text(), ["Un", "Deux"]);
key("z");  // nothing before
assert.deepStrictEqual(text(), ["Un", "Deux"]);
key("y");
key("z", { shiftKey: true });
assert.deepStrictEqual(text(), ["Un", "Deux mots", "Collé 1", "Collé 2"]);
assert.strictEqual(told, 5);

// the menu of the browser follows the same history; a new change forgets what was taken back
const menu = new Event("beforeinput", { inputType: "historyUndo" });
page.dispatchEvent(menu);
assert.deepStrictEqual([menu.defaultPrevented, text().length], [true, 2]);
letter(page.childNodes[0], "e");
key("y");
assert.deepStrictEqual(text(), ["Une", "Deux mots"]);

// an arrow cuts a run of typing in two
letter(page.childNodes[0], " f");
page.dispatchEvent(new Event("keydown", { key: "ArrowLeft" }));
letter(page.childNodes[0], "ois");
key("z");
assert.deepStrictEqual(text()[0], "Une f");

// a long day stays within what the memory holds
for (let i = 0; i < 260; i += 1) { stack.step(); page.replaceChildren(el("p", null, new Text("version " + i))); }
let back = 0;
while (stack.undo()) back += 1;
assert.strictEqual(back, 200);
stack.reset();
assert.deepStrictEqual([stack.undo(), stack.redo()], [false, false]);
console.log("undo OK");
