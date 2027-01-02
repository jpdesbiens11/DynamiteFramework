/* The scripts of the platform start, in a page that accepts anything: an error in the first lines of a script leaves the screen empty for everybody.
     node tests/js/driver/screens_load.js FILE   (run by tests/test_screens_load.py)   FILE: {name of a page: [its scripts, in order]}; prints {failures} */
const fs = require("fs"), vm = require("vm"), path = require("path");
const ROOT = path.join(__dirname, "..", "..", "..", "static"), pages = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

const anything = () => new Proxy(function () {}, {
  get: (at, k) => (k in at && k !== "name" && k !== "length" ? at[k] : k === Symbol.toPrimitive ? () => "" : k === Symbol.iterator ? function* () {} : k === "then" ? undefined : anything()),
  set: (at, k, v) => { at[k] = v; return true; }, apply: anything, construct: anything });
const nothing = () => {}, store = { getItem: () => null, setItem: nothing, removeItem: nothing };
function page() {
  const sandbox = { console: { log: nothing, info: nothing, warn: nothing, error: nothing }, location: { hash: "", pathname: "/", search: "", origin: "" }, localStorage: store, sessionStorage: store,
    URL, URLSearchParams, Intl, TextEncoder, TextDecoder, performance: { now: () => 0 }, fetch: () => new Promise(nothing) };
  for (const name of ["setTimeout", "clearTimeout", "setInterval", "clearInterval", "requestAnimationFrame", "addEventListener", "removeEventListener"]) sandbox[name] = nothing;
  for (const name of ["document", "history", "navigator", "matchMedia", "getComputedStyle", "MutationObserver", "ResizeObserver", "IntersectionObserver", "Event", "CustomEvent", "HTMLElement", "Node",
    "Element", "Image", "FormData", "Blob", "FileReader", "crypto", "CSS", "NodeFilter"]) sandbox[name] = anything();
  sandbox.window = sandbox.self = sandbox;
  return vm.createContext(sandbox);
}

const failures = [], read = {};
for (const [name, scripts] of Object.entries(pages)) {
  const sandbox = page();
  for (const file of scripts) {
    try { vm.runInContext(read[file] = read[file] || fs.readFileSync(path.join(ROOT, file), "utf8"), sandbox, { filename: file }); } catch (err) { failures.push(name + " " + file + ": " + String(err).slice(0, 200)); }
  }
}
console.log(JSON.stringify({ failures }));
