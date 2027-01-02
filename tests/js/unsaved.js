/* Text being typed is never lost without a word (0.7.4, D-F-055): unsaved.js with the real api.js, on a small page. */
const assert = require("assert");
const { document, window, open, type, leave, Event, wait } = require("./driver/mini_dom.js");

const asked = [];
let agrees = false, answer = () => [200, {}];
const DA = open(["api.js", "tools/unsaved.js"], { confirm: (s) => { asked.push(s.replace(/\s+/g, " ")); return agrees; }, location: { hash: "#/a" }, history: { pushState() {} },
  fetch: async (url, o) => { const [status, body] = answer(url, o && o.body && JSON.parse(o.body)), text = JSON.stringify(body);
    return { ok: status < 400, status, headers: { get: () => "application/json" }, text: async () => text, json: async () => body }; } });
const { el, unsaved: U } = DA, main = el("main"), questions = () => asked.splice(0);
document.body.append(main);
const field = (label, node) => el("label", null, el("span", { class: "field-label" }, label), node);
const draw = (...nodes) => { U.renew(main); main.append(...nodes); };
const box = (label, value) => field(label, el("textarea", null, value || "")), area = (i = 0) => main.querySelectorAll("textarea")[i];
const apart = () => document.body.querySelectorAll(".kept-text-area").map((n) => n.value), close = () => document.body.querySelectorAll(".kept-text").forEach((n) => n.remove());
const gone = (oldURL) => { const ev = new Event("hashchange", { oldURL }); window.dispatchEvent(ev); return !ev.halted; };
const start = (...nodes) => { U.forget(null); DA.clear(main); main.append(...nodes); questions(); close(); };

