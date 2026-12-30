/* Headframe · « Stratégie » (0.2.0, D-F-020, JP: « afin de présenter la stratégie aux dirigeants »): the slides for the management, drawn from
   the Space. The server says what each slide holds (modules/headframe/deck.py) and draws the same blocks in PowerPoint: here they are read,
   presented full screen, printed. Only the audience, the message and the decision are typed; a slide without data is not shown, and the
   list above says what is missing. */
(function () {
  "use strict";

  const { el } = DA;
  const H = DA.headframe;
  const lang = () => (DA.lang && DA.lang() === "en" ? "en" : "fr");

  /* ---------- the blocks ---------- */
  const width = (node, share) => { node.style.width = Math.max(0, Math.min(100, share)) + "%"; return node; };
  const cell = (c, head) => el(head ? "th" : "td", { class: (c.num ? "hf-n " : "") + (c.tone ? "hf-tone-" + c.tone : "") }, c.code ? [el("span", { class: "hf-code" }, c.code), " "] : null, el("span", null, c.text), c.sub ? el("div", { class: "muted" }, c.sub) : null);

  const DRAW = {
    big: (b) => el("p", { class: "hf-s-big" }, b.text.split("\n").filter((row) => row.trim()).map((row) => el("span", null, row))),
    tiles: (b) => el("div", { class: "hf-s-tiles" }, b.items.map((t) => el("div", { class: t.tone ? "hf-tone-" + t.tone : "" }, el("span", { class: "muted" }, t.label), el("strong", null, t.value), t.sub ? el("span", { class: "muted" }, t.sub) : null))),
    bars: (b) => el("div", { class: "hf-s-bars" }, el("h4", null, b.title), b.items.map((i) => el("div", { class: "hf-s-bar" }, el("span", null, i.label), el("span", { class: "hf-s-track" }, i.value ? width(el("span"), i.value) : null), el("strong", null, i.text)))),
    shares: (b) => {
      const most = Math.max(...b.rows.map((r) => r.parts.reduce((n, p) => n + p.value, 0)), 1);
      const keys = [...new Map(b.rows.flatMap((r) => r.parts.map((p) => [p.key, p.label]))).entries()];
      return el("div", { class: "hf-s-bars" }, el("h4", null, b.title), b.rows.map((r) => el("div", { class: "hf-s-bar" }, el("span", null, r.label),
        el("span", { class: "hf-s-stack" }, r.parts.map((p) => width(el("span", { class: "hf-a-" + p.key, "data-tip": p.label + " · " + p.text }), 100 * p.value / most))), el("strong", null, r.total))),
      el("p", { class: "hf-legend" }, keys.map(([key, label]) => el("span", { class: "hf-actor hf-a-" + key }, el("span", { class: "hf-dot", "aria-hidden": "true" }), label))));
    },
    table: (b) => {
      const all = b.wide.reduce((n, w) => n + w, 0);
      return el("table", { class: "hf-s-table" }, el("thead", null, el("tr", null, b.head.map((h, i) => width(el("th", { class: b.rows.length && b.rows[0][i].num ? "hf-n" : "" }, h), 100 * b.wide[i] / all)))),
        el("tbody", null, b.rows.map((r, i) => el("tr", { class: (b.marked || []).includes(i) ? "hf-s-mark" : "" }, r.map((c) => cell(c))))));
    },
    more: (b) => el("p", { class: "muted" }, "et " + b.count + " autre(s)"),
    list: (b) => el("div", null, b.title ? el("h4", null, b.title) : null, el("ul", { class: "hf-s-list" }, b.items.map((i) => el("li", null, i.label ? el("span", { class: "muted" }, i.label) : null, el("span", null, i.code ? [el("span", { class: "hf-code" }, i.code), " "] : null, el("span", null, i.text)))))),
    /* 0.3.0 (D-F-027): columns side by side. « stairs »: the first line on the ground, each next one a step higher; « fence »: a place apart */
    columns: (b) => el("div", { class: "hf-s-columns" }, b.columns.map((c) => el("section", { class: c.shape ? "hf-s-" + c.shape : "" }, el("h4", null, el("span", null, c.title), c.count === null ? null : el("span", { class: "hf-s-count" }, String(c.count))),
      c.lead ? el("p", { class: "muted" }, c.lead) : null, el("ul", { class: "hf-s-lines" }, c.items.map((i, k) => {
        const line = el("li", { class: i.tone ? "hf-tone-" + i.tone : "" }, i.label ? el("span", { class: "muted" }, i.label) : null, el("span", null, i.code ? [el("span", { class: "hf-code" }, i.code), " "] : null, el("span", null, i.text)), i.sub ? el("span", { class: "muted" }, i.sub) : null);
        if (c.shape === "stairs") line.style.marginLeft = k * Math.min(9, 45 / c.items.length) + "%";
        return line;
      })), c.more ? el("p", { class: "muted" }, "et " + c.more + " autre(s)") : null))),
    scaffold: (b) => DA.scaffold(b.scaffold, { small: true }),
  };

  H.bars = DRAW.bars;  // « Gains » draws the same three bars

  /* 0.2.1 (D-F-025): a slide too full for its page gets smaller letters, as in the PowerPoint file; on a narrow screen a slide has no page.
     0.3.0: on the cover, a long message gets smaller letters, and the scaffold keeps the room its names need. */
  function fitPage(node) {
    const inside = node.firstElementChild, page = Math.ceil(node.clientWidth * 9 / 16) + 1;
    if (!page || getComputedStyle(inside).minHeight === "0px") return;
    let k = 1;
    if (node.classList.contains("hf-slide-cover")) {
      const body = inside.querySelector(".hf-s-body"), low = (x) => x.getBoundingClientRect().bottom;
      while (k > .55 && low(body.lastElementChild) > low(body) + 1) { k -= .05; inside.style.setProperty("--title", k.toFixed(2)); }
      return;
    }
    for (let turn = 0; turn < 5 && inside.offsetHeight > page; turn += 1) { k *= page / inside.offsetHeight - .01; inside.style.setProperty("--fit", k.toFixed(3)); }
  }

  function slide(s, n, count) {
    const cover = s.key === "cover";
    const facts = cover ? [s.client ? el("p", null, el("span", { class: "muted" }, "Pour "), s.client) : null, el("p", { class: "muted" }, s.audience ? [el("span", null, s.audience), " · "] : null, el("span", null, s.date))] : null;
    return el("article", { class: "hf-slide" + (cover ? " hf-slide-cover" : ""), "data-key": s.key, "aria-label": "Diapositive " + n + " · " + s.title }, el("div", { class: "hf-slide-in" },
      el("header", null, el(cover ? "h2" : "h3", null, s.title), s.lead ? el("p", { class: "hf-s-lead" }, s.lead) : null, facts), el("div", { class: "hf-s-body" }, s.blocks.map((b) => DRAW[b.type](b))),
      el("footer", null, el("span", null, s.note || "Dynamite Framework"), el("span", null, n + " / " + count))));
  }

  /* ---------- full screen, one slide at a time: arrows, space, Escape, as in every presentation tool ---------- */
  function present(slides) {
    let n = 0;
    const stage = el("div", { class: "hf-stage" }), count = el("span", { "aria-live": "polite" });
    const box = el("div", { class: "hf-show", role: "dialog", "aria-modal": "true", "aria-label": "Présentation", tabindex: "-1" }, stage, el("div", { class: "hf-show-bar" }, el("button", { type: "button", class: "btn btn-small", onclick: () => go(-1) }, "Précédente"), count,
      el("button", { type: "button", class: "btn btn-small", onclick: () => go(1) }, "Suivante"), el("button", { type: "button", class: "btn btn-small", onclick: () => end() }, "Quitter")));
    const back = document.activeElement;
    function go(move) {
      n = Math.max(0, Math.min(slides.length - 1, n + move));
      DA.clear(stage);
      stage.append(slide(slides[n], n + 1, slides.length));
      fitPage(stage.firstElementChild);
      count.textContent = (n + 1) + " / " + slides.length;
    }
    function keys(ev) {
      const move = { ArrowRight: 1, ArrowDown: 1, PageDown: 1, " ": 1, Enter: 1, ArrowLeft: -1, ArrowUp: -1, PageUp: -1, Home: -99, End: 99 }[ev.key];
      if (ev.key === "Escape") { ev.preventDefault(); end(); return; }
      if (!move || (ev.target.closest("button") && [" ", "Enter"].includes(ev.key))) return;
      ev.preventDefault();
      go(move);
    }
    const left = () => { if (!document.fullscreenElement) end(); };
    function end() {
      if (!box.isConnected) return;
      document.removeEventListener("keydown", keys, true);
      document.removeEventListener("fullscreenchange", left);
      window.removeEventListener("hashchange", end);
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      box.remove();
      if (back && back.focus) back.focus();
    }
    stage.addEventListener("click", () => go(1));
    document.body.append(box);
    document.addEventListener("keydown", keys, true);
    window.addEventListener("hashchange", end);
    go(0);
    box.focus();
    /* the whole page, not the box: the watermark and the shield of a confidential Space stay over the slides. Refused (a frame, a policy)? The window is enough. */
    if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().then(() => document.addEventListener("fullscreenchange", left)).catch(() => {});
  }

  /* the words of the file, as the screen shows them: {French: English} */
  function words(deck) {
    if (lang() !== "en" || !DA.translateText) return {};
    const out = {}, seen = (v) => {
      if (typeof v === "string") { const t = v.trim() ? DA.translateText(v) : v; if (t !== v) out[v] = t; }
      else if (Array.isArray(v)) v.forEach(seen);
      else if (v && typeof v === "object") Object.values(v).forEach(seen);
    };
    seen([deck.slides, deck.own]);
    return out;
  }

  async function load(ui) {
    const of = ui.m;
    ui.memo.loading = of;
    try {
      ui.memo.deck = await DA.api.get(H.base(ui.ctx) + "/strategy?lang=" + lang());
      ui.memo.deckOf = of;
    } catch (err) { ui.memo.error = err.message; ui.memo.deckOf = of; }
    ui.redraw();
  }

  H.page("strategy", {
    title: "Stratégie",
    lead: "La présentation pour la direction, écrite à partir de vos données : où l'IA aide, avec quels outils et à quel prix, ce qui est prouvé, et la décision que vous demandez.",
    tables: ["settings"],
    actions(ui) {
      const deck = ui.memo.deck;
      return [H.guarded(ui, el("button", { type: "button", class: "btn btn-small", onclick: () => ui.open("settings") }, "Message et décision")),
        deck ? el("button", { type: "button", class: "btn btn-small", onclick: () => window.print() }, "Imprimer") : null,
        deck ? el("button", { type: "button", class: "btn btn-small", onclick: () => DA.api.download(H.base(ui.ctx) + "/strategy.pptx", { lang: lang(), words: words(deck) }).catch((err) => DA.toast(err.message, "error")) }, "PowerPoint (.pptx)") : null,
        deck ? el("button", { type: "button", class: "btn btn-primary btn-small", onclick: () => present(deck.slides) }, "Présenter") : null];
    },
    draw(ui) {
      if (ui.memo.deckOf !== ui.m && ui.memo.loading !== ui.m) load(ui);
      const deck = ui.memo.deck;
      if (!deck) return el("p", { class: "muted", role: "status" }, ui.memo.error || "Préparation des diapositives…");
      const pages = deck.slides.map((s, i) => slide(s, i + 1, deck.slides.length));
      setTimeout(() => pages.forEach(fitPage), 0);  // once they are on the page
      const label = (page) => { const hit = H.SHELL.nav.flatMap((g) => g.items).find(([k]) => k === page); return hit ? hit[1] : page; };
      return [deck.missing.length ? el("section", { class: "hf-s-missing" }, el("h2", null, "Pour compléter la présentation"), el("ul", { class: "hf-plain" }, deck.missing.map((x) => el("li", null, el("span", null, x.text), " ",
        x.page === "strategy" ? H.guarded(ui, el("button", { type: "button", class: "btn btn-small", onclick: () => ui.open("settings") }, "Écrire")) : el("a", { href: H.href(ui.ctx, x.page) }, label(x.page)))))) : null,
      el("div", { class: "hf-slides" }, pages)];
    },
  });
})();
