/* Forge · « Défis » (0.6.0, D-F-039, JP: « les défis actuels d'une compagnie de logiciel de Simulation… je dois être certain de comprendre… je veux les voir
   dans dynamiteframework svp. pour aligner les analyses et les solutions chiffrées en conséquence »). Before the survey, because it is why the site exists.
   Drawn first, as the wind on an airfield:
     the weather: a mast for each challenge, under the sky of its moment; the stronger the wind, the higher the windsock stands;
     what this site answers: how many challenges, how many hours and how much money, each process counted once;
     a sheet for each challenge, the strongest first: what happens, both sides of the wind, what is known with its source, what to ask, what answers it;
     the work that answers no challenge, and the questions to take to a meeting, on a clipboard.
   The figures come from modules/headframe/challenges.py and branches.py: nothing is counted here. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const OPEN = 2;  // up to two sheets are open at once; more, and each one waits folded
  const LISTS = ["processes", "steps", "pilots", "tools", "trainings"];
  const SURE = { guess: 0, extract: 1, read: 2, told: 2, measured: 2 };
  const link = (ui, r, table) => el("a", { class: "hf-code", href: H.href(ui.ctx, H.PAGE[table], r.code), onclick: (ev) => ev.stopPropagation() }, r.code);
  const sock = (c) => "wind" + (c.force || 0);
  const force = (m, c) => (c.force ? m.labels.forces[c.force] : "À juger");
  const mine = (ui, c) => ui.m.facts.filter((f) => f.challenge_id === c.id);
  const answers = (ui, c) => LISTS.map((t) => [t, ui.m[t].filter((r) => c[t].includes(r.id))]).filter(([, rows]) => rows.length);
  const paragraphs = (text) => text.split(/\n+/).map((t) => t.trim()).filter(Boolean).map((t) => el("p", null, t));
  const freed = (f) => (f && f.year.freed !== null ? H.num(f.year.freed, 0) + " h" : null);

  /* ---------- the weather ---------- */
  function mast(ui, c) {
    const m = ui.m;
    return el("li", null, el("button", { type: "button", class: "hf-mast", "data-tip": c.code + " · " + c.title, onclick: () => show(ui, c) },
      el("span", { class: "hf-mast-sock" }, H.picto(sock(c)), el("span", { class: "hf-mast-family" }, H.picto(H.drawn("families", c.family)))),
      el("span", { class: "hf-mast-foot" }, el("strong", null, force(m, c)), el("span", { class: "hf-mast-name" }, c.title), c.reply === "none" ? el("span", { class: "hf-mast-bare" }, "sans réponse") : null)));
  }

  function weather(ui) {
    const m = ui.m;
    return el("div", { class: "hf-sheet hf-sky" }, Object.entries(m.labels.horizons).map(([key, word]) => {
      const list = m.challenges.filter((c) => c.horizon === key);
      const box = el("section", { class: "hf-sky-part" }, el("h3", null, H.picto(H.drawn("horizons", key), "l"), el("span", null, word)),
        list.length ? el("ul", { class: "hf-plain hf-masts" }, list.map((c) => mast(ui, c))) : el("p", { class: "hf-missing hf-sky-calm" }, "aucun défi noté"), el("div", { class: "hf-earth", "aria-hidden": "true" }));
      box.style.flexGrow = String(Math.max(1, Math.min(6, list.length)));
      return box;
    }));
  }

  /* open its sheet, and go down to it */
  function show(ui, c) {
    ui.memo["ch" + c.id] = true;
    ui.redraw();
    const sheetOf = document.getElementById("hf-ch-" + c.id);
    if (sheetOf) { sheetOf.scrollIntoView({ block: "start" }); sheetOf.querySelector(".hf-name-btn").focus({ preventScroll: true }); }
  }

  /* ---------- what the site answers, all challenges together ---------- */
  function sums(ui) {
    const m = ui.m, w = m.weather, f = w.figures, bare = w.count - w.answered;
    const money = f && f.money.net !== null ? H.money(m, f.money.net) : "—", real = f && (f.money.proven !== null ? ["proven", f.money.proven] : f.money.measured !== null ? ["measured", f.money.measured] : null);
    return el("div", { class: "hf-tiles" },
      H.tile("Défis avec une réponse", w.answered + " / " + w.count, bare ? el("span", null, bare + " sans réponse") : "chacun a la sienne", bare ? "" : "good", null, "shield_ok"),
      H.tile("Heures libérées par an", (f && freed(f)) || "—", f && f.year.today !== null ? el("span", null, "sur " + H.num(f.year.today, 0) + " h aujourd'hui") : "à estimer", "", "Chaque processus compte une seule fois, même s'il répond à deux défis.", "hours"),
      H.tile("Argent par an", money, real ? [H.stamp(real[0], el("b", null, H.money(m, real[1]))), ...H.lacks(f.money.tools ? "avant le coût des outils" : null)] : f && f.money.net !== null ? H.stamp("estimated") : "à chiffrer", "", "Une fois les outils payés.", "money"),
      H.tile("Questions ouvertes", String(w.open), w.open ? el("a", { href: "#", onclick: (ev) => { ev.preventDefault(); document.getElementById("hf-questions").scrollIntoView({ block: "start" }); } }, "Les voir") : "rien à demander", "", null, "unknown"));
  }

  /* ---------- a challenge ---------- */
  function known(ui, c) {  // how well it is known, one ball a fact: full, half, empty; what is still to ask waits with a question mark
    const list = mine(ui, c), told = list.filter((f) => !f.open).sort((a, b) => SURE[b.level] - SURE[a.level]), open = list.length - told.length;
    if (!list.length) return el("span", { class: "hf-missing" }, "ni fait, ni question");
    return el("span", { class: "hf-known" }, told.length ? el("span", { class: "hf-known-balls" }, told.map((f) => H.ball(SURE[f.level], ui.m.labels.evidence[f.level], f.text.length > 160 ? f.text.slice(0, 160) + "…" : f.text))) : null,
      el("span", { class: "muted" }, [told.length ? told.length + (told.length > 1 ? " faits" : " fait") : null, open ? open + (open > 1 ? " questions" : " question") : null].filter(Boolean).join(" · ")));
  }

  const aYear = (picto, v) => el("span", { class: "hf-sign" }, H.picto(picto, "s"), el("span", null, v, " ", el("span", null, "par an")));
  function worth(ui, f) {  // hours, money, delay: what is known of them, never a zero for a blank
    const m = ui.m, real = f.money.proven !== null ? ["proven", f.money.proven] : f.money.measured !== null ? ["measured", f.money.measured] : null, out = [];
    if (f.year.freed !== null) out.push(aYear("hours", H.num(f.year.freed, 0) + " h"));
    if (f.money.net !== null) out.push(aYear("money", H.money(m, f.money.net)));
    const lead = Array.isArray(f.lead) ? null : f.lead;
    if (lead && lead.before !== null && lead.target !== null) out.push(H.sign("delay", H.num(lead.before) + " → " + H.num(lead.target) + " jours", "s"));
    if (real) out.push(H.stamp(real[0], el("b", null, H.money(m, real[1]))), ...H.lacks(f.money.tools ? "avant le coût des outils" : null));
    else if (out.length) out.push(H.stamp("estimated"));
    return out.length ? el("div", { class: "hf-worth" }, out) : null;
  }

  function reply(ui, table, r) {
    const m = ui.m, branch = table === "processes" ? m.branches.rows.find((b) => b.at === "site" && b.id === r.id) : null;
    const picto = { processes: branch ? H.drawn("natures", r.nature) : "tree", steps: r.actor || "stairs", pilots: table === "pilots" ? H.drawn("stages", r.stage) : "", tools: table === "tools" ? H.drawn("kinds", r.kind) : "", trainings: "learn" }[table];
    const step = table === "steps" ? { year: { freed: r.hours_year }, money: { net: r.money_year, measured: null, proven: null }, lead: null } : null;
    const facts = branch ? worth(ui, branch) || el("span", { class: "hf-missing" }, "heures à noter") : step ? worth(ui, step)
      : table === "pilots" ? el("div", { class: "hf-worth" }, el("span", null, m.labels.stages[r.stage]), r.budget !== null ? H.sign("money", H.money(m, r.budget), "s") : null)
        : table === "tools" ? el("div", { class: "hf-worth" }, el("span", null, m.labels.tool_kinds[r.kind]), r.annual !== null ? aYear("tag", H.money(m, r.annual)) : null)
          : el("div", { class: "hf-worth" }, r.people ? H.sign("team", H.num(r.people, 0) + " personnes", "s") : null, r.hours ? H.sign("hours", H.num(r.hours) + " h", "s") : null);
    return el("li", null, H.picto(picto, "l"), el("div", null, el("a", { class: "hf-reply-name", href: H.href(ui.ctx, H.PAGE[table], r.code) }, H.name(r)), " ", el("span", { class: "muted" }, r.code), facts));
  }

  function replies(ui, c) {
    const list = answers(ui, c), edit = H.guarded(ui, el("button", { type: "button", class: "btn btn-small", onclick: () => ui.open("challenges", c.id) }, "Relier une réponse"));
    return el("section", { class: "hf-replies" }, el("h3", null, H.picto("shield_ok"), el("span", null, "Ce qui y répond dans ce chantier")),
      list.length ? [el("ul", { class: "hf-plain hf-reply-list" }, list.map(([t, rows]) => rows.map((r) => reply(ui, t, r))).flat()), edit]
        : el("div", { class: "hf-crate" }, H.picto("unknown", "l"), el("div", null, el("strong", null, "Rien n'y répond encore."), el("div", { class: "muted" }, "Un processus à refaire, un projet pilote, un outil ou une formation.")), edit));
  }

  function fact(ui, f) {
    const m = ui.m, on = ui.sel && ui.sel.table === "facts" && ui.sel.id === f.id;
    const source = f.url ? el("a", { href: f.url, target: "_blank", rel: "noopener" }, f.source || f.url) : f.source || null;
    return H.opens(el("li", { class: on ? "hf-sel" : "" }, H.ball(SURE[f.level], m.labels.evidence[f.level]), el("div", null, f.question ? el("div", { class: "muted" }, f.question) : null, el("div", { class: "hf-text" }, f.text),
      el("div", { class: "hf-source muted" }, H.picto(H.drawn("evidence", f.level), "s"), el("span", null, m.labels.evidence[f.level]), source ? [" · ", source] : null, f.seen_on ? [" · ", el("span", null, H.date(f.seen_on))] : null)),
      ui.editable ? el("button", { type: "button", class: "hf-fold", "aria-label": "Modifier " + f.code, "data-tip": "Modifier", onclick: () => ui.open("facts", f.id) }, "✎") : null), () => ui.open("facts", f.id));
  }

  const ask = (ui, f) => el("li", { class: ui.sel && ui.sel.table === "facts" && ui.sel.id === f.id ? "hf-sel" : "" }, el("span", { class: "hf-box", "aria-hidden": "true" }), el("span", { class: "hf-ask-text" }, f.question),
    H.guarded(ui, el("button", { type: "button", class: "btn btn-small", onclick: () => ui.open("facts", f.id) }, "Noter la réponse")));

  function side(key, picto, title, text, missing) {
    return el("section", { class: "hf-lee hf-lee-" + key }, H.picto(picto, "xl"), el("div", null, el("h3", null, title), text ? paragraphs(text) : el("p", { class: "hf-missing" }, missing)));
  }

  function sheet(ui, c) {
    const m = ui.m, open = ui.memo["ch" + c.id], list = mine(ui, c), told = list.filter((f) => !f.open), wait = list.filter((f) => f.open), f = c.figures;
    const head = el("header", { class: "hf-note-head" }, el("span", { class: "hf-gale" }, H.picto(sock(c)), el("strong", null, force(m, c))),
      el("div", { class: "hf-note-title" }, el("button", { type: "button", class: "hf-name-btn", onclick: () => ui.open("challenges", c.id) }, c.title), " ", H.code(c),
        el("div", { class: "hf-note-kind" }, H.sign(H.drawn("families", c.family), m.labels.families[c.family], "s"), H.sign(H.drawn("horizons", c.horizon), m.labels.horizons[c.horizon], "s"), known(ui, c))),
      el("span", { class: "hf-answered hf-answered-" + c.reply }, H.picto(H.drawn("replies", c.reply), "l"), el("span", null, el("strong", null, m.labels.replies[c.reply]), f && freed(f) ? el("span", { class: "muted" }, freed(f) + " par an") : null)),
      el("button", { type: "button", class: "hf-fold", "aria-expanded": String(open), "aria-label": (open ? "Replier " : "Déplier ") + c.code, onclick: () => { ui.memo["ch" + c.id] = !open; ui.redraw(); } }, open ? "▾" : "▸"));
    const node = el("article", { id: "hf-ch-" + c.id, class: "hf-sheet hf-challenge" + (ui.sel && ui.sel.table === "challenges" && ui.sel.id === c.id ? " hf-sel" : "") }, head);
    if (!open) return node;
    node.append(el("div", { class: "hf-story" }, c.story ? paragraphs(c.story) : el("p", { class: "hf-missing" }, "Ce qui se passe : à écrire.")),
      el("div", { class: "hf-lees" }, side("down", "risk", "Si on ne fait rien", c.if_nothing, "À écrire : ce qu'on perd, et quand."), side("up", "rocket", "L'ouverture", c.opening, "À écrire : ce que le même vent permet de gagner.")),
      replies(ui, c),
      el("div", { class: "hf-proofs" }, el("section", null, el("h3", null, H.picto("lesson"), el("span", null, "Ce qu'on sait")), told.length ? el("ul", { class: "hf-plain hf-facts" }, told.map((x) => fact(ui, x))) : el("p", { class: "hf-missing" }, "Aucun fait noté."),
        H.guarded(ui, H.add(ui, "facts", { challenge_id: c.id, level: "read" }, "Un fait"))),
      el("section", null, el("h3", null, H.picto("unknown"), el("span", null, "Ce qu'il faut demander")), wait.length ? el("ul", { class: "hf-plain hf-to-ask" }, wait.map((x) => ask(ui, x))) : el("p", { class: "muted" }, "Rien en attente."),
        H.guarded(ui, H.add(ui, "facts", { challenge_id: c.id }, "Une question")))));
    if (c.notes) node.append(el("p", { class: "hf-note" }, c.notes));
    return node;
  }

  /* ---------- both ways: the work that answers no challenge ---------- */
  function idle(ui) {
    const m = ui.m, w = m.weather.idle, rows = [["processes", m.processes.filter((p) => w.processes.includes(p.id))], ["pilots", m.pilots.filter((p) => w.pilots.includes(p.id))]].map(([t, list]) => list.map((r) => [t, r])).flat();
    if (!rows.length) return null;
    return el("section", null, el("h2", null, "Ce travail ne répond à aucun défi noté"), el("p", { class: "muted" }, "Est-ce le bon travail, ou manque-t-il un défi ?"),
      el("ul", { class: "hf-plain hf-idle" }, rows.map(([t, r]) => el("li", null, H.picto(t === "processes" ? H.drawn("natures", r.nature) : H.drawn("stages", r.stage)), el("span", null, H.name(r), " ", link(ui, r, t))))));
  }

  /* ---------- the clipboard of a meeting ---------- */
  function clipboard(ui) {
    const m = ui.m, groups = m.challenges.map((c) => [c, mine(ui, c).filter((f) => f.open)]).filter(([, list]) => list.length);
    if (!groups.length) return null;
    const text = () => groups.map(([c, list]) => c.title + "\n" + list.map((f) => "  ☐ " + f.question).join("\n")).join("\n\n");
    const copy = async () => { try { await navigator.clipboard.writeText(text()); DA.toast("Questions copiées.", "success"); } catch (err) { DA.toast("Copie refusée par le navigateur. Correctif : utilisez « Exporter les questions (.csv) ».", "error"); } };
    return el("section", { id: "hf-questions" }, el("h2", null, "Questions à poser"), el("div", { class: "hf-toolbar" }, el("button", { type: "button", class: "btn btn-small", onclick: copy }, "Copier les questions"),
      el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/questions.csv", download: "" }, "Exporter les questions (.csv)")),
    el("div", { class: "hf-clipboard" }, el("span", { class: "hf-clip", "aria-hidden": "true" }), groups.map(([c, list]) => el("section", null, el("h3", null, H.picto(H.drawn("families", c.family)), el("span", null, c.title)), el("ul", { class: "hf-plain hf-to-ask" }, list.map((f) => ask(ui, f)))))));
  }

  H.EXTRA.challenges = (ui, c) => el("div", { class: "hf-extra" }, H.guarded(ui, el("div", { class: "hf-toolbar" }, H.add(ui, "facts", { challenge_id: c.id, level: "read" }, "Un fait"), H.add(ui, "facts", { challenge_id: c.id }, "Une question"))));

  H.page("challenges", {
    title: "Défis",
    lead: "Avant de toucher au travail, on regarde d'où vient le vent : ce qui menace l'entreprise, ce qu'elle peut y gagner, et ce qui y répond déjà dans ce chantier.",
    tables: ["challenges", "facts"],
    actions: (ui) => [H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", "data-new": "F0.6.0-challenge", onclick: () => ui.open("challenges") }, H.NEW.challenges)),
      ui.m.challenges.length ? el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/challenges.csv", download: "" }, "Exporter (.csv)") : null],
    draw(ui) {
      const m = ui.m;
      if (!m.challenges.length) return DA.spaces.startHere("Le premier défi", "Qu'est-ce qui pourrait vous faire perdre un client, un expert ou un contrat d'ici trois ans ? Écrivez-le en une phrase, puis ce que vous en savez, et ce qu'il faut demander.",
        ui.editable ? [["Ajouter un défi", () => ui.open("challenges"), true], ["Le faire avec une IA", () => H.rtOpen(ui.ctx, null, "challenges")], ["Voir l'exemple dans DEMO", "#/forge/DEMO/challenges"]] : [["Voir l'exemple dans DEMO", "#/forge/DEMO/challenges"]]);
      const hot = ui.sel && (ui.sel.table === "challenges" ? ui.sel.id : (m.facts.find((f) => f.id === ui.sel.id) || {}).challenge_id);
      m.challenges.forEach((c, i) => { if (!(("ch" + c.id) in ui.memo)) ui.memo["ch" + c.id] = m.challenges.length <= OPEN || !i; });  // the strongest is open: it shows what a sheet holds
      if (hot && ui.memo.hot !== hot) { ui.memo.hot = hot; ui.memo["ch" + hot] = true; }
      const all = m.challenges.every((c) => ui.memo["ch" + c.id]);
      return [weather(ui), sums(ui), el("section", null, el("h2", null, "Du plus fort au plus faible"),
        m.challenges.length > 1 ? el("div", { class: "hf-toolbar" }, el("button", { type: "button", class: "btn btn-small", onclick: () => { m.challenges.forEach((c) => { ui.memo["ch" + c.id] = !all; }); ui.redraw(); } }, all ? "Tout replier" : "Tout déplier"),
          el("span", { class: "hf-balls-key muted" }, H.ball(2, "sûr"), el("span", null, "lu à la source, dit ou mesuré chez vous"), H.ball(1, "à moitié"), el("span", null, "lu dans un extrait"), H.ball(0, "supposé"), el("span", null, "supposé"))) : null,
        el("div", { class: "hf-challenges" }, m.challenges.map((c) => sheet(ui, c)))), idle(ui), clipboard(ui)];
    },
  });
})();