(async () => {
  // drawn again: the text, the caret and the focus come back, even when the fields changed places
  start(box("But"), box("Note"));
  type(area(1), "Une longue note");
  area(1).setSelectionRange(3, 5);
  draw(box("Nouveau champ"), box("But"), box("Note"));
  await wait(5);
  assert.deepStrictEqual([area(0).value, area(1).value, area(2).value], ["", "", "Une longue note"]);
  assert.strictEqual(document.activeElement, area(2));
  assert.deepStrictEqual([area(2).selectionStart, area(2).selectionEnd], [3, 5]);

  // a part that comes later is waited for; one that never comes shows its text apart
  draw(box("But"));
  await wait(5);
  main.append(box("Note"));
  await wait(5);
  assert.deepStrictEqual([area(1).value, apart()], ["Une longue note", []]);
  draw(box("But"));
  await wait(2200);
  assert.deepStrictEqual(apart(), ["Une longue note"]);

  // a colleague changed the value meanwhile: theirs stays, the text typed is shown apart
  start(box("Note", "avant"));
  type(area(), "le mien");
  draw(box("Note", "celui du collègue"));
  await wait(2200);
  assert.deepStrictEqual([area().value, apart()], ["celui du collègue", ["le mien"]]);

  // left before the page was drawn again in full: the question still comes, and the text never lands in the next page
  start(box("Note"));
  type(area(), "Pour la première page");
  draw();
  assert.deepStrictEqual([gone("#/a"), questions().length], [false, 1]);
  agrees = true;
  assert.strictEqual(gone("#/a"), true);
  agrees = false;
  main.append(box("Note"));
  await wait(5);
  assert.deepStrictEqual([area().value, U.any()], ["", false]);

  // several fields alike: each finds its own by data-keep
  const line = (id, v) => el("p", { "data-keep": "line-" + id }, el("textarea", { placeholder: "Commentaire" }, v || ""));
  start(line(1), line(2));
  type(area(1), "pour deux");
  draw(line(3), line(2), line(1));
  await wait(5);
  assert.deepStrictEqual([area(0).value, area(1).value, area(2).value], ["", "pour deux", ""]);

  // emptying the page does not save a half-typed value
  let saves = 0;
  const own = () => { const f = el("textarea", { "aria-label": "Titre" }); f.addEventListener("blur", () => { saves += 1; }); return f; };
  start(own());
  type(area(), "Moit");
  draw(own());
  assert.strictEqual(saves, 0);

  // leaving asks, with the words; staying keeps, accepting loses
  start(box("Note"));
  assert.strictEqual(gone("#/a"), true);
  type(area(), "Une longue note");
  assert.deepStrictEqual([gone("#/a"), area().value, questions()], [false, "Une longue note", ["Ce texte n'est pas enregistré : « Une longue note » Partir et le perdre ?"]]);
  const tab = new Event("beforeunload");
  window.dispatchEvent(tab);
  assert.strictEqual(tab.defaultPrevented, true);
  agrees = true;
  assert.deepStrictEqual([gone("#/a"), questions().length, U.any()], [true, 1, false]);
  agrees = false;

  // what the server took is saved; what it refused is not; what was typed since is not either
  start(box("Note"));
  type(area(), "Acceptée");
  await DA.api.put("/api/x", { note: "Acceptée", was: { note: "" } });
  assert.deepStrictEqual([gone("#/a"), questions()], [true, []]);
  type(area(), "Refusée");
  answer = () => [400, { error: "Non. Correctif : autre chose." }];
  await assert.rejects(DA.api.put("/api/x", { note: "Refusée" }));
  assert.strictEqual(U.any(), true);
  answer = () => { area().value = "Refusée, puis reprise"; return [200, {}]; };
  await DA.api.put("/api/x", { note: "Refusée" });
  assert.strictEqual(U.any(), true);
  answer = () => [200, {}];
  await DA.api.put("/api/x", { was: { note: "Refusée, puis reprise" } });
  assert.strictEqual(U.any(), true);

  // no question for a search, a field put back as it was, a value the page wrote, a lone line that saves itself, or Diamond
  const quiet = (f, act) => { start(el("form", null, f)); act(f); return [U.any(), gone("#/a"), questions().length]; };
  const calm = [false, true, 0];
  assert.deepStrictEqual(quiet(el("input", { type: "search" }), (f) => type(f, "moteur")), calm);
  assert.deepStrictEqual(quiet(el("textarea", null, "a"), (f) => { type(f, "ab"); type(f, "a"); }), calm);
  assert.deepStrictEqual(quiet(el("textarea"), (f) => { f.value = "écrit par la page"; f.dispatchEvent(new Event("input", { bubbles: true })); }), calm);
  start(el("input", { type: "text" }));
  type(main.querySelector("input"), "seule");
  assert.strictEqual(U.any(), false);
  document.documentElement.setAttribute("data-module", "diamond");
  assert.deepStrictEqual(quiet(el("textarea"), (f) => type(f, "Diamond")), calm);
  document.documentElement.setAttribute("data-module", "agile");

  // a part whose text lives in the script: its state waits for the next drawing, and leaving asks with its words
  start(el("div"));
  let lines = ["un", "deux"];
  U.hold("lines", main.firstChild, { whole: true, dirty: () => true, get: () => lines, says: () => lines.join(", ") });
  draw(el("div"));
  lines = null;
  assert.deepStrictEqual([U.held("lines"), U.held("lines")], [["un", "deux"], null]);
  lines = ["trois"];
  U.hold("lines", main.firstChild, { dirty: () => true, says: () => lines.join(", ") });
  assert.deepStrictEqual([U.ask(main), questions()], [false, ["Ce texte n'est pas enregistré : « trois » Partir et le perdre ?"]]);
  assert.deepStrictEqual([U.mayRedraw(), questions().length], [false, 1]);  // nothing could give it back

  // a field that saves itself when one leaves it still does, with the text given back
  const sent = [];
  const self = () => { const f = el("textarea", { "aria-label": "Titre" }); f.addEventListener("change", () => sent.push(f.value)); return f; };
  start(self());
  type(area(), "Titre complet");
  draw(self());
  await wait(5);
  area().dispatchEvent(new Event("blur"));
  assert.deepStrictEqual(sent, ["Titre complet"]);
  leave(area());
  U.forget(null);
  console.log("unsaved OK");
})().catch((err) => { console.error(err); process.exit(1); });
