/* Forge · « Comparer les branches » (0.6.0, D-F-037, D-F-038, JP: « comment décider dans ce cas sur quelle branche de fonctions prioriser les efforts et les
   outils coûteux ($$$) », then « une compagnie de logiciel doit supporter ses produits existants, régler les change management, les améliorer, créer des
   nouveaux produits utilisables, innover », then « des diagrammes le plus possible pour montrer l'échafaudage »). Drawn first, from top to bottom:
     every kind of work of the company, a wall of bricks each, one brick for so many hours; an empty lot where nothing is written yet;
     the scaffold of the branches: the most useful floor at the top, its bricks, its money, its delay, the tools hanging under it; on the ground, what has no
       figure or is in Diamond only; beside it, behind its fence, the team that innovates: a question, not a rank;
     the rack of the tools to pay for, each with its price on a tag.
   The same figures in a table wait behind a click. They come from modules/headframe/branches.py. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const DIAMOND = "diamond", APART = "innovate", FLOORS = 7;
  const link = (href, code) => el("a", { class: "hf-code", href, onclick: (ev) => ev.stopPropagation() }, code);
  const commas = (list, draw) => list.map((x, i) => [i ? ", " : null, draw(x)]).flat(2);
  const best = (b) => (b.money.proven !== null ? ["proven", b.money.proven] : b.money.measured !== null ? ["measured", b.money.measured] : null);
  const days = (v) => (v === null || v === undefined ? "?" : H.num(v));
  const hours = (b) => (b.year.today === null ? el("span", { class: "hf-missing" }, "heures à noter") : b.year.freed === null ? el("span", { class: "muted" }, H.num(b.year.today, 0) + " h par an")
    : el("span", null, el("strong", null, H.num(b.year.freed, 0) + " h"), el("span", { class: "muted" }, " libérées sur " + H.num(b.year.today, 0) + " par an")));

  /* ---------- every kind of work: a wall each ---------- */
  function kinds(ui) {
    const m = ui.m, list = m.branches.natures.filter((n) => n.key || n.count), unit = H.unit(Math.max(...list.map((n) => n.today || 0), 1), 60);
    const lot = (n) => {
      const teams = n.key === APART ? m.branches.apart.pilots : [], empty = !n.count && !teams.length;
      const first = n.key && n.key !== APART && m.branches.rows.find((r) => r.nature === n.key && r.priority !== null);
      return el("li", { class: "hf-lot" + (empty ? " hf-lot-empty" : "") }, el("div", { class: "hf-lot-wall" }, n.today ? H.bricks(n.today, n.freed, unit, 5) : el("span", { class: "hf-lot-void", "aria-hidden": "true" })),
        H.picto(H.drawn("natures", n.key), "xl"), el("strong", null, m.labels.natures[n.key]),
        n.today ? el("span", { class: "muted" }, H.num(n.today, 0) + " h par an") : null, n.freed ? el("span", { class: "hf-freed" }, H.num(n.freed, 0) + " h à libérer") : null,
        empty ? el("span", { class: "hf-missing" }, "rien de décrit") : null, teams.length ? el("span", { class: "muted" }, "à part : ", commas(teams, (p) => link(H.href(ui.ctx, "pilots", p.code), p.code))) : null,
        n.blind ? el("span", { class: "muted" }, n.blind + " sans heures") : null, first ? el("span", { class: "muted" }, "d'abord ", link(H.href(ui.ctx, "tree", first.code), first.code)) : null);
    };
    return el("div", { class: "hf-sheet" }, el("ul", { class: "hf-lots" }, list.map(lot)), H.brickKey(unit, "h par an"));
  }

  /* ---------- the scaffold: one floor a branch, the most useful at the top ---------- */
  const brace = () => H.svg("svg", { class: "hf-brace", viewBox: "0 0 60 60", preserveAspectRatio: "none", "aria-hidden": "true" },
    ...[["hf-brace-x", "M8 58 L52 12 M8 12 L52 58"], ["hf-brace-post", "M8 0 V60 M52 0 V60"], ["hf-brace-rail", "M0 12 H60"]].map(([cls, d]) => H.svg("path", { class: cls, d, "vector-effect": "non-scaling-stroke" })));

  function floor(ui, spec) {  // spec: {rank, picto, title, sub, row, unit, tools, go, on}
    const m = ui.m, b = spec.row, real = best(b);
    const node = el("li", { class: "hf-floor" + (spec.rank === 1 ? " hf-floor-first" : "") + (spec.on ? " hf-sel" : "") }, el("div", { class: "hf-floor-rank" }, brace(), el("span", { class: "hf-medal" }, String(spec.rank))),
      el("div", { class: "hf-floor-name" }, H.picto(spec.picto, "xl"), el("div", null, spec.rank === 1 ? el("span", { class: "hf-first" }, H.picto("flag", "s"), el("span", null, "commencez ici")) : null,
        el("button", { type: "button", class: "hf-name-btn", onclick: (ev) => { ev.stopPropagation(); spec.go(); } }, spec.title), spec.sub)),
      el("div", { class: "hf-floor-load" }, b.year.today ? H.bricks(b.year.today, b.year.freed, spec.unit, 12) : el("span", { class: "hf-lot-void", "aria-hidden": "true" }), hours(b)),
      el("div", { class: "hf-floor-money" }, H.amount(m, b.money.net, "par an"), real ? [H.stamp(real[0], el("b", null, H.money(m, real[1]))), ...H.lacks(b.money.tools ? "avant le coût des outils" : null)] : null,
        b.money.invest ? el("span", { class: "hf-invest muted", "data-tip": "Mise en place des nouveaux outils, et le temps qu'il faut pour la rembourser" }, H.picto("invest", "s"), el("span", null, el("span", null, "investir ", H.money(m, b.money.invest)), b.money.payback !== null ? el("span", null, "remboursé en " + H.num(b.money.payback) + " mois") : null)) : null),
      spec.tools && spec.tools.length ? el("div", { class: "hf-hooks" }, spec.tools.map((t) => H.token(ui, t, t.share ? el("b", null, H.money(m, t.share)) : null))) : null);
    node.addEventListener("click", spec.go);
    return node;
  }

  const wait = (ui, b) => {
    const l = b.lead, code = link(H.href(ui.ctx, "tree", b.code), b.code);
    if (l.before === null && l.target === null) return el("div", { class: "hf-wait" }, code);
    return el("div", { class: "hf-wait" }, code, el("span", { class: "hf-sign", "data-tip": "Délai, de la demande à la livraison" }, H.picto("delay", "s"), el("span", null, days(l.before) + " → " + days(l.target) + " jours"), l.real !== null && l.real !== undefined ? el("span", { class: "muted" }, "mesuré ", H.num(l.real)) : null));
  };
  const lacks = (ui, b) => (b.missing.length ? el("div", { class: "hf-lacks" }, H.picto("risk", "s"), el("span", null, "à noter : ", commas(b.missing, (k) => el("span", null, ui.m.labels.missing[k])))) : null);

  function site(ui) {
    const m = ui.m, ranked = m.branches.rows.filter((b) => b.priority !== null), groups = m.branches.groups, all = ui.memo.floors, unit = H.unit(Math.max(...ranked.map((b) => b.year.today || 0), 1), 48);
    const ground = m.branches.rows.filter((b) => b.priority === null && b.nature !== APART), top = all ? ranked : ranked.slice(0, FLOORS), few = ui.memo.ground ? ground : ground.slice(0, 8);
    const more = (key, n, word) => (n > 0 ? el("button", { type: "button", class: "btn btn-small", onclick: () => { ui.memo[key] = true; ui.redraw(); } }, word.replace("#", String(n))) : null);
    return el("section", { class: "hf-site-work" }, el("h2", null, groups.length ? "Les processus, un par un" : "L'échafaudage des branches"), el("p", { class: "muted" }, "L'étage du haut rapporte le plus pour l'effort demandé. Un clic ouvre sa fiche."),
      ranked.length ? el("ol", { class: "hf-floors" }, top.map((b, i) => floor(ui, { rank: i + 1, picto: H.drawn("natures", b.nature), title: b.name, sub: [wait(ui, b), lacks(ui, b)], row: b, unit,
        tools: m.branches.tools.filter((t) => t.branches.includes(b.code)), go: () => ui.open("processes", b.id), on: ui.sel && ui.sel.table === "processes" && ui.sel.id === b.id }))) : null,
      el("div", { class: "hf-earth", "aria-hidden": "true" }), more("floors", ranked.length - top.length, "Voir les # autres étages"), ranked.length ? H.brickKey(unit, "h par an") : null,
      ground.length ? el("div", { class: "hf-ground" }, el("h3", null, "Au sol, pas encore de quoi les classer"), el("ul", { class: "hf-crates" }, few.map((b) => crate(ui, b))), more("ground", ground.length - few.length, "Voir les # autres")) : null);
  }

  /* on the ground: a branch without figures is not the last one; a function of Diamond has no version yet */
  function crate(ui, b) {
    const there = b.at === DIAMOND, go = () => ui.open("processes", b.id);
    return el("li", { class: "hf-crate" + (there ? " hf-crate-diamond" : "") }, there ? DA.icon("diamond", "hf-crate-mark") : H.picto(H.drawn("natures", b.nature), "l"),
      el("div", null, there ? el("strong", null, b.name) : el("button", { type: "button", class: "hf-name-btn", onclick: go }, b.name), " ", link(there ? DA.xref.href(ui.ctx.key, b.code, DIAMOND) : H.href(ui.ctx, "tree", b.code), b.code),
        there ? el("div", { class: "muted" }, "dans Diamond seulement : ouvrez-la pour créer sa version") : lacks(ui, b)));
  }

  /* the large branches: in the tree of a whole company, a secondary function of Diamond gathers several processes */
  function large(ui) {
    const list = ui.m.branches.groups, ranked = list.filter((g) => g.priority !== null), rest = list.filter((g) => g.priority === null), unit = H.unit(Math.max(...list.map((g) => g.year.today || 0), 1), 48);
    if (!list.length) return null;
    const inside = (g) => el("div", { class: "hf-wait muted" }, link(DA.xref.href(ui.ctx.key, g.code, DIAMOND), g.code), H.picto("tree", "s"), el("span", null, g.processes.length + (g.processes.length > 1 ? " processus, d'abord " : " processus : ")), link(H.href(ui.ctx, "tree", g.processes[0]), g.processes[0]), g.blind ? el("span", { class: "hf-missing" }, " · " + g.blind + " sans heures") : null);
    return el("section", { class: "hf-site-work" }, el("h2", null, "L'échafaudage des grandes branches"),
      el("p", { class: "muted" }, "Dans Diamond, ces fonctions rassemblent plusieurs processus : leurs chiffres additionnés, et la même règle. Choisissez d'abord l'étage, puis un de ses processus."),
      el("ol", { class: "hf-floors" }, ranked.map((g, i) => floor(ui, { rank: i + 1, picto: H.areaPicto(g.name), title: g.name, sub: inside(g), row: g, unit, go: () => { location.hash = H.href(ui.ctx, "tree", g.processes[0]); } }))),
      el("div", { class: "hf-earth", "aria-hidden": "true" }), H.brickKey(unit, "h par an"),
      rest.length ? el("div", { class: "hf-ground" }, el("h3", null, "Au sol, pas encore de quoi les classer"), el("ul", { class: "hf-crates" }, rest.map((g) => el("li", { class: "hf-crate" }, H.picto(H.areaPicto(g.name), "l"), el("div", null, el("strong", null, g.name), inside(g)))))) : null);
  }

  /* ---------- innovation: behind its fence ---------- */
  function apart(ui) {
    const m = ui.m, a = m.branches.apart, own = m.branches.rows.filter((r) => a.branches.includes(r.code));
    return el("section", { class: "hf-yard-apart" }, el("h2", null, "À part, pour innover"), el("p", { class: "muted" }, "Une question, pas un rang : au gain par effort, l'innovation perdrait presque toujours. Elle se juge sur ce qu'elle apprend."),
      H.fence(a.pilots.map((p) => el("article", { class: "hf-tent" }, H.picto("rocket", "xl"), el("div", null, el("strong", null, p.name), " ", link(H.href(ui.ctx, "pilots", p.code), p.code),
        el("p", { class: "hf-question" }, p.question || el("span", { class: "hf-missing" }, "question à écrire")),
        el("div", { class: "hf-tent-facts" }, el("span", { "data-tip": "Critères atteints" }, Array.from({ length: p.criteria }, (_, i) => el("span", { class: i < p.met ? "" : "hf-off-flag" }, H.picto("flag", "s"))), el("span", null, p.criteria ? p.met + " sur " + p.criteria : "aucun critère")),
          p.budget === null ? null : H.sign("money", H.money(m, p.budget), "s"), H.sign("delay", p.end || "sans date", "s"), H.sign(p.kept < p.rules ? "shield_todo" : "shield_ok", p.kept + " / " + p.rules + " règles", "s"))))),
        own.length ? el("p", null, H.picto("tree", "s"), " ", commas(own, (b) => [b.name, " ", link(H.href(ui.ctx, "tree", b.code), b.code)])) : null,
        a.pilots.length ? null : el("p", { class: "hf-tent" }, H.picto("rocket", "xl"), el("span", null, el("span", null, "Aucune équipe à part encore : une question, un budget, une date."), " ", el("a", { href: H.href(ui.ctx, "pilots") }, "Projets pilotes")))));
  }

  /* ---------- the rack of the tools to pay for ---------- */
  function rack(ui) {
    const m = ui.m, list = m.branches.tools;
    if (!list.length) return null;
    const proof = (t) => el("span", { class: "hf-trial hf-trial-" + t.trial.state }, H.picto(H.drawn("trials", t.trial.state), "s"), el("span", null, m.labels.trials[t.trial.state]), t.trial.code ? [" ", link(t.trial.page === "measures" ? "#/testing/" + ui.ctx.key + "/measures/" + t.trial.code : H.href(ui.ctx, t.trial.page, t.trial.code), t.trial.code)] : null);
    return el("section", null, el("h2", null, "Le râtelier des outils à payer"), el("p", { class: "muted" }, "Le plus cher d'abord, mise en place comprise. Un outil qui sert plusieurs branches partage son prix. Sans aucun essai, commencez par un projet pilote sur un seul cas."),
      el("ul", { class: "hf-rack" }, list.map((t) => el("li", { class: "hf-hung" }, H.picto(H.drawn("kinds", t.kind), "xl"), el("button", { type: "button", class: "hf-name-btn", onclick: () => ui.go(t.code) }, t.name),
        el("span", { class: "hf-price" }, el("strong", null, H.money(m, t.annual)), el("span", null, "par an")), t.setup ? el("span", { class: "muted" }, "+ " + H.money(m, t.setup) + " une fois") : null,
        t.branches.length ? el("span", { class: "hf-serves" }, H.picto("branch", "s"), " ", commas(t.branches, (code) => link(H.href(ui.ctx, "tree", code), code))) : el("span", { class: "hf-missing" }, "aucune branche ne s'en sert"), proof(t)))));
  }

  /* ---------- the same figures, in a table ---------- */
  function nature(ui, b) {
    const names = ui.m.labels.natures;
    if (!ui.editable) return names[b.nature];
    const pick = el("select", { "aria-label": "Nature du travail de " + b.code }, Object.entries(names).map(([k, label]) => el("option", { value: k, selected: k === b.nature }, label)));
    pick.addEventListener("click", (ev) => ev.stopPropagation());
    pick.addEventListener("change", () => ui.run("patch", "/processes/" + b.id, { nature: pick.value }));
    return pick;
  }

  function line(ui, b, rank, compact) {
    const m = ui.m, real = best(b), lead = b.lead;
    const wide = (...cells) => (compact ? [] : cells);
    return H.rowOpen(el("tr", { class: ui.sel && ui.sel.table === "processes" && ui.sel.id === b.id ? "hf-sel" : "" }, el("td", { class: "hf-n" }, rank ? String(rank) : "—"), el("td", null, link(H.href(ui.ctx, "tree", b.code), b.code), " ", b.name),
      wide(el("td", null, nature(ui, b)), el("td", { class: "hf-n" }, H.num(b.year.freed, 0))), el("td", { class: "hf-n", "data-tip": "Temps libéré et gains, moins la part des nouveaux outils" }, H.money(m, b.money.net), real ? el("div", null, H.stamp(real[0], H.money(m, real[1]))) : null),
      wide(el("td", { class: "hf-n" }, b.money.invest ? H.money(m, b.money.invest) : "—", b.money.payback !== null ? el("div", { class: "muted" }, H.num(b.money.payback) + " mois") : null),
        el("td", { class: "hf-n nowrap" }, lead.before === null && lead.target === null ? "—" : days(lead.before) + " → " + days(lead.target)),
        el("td", { class: "hf-n", "data-tip": "Étapes où le terrain est bon pour une IA, sur les étapes évaluées" }, b.ground.rated ? b.ground.good + " / " + b.ground.rated : "—"), el("td", { class: "hf-n" }, H.num(b.effort))),
      el("td", { class: "hf-n" }, b.nature === APART ? el("span", { class: "muted" }, "à part") : el("strong", null, H.num(b.priority)))), () => ui.open("processes", b.id));
  }

  function figures(ui) {
    const compact = !!ui.sel, box = el("details", { class: "hf-group", open: !!ui.memo.figures }, el("summary", null, "Les mêmes chiffres, en tableau"));
    const show = () => {
      if (!box.open || box.querySelector("table")) return;
      let rank = 0;
      const heads = ["Rang", "Branche"].concat(compact ? [] : ["Nature du travail", "Heures libérées par an"], ["Argent par an"], compact ? [] : ["À investir", "Délai, en jours", "Bon terrain", "Effort"], ["Priorité"]);
      const node = H.table(heads, ui.m.branches.rows.filter((b) => b.at !== DIAMOND).map((b) => line(ui, b, b.priority === null ? 0 : ++rank, compact)));
      node.classList.add("hf-branches");
      box.append(node);
    };
    box.addEventListener("toggle", () => { ui.memo.figures = box.open; show(); });
    show();
    return box;
  }

  function how(ui) {
    const box = el("details", { class: "hf-group", open: !!ui.memo.how }, el("summary", null, "Comment ces branches se comparent"), el("ul", null, [
      "Priorité = valeur ÷ effort, sur les meilleures étapes de la branche, autant qu'une vague en prend : la même règle que dans « Priorités et vagues ».",
      "Argent par an = temps libéré au taux horaire, plus les gains notés, moins la part des nouveaux outils. Leur mise en place est à part, dans « À investir ».",
      "Le délai se montre, mais ne compte pas dans le rang : il dit combien le client attend, pas ce que le changement demande.",
      "Une branche sans chiffres n'est pas la dernière : elle n'a pas de rang, et la page dit ce qu'il reste à noter. Un ordre de grandeur suffit au départ.",
    ].map((text) => el("li", null, text))));
    box.addEventListener("toggle", () => { ui.memo.how = box.open; });
    return box;
  }

  H.page("branches", {
    title: "Comparer les branches",
    lead: "Une branche est un processus avec ses étapes. Ce que chacune rapporterait, ce qu'elle coûte, et ce qui manque pour le dire : pour choisir où mettre l'effort et l'argent.",
    tables: ["processes"],
    actions: (ui) => [ui.m.branches.rows.length ? el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/branches.csv", download: "" }, "Exporter (.csv)") : null],
    draw(ui) {
      if (!ui.m.branches.rows.length) return DA.spaces.startHere("Rien à comparer encore", "La comparaison porte sur des processus : ajoutez le premier, ou décrivez l'entreprise dans Diamond.", [["Aller à l'arbre", H.href(ui.ctx, "tree"), true]]);
      const big = large(ui);
      return [el("section", null, el("h2", { "data-new": "F0.6.0-branches" }, "Tout le travail de l'entreprise"), el("p", { class: "muted" }, "Ses heures d'une année, aujourd'hui. Un terrain vide est un travail que personne n'a encore décrit."), kinds(ui)),
        el("div", { class: "hf-yard" }, el("div", null, big, site(ui)), apart(ui)), rack(ui), figures(ui), how(ui)];
    },
  });
})();
