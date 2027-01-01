/* The Space a tab opens on (0.6.2, D-F-049): spaces.js alone, with a browser tab's memory. */
const assert = require("assert"), fs = require("fs"), path = require("path"), vm = require("vm");

const file = path.join(__dirname, "..", "..", "static", "js", "tools", "spaces.js");

/* A browser tab: go(address) visits a page, open(tab) clicks a tab and says where it lands ("" : the list of Spaces). */
function tab(keys, { star = "", memory = {}, broken = false } = {}) {
  const heard = [], store = { getItem: (k) => (k in memory ? memory[k] : null), setItem: (k, v) => { memory[k] = String(v); } };
  const fail = () => { throw new Error("private mode"); };
  const page = { console, location: { hash: "", replace(address) { page.location.hash = address; } }, sessionStorage: broken ? { getItem: fail, setItem: fail } : store,
    addEventListener: (name, run) => heard.push(run), dispatchEvent: () => heard.forEach((run) => run()),
    DA: { api: {}, el: () => null, toast: () => null, addressOf: (m) => (m === "headframe" ? "forge" : m),
      session: { prefs: { default_space: star }, projects: keys.map((key) => ({ key, name: key })) } } };
  page.window = page;
  vm.runInContext(fs.readFileSync(file, "utf8"), vm.createContext(page), { filename: file });
  return { memory, spaces: page.DA.spaces, session: page.DA.session,
    go(address) { page.location.hash = address; heard.forEach((run) => run()); },
    open(name) { page.location.hash = "#/" + name; return page.DA.spaces.enter(name, [], (k) => "#/" + name + "/" + k) ? page.location.hash : ""; } };
}

let t = tab(["DEMO"]);  // a new site: the example is the only Space
assert.strictEqual(t.open("diamond"), "", "nothing opened yet: the list");
t.go("#/forge/DEMO/overview");
for (const name of ["diamond", "goldmine", "agile", "exploration", "dynamite", "testing", "forge"]) assert.strictEqual(t.open(name), "#/" + name + "/DEMO", name);
assert.strictEqual(t.spaces.workKey(), "", "DEMO is never the Space one works in");
assert.strictEqual(t.spaces.enter("diamond", ["spaces"], String), false, "« Tous les Spaces » still shows the list");

t = tab(["DEMO", "ACME", "TRAINING"]);  // a Space of one's own wins, whichever was opened first
t.go("#/forge/DEMO/overview"); t.go("#/forge/ACME/tree"); assert.strictEqual(t.open("diamond"), "#/diamond/ACME");
t.go("#/dynamite/DEMO/page/1"); assert.strictEqual(t.open("diamond"), "#/diamond/ACME", "a page of the help does not take one away from one's work");
t = tab(["DEMO", "ACME"], { star: "ACME" }); t.go("#/forge/DEMO/overview"); assert.strictEqual(t.open("diamond"), "#/diamond/ACME", "the star first");
t = tab(["DEMO", "ACME"], { star: "DEMO" }); t.go("#/forge/ACME/tree"); assert.strictEqual(t.open("diamond"), "#/diamond/DEMO", "the star first, DEMO too");

t = tab(["DEMO", "TRAINING", "TESTING"]);  // the other common Spaces are still never followed
t.go("#/dynamite/TRAINING/page/3"); t.go("#/testing/TESTING"); assert.strictEqual(t.open("diamond"), "");
t = tab(["ACME"], { memory: { "da.visitedDemo": "DEMO" } }); assert.strictEqual(t.open("diamond"), "", "DEMO hidden or withdrawn: the list");
t = tab(["DEMO"], { broken: true }); t.go("#/forge/DEMO/overview"); assert.strictEqual(t.open("diamond"), "", "no memory in the browser: the list, no error");
console.log("space_follow.js: ok");
