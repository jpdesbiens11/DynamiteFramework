/* Forge · « Modèles et coûts » (0.2.0, D-F-017, JP: « identifier les outils et modèles adéquats selon leur $$$, les infrastructures »):
   a model and the place where it runs, side by side with what answers the same need. The money spent is drawn month after month, for a use
   that grows; the figures come from the server (modules/headframe/costs.py), a cost that is not known stays « — », never zero. 0.6.0
   (D-F-038): every place has its drawing, in the rows and in the guide. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const NS = "http://www.w3.org/2000/svg";
  const TONE = { idea: "neutral", chosen: "ok", dropped: "off" };
  const DATA = { yes: ["Données permises", "ok"], no: ["Données interdites", "danger"], "": ["Données à vérifier", "warn"] };
  const MONTHS = 36;
  /* the six places, for a person who has to choose one: no price here, prices age */
  const PLACES = [["web", "Pour commencer demain, sans rien installer.", "Le prix suit le nombre de personnes ; les données partent chez le fournisseur."],
    ["api", "Pour un script ou un agent qui interroge le modèle.", "Le prix suit l'usage : fixez un plafond de dépense dès le premier jour."],
    ["vps", "Pour héberger l'outil, ou un petit modèle lent.", "Sans GPU, un grand modèle y est trop lent pour travailler avec."],
    ["gpu_rent", "Pour essayer un modèle ouvert quelques heures avant d'acheter.", "Il se paie tant qu'il est allumé, même sans rien faire."],
    ["gpu_local", "Pour des données qui ne sortent pas et un usage de tous les jours.", "Il s'achète, consomme, tombe en panne et se remplace."],
    ["pc", "Pour essayer un petit modèle à coût nul.", "La mémoire du poste limite la taille du modèle."]];

  /* ---------- the money after a month ---------- */
  function at(curve, month) {
    for (let i = 1; i < curve.length; i += 1) {
      const [x0, y0] = curve[i - 1], [x1, y1] = curve[i];
      if (month <= x1 && x1 > x0) return y0 + (y1 - y0) * (month - x0) / (x1 - x0);
    }
    return curve[curve.length - 1][1];
  }

  function scale(top) {  // four or five round marks
    const raw = Math.max(top, 1) / 4, power = Math.pow(10, Math.floor(Math.log10(raw)));
    const step = [1, 2, 2.5, 5, 10].map((k) => k * power).find((s) => s >= raw);
    const marks = [];
    for (let v = 0; v < top + step; v += step) marks.push(Math.round(v * 100) / 100);
    return marks;
  }

  const factorOf = (ui) => ui.memo.factor || "1";
  const drawn = (rows) => rows.filter((o) => o.cost.curves && o.status !== "dropped");
  /* the colour follows the option, never its rank; past four, one neutral ink and another dash for each line */
  const color = (rows, o) => { const i = rows.indexOf(o); return i < 4 ? "hf-o-" + (i + 1) : "hf-o-n" + (i > 4 ? " hf-dash-" + ((i - 5) % 3 + 1) : ""); };

  /* ---------- the lines ---------- */
  function chart(ui, rows, leaders) {
    const m = ui.m, factor = factorOf(ui), lines = drawn(rows);
    if (lines.length < 2) return null;
    const marks = scale(Math.max(...lines.map((o) => Math.max(...o.cost.curves[factor].map((p) => p[1])))));
    const top = marks[marks.length - 1];
    const x = (v) => 100 * v / MONTHS, y = (v) => 100 - 100 * v / top;
    const plot = el("div", { class: "hf-plot hf-cost-plot", tabindex: "0", role: "slider", "aria-label": "Mois lu sur le graphique", "aria-valuemin": "0", "aria-valuemax": String(MONTHS) });
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 100 100");
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("aria-hidden", "true");
    const path = (d, cls) => { const p = document.createElementNS(NS, "path"); p.setAttribute("d", d); p.setAttribute("class", cls); p.setAttribute("vector-effect", "non-scaling-stroke"); svg.append(p); return p; };
    marks.forEach((v) => {
      path("M0 " + y(v) + " H100", "hf-grid");
      const tick = el("span", { class: "hf-ytick" }, H.money(m, v));
      tick.style.top = y(v) + "%";
      plot.append(tick);
    });
    leaders.slice(1).forEach((l) => path("M" + x(l.start) + " 0 V100", "hf-mark"));
    lines.forEach((o) => path("M" + o.cost.curves[factor].map((p) => x(p[0]).toFixed(2) + " " + y(p[1]).toFixed(2)).join(" L"), "hf-serie " + color(rows, o)));
    const cursor = path("M100 0 V100", "hf-cursor");
    const dots = lines.map((o) => { const dot = el("span", { class: "hf-cost-dot " + color(rows, o), "aria-hidden": "true" }); plot.append(dot); return dot; });
    /* the names at the end of the lines: pushed apart when lines end together, and back up when the last ones would leave the plot */
    const ends = lines.map((o) => [o.code, y(at(o.cost.curves[factor], MONTHS))]).sort((a, b) => a[1] - b[1]);
    ends.forEach((e, i) => { if (i) e[1] = Math.max(e[1], ends[i - 1][1] + 8); });
    for (let i = ends.length - 1, room = 100; i >= 0; i -= 1) { ends[i][1] = Math.min(ends[i][1], room); room = ends[i][1] - 8; }
    ends.forEach(([code, height]) => {
      const tag = el("span", { class: "hf-end" }, code);
      tag.style.left = "100%";
      tag.style.top = height + "%";
      plot.append(tag);
    });
    plot.prepend(svg);
    const month = el("strong", null), values = lines.map(() => el("span", { class: "hf-cost-value" }));
    const show = (v) => {
      const now = Math.max(0, Math.min(MONTHS, Math.round(v)));
      ui.memo.month = now;
      month.textContent = now ? "Après " + now + " mois" : "Au départ";
      cursor.setAttribute("d", "M" + x(now) + " 0 V100");
      lines.forEach((o, i) => {
        const spent = at(o.cost.curves[factor], now);
        values[i].textContent = H.money(m, spent);
        dots[i].style.left = x(now) + "%";
        dots[i].style.top = y(spent) + "%";
      });
      plot.setAttribute("aria-valuenow", String(now));
      plot.setAttribute("aria-valuetext", month.textContent + ". " + lines.map((o, i) => o.code + " " + values[i].textContent).join(", "));
    };
    const read = (ev) => { const box = plot.getBoundingClientRect(); show(MONTHS * (ev.clientX - box.left) / box.width); };
    plot.addEventListener("pointermove", read);
    plot.addEventListener("pointerdown", read);
    plot.addEventListener("keydown", (ev) => {
      const move = { ArrowLeft: -1, ArrowRight: 1, Home: -MONTHS, End: MONTHS }[ev.key];
      if (move) { ev.preventDefault(); show(ui.memo.month + move); }
    });
    show(ui.memo.month === undefined ? MONTHS : ui.memo.month);
    return el("figure", { class: "hf-chart hf-cost" }, el("figcaption", null, el("strong", null, "Argent dépensé en tout, mois après mois"), month),
      plot, el("div", { class: "hf-cost-x", "aria-hidden": "true" }, [0, 6, 12, 18, 24, 30, 36].map((n) => { const tick = el("span", null, n === MONTHS ? n + " mois" : String(n)); tick.style.left = x(n) + "%"; return tick; })),
      el("ul", { class: "hf-cost-keys" }, lines.map((o, i) => el("li", { class: color(rows, o) }, el("span", { class: "hf-line-key", "aria-hidden": "true" }), H.code(o), " ", el("span", { class: "hf-cost-name" }, o.name), values[i]))),
      el("p", { class: "muted" }, "Déplacez le curseur sur le graphique, ou servez-vous des flèches du clavier."));
  }

  /* an option of the comparison has hours that no rate can price yet: its amount is too low, and naming the cheapest would be a guess */
  const unpriced = (rows) => rows.some((o) => o.status !== "dropped" && o.cost.month !== null && o.data_ok !== "no" && o.cost.fits !== false && !o.cost.people_counted);

  function verdict(ui, rows, leaders) {
    const ready = rows.filter((o) => o.cost.month !== null && o.status !== "dropped");
    if (!leaders.length) {
      return el("p", { class: "muted" }, ready.length > 1 ? "Moins de deux options sont permises : regardez les données et la mémoire." : "Pour comparer, il faut deux options dont le prix est complet.");
    }
    if (unpriced(rows)) return el("p", { class: "muted" }, "La moins chère reste inconnue : il manque le taux horaire pour compter le travail des gens.");
    const name = (code) => { const o = rows.find((r) => r.code === code); return [H.code(o), " ", el("strong", null, o.name)]; };
    /* options that cost the same are named together: two free ones are both the cheapest */
    const names = (l) => [...name(l.code), ...l.ties.flatMap((code, i) => [el("span", null, i === l.ties.length - 1 ? " et " : ", "), ...name(code)]), l.ties.length ? el("span", null, ", à égalité") : null];
    return el("p", { class: "hf-cost-verdict" }, H.picto("flag"), " ", el("span", { class: "muted" }, "La moins chère à cet usage : "), names(leaders[0]), leaders.length > 1 ? el("span", null, " au début") : el("span", null, " pendant les trois ans"),
      leaders.slice(1).flatMap((l) => [el("span", null, ", puis "), ...names(l), " ", el("span", null, "à partir du mois " + l.start)]), ".");
  }

  /* ---------- the table ---------- */
  function warnings(o) {
    const c = o.cost, out = [];
    if (c.missing.length) return out;
    if (!c.sourced) out.push("Prix sans source ou sans date");
    else if (c.stale) out.push("Prix de plus de 90 jours");
    if (c.fits === false) out.push("Le modèle ne tient pas dans la mémoire");
    if (!c.people_counted) out.push("Travail des gens non compté : aucun taux horaire");
    return out;
  }

  /* three years, drawn: every option of the tool on the same scale, the cheapest in the colour of the module */
  const total = (ui, o) => (o.cost.month === null || o.status === "dropped" ? null : at(o.cost.curves[factorOf(ui)], MONTHS));
  function three(ui, rows, o) {
    const all = rows.map((x) => total(ui, x)).filter((v) => v !== null), v = total(ui, o), bar = el("span");
    if (v === null) return el("td", { class: "hf-n" }, o.cost.month === null ? "—" : H.money(ui.m, at(o.cost.curves[factorOf(ui)], MONTHS)));
    bar.style.width = (100 * v / Math.max(...all, 1)).toFixed(1) + "%";
    return el("td", { class: all.length > 1 && !unpriced(rows) && v === Math.min(...all) ? "hf-cost-low" : "" }, el("span", { class: "hf-cost-bar", "aria-hidden": "true" }, bar), el("strong", null, H.money(ui.m, v)));
  }

  function row(ui, rows, o, compact, ai) {
    const m = ui.m, c = o.cost, f = factorOf(ui), known = c.month !== null;
    const hours = [c.hours.admin ? el("span", null, H.num(c.hours.admin) + " h par mois") : null, c.hours.setup ? el("span", null, H.num(c.hours.setup) + " h au départ") : null].filter(Boolean);
    const field = (key) => m.fields.options[key].label;
    return H.rowOpen(el("tr", { class: (ui.sel && ui.sel.table === "options" && ui.sel.id === o.id ? "hf-sel" : "") + (o.status === "dropped" ? " hf-off" : "") },
      el("td", null, el("span", { class: "hf-step-of" }, H.mark(H.drawn("places", o.place), m.labels.places[o.place], "l"), el("span", null, H.code(o), " ", el("strong", null, o.name), el("div", { class: "muted" }, el("span", null, m.labels.places[o.place]), [o.model, o.provider].filter(Boolean).flatMap((v) => [" · ", el("span", null, v)])),
        c.missing.length ? el("div", { class: "hf-missing" }, el("span", null, "Il manque : "), el("span", null, field(c.missing[0])), c.missing.length > 1 ? el("span", null, " et " + (c.missing.length - 1) + " autre(s)") : null) : null,
        warnings(o).map((w) => el("div", { class: "hf-warn" }, w))))),
      three(ui, rows, o), el("td", { class: "hf-n" }, known ? H.money(m, c.fixed + c.usage * Number(f) + c.people_month, 0) : "—"), compact ? null : el("td", { class: "hf-n" }, known ? H.money(m, c.first + c.people_first) : "—"),
      compact ? null : el("td", null, hours.length ? hours.map((h) => el("div", { class: "nowrap" }, h)) : "—"), compact ? null : el("td", null, DA.badge(...DATA[o.data_ok]), o.data_place ? el("div", { class: "hf-sign muted nowrap" }, H.picto(H.drawn("data_places", o.data_place), "s"), el("span", null, m.labels.data_places[o.data_place])) : null),
      compact || !ai ? null : el("td", { class: "hf-n" }, o.real === null ? "—" : H.num(o.real, 0) + " %"),
      el("td", null, DA.badge(m.labels.option_statuses[o.status], TONE[o.status]))), () => ui.open("options", o.id));
  }

  function group(ui, g) {
    const m = ui.m, rows = g.options.map((id) => m.options.find((o) => o.id === id)), tool = m.tools.find((t) => t.id === g.tool_id);
    const leaders = g.leaders[factorOf(ui)], compact = !!ui.sel, ai = !tool || H.isAi(tool);  // only an AI gives « good answers »
    const heads = ["Option", "Trois ans", "Par mois", compact ? null : "Au départ", compact ? null : "Travail des gens", compact ? null : "Données", compact || !ai ? null : "Bonnes réponses", "Décision"].filter(Boolean);
    return el("section", { class: "hf-cost-group" }, el("h2", { class: "hf-sign" }, H.picto(tool ? H.drawn("kinds", tool.kind) : "unknown", "l"), tool ? [H.code(tool), " ", el("span", null, tool.name)] : el("span", null, "Sans outil précis")), verdict(ui, rows, leaders),
      el("div", { class: "hf-cost-table" }, H.table(heads, rows.map((o) => row(ui, rows, o, compact, ai)))), H.add(ui, "options", { tool_id: g.tool_id, place: "web" }), chart(ui, rows, leaders));
  }

  /* ---------- the panel ---------- */
  H.EXTRA.options = (ui, o) => {
    const m = ui.m, c = o.cost, tool = m.tools.find((t) => t.id === o.tool_id);
    const facts = c.month === null ? [] : [["Fixe, par mois", H.money(m, c.fixed, 2)], ["À l'usage, par mois", c.usage ? H.money(m, c.usage, 2) : null], ["Par demande", c.per_request === null ? null : H.money(m, c.per_request, 4)], ["Au départ", c.first ? H.money(m, c.first) : null],
      ["Achats en trois ans", c.renewals > 1 ? String(c.renewals) : null], ["Travail des gens, par mois", c.people_month ? H.money(m, c.people_month) : null], ["Mise en place par les gens", c.people_first ? H.money(m, c.people_first) : null]].filter(([, v]) => v);
    /* set aside, the option kept no longer says what the tool costs: what counts from now on is said */
    const back = !tool || o.status !== "chosen" ? null : tool.annual_cost === null ? "Le coût de l'outil est de nouveau inconnu." : "Le coût noté sur la fiche de l'outil compte de nouveau, par an : " + H.money(m, tool.annual_cost);
    const set = async (status, said) => { if (await ui.run("post", "/options/" + o.id + "/status", { status }, said) && back) DA.toast(back, "info"); };
    return el("div", { class: "hf-extra" }, el("h3", null, "Ce qu'elle coûte"), c.month === null ? el("p", { class: "hf-missing" }, "Coût inconnu : il manque ", c.missing.flatMap((k, i) => [i ? ", " : null, el("span", null, m.fields.options[k].label)]), ".")
      : el("dl", { class: "hf-facts" }, facts.flatMap(([k, v]) => [el("dt", null, k), el("dd", null, v)])), warnings(o).map((w) => el("p", { class: "hf-warn" }, w)),
    el("h3", null, "La décision ", DA.badge(m.labels.option_statuses[o.status], TONE[o.status])),
    tool ? null : el("p", { class: "muted" }, "Rattachez-la à un outil : quand vous la retiendrez, son coût sera celui de l'outil."),
    ui.editable ? el("div", { class: "hf-wave-actions" }, o.status === "chosen" ? null : el("button", { type: "button", class: "btn btn-small btn-primary", disabled: o.data_ok === "no", onclick: () => ui.run("post", "/options/" + o.id + "/choose", {}, (r) => (r.cost_known ? o.code + " retenue. Son coût est maintenant celui de l'outil." : o.code + " retenue.")) }, "Retenir"),
      o.status === "idea" ? null : el("button", { type: "button", class: "btn btn-small", onclick: () => set("idea", o.code + " remise à comparer.") }, "Remettre à comparer"),
      o.status === "dropped" ? null : el("button", { type: "button", class: "btn btn-small", onclick: () => set("dropped", o.code + " écartée.") }, "Écarter")) : null,
    !tool || H.isAi(tool) ? [el("h3", null, "Ses réponses sont-elles bonnes ?"), el("p", { class: "muted" }, "Donnez-lui des cas dont vous connaissez la réponse, et comptez. Un classement public ne dit rien de votre travail."), H.measure(ui, "option", o)] : null);
  };

  /* the six places, drawn: where the work is done, what it suits, what to know. Open while there is nothing to compare yet */
  function guide(ui) {
    return el("details", { class: "hf-group", open: !ui.m.options.length }, el("summary", null, "Quelle infrastructure pour quel besoin ?"),
      el("ul", { class: "hf-plain hf-places" }, PLACES.map(([key, good, care]) => el("li", null, H.picto(H.drawn("places", key), "xl"), el("div", null, el("strong", null, ui.m.labels.places[key]),
        el("p", { class: "hf-sign" }, H.picto("happy", "s"), el("span", null, good)), el("p", { class: "hf-sign muted" }, H.picto("innovate", "s"), el("span", null, care)))))),
      el("p", { class: "muted" }, "Un prix se lit chez le fournisseur, avec sa date. Celui qu'une IA vous donne de mémoire est à vérifier."));
  }

  const exported = (ui, name, label) => el("a", { class: "btn btn-small", href: H.base(ui.ctx) + "/export/" + name + ".csv", download: "" }, label);

  H.page("options", {
    title: "Modèles et coûts",
    lead: "Le même travail peut se faire dans plusieurs endroits et à plusieurs prix. Comparez ce que chaque option coûte vraiment en trois ans, travail des gens compris.",
    tables: ["options"],
    actions: (ui) => [ui.m.options.length ? exported(ui, "options", "Exporter (.csv)") : null, ui.m.options.length ? exported(ui, "curves", "Courbes (.csv)") : null,
      H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => ui.open("options") }, H.NEW.options))],
    draw(ui) {
      const m = ui.m;
      if (!m.options.length) {
        return [DA.spaces.startHere("Trois options pour un outil", "Prenez un outil de la cible et décrivez trois façons de l'avoir : par le web, à l'usage, sur votre machine. Mettez le prix du fournisseur, sa page et la date.",
          ui.editable ? [["Ajouter une option", () => ui.open("options"), true], ["Le faire avec une IA", () => H.rtOpen(ui.ctx, null, "interview")]] : []), guide(ui)];
      }
      const now = factorOf(ui);
      const uses = m.options.some((o) => o.cost.usage) ? el("div", { class: "hf-toolbar", role: "group", "aria-label": "Et si l'usage grandit ?" }, el("strong", null, "Et si l'usage grandit ?"),
        Object.keys(m.compared[0].leaders).sort((a, b) => a - b).map((f) => el("button", { type: "button", class: "btn btn-small", "aria-pressed": String(f === now), onclick: () => { ui.memo.factor = f; ui.redraw(); } }, "× " + f)),
        el("span", { class: "muted" }, "Seul ce qui se paie à l'usage change.")) : null;
      return [uses, ...m.compared.map((g) => group(ui, g)), guide(ui)];
    },
  });
})();
