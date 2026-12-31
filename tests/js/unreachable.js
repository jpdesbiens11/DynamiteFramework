/* What a page says when the answer does not come from the platform: api.js, with a fetch that answers in its place. */
const assert = require("assert"), fs = require("fs"), path = require("path"), vm = require("vm");

const file = path.join(__dirname, "..", "..", "static", "js", "api.js");
let answer;
const page = { console, setTimeout, fetch: async () => answer() };
page.window = page;
vm.runInContext(fs.readFileSync(file, "utf8"), vm.createContext(page), { filename: file });
const DA = page.DA;

const reply = (status, text) => ({ ok: status < 400, status, headers: { get: () => (text[0] === "{" ? "application/json" : "text/html") },
  text: async () => text, json: async () => JSON.parse(text) });
const said = async (make) => {
  answer = make;
  try { await DA.api.get("/api/projects"); } catch (err) { return [err.status, err.message]; }
  return null;
};

(async () => {
  let [status, message] = await said(() => { throw new TypeError("Failed to fetch"); });
  assert.strictEqual(status, 0);
  assert.match(message, /^Serveur injoignable\. Correctif : ouvrez cette adresse dans un autre onglet/);
  [status, message] = await said(() => reply(502, "<h1>Bad gateway</h1>"));
  assert.strictEqual(status, 502);
  assert.match(message, /^Serveur injoignable \(502\)\. Correctif : /);
  const refusal = "Déjà pris. Correctif : un autre nom.";
  assert.deepStrictEqual(await said(() => reply(409, JSON.stringify({ error: refusal }))), [409, refusal]);
  assert.deepStrictEqual(await said(() => reply(200, "<h1>This machine is stopped</h1>")), [0, DA.unreachable().message]);
  assert.strictEqual(await said(() => reply(200, '{"projects": []}')), null);
  const folder = path.join(__dirname, "..", "..", "static", "i18n");
  const words = Object.assign({}, ...fs.readdirSync(folder).filter((n) => /^en_\d+\.json$/.test(n))
    .map((n) => JSON.parse(fs.readFileSync(path.join(folder, n), "utf8"))));
  for (const text of [DA.unreachable().message, DA.unreachable(502).message.replace("502", "#")]) assert.ok(words[text], text);
  console.log("unreachable OK");
})().catch((err) => { console.error(err); process.exit(1); });
