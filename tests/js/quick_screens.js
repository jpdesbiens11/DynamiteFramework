/* What a screen shows when actions follow each other faster than the server answers, or when it refuses one: the real screens on a small page.
   The answers come in the order the test chooses, in Montreal: the day is the one of the person, not of Greenwich. */
process.env.TZ = "America/Toronto";
const assert = require("assert");
const { page, document, window, open, Event, wait } = require("./driver/mini_dom.js");

const Node = page.Node;
Node.prototype.replaceWith = function (other) {  // as Chromium: the other node is in place, then the field leaves and is blurred
  const into = this.parentNode;
  if (!into) return;
  other.remove();
  other.parentNode = into;
  into.childNodes.splice(into.childNodes.indexOf(this), 0, other);
  into.removeChild(this);
};
const flat = Node.prototype.querySelectorAll;
Node.prototype.querySelectorAll = function (what) {  // « a b » too: inside one another
  return what.split(",").flatMap((one) => one.trim().split(/\s+/).reduce((roots, part) => [...new Set(roots.flatMap((r) => flat.call(r, part)))], [this]));
};
const Element = Object.getPrototypeOf(document.body);
Object.defineProperty(Element, "style", { get() { return this.styles || (this.styles = { setProperty() {} }); } });
Object.defineProperty(Element, "dataset", { get() { return this.data || (this.data = {}); } });

document.getElementById = (id) => document.all().find((n) => n.nodeType === 1 && n.getAttribute("id") === id) || null;

const calls = [], held = [];
let hold = false, reply = () => [200, {}];
const DA = open(["api.js", "tools/unsaved.js"], { confirm: () => true, location: { hash: "#/a", replace() {} }, history: { pushState() {} }, URLSearchParams,
  fetch: async (url, o) => {
    const method = (o && o.method) || "GET", body = o && o.body ? JSON.parse(o.body) : null;
    calls.push([method, url, body]);
    const turn = hold ? new Promise((go) => held.push({ url, go })) : null, [status, json] = reply(method, url, body);
    if (turn) await turn;
    return { ok: status < 400, status, headers: { get: () => "application/json" }, text: async () => JSON.stringify(json), json: async () => json };
  } });
const load = (...files) => open(files);
const { el } = DA;
DA.session = Object.assign(DA.session || {}, { user: { id: 1, is_admin: true }, projects: [] });
DA.lang = DA.lang || (() => "fr");
DA.pageIcon = DA.pageIcon || (() => el("span"));
DA.keepScroll = DA.keepScroll || ((draw) => draw());
DA.adminNav = DA.adminNav || (() => null);
const main = el("main");
document.body.append(main);
const fresh = () => { DA.unsaved.forget(null); const p = el("section"); DA.clear(main); main.append(p); calls.length = 0; held.length = 0; hold = false; return p; };
const named = (root, label) => root.querySelectorAll("select,input,textarea").find((n) => n.getAttribute("aria-label") === label);
const change = (node, value) => { if (typeof value === "boolean") node.checked = value; else node.value = value; node.dispatchEvent(new Event("change", { bubbles: true })); };
const key = (node, k) => node.dispatchEvent(new Event("keydown", { bubbles: true, key: k }));
const rest = () => wait(20);

const meta = { role: "admin", project: { id: 9, key: "AAA", name: "Essai", role: "admin" }, blocks: [], enabled: true, key: "AAA", members: [], sprints: [], versions: [{ id: 5, name: "v1", is_released: 0 }], transitions: [], custom_fields: [],
  labels: [{ id: 6, name: "urgent", color_key: "blue", uses: 1 }], statuses: [{ id: 1, workflow_id: 1, name: "To Do", category: "todo", is_initial: 1 }],
  workflows: [{ id: 1, name: "Simple", controls: {}, lost_controls: {} }, { id: 2, name: "Autre", controls: {}, lost_controls: {} }],
  types: [{ id: 3, name: "Task", icon_key: "task", workflow_id: 1, is_requirement: 0 }] };
