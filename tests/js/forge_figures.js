/* 0.7.3 (D-F-054): what a screen of Forge says of its figures. An untouched number never leaves for the server (it wiped out the correction of a
   colleague), and a total says what it leaves out.
     node tests/js/forge_figures.js   (prints "forge_figures OK" or the failures) */
const fs = require("fs"), vm = require("vm"), path = require("path");

const sandbox = { console, DA: { el: (tag, attrs, ...kids) => ({ tag, attrs, kids }), headframe: { PAGE: {}, picto: () => null } } };
sandbox.window = sandbox; vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "..", "static", "js", "headframe", "parts.js"), "utf8"), sandbox);
const H = sandbox.DA.headframe, failures = [];
const check = (name, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) failures.push(name + " -> " + JSON.stringify(got)); };

/* the form shows « 2,5 » for the 2.5 of the server */
for (const [typed, kept, want] of [["2,5", 2.5, true], ["2,50", 2.5, true], ["2.5", 2.5, true], ["3", 3, true], ["1 200,5", 1200.5, true], ["", null, true], ["0", 0, true], ["6,5", 2.5, false], ["", 0, false], ["0", null, false], ["abc", 2.5, false]]) check("num " + typed + " / " + kept, H.unchanged("num", typed, kept), want);
check("int", [H.unchanged("int", "3", 3), H.unchanged("int", "4", 3)], [true, false]);
check("a text is compared as it is", [H.unchanged("text", "2,5", "2.5"), H.unchanged("text", "a", "a"), H.unchanged("long", "", null), H.unchanged(undefined, [1, 2], [1, 2])], [false, true, true, true]);

/* what a total leaves out */
check("every activity has its figures", [H.counted(4, 4), H.counted(0, 0)], [null, null]);
check("some have not", [H.counted(1, 4), H.counted(0, 4), H.counted(3, 4)], ["1 activité chiffrée sur 4", "0 activité chiffrée sur 4", "3 activités chiffrées sur 4"]);
check("tools without a price", [H.unpaid([]), H.unpaid(["O-2", "O-3"]), H.unpaid(["O-1", "O-2", "O-3", "O-4", "O-5"])], [null, "sans le coût de O-2, O-3", "sans le coût de O-1, O-2, O-3, O-4…"]);
check("nothing is said of nothing", H.lacks(null, "", undefined).length, 0);
check("one line each", H.lacks("a", null, "b").map((n) => n.kids[0]), ["a", "b"]);

/* a number that rounds to nothing has no sign */
Object.assign(sandbox.DA, { agile: {}, registerModule: () => {}, mark: () => "" });
vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "..", "static", "js", "headframe", "headframe.js"), "utf8"), sandbox);
const F = sandbox.DA.headframe, cad = { settings: { currency: "CAD" } }, plain = (text) => text.replace(/[\u00a0\u202f]/g, " ").replace("\u2212", "-");
check("no « -0 »", [-0, 0, -0.04, 0.04, -0.05, 0.05, -10, 2.5].map((v) => plain(F.signed(v))), ["0", "0", "0", "0", "-0,1", "+0,1", "-10", "+2,5"]);
check("nor in a plain number or an amount", [F.num(-0), F.num(-0.4, 0), F.num(-0.6, 0), F.money(cad, -0.3), F.money(cad, -1)].map(plain), ["0", "0", "-1", "0 $", "-1 $"]);
check("unknown stays unknown", [F.num(null), F.signed(null), F.money(cad, undefined)], ["—", "—", "—"]);

console.log(failures.length ? "FAILED\n" + failures.join("\n") : "forge_figures OK");
process.exit(failures.length ? 1 : 0);
