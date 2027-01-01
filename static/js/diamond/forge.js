/* Diamond · the version in co-intelligence of a function (Dynamite Framework 0.6.0, D-F-037, JP: « Relier Diamond à Forge »). The one screen of
   Diamond that does not come from DynamiteAgile. In the panel of a function, in the tree and in the functional structure, a button makes its version
   at the building site; then the two stand side by side: hours, delay and money, estimated, measured, proven. The box carries the code of the version.
   Everything is read from Forge and nothing is kept here: if Forge refuses, the page is what it was before.
     D.forge.block(state, f, editable) -> the block of the panel, filled when the answer comes
     D.forge.marks(holder, state)      -> the codes on the boxes just drawn */
(function () {
  "use strict";

  const { api, el, clear, field, toast } = DA;
  const D = DA.diamond;
  const KINDS = { processes: "Les processus", steps: "Les étapes", activities: "Les activités" };
  const base = (state) => "/api/headframe/p/" + state.ctx.pid + "/diamond";
  const forge = (state, path) => "#/" + DA.addressOf("headframe") + "/" + state.ctx.key + "/" + path;
  const known = (v) => v !== null && v !== undefined;
  const locale = () => (DA.lang && DA.lang() === "en" ? "en-CA" : "fr-CA");
  const num = (v, digits) => (known(v) ? Number(v).toLocaleString(locale(), { maximumFractionDigits: digits === undefined ? 1 : digits }) : "—");
  const money = (all, v) => (known(v) ? Number(v).toLocaleString(locale(), { style: "currency", currency: all.currency, currencyDisplay: "narrowSymbol", maximumFractionDigits: 0 }) : "—");
  const button = (label, onclick, primary) => el("button", { type: "button", class: "btn btn-small" + (primary ? " btn-primary" : ""), onclick }, label);
  const hint = (...parts) => el("p", { class: "muted dm-hint" }, parts.flat(2));
  const actions = (...buttons) => (buttons.some(Boolean) ? el("div", { class: "dm-actions" }, buttons) : null);

  /* one request for a page; a write in Diamond (a function added, a brick moved) asks again */
  function load(state) {
    const kept = state.forge;
    if (!kept || kept.data !== state.data || kept.concepts !== state.concepts) keep(state, api.get(base(state)).catch(() => null));
    return state.forge.answer;
  }

  function keep(state, answer) {
    state.forge = { data: state.data, concepts: state.concepts, answer: Promise.resolve(answer) };
  }

  /* ---------- the block of the panel ---------- */
  function block(state, f, editable) {
    const box = el("section", { class: "dm-add dm-forge", "aria-label": "Version en co-intelligence", hidden: true });
    const fill = (all) => {
      clear(box);
      box.hidden = !all;
      if (all) box.append(el("h3", { "data-new": "F0.6.0-version" }, "Version en co-intelligence"), el("div", { class: "dm-forge-in" }, content(state, all, f, editable, write)));
    };
    const write = async (path, body, said) => {
      try {
        const all = await api.post(base(state) + path, body || {});
        keep(state, all);
        fill(all);
        if (state.forgeHolder) marks(state.forgeHolder, state);
        toast(said(all), "success");
        return true;
      } catch (err) { toast(err.message, "error"); return false; }
    };
    load(state).then(fill);
    return box;
  }

  function content(state, all, f, editable, write) {
    const v = all.functions[f.id], place = all.tree[f.id];
    if (v && v.state === "live") return live(state, all, f, v, editable, write);
    if (v && v.state === "gather") return gather(state, all, f, v, editable, write);
    if (v) {
      const undo = editable ? button("Défaire le lien", () => unlink(f, v, write)) : null;
      return v.state === "moved" ? [hint(el("span", null, "Cette fonction a changé de place dans l'arbre depuis que sa version existe : "), code(state, v), "."), actions(undo)]
        : [hint(el("span", null, "Archivée dans Forge : "), el("strong", null, v.code), "."), editable && place ? actions(button("En créer une autre", () => preview(state, all, f, write), true), undo) : null];
    }
    if (f.is_primary) return whole(state, all, editable, write);
    if (!place) return hint("Choisissez une fonction secondaire, tertiaire ou technique : c'est elle qui se transforme.");
    return free(state, all, f, editable, write);
  }

  /* the primary function is what the company is for: it does not change, its branches do */
  function whole(state, all, editable, write) {
    const branches = Object.entries(all.tree).filter(([, [level]]) => level === 2), there = branches.filter(([id]) => ["live", "gather"].includes((all.functions[id] || {}).state)).length;
    return [hint(el("span", null, "La raison d'être ne change pas : ce sont ses branches qui se transforment."), branches.length ? [" ", el("span", null, there + " sur " + branches.length + " au chantier.")] : null),
      actions(editable ? tieAll(all, write) : null, there ? toCompare(state) : null)];
  }

  const toCompare = (state) => el("a", { class: "btn btn-small", href: forge(state, "branches") }, "Comparer les branches");
  const code = (state, v) => el("a", { class: "dm-forge-code", href: forge(state, "tree/" + v.code) }, v.code);

  function tieAll(all, write, primary) {
    const count = Object.keys(all.twins).length;
    return count ? button(count > 1 ? "Relier les " + count + " fonctions de même nom" : "Relier la fonction de même nom",
      () => write("/match", {}, (a) => (a.matched.functions > 1 ? a.matched.functions + " fonctions reliées par leur nom." : "Une fonction reliée par son nom.")), primary) : null;
  }

  /* how many functions of this branch have the name of something at the site */
  function twinsUnder(all, top) {
    return Object.keys(all.twins).filter((id) => {
      let up = all.tree[id][1];
      while (up && up !== top) up = (all.tree[up] || [])[1];
      return up === top;
    }).length;
  }

  /* no version yet. A twin first: what has the same name at the site is most likely the version, a second one would count twice */
  function free(state, all, f, editable, write) {
    if (!editable) return hint("Pas encore au chantier.");
    const twin = all.twins[f.id], under = twin ? 0 : twinsUnder(all, f.id);
    const tie = (item) => write("/" + f.id + "/link", { table: item.table, id: item.id }, () => "F" + f.number + " est reliée à " + item.code + ".");
    const create = (label, primary) => button(label, () => preview(state, all, f, write), primary);
    if (twin) {
      return [el("p", { class: "dm-hint" }, code(state, twin), " ", el("span", null, "porte déjà ce nom dans Forge.")),
        actions(button("Relier à " + twin.code, () => tie(twin), true), Object.keys(all.twins).length > 1 ? tieAll(all, write) : null, create("Créer une autre version"))];
    }
    if (under) {
      return [el("p", { class: "dm-hint" }, under > 1 ? under + " fonctions de cette branche portent déjà un nom de Forge. Reliez-les d'abord." : "Une fonction de cette branche porte déjà un nom de Forge. Reliez-la d'abord."),
        actions(tieAll(all, write, true), create("Créer une autre version"))];
    }
    const lists = all.tree[f.id][2].map((kind) => [kind, all.choices[kind]]).filter(([, rows]) => rows.length), picker = el("div", { class: "dm-forge-pick", hidden: true });
    if (lists.length) {
      const up = all.functions[all.tree[f.id][1]], near = (c) => (up && c.up === up.id ? 0 : 1);  // the steps of its own process first
      const options = (rows) => rows.slice().sort((a, b) => near(a) - near(b)).map((c) => el("option", { value: c.code }, c.code + " " + c.name));
      const select = el("select", { "aria-label": "Déjà au chantier" }, lists.length > 1 ? lists.map(([kind, rows]) => el("optgroup", { label: DA.translateText(KINDS[kind]) }, options(rows))) : options(lists[0][1]));
      picker.append(select, button("Relier", () => tie(lists.flatMap(([, rows]) => rows).find((c) => c.code === select.value))));
    }
    return [hint("Pas encore au chantier. L'originale ne bougera pas."),
      actions(create("Créer dans Forge", true), lists.length ? button("Déjà au chantier ?", () => { picker.hidden = !picker.hidden; }) : null), picker];
  }

  function unlink(f, v, write) {
    if (window.confirm(DA.translateText("Défaire le lien entre F" + f.number + " et " + v.code + " ? Rien n'est effacé, ni dans Diamond ni dans Forge."))) {
      write("/" + f.id + "/unlink", {}, () => "Lien défait. " + v.code + " reste dans Forge.");
    }
  }

  /* ---------- the two, side by side ---------- */
  function table(heads, rows) {  // heads: the title of each column, or one title for the whole table
    return el("table", null, Array.isArray(heads) ? el("thead", null, el("tr", null, heads.map((h) => el("th", { scope: "col" }, h)))) : el("caption", null, heads),
      el("tbody", null, rows.map(([label, ...cells]) => el("tr", null, el("th", { scope: "row" }, label), cells.map((c) => el("td", null, c))))));
  }

  /* a year: what it frees and what it costs, of one process, of one step, or of the processes that a function gathers */
  function year(all, fact) {
    const y = fact.year, m = fact.money, won = [["Estimé", y.freed, m.gross], ["Mesuré", y.measured, m.measured], ["Prouvé", y.proven, m.proven]];
    const costs = [["Nouveaux outils, par an", m.tools], ["À investir une fois", m.invest], ["Il reste, par an (estimé)", m.net]].filter(([, v]) => known(v)).map(([label, v]) => [label, money(all, v)])
      .concat(known(m.payback) ? [["Remboursé en mois (estimé)", num(m.payback)]] : []);
    return [won.some((r) => r.slice(1).some(known)) ? table(["Gagné par an", "En heures", "En argent"], won.map(([label, hours, sum]) => [label, num(hours, 0), money(all, sum)])) : null,
      m.tools || m.invest ? table("Ce que ça coûte, et ce qui reste", costs) : null];
  }

  const proofs = (state, list) => (list.length ? hint("Prouvé dans Testing : ", list.map((p, i) => [i ? ", " : null, el("a", { class: "dm-forge-code", href: "#/testing/" + state.ctx.key + "/measures/" + p }, p)]), ".") : null);
  const more = (state, all, f, v, write) => (v.todo ? button("Compléter (" + v.todo + ")", () => preview(state, all, f, write), true) : null);

  function live(state, all, f, v, editable, write) {
    const fact = v.fact, h = fact.hours, lead = fact.lead, phase = fact.phase && all.phases[fact.phase];
    const delay = lead ? [[["Délai, en jours", lead.of === v.code ? null : [" ", el("span", { class: "nowrap" }, "(" + lead.of + ")")]].flat(), lead.before, lead.target, lead.real]] : [];
    const once = [["Heures", h.before, h.target, h.real]].concat(delay).filter((r) => r.slice(1).some(known));
    return [el("p", { class: "dm-forge-head" }, code(state, v), v.name === f.text ? null : [" ", el("span", null, v.name)],
        phase ? [" ", el("span", { class: "badge badge-info" }, el("span", null, phase[0] + "."), " ", el("span", null, phase[1]))] : fact.steps || fact.settled ? [" ", el("span", { class: "badge badge-ok" }, "Chantier terminé")] : null),
      v.of ? hint("Elle améliore " + v.of + " : une seule version pour les deux, comptée une seule fois.") : null,
      once.length ? table(["Une fois", "Aujourd'hui", "Cible", "Mesuré"], once.map(([label, ...cells]) => [label, ...cells.map((c) => num(c))])) : null,
      h.measured && h.measured < h.total ? hint("Mesuré sur " + h.measured + " activités de " + h.total + ".") : null,
      fact.year ? year(all, fact) : null, proofs(state, fact.proof),
      fact.missing && fact.missing.length ? hint("Reste à noter dans Forge : ", fact.missing.map((k, i) => [i ? ", " : null, el("span", null, all.missing[k])]), ".") : null,
      editable ? actions(more(state, all, f, v, write), v.of ? null : button("Défaire le lien", () => unlink(f, v, write))) : null].flat();
  }

  /* in the tree of a whole company, a secondary function gathers processes: what they bring adds up, their delays do not */
  function gather(state, all, f, v, editable, write) {
    const sums = known(v.fact.year.freed) || known(v.fact.year.measured) || known(v.fact.year.proven);
    return [hint(sums ? "Elle rassemble des processus. Les chiffres sont leur somme ; chaque délai reste dans sa fiche." : "Elle rassemble des processus."),
      el("ul", { class: "dm-forge-list" }, v.items.map((p) => el("li", null, code(state, p), " ", el("span", null, p.name)))), year(all, v.fact), proofs(state, v.fact.proof),
      v.fact.blind ? hint(v.fact.blind > 1 ? v.fact.blind + " processus n'ont pas encore leurs heures." : "Un processus n'a pas encore ses heures.") : null,
      actions(editable ? more(state, all, f, v, write) : null, toCompare(state))].flat();
  }

  /* ---------- what will be made, before it is ---------- */
  async function preview(state, all, f, write) {
    const ask = (first) => api.get(base(state) + "/" + f.id + (first ? "?first=" + first : ""));
    let plan = null, close = () => {};
    try { plan = await ask(); } catch (err) { toast(err.message, "error"); return; }
    const name = "F" + f.number, adds = plan.state === "live" || (plan.state === "gather" && !plan.first.ask), made = () => plan.new.processes.length;
    const input = (attrs) => el("input", Object.assign({ type: "text", autocomplete: "off" }, attrs));
    const area = input({ maxlength: 120, list: "dm-forge-areas" }), runs = input({ inputmode: "decimal" }), delay = input({ inputmode: "decimal" });
    const nature = el("select", null, Object.entries(all.natures).map(([k, label]) => el("option", { value: k }, label)));
    const asked = () => (made() === 1 ? { area, nature, runs_per_year: runs, lead_before: delay } : made() ? { area, nature } : {});
    const said = (a) => {
      const v = a.functions[f.id];
      if (v && v.code) return v.code + (adds ? " est complété dans Forge." : " est créé dans Forge. L'originale n'a pas bougé.");
      return adds ? "Les processus de " + name + " sont complétés dans Forge." : made() > 1 ? made() + " processus sont créés dans Forge. Les originales n'ont pas bougé." : "Un processus est créé dans Forge. L'originale n'a pas bougé.";
    };
    const form = el("form", { class: "ag-form dm-form dm-forge-form", onsubmit: async (ev) => {
      ev.preventDefault();
      const body = plan.first.ask ? { first: plan.first.level } : {};
      Object.entries(asked()).forEach(([k, box]) => { if (box.value.trim()) body[k] = box.value.trim(); });
      if (await write("/" + f.id, body, said)) close();
    } });
    const draw = () => {
      clear(form);
      form.append(...[el("p", null, adds ? "Diamond a changé depuis. Voici ce qui manque dans Forge :" : "L'originale reste dans Diamond, telle quelle. Sa version commence avec ce que Diamond sait déjà :"),
        plan.first.ask ? which(plan, async (level) => {
          try { plan = await ask(level); } catch (err) { toast(err.message, "error"); }
          draw();
          form.querySelector("[name=dm-forge-first]:checked").focus();
        }) : null, contents(plan),
        made() ? [el("h3", null, "Ce que Diamond ne sait pas"), hint("Laissez vide ce que vous ne savez pas encore : rien n'est inventé. Les heures et les prix se notent ensuite dans Forge."),
          el("div", { class: "dm-row" }, field("Fonction de l'entreprise", area), field("Nature du travail", nature)), el("datalist", { id: "dm-forge-areas" }, all.areas.map((a) => el("option", { value: a }))),
          made() === 1 ? el("div", { class: "dm-row" }, field("Fois par an", runs), field("Délai actuel, en jours", delay, "De la demande à la livraison."))
            : hint("« Fois par an » et le délai se notent ensuite dans la fiche de chaque processus.")] : null,
        el("div", { class: "form-actions" }, el("button", { type: "button", class: "btn", onclick: () => close() }, "Annuler"),
          el("button", { type: "submit", class: "btn btn-primary" }, adds ? "Compléter dans Forge" : "Créer dans Forge"))].flat().filter(Boolean));
    };
    draw();
    close = DA.modal((adds ? "Compléter la version de " : "Créer la version en co-intelligence de ") + name, form);
  }

  /* which function is the process? Asked once in a branch: afterwards, what is at the site answers */
  function which(plan, choose) {
    const choice = (level, ...text) => el("label", { class: "dm-ai-mode" },
      el("input", { type: "radio", name: "dm-forge-first", value: level, checked: plan.first.level === level, onchange: () => choose(level) }), el("span", null, text));
    return el("fieldset", { class: "dm-forge-first" }, el("legend", null, "Dans cette branche, quel est le processus ?"), hint("Un processus se compte : tant de fois par an, tant d'heures chaque fois."),
      choice(2, el("strong", null, plan.first.top.code), " ", el("span", null, plan.first.top.text)),
      choice(3, el("span", null, "Chacune de ses fonctions tertiaires : "), el("strong", null, plan.first.under.map((g) => g.code).join(", "))));
  }

  /* what comes along, and what stays in Diamond */
  function contents(plan) {
    const n = plan.count, names = (rows) => rows.map((r) => r.code + " " + (r.text || r.name)).join(" · ");
    const line = (count, one, many, detail) => (count ? el("li", null, el("strong", null, String(count)), " ", el("span", null, count > 1 ? many : one), detail ? el("span", { class: "muted" }, " : " + detail) : null) : null);
    const stay = [line(plan.left.whole, "ligne du DFMEA : elle parle de la fonction entière, Forge la veut par activité", "lignes du DFMEA : elles parlent de la fonction entière, Forge les veut par activité"),
      line(plan.left.gather, "risque de toute la branche : dans Forge, un risque se note sur un processus", "risques de toute la branche : dans Forge, un risque se note sur un processus"),
      line(plan.left.closed, "risque déjà fermé", "risques déjà fermés"), n.risks ? el("li", null, "Le responsable et l'échéance des risques : la même action ne se demande pas deux fois.") : null,
      plan.aside.length ? el("li", null, el("span", null, "Mis de côté dans Forge, laissés ainsi : "), plan.aside.join(", "), ".") : null].filter(Boolean);
    return [el("ul", { class: "dm-forge-list" }, line(n.processes, "processus", "processus, un par fonction tertiaire", names(plan.new.processes)), line(n.steps, "étape", "étapes", names(plan.new.steps)),
      line(n.activities, "activité", "activités", plan.new.activities.length ? names(plan.new.activities) : "à détailler dans Forge"),
      line(n.tools, "outil ou agent IA, sans prix ni règle sur les données", "outils ou agents IA, sans prix ni règle sur les données", names(plan.tools.filter((t) => t.how === "none"))),
      line(n.reused, "outil déjà dans Forge", "outils déjà dans Forge", names(plan.tools.filter((t) => t.how !== "none"))),
      line(n.risks, "risque, à relire pour la nouvelle façon de faire", "risques, à relire pour la nouvelle façon de faire", names(plan.risks)), line(n.fmea, "ligne du DFMEA", "lignes du DFMEA")),
    ...(stay.length ? [el("h3", null, "Ce qui reste dans Diamond"), el("ul", { class: "dm-forge-list" }, stay)] : [])];
  }

  /* ---------- on the boxes ---------- */
  function marks(holder, state) {
    state.forgeHolder = holder;
    const number = new Map((state.data.functions || []).map((f) => [String(f.number), f.id]));
    const boxes = Array.from(holder.querySelectorAll(".dm-node[data-f], .dm-st-func[data-node]"));
    if (!boxes.length) return;
    load(state).then((all) => boxes.forEach((box) => {
      const v = all && all.functions[box.dataset.f ? number.get(box.dataset.f) : box.dataset.node.split(":")[1]], old = box.querySelector(".dm-forge-chip");
      if (old) old.remove();
      if (v && v.state === "live") box.append(el("span", { class: "dm-forge-chip", "data-tip": "Sa version en co-intelligence, dans Forge" }, v.code));
    }));
  }

  D.forge = { block, marks };
})();
