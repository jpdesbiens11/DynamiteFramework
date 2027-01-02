/* The form of an artefact of Forge, with the model of a server (run by tests/test_forge_form.py): node forge_form.js FILE   FILE: {model, risk} */
const assert = require("assert"), fs = require("fs");
const { document, open, type, wait, Event } = require("./mini_dom.js");
const { model, risk, gone } = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

const DA = open(["api.js"]);
DA.headframe = { PAGE: {}, picto: () => null, drawn: () => "" };
DA.toast = () => {};
open(["headframe/parts.js"]);
const H = DA.headframe;

(async () => {
  const sent = [], ui = { m: model, editable: true, sel: { table: "risks", id: risk, preset: {} }, ctx: { key: "AAA" }, run: async (...what) => { sent.push(what); return null; } };
  const item = model.risks.find((r) => r.id === risk), form = H.form(ui, "risks", item, {});
  document.body.append(form);
  const owner = form.querySelectorAll("select").find((s) => s.dataset.key === "owner_id");
  assert.strictEqual(owner.value, String(item.owner_id), "the owner stays chosen");
  const said = owner.selectedOptions[0].textContent;
  assert.ok(said.includes(gone) && said.includes("n'est plus membre"), said);
  type(form.querySelectorAll("textarea, input").find((f) => f.value === item.cause && f.value), "Fichier copié à la main");
  form.dispatchEvent(new Event("submit", { bubbles: true }));
  await wait(5);
  assert.strictEqual(JSON.stringify(sent), JSON.stringify([["patch", "/risks/" + risk, { cause: "Fichier copié à la main" }, "Enregistré."]]));
  owner.value = "";
  form.dispatchEvent(new Event("submit", { bubbles: true }));
  await wait(5);
  assert.strictEqual(sent[1][2].owner_id, "", "somebody can still take them off");

  ui.sel = { table: "pilots", id: null, preset: {} };
  ui.draft = null;
  const marks = H.form(ui, "pilots", null, {}).querySelectorAll("[data-new]").map((n) => n.getAttribute("data-new"));
  assert.deepStrictEqual(marks.sort(), ["F0.5.0-benefits", "F0.5.0-hardware", "F0.5.0-tooling"]);
  console.log("forge_form OK");
  process.exit(0);
})().catch((err) => { console.error(err); process.exit(1); });
