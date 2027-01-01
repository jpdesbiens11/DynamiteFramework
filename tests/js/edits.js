/* CON-1: DA.edits sends the fields a person changed, with what they held when the form was opened.
     node tests/js/edits.js   (prints "edits OK" or the failures) */
const fs = require("fs"), vm = require("vm"), path = require("path"), assert = require("assert");
const source = fs.readFileSync(path.join(__dirname, "..", "..", "static/js/api.js"), "utf8");
const sandbox = { console, document: { addEventListener() {} }, location: { hash: "" }, addEventListener() {} };
sandbox.window = sandbox; vm.createContext(sandbox); vm.runInContext(source, sandbox);
const { edits } = sandbox.DA;
const plain = (x) => JSON.parse(JSON.stringify(x));

const form = { title: "Joint", rate: "1,5", status: "todo", progress: "10" };
const changed = edits(() => Object.assign({}, form), { title: "Joint", rate: 1.5, status: "todo", progress: 10 }, [["status", "progress"]]);
assert.strictEqual(changed(), null, "nothing changed: nothing sent, whatever the format of the numbers");
form.title = "Joint torique";
assert.deepStrictEqual(plain(changed()), { was: { title: "Joint" }, title: "Joint torique" });
form.progress = "80";  // a group goes whole, and only what was touched is compared
assert.deepStrictEqual(plain(changed()), { was: { title: "Joint", progress: 10 }, title: "Joint torique", progress: "80", status: "todo" });
form.extra = 1;
assert.strictEqual(plain(changed()).was.extra, null);
console.log("edits OK");
