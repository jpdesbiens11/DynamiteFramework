/* Screens whose answers come late, are refused or are asked twice: the last choice wins, one click sends once, another account or another
   Space starts afresh, and a heavy action asks first. */
const assert = require("assert");
const { document, window, open, Event, wait } = require("./driver/mini_dom.js");

const asked = [], hash = { value: "#/dashboard" };
let answer = true;
const DA = open(["api.js"], { confirm: (q) => { asked.push(q); return answer; }, scrollTo: () => {}, scrollX: 0, scrollY: 0, URLSearchParams, File: class {},
  location: { get hash() { return hash.value; }, set hash(v) { hash.value = v; }, replace(v) { hash.value = v; } }, navigator: {}, localStorage: { getItem: () => null, setItem() {} } });
const { el } = DA, sent = [], toasts = [];
let reply = async () => ({});
["get", "post", "put", "patch", "upload"].forEach((m) => { DA.api[m] = (url, body) => { sent.push([m, url, body]); return reply(url, body, m); }; });
DA.toast = (text, kind) => toasts.push([kind, text]);
DA.t = (k) => k; DA.mark = () => null; DA.icon = () => el("i"); DA.lang = () => "fr"; DA.keyOf = (k) => k;
DA.unsaved = { renew: (n) => n.replaceChildren() };
DA.session = { user: { id: 1 }, projects: [{ key: "AAA", name: "Un" }, { key: "BBB", name: "Deux" }], modules: [] };
DA.moduleLayout = (main) => { const page = el("section"); main.append(page); return page; };
DA.spaces = { defaultKey: () => "AAA", workKey: () => "AAA", picker: () => null };
DA.changesCount = { forget() {} };
DA.modal = (_title, body) => { const box = el("div", { class: "modal" }, body); document.body.append(box); return () => box.remove(); };
open(["tools/dashboard.js", "tools/changes.js", "tools/members.js", "tools/search.js", "tools/search_page.js", "tools/audit.js"], {});

const page = () => { const main = el("main"); document.body.replaceChildren(main); return main; };
const pick = (sel, v) => { sel.value = v; sel.dispatchEvent(new Event("change", { bubbles: true })); };
const click = (n) => n.dispatchEvent(new Event("click", { bubbles: true }));
const button = (root, text) => root.querySelectorAll("button").find((b) => b.textContent === text);
const later = (ms, v) => wait(ms).then(() => v);

async function dashboard() {
  const people = [{ id: 1, display_name: "Ana" }, { id: 2, display_name: "Ben" }, { id: 3, display_name: "Cho" }];
  const board = (url) => { const id = Number((url.match(/user=(\d+)/) || [0, 0])[1]); return { me: 1, user: "Ana", people, viewing: id ? people[id - 1] : null, kpis: [], sections: [], projects: [] }; };
  reply = async (url) => later(url.includes("user=2") ? 30 : 1, board(url));
  const main = page();
  DA.coreViews.dashboard(main);
  await wait(5);
  const sel = () => main.querySelector("select.db-viewas"), title = () => main.querySelector("h1").textContent;
  pick(sel(), "2"); pick(sel(), "3");
  await wait(50);
  assert.strictEqual(title(), "Dashboard de Cho");  // not Ben, whose answer came last

  reply = async () => { throw new DA.ApiError(0, "Serveur injoignable."); };
  pick(sel(), "2");
  await wait(5);
  assert.deepStrictEqual([title(), sel().value], ["Dashboard de Cho", "3"]);  // what is shown stays, and is named right
  assert.ok(main.querySelector(".db-failed").textContent.includes("Serveur injoignable."));
  reply = async (url) => board(url);
  click(button(main, "Recommencer"));
  await wait(5);
  assert.deepStrictEqual([title(), main.querySelector(".db-failed")], ["Dashboard de Ben", null]);

  DA.session.user = { id: 4 };  // signed out, somebody else signs in
  sent.length = 0;
  DA.coreViews.dashboard(page());
  await wait(5);
  assert.strictEqual(sent[0][1], "/api/dashboard");
  reply = async () => { throw new DA.ApiError(503, "Occupé."); };
  const empty = page();
  DA.coreViews.dashboard(empty);
  await wait(5);
  assert.ok(empty.textContent.includes("Occupé.") && !empty.textContent.includes("…") && button(empty, "Recommencer"));
}

