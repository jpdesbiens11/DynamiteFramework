/* What the export of the hours takes when nobody touches a box: every claimable line and every Space that has hours.
     node tests/js/timesheet_export.js   (prints "timesheet_export OK" or the failures) */
const fs = require("fs"), vm = require("vm"), path = require("path");

const el = (tag, attrs, ...kids) => {
  const node = { tag, attrs: attrs || {}, kids: kids.flat(Infinity), dataset: {}, listeners: {}, style: {}, textContent: "",
    checked: !!(attrs && attrs.checked), value: attrs && attrs.value, setAttribute(k, v) { this.attrs[k] = v; }, getAttribute(k) { return this.attrs[k]; },
    addEventListener(type, fn) { this.listeners[type] = fn; }, querySelector(t) { return this.kids.find((k) => k && k.tag === t); } };
  return node;
};
const store = {};
const sandbox = { console, DA: { el }, localStorage: { getItem: (k) => store[k] || null, setItem: (k, v) => { store[k] = v; } } };
sandbox.window = sandbox; vm.createContext(sandbox);
for (const f of ["fold.js", "manage.js"]) vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "..", "static/js/timesheet", f), "utf8"), sandbox);
const failures = [];
const check = (name, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) failures.push(name + " -> " + JSON.stringify(got)); };
const texts = (n) => (n && n.kids ? n.kids.map(texts).join(" ") : typeof n === "string" ? n : "");
const boxOf = (n, value) => (n && n.tag === "input" && n.value === value ? n : ((n && n.kids) || []).map((k) => boxOf(k, value)).find(Boolean));

const data = {
  meta: { task_sets: { s: { label: "Programme", tasks: [{ key: "T-01", label: "Essais", active: false }, { key: "T-02", label: "Conception" },
    { key: "INT-VAC", label: "Vacances", claimable: false }] } } },
  projects: [{ key: "AAA", name: "Fini", is_archived: 1, hours: 8 }, { key: "BBB", name: "En cours", is_archived: 0, hours: 5 },
    { key: "OLD", name: "Jamais servi", is_archived: 1, hours: 0 }],
};
const picker = sandbox.DA.timesheet.budgetPicker(data, () => {});
check("a line closed during the month is still claimed", picker.selection(), { ok: true, tasks: "T-01,T-02", projects: "" });
boxOf(picker.node, "BBB").checked = false;
check("an archived Space that has hours keeps its own box", picker.selection().projects, "AAA");
check("and says it is archived", /Fini\s+\(archivé\)/.test(texts(picker.node)), true);
check("an archived Space without hours is not offered", boxOf(picker.node, "OLD") === undefined, true);

console.log(failures.length ? "FAILURES\n" + failures.join("\n") : "timesheet_export OK");
process.exit(failures.length ? 1 : 0);
