/* JSB-2: a decision is about the step on screen, one click = one decision. Run by tests/test_update_review_js.py. */
const assert = require("assert");
const path = require("path");
const tick = () => new Promise((r) => setTimeout(r, 0));
function node(tag, attrs, kids) {
  const n = { tag, attrs: attrs || {}, kids: [], disabled: false, append(...k) { this.kids.push(...k.flat(9).filter(Boolean)); }, addEventListener() {}, focus() {},
    all(t) { return this.kids.flatMap((k) => (k.all ? (k.tag === t ? [k] : []).concat(k.all(t)) : [])); }, querySelectorAll(t) { return this.all(t); } };
  n.append(...(kids || []));
  return n;
}
const sent = [];
const waiting = [];
global.window = global;
global.DA = { el: (t, a, ...k) => node(t, a, k), clear: (n) => { n.kids = []; }, toast() {}, badge: () => node("b"), table: () => node("table"),
  api: {
    get: (url) => new Promise((ok) => waiting.push([url, () => { const n = Number(url.split("/").pop()); ok({ step: { n, title: "T" + n, status: "pending", kind: "x" }, total: 3, files: [] }); }])),
    post: async (url, body) => { sent.push([url, body.decision]); const done = sent.length; await tick();
      return { approved: done, total: 3, steps: [1, 2, 3].map((n) => ({ n, title: "T" + n, status: n <= done ? "approved" : "pending" })) }; } } };
require(path.join(__dirname, "..", "..", "static", "js", "admin_update_review.js"));
const box = node("div");
const summary = { approved: 0, total: 3, steps: [1, 2, 3].map((n) => ({ n, title: "T" + n, status: "pending" })) };
DA.updateReview.show(box, { base: "/r", summary });
const label = (b) => b.kids.join("");
const approve = () => box.all("button").find((b) => label(b) === "Approuver cette étape");
const nav = (n) => box.all("button").filter((b) => b.attrs.class.startsWith("up-nav-btn"))[n - 1];
(async () => {
  nav(3).attrs.onclick();                  // step 3 asked while step 1 is loading; the answers come in the wrong order
  waiting.pop()[1](); await tick();
  waiting.pop()[1](); await tick();
  assert(JSON.stringify(box.all("h3")[0].kids).includes("T3"), "the late answer of step 1 must not replace step 3");
  approve().attrs.onclick();
  approve().attrs.onclick();               // double click
  await tick(); await tick();
  while (waiting.length) { waiting.pop()[1](); await tick(); }
  if (approve()) approve().attrs.onclick();   // second click falls on the next step, just drawn
  await tick();
  assert.deepStrictEqual(sent, [["/r/3", "approve"]]);
  console.log("ok");
  process.exit(0);
})().catch((e) => { console.error(e.message); process.exit(1); });