async function changes() {
  reply = async (url) => {
    const q = new URLSearchParams(url.split("?")[1]);
    return later(q.get("who") === "ADM" ? 30 : 1, { space: { key: q.get("space"), name: "" }, since: "", seen_at: null, revisions: ["revA.01"], people: ["ADM", "EDT"],
      tabs: [{ key: "agile", label: "Agile" }], new: 0, total: 1, more: false, lines: [{ ids: [1], ts: "2027-01-02T10:00:00+00:00", initials: q.get("who") || "TOUS", source: "", tab_label: "Agile",
        code: "T", title: "", href: "#/", verb: "Modification", fields: [], count: 1 }] });
  };
  const main = page();
  DA.coreViews.changes(main, ["AAA"]);
  await wait(5);
  const lists = () => main.querySelectorAll("select");
  pick(lists()[2], "ADM"); pick(lists()[2], "EDT");
  await wait(50);
  assert.deepStrictEqual([lists()[2].value, main.querySelector(".chg-who").textContent], ["EDT", "EDT"]);
  pick(lists()[0], "revA.01"); await wait(5);
  pick(lists()[1], "agile"); await wait(5);
  DA.coreViews.changes(page(), ["BBB"]);
  await wait(5);
  assert.strictEqual(sent[sent.length - 1][1], "/api/changes?space=BBB&since=visit");
}

async function members() {
  reply = async (url) => (url.endsWith("managed-projects") ? { projects: [{ id: 7, key: "AAA", name: "Un" }] } : { members: [{ id: 2, display_name: "Ben", username: "ben", role: "reader" }], candidates: [] });
  const main = page();
  await DA.coreViews.members(main, []);
  await wait(5);
  sent.length = 0; answer = false;
  click(button(main, "mem.remove"));
  assert.ok(asked.pop().includes("Ben"));
  assert.strictEqual(sent.length, 0);
  answer = true;
  click(button(main, "mem.remove"));
  assert.strictEqual(JSON.stringify(sent[0]), '["put","/api/projects/7/members/2",{"role":null}]');
  await wait(5);
}

async function search() {
  reply = async () => ({ types: { page: { group: "Pages", label: "Page" } }, results: [], counts: {}, total: 0 });
  const form = async () => { const main = page(); await DA.coreViews.search(main, ["zinc"]); return main.querySelector("form"); };
  const sendWith = async (n) => {
    const f = await form(), boxes = f.querySelectorAll("input").filter((i) => ["AAA", "BBB"].includes(i.getAttribute("value")));
    boxes.slice(0, n).forEach((b) => { b.checked = true; });
    f.dispatchEvent(new Event("submit"));
    return DA.search.apiUrl("zinc", Object.fromEntries(new URLSearchParams(hash.value.split("?")[1])));
  };
  assert.ok(!(await sendWith(2)).includes("spaces="));  // all
  assert.ok(!(await sendWith(0)).includes("spaces="));  // none = all
  assert.ok((await sendWith(1)).includes("spaces=AAA"));
}

async function observation() {
  let refuse = true;
  reply = async (url, _body, m) => {
    if (m === "get") return { kinds: { improvement: "Idée" }, priorities: { normal: "Normale" } };
    if (m === "upload" && refuse) throw new DA.ApiError(413, "Trop lourde.");
    return later(5, { item: { id: 9 } });
  };
  page();
  await DA.audit.start({ shot: { dataUrl: "", blob: {} }, description: "Un bouton" });
  const form = document.querySelector(".au-form"), count = (m) => sent.filter((s) => s[0] === m).length;
  sent.length = 0;
  form.dispatchEvent(new Event("submit")); form.dispatchEvent(new Event("submit"));  // a double click
  await wait(20);
  assert.deepStrictEqual([count("post"), count("upload")], [1, 1]);
  assert.ok(toasts.pop()[1].includes("#9"));
  refuse = false;
  form.dispatchEvent(new Event("submit"));
  await wait(20);
  assert.deepStrictEqual([count("post"), count("upload"), document.querySelector(".au-form")], [1, 2, null]);
}

(async () => {
  for (const part of [dashboard, changes, members, search, observation]) await part();
  console.log("screen answers OK");
  process.exit(0);
})().catch((err) => { console.error(err); process.exit(1); });
