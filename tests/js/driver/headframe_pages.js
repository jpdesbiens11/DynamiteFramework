/* 0.4.0 (D-F-033): every page of Headframe is drawn with models of the server, without a browser. The screen is a stub that accepts anything, so only
   the code of the pages can fail: a list read with another shape, a field that an empty Space does not have.
     node tests/js/driver/headframe_pages.js FILE   (run by tests/test_headframe_site.py)   FILE: {scripts: [paths], spaces: [{key, model, deck}]}; prints {failures, pages, walk} */
const fs = require("fs"), vm = require("vm"), path = require("path");
const { scripts, spaces } = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

const anything = () => new Proxy(function () {}, {
  get: (at, k) => (k in at && k !== "name" && k !== "length" ? at[k] : k === Symbol.toPrimitive ? () => "" : k === Symbol.iterator ? function* () {} : k === "then" ? undefined : anything()),
  set: (at, k, v) => { at[k] = v; return true; }, apply: anything, construct: anything });
const links = [];
const el = (tag, attrs, ...kids) => {
  if (tag === "a") links.push([attrs.class || "", attrs.href, kids.flat(9).filter((k) => typeof k === "string").join(" ")]);
  return anything();
};
const A = { views: {}, pageHead: anything, canEdit: () => true, render() {} };
const own = { el, agile: A, registerModule() {}, keepScroll: (draw) => draw(), lang: () => "fr", api: { get: null } };
const DA = new Proxy(own, { get: (at, k) => (k in at || k === "headframe" ? at[k] : anything()), set: (at, k, v) => { at[k] = v; return true; } });
const timers = [];
const sandbox = { console, DA, document: anything(), location: { hash: "" }, history: anything(), localStorage: anything(), navigator: anything(), URL, Intl,
  setTimeout: (run) => { timers.push(run); }, clearTimeout() {}, requestAnimationFrame: (run) => { timers.push(run); }, addEventListener() {}, matchMedia: anything, getComputedStyle: anything };
sandbox.window = sandbox; vm.createContext(sandbox);
scripts.forEach((file) => vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "..", "..", "static", file), "utf8"), sandbox, { filename: file }));

(async () => {
  const failures = [], walk = {};
  for (const space of spaces) {
    own.api.get = async (url) => (/strategy/.test(url) ? space.deck : space.model);
    for (const view of Object.keys(A.views)) {
      links.length = 0;
      try {
        await A.views[view](anything(), { key: space.key, pid: 1, arg: "" });
        for (let turn = 0; turn < 5; turn += 1) { await null; timers.splice(0).forEach((run) => run()); await new Promise((r) => setImmediate(r)); }
      } catch (err) { failures.push(space.key + " " + view + ": " + String(err.stack).split("\n").slice(0, 3).join(" ")); }
      walk[view] = links.filter(([cls]) => cls.startsWith("hf-walk-")).slice(-2).map(([, href]) => href.split("/").pop());  // the last drawing
    }
  }
  console.log(JSON.stringify({ failures, pages: Object.keys(A.views), walk }));
})();