const ctx = () => ({ key: "AAA", pid: 9, role: "admin", meta: JSON.parse(JSON.stringify(meta)), module: "agile", arg: "1", view: "x", shell: { home: "board", module: "agile" }, main: el("div"), refresh() { ctx.refreshed = (ctx.refreshed || 0) + 1; } });

const failures = [], check = async (what, run) => { try { await run(); } catch (err) { failures.push(what + ": " + String(err.stack).split("\n").slice(0, 4).join(" ")); } };
process.on("uncaughtException", (err) => failures.push(String(err.stack)));
process.on("unhandledRejection", (err) => failures.push(String(err && err.stack)));

(async () => {
  load("agile/agile.js", "agile/activity.js", "agile/issue.js", "agile/board.js", "agile/settings.js", "agile/goldmine.js", "agile/changes.js", "agile/pugh.js", "agile/qa.js");
  const A = DA.agile, V = A.views;

  // two drawings asked at once: one page, not two
  for (const view of ["goldmine", "changes"]) await check(view + " drawn twice", async () => {
    const p = fresh();
    reply = () => [200, { enabled: false }];
    await V[view](p, ctx());
    const alone = p.textContent;
    await Promise.all([V[view](p, ctx()), V[view](p, ctx())]);
    assert.strictEqual(p.textContent, alone, view);
  });

  // the timesheets to approve: the list shows what the filter says, whatever the order of the answers
  load("timesheet/manage.js");
  await check("approvals", async () => {
    const p = fresh();
    reply = (m, url) => [200, { weeks: [], meta: {}, cut_at: /approved/.test(url) ? 222 : 111 }];
    await DA.timesheet.approvalView(p, () => {});
    const filter = named(p, "Status"), holder = p.querySelector(".tt-approvals");
    hold = true;
    change(filter, "returned"); change(filter, "approved");
    const [late, last] = held;
    last.go(); await rest();
    late.go(); await rest();
    assert.strictEqual(holder.querySelectorAll(".empty").length, 1);
    assert.ok(holder.textContent.includes("222") && !holder.textContent.includes("111"), holder.textContent);
  });

  // the list of tickets: same thing
  await check("ticket list", async () => {
    const p = fresh(), ticket = (title) => ({ number: 1, key: "AAA-1", title, type_name: "Task", icon_key: "task", status_name: "To Do", status_category: "todo", priority: "medium", labels: [], updated_at: "2027-01-01T00:00:00Z" });
    reply = (m, url) => [200, { issues: [ticket(/category=done/.test(url) ? "Terminé hier" : "Tous les tickets")] }];
    await V.issues(p, ctx());
    await rest();
    hold = true;
    change(named(p, "Status"), "cat:done"); change(named(p, "Status"), "");
    const [late, last] = held;
    last.go(); await rest();
    late.go(); await rest();
    assert.ok(p.textContent.includes("Tous les tickets") && !p.textContent.includes("Terminé hier"));
  });

  // a ticket: two fields saved one after the other leave one ticket; Escape in the title writes nothing, Enter writes once
  await check("ticket", async () => {
    const p = fresh(), c = ctx();
    const issue = { id: 1, number: 1, key: "AAA-1", title: "Ancien titre", description: "", can_edit: true, type_id: 3, type_name: "Task", icon_key: "task", status_id: 1, status_name: "To Do",
      status_category: "todo", priority: "medium", children: [], links: [], comments: [], history: [], labels: [], attachments: [], worklogs: [], transitions: [], watchers: [], activity: [],
      created_at: "2027-01-01", updated_at: "2027-01-01" };
    reply = (m, url) => (/\/issues\/1$/.test(url) ? [200, { issue }] : [200, {}]);
    await V.issue(p, c);
    const copies = () => p.querySelectorAll(".ag-issue").length, title = () => p.querySelector(".ag-issue-title"), writes = () => calls.filter((x) => x[0] === "PATCH");
    assert.strictEqual(copies(), 1);
    title().dispatchEvent(new Event("click", { bubbles: true }));
    let input = named(p, "Title");
    input.value = "Autre titre";
    key(input, "Escape"); await rest();
    assert.deepStrictEqual([writes().length, title().textContent, named(p, "Title")], [0, "Ancien titre", undefined]);
    title().dispatchEvent(new Event("click", { bubbles: true }));
    input = named(p, "Title");
    input.value = "Nouveau titre";
    key(input, "Enter"); input.dispatchEvent(new Event("blur")); await rest();
    assert.deepStrictEqual(writes().map((x) => x[2].title), ["Nouveau titre"]);

    await rest();
    issue.title = "Nouveau titre";
    hold = true; held.length = 0;
    const priority = named(p, "Priority");
    change(priority, "high"); change(named(p, "Points"), "3");
    while (held.length) { held.splice(0).forEach((h) => h.go()); await rest(); }
    assert.strictEqual(copies(), 1);
    hold = false;
  });

  // a choice refused: the field shows again what is recorded
  await check("settings", async () => {
    const p = fresh(), c = ctx();
    V.settings(p, c);
    reply = () => [409, { error: "Non." }];
    const wf = named(p, "Workflow"), rename = named(p, "Nom"), sent = named(p, "Livrée"), req = named(p, "Requirement"), color = named(p, "Couleur");
    const was = [wf.value, rename.value, sent.checked, req.checked, color.value];
    change(wf, "2"); change(rename, "Autre nom"); change(sent, true); change(req, true); change(color, "red");
    await rest();
    assert.deepStrictEqual([wf.value, rename.value, sent.checked, req.checked, color.value], was);
    assert.strictEqual(ctx.refreshed, undefined);
    reply = () => [200, {}];
    change(wf, "2"); await rest();
    assert.deepStrictEqual([wf.value, ctx.refreshed], ["2", 1]);
  });

  // the result of a test in a plan: the recorded choices come back, the justification being written stays
  await check("test result", async () => {
    const p = fresh();
    DA.testing = { api: (x) => x, href: (x) => "#/" + x, evidenceBlock: () => null, criterion: () => null };
    load("testing/testing_bundles.js");
    const plan = { status: "results", blockers: [], evidence: [{ id: 3, name: "photo" }], result_labels: { passed: "Passed", failed: "Failed" }, test_rows: [{ test_id: "TST-1", title: "Chute" }],
      bundles: [{ id: 2, proto: "P1", serial: "", note: "", results: {} }] };
    p.append(DA.testing.execution(plan, "PLAN-1", () => { throw new Error("nothing was saved"); }));
    reply = () => [403, { error: "Non." }];
    const result = named(p, "Résultat TST-1"), note = named(p, "Note TST-1"), proof = p.querySelector(".tb-ev").querySelector("input");
    note.value = "Fissure au coin";
    change(result, "failed"); await rest();
    assert.deepStrictEqual([result.value, note.value], ["", "Fissure au coin"]);
    proof.checked = true;
    calls.length = 0;
    for (const h of proof.heard) h.run.call(proof, { target: proof });
    await rest();
    assert.deepStrictEqual([calls.length, calls[0][2].evidence, proof.checked, note.value], [1, [3], false, "Fissure au coin"]);
  });

  // the wave of a step in Forge
  await check("wave", async () => {
    const p = fresh(), nodes = (a) => a.flat(9).filter((n) => n instanceof Node);
    let spec = null;
    DA.headframe = new Proxy({ page: (name, what) => { spec = what; }, table: (heads, rows) => el("table", null, rows), rowOpen: (tr) => tr, guarded: (ui, n) => n },
      { get: (at, k) => at[k] || ((...a) => el("span", null, nodes(a))) });
    load("headframe/priorities.js");
    const step = { id: 1, code: "E-1", number: 1, name: "Saisie", area: "RH", priority: 1, value: 1, effort: 1, parts: {}, hours_year: 1, money_year: 1, wave_id: null, tools_unpriced: [] };
    const ui = { ctx: {}, editable: true, memo: {}, open() {}, redraw() {}, run: async () => null,
      m: { steps: [step], areas: [], pilots: [], settings: {}, labels: { efforts: {} }, waves: [{ id: 4, code: "V-1", number: 1, position: 1, status: "planned", steps: [], open_risks: [] }] } };
    p.append(...nodes([spec.draw(ui)]));
    const pick = named(p, "Vague de E-1");
    change(pick, "4"); await rest();
    assert.strictEqual(pick.value, "");
    ui.run = async () => ui.m;
    change(pick, "4"); await rest();
    assert.strictEqual(pick.value, "4");
  });

  // the questions: the day of the person, and a refused choice
  await check("questions", async () => {
    const RealDate = Date, evening = RealDate.parse("2027-03-02T01:30:00Z");  // 20:30 on 1 March in Montreal
    page.Date = window.Date = class extends RealDate { constructor(...a) { super(...(a.length ? a : [evening])); } static now() { return evening; } };
    const p = fresh(), c = ctx();
    const q = { id: 4, ref: "Q-1", number: 2, req_key: "AAA-2", req_title: "Masse", direction: "team", status: "open", waiting_on: "client", due_date: "2027-03-01", question: "?", events: [], owner_id: null, blocking: 0 };
    reply = () => [200, { can_edit: true, questions: [q], items: [q], qa: [q], counts: { team: 0, client: 1, open: 1, answered: 0, closed: 0, blocking: 0, all: 1 }, members: [{ id: 1, display_name: "Ana" }], requirements: [] }];
    await V.qa(p, c);
    const due = p.querySelector(".qa-due");
    assert.ok(due && !due.classList.contains("qa-late"), "due today is not late in the evening");
    reply = () => [409, { error: "Non." }];
    const owner = named(p, "Assignee (équipe)"), box = p.querySelector(".qa-block-toggle").querySelector("input");
    change(owner, "1"); change(box, true); await rest();
    assert.deepStrictEqual([owner.value, box.checked], ["", false]);
    page.Date = window.Date = RealDate;
  });

  // a Pugh matrix: the keyboard stays on the cell just rated; another reference is another round
  await check("pugh", async () => {
    const p = fresh(), c = ctx();
    const concepts = [{ id: 1, name: "A" }, { id: 2, name: "B" }, { id: 3, name: "C" }], t = (rank) => ({ plus: 0, same: 0, minus: 0, net: 0, rated: 0, rank });
    const criteria = [{ id: 7, number: 1, key: "AAA-1", kind: "need", statement: "x", title: "x", group: "g" }];
    const data = (scores) => ({ matrix: { id: 8, title: "M", round: 1, status: "draft", datum_id: 1, rationale: "", decision_note: "" }, rounds: [], concepts, criteria, scores,
      totals: { 1: t(1), 2: t(1), 3: t(null) }, requirements: [], labels: { lifecycle: {}, category: {}, categories: {}, kinds: {} }, candidates: [] });
    reply = (m, url, body) => [200, data(body && body.score ? [{ criterion_id: 7, concept_id: body.concept_id, score: body.score, note: "" }] : [])];
    c.arg = "8";
    await V.pugh(p, c);
    const cell = () => p.querySelector('[data-cell="7:2"]');
    cell().focus();
    change(cell(), "+"); await rest();
    assert.strictEqual(document.activeElement, cell());
    assert.ok(p.textContent.includes("—"));
    const datum = named(p, "Référence (datum)");
    calls.length = 0;
    change(datum, "2"); await rest();
    assert.deepStrictEqual([calls.length, datum.value], [0, "1"]);
    const dialog = document.querySelectorAll(".modal").pop();
    assert.ok(dialog && dialog.querySelectorAll("select").some((s) => s.value === "2"));
  });
  failures.forEach((f) => console.error(f));
  process.exit(failures.length ? 1 : 0);
})().catch((err) => { console.error(err); process.exit(1); });
