/* Forge · « Satisfaction » (0.1.0, JP: « la clé de la réussite »): the employees and the customers, before, during and after the change.
   Faces first (0.6.0, D-F-038): before, during, after, for each audience. Then one line per audience on one scale (0 to 10); the start of the
   waves is marked, so a fall is read beside what caused it. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const NS = "http://www.w3.org/2000/svg";
  const KEYS = ["employees", "customers"];
  const day = (iso) => Date.parse(iso + "T12:00:00Z") / 86400000;

  function chart(ui) {
    const m = ui.m, all = m.pulses.slice().sort((a, b) => a.date.localeCompare(b.date) || a.number - b.number);
    const marks = m.waves.filter((w) => w.start_date && w.status !== "planned");
    const days = all.map((p) => day(p.date)).concat(marks.map((w) => day(w.start_date)), [day(m.today)]);
    const first = Math.min(...days) - 4, span = Math.max(...days) + 4 - first;
    const x = (iso) => 100 * (day(iso) - first) / span, y = (v) => 100 - 10 * v;
    const plot = el("div", { class: "hf-plot" });
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 100 100");
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("aria-hidden", "true");
    const path = (d, cls) => { const p = document.createElementNS(NS, "path"); p.setAttribute("d", d); p.setAttribute("class", cls); p.setAttribute("vector-effect", "non-scaling-stroke"); svg.append(p); };
    [0, 2, 4, 6, 8, 10].forEach((v) => {
      path("M0 " + y(v) + " H100", "hf-grid");
      const tick = el("span", { class: "hf-ytick" }, String(v));
      tick.style.top = y(v) + "%";
      plot.append(tick);
    });
    marks.forEach((w) => {
      path("M" + x(w.start_date).toFixed(2) + " 0 V100", "hf-mark");
      const tag = el("span", { class: "hf-mark-tag", "data-tip": w.name }, el("span", null, "Début de "), w.code);
      tag.style.left = x(w.start_date) + "%";
      plot.append(tag);
    });
    KEYS.forEach((k) => {
      const mine = all.filter((p) => p.audience === k);
      if (mine.length > 1) path("M" + mine.map((p) => x(p.date).toFixed(2) + " " + y(p.score).toFixed(2)).join(" L"), "hf-serie hf-s-" + k);
      mine.forEach((p, i) => {
        const tip = m.labels.audiences[k] + " · " + p.date + " · " + H.num(p.score) + " / 10" + (p.responses ? " · " + p.responses + " réponses" : "");
        const dot = el("button", { type: "button", class: "hf-point hf-s-" + k, "aria-label": tip, "data-tip": tip, onclick: () => ui.open("pulses", p.id) }, el("span", { "aria-hidden": "true" }));
        dot.style.left = x(p.date) + "%";
        dot.style.top = y(p.score) + "%";
        plot.append(dot);
        if (i === mine.length - 1) {
          const end = el("span", { class: "hf-end hf-sign" }, H.picto(H.face(p.score), "s"), el("span", null, H.num(p.score)));
          end.style.left = x(p.date) + "%";
          end.style.top = y(p.score) + "%";
          plot.append(end);
        }
      });
    });
    plot.prepend(svg);
    return el("figure", { class: "hf-chart" }, el("figcaption", null, el("strong", null, "Note moyenne, de 0 à 10"), el("span", { class: "hf-legend" }, KEYS.filter((k) => all.some((p) => p.audience === k)).map((k) => el("span", { class: "hf-key hf-s-" + k }, el("span", { class: "hf-line-key", "aria-hidden": "true" }), m.labels.audiences[k])))),
      plot, el("div", { class: "hf-xaxis" }, el("span", null, all[0].date), el("span", null, m.today)));
  }

  /* three faces an audience: what nobody has asked yet is an empty place */
  function faces(ui) {
    const m = ui.m;
    return el("div", { class: "hf-moods" }, KEYS.map((k) => {
      const s = m.satisfaction[k], fell = s.change !== null && s.change <= -1;
      return el("section", { class: "hf-sheet hf-mood" }, el("header", null, H.picto(H.drawn("audiences", k), "xl"), el("div", null, el("strong", null, m.labels.audiences[k]), el("div", { class: fell ? "hf-missing" : "muted" },
        s.change !== null ? el("span", null, H.signed(s.change) + " depuis l'avant") : s.last === null ? "Pas encore mesurée" : "Reprendre la mesure"))),
      el("ol", { class: "hf-faces" }, ["before", "during", "after"].map((ph) => {
        const v = s.phases[ph];
        return el("li", { class: v ? "" : "hf-face-none" }, el("span", { class: "muted" }, m.labels.phases[ph]), v ? H.picto(H.face(v.score), "xl") : el("span", { class: "hf-face-empty", "aria-hidden": "true" }),
          v ? el("strong", null, H.num(v.score) + " / 10") : el("span", { class: "muted" }, "—"), v && v.responses ? el("span", { class: "muted" }, v.responses + " réponses") : null);
      })));
    }));
  }

  H.page("pulse", {
    title: "Satisfaction",
    lead: "La clé d'une transformation : les gens. Mesurez avant de changer, pendant, puis après, avec une seule question notée de 0 à 10. Des groupes, jamais des noms.",
    tables: ["pulses"],
    actions: (ui) => [H.guarded(ui, el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => ui.open("pulses", null, { date: ui.m.today, phase: ui.m.waves.some((w) => w.status === "active") ? "during" : "before" }) }, H.NEW.pulses))],
    draw(ui) {
      const m = ui.m;
      if (!m.pulses.length) return DA.spaces.startHere("La mesure de départ", "Posez la même question à l'équipe et à quelques clients : « De 0 à 10, êtes-vous satisfait de cette façon de travailler ? » Sans départ, rien à comparer ensuite.",
        ui.editable ? [["Noter la première mesure", () => ui.open("pulses", null, { date: m.today, phase: "before" }), true]] : []);
      return [faces(ui), chart(ui), el("p", { class: "muted" }, "Un visage content à partir de 7 sur 10, neutre à partir de 5, fâché en dessous : un choix maison."), el("section", null, el("h2", null, "Toutes les mesures"), H.table(["Code", "Date", "Qui", "Moment", "Note sur 10", "Réponses", "Ce que les gens disent"], m.pulses.slice().sort((a, b) => b.date.localeCompare(a.date)).map((p) => H.rowOpen(el("tr", { class: ui.sel && ui.sel.id === p.id ? "hf-sel" : "" },
        el("td", null, H.code(p)), el("td", { class: "nowrap" }, p.date), el("td", null, H.sign(H.drawn("audiences", p.audience), m.labels.audiences[p.audience], "s")), el("td", null, m.labels.phases[p.phase]), el("td", { class: "hf-n" }, H.sign(H.face(p.score), H.num(p.score), "s")), el("td", { class: "hf-n" }, p.responses === null ? "—" : String(p.responses)), el("td", null, p.comment || "—")), () => ui.open("pulses", p.id)))))];
    },
  });
})();
