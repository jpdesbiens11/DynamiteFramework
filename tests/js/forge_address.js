/* The address of Forge (0.5.0, D-F-034): api.js alone. Prints its table, for the test that compares it with core/address.py. */
const assert = require("assert"), fs = require("fs"), path = require("path"), vm = require("vm");

const file = path.join(__dirname, "..", "..", "static", "js", "api.js");
const page = { console, setTimeout, fetch: async () => null };
page.window = page;
vm.runInContext(fs.readFileSync(file, "utf8"), vm.createContext(page), { filename: file });
const { movedAddress, addressOf, keyOf } = page.DA;

for (const [before, now] of [
  ["#/headframe", "#/forge"], ["#/headframe/DEMO", "#/forge/DEMO"], ["#/headframe/DEMO/risks", "#/forge/DEMO/risks"],
  ["#/headframe/DEMO/compare/7?x=1", "#/forge/DEMO/compare/7?x=1"], ["#headframe/DEMO", "#/forge/DEMO"], ["#/headframe?x", "#/forge?x"],
  ["#/forge/DEMO", ""], ["#/headframes/DEMO", ""], ["#/dynamite/DEMO/headframe", ""], ["#/help/headframe", ""], ["#/diamond/DEMO/ftree", ""],
  ["#/constructor", ""], ["#/toString/x", ""], ["", ""], ["#/", ""], [undefined, ""],
]) assert.strictEqual(movedAddress(before), now, String(before));
assert.deepStrictEqual([addressOf("headframe"), addressOf("diamond"), keyOf("forge"), keyOf("headframe"), keyOf("agile"), keyOf("")],
  ["forge", "diamond", "headframe", "headframe", "agile", ""]);
const table = /const ADDRESS = \{([^}]*)\}/.exec(fs.readFileSync(file, "utf8"))[1];
console.log(JSON.stringify(Object.fromEntries(table.split(",").map((pair) => pair.split(":").map((w) => w.trim().replace(/"/g, ""))).filter(([key]) => key !== "__proto__"))));
