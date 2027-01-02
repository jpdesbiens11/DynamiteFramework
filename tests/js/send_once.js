/* A double click writes once: the same write again, while the first has not answered, is the first. api.js, with a fetch that answers when told. */
const assert = require("assert"), fs = require("fs"), path = require("path"), vm = require("vm");

const file = path.join(__dirname, "..", "..", "static", "js", "api.js");
const sent = [];
const page = { console, setTimeout, fetch: (url, opts) => new Promise((done) => sent.push({ url, method: opts.method, done: (status, body) => done({ ok: status < 400, status,
  headers: { get: () => "application/json" }, text: async () => JSON.stringify(body), json: async () => body }) })) };
page.window = page;
vm.runInContext(fs.readFileSync(file, "utf8"), vm.createContext(page), { filename: file });
const api = page.DA.api, next = async () => { for (let i = 0; i < 5; i += 1) await null; };

(async () => {
  const two = [api.post("/risks", { title: "Un" }), api.post("/risks", { title: "Un" })];
  await next();
  assert.strictEqual(sent.length, 1, "two clicks, one demand");
  sent[0].done(200, { created: 7 });
  assert.deepStrictEqual((await Promise.all(two)).map((r) => r.created), [7, 7]);
  api.post("/risks", { title: "Un" });
  await next();
  assert.strictEqual(sent.length, 2, "once answered, the same again is a new one");

  api.post("/risks", { title: "Deux" }); api.put("/risks", { title: "Deux" }); api.get("/risks"); api.get("/risks");
  await next();
  assert.strictEqual(sent.length, 6, "another text, another method and a reading are sent");

  api.patch("/c", { on: 1 }); api.patch("/c", { on: 0 }); api.patch("/c", { on: 1 });
  await next();
  assert.strictEqual(sent.length, 9, "a value put back is sent");

  api.post("/steps/1/move", { direction: "up" }); api.post("/steps/1/move", { direction: "up" });
  await next();
  assert.strictEqual(sent.length, 11, "« up » twice moves twice");

  const refused = [api.post("/x", {}), api.post("/x", {})].map((p) => p.catch((err) => err.status));
  await next();
  sent[11].done(409, { error: "Déjà pris." });
  assert.deepStrictEqual([sent.length, await Promise.all(refused)], [12, [409, 409]]);
  api.post("/x", {});
  await next();
  assert.strictEqual(sent.length, 13, "after a refusal one tries again");
  console.log("send_once OK");
  process.exit(0);
})().catch((err) => { console.error(err); process.exit(1); });
