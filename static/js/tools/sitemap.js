/* « Accueil », the map of the site (0.7.0, D-F-050): every tool on its plot around what is being built; a click opens the tool.
   The picture (static/img/sketch/site.svg, tools/visual_site.py) is decorative and holds no word: the names are links laid over it, so they
   are read, translated and reached with the keyboard. On a narrow screen the picture gives way to the same links, each with its model. */
(function () {
  "use strict";
  const { el } = DA;

  /* key -> middle of the bottom edge of its name, in % of the picture: visual_site.site_labels(); tests/test_visual.py compares them.
     In the order of the work, the order of the Tab key. */
  const AT = {
    debuter: [9.79, 74.17], headframe: [21.23, 62.83], goldmine: [44.1, 40.17], diamond: [32.66, 51.5], exploration: [32.66, 74.17], agile: [44.1, 85.5],
    dynamite: [66.97, 85.5], testing: [55.53, 96.83], tools: [78.4, 51.5], training: [89.84, 62.83], timesheet: [78.4, 74.17], dashboard: [66.97, 40.17],
  };

  function plot(key, session) {
    const core = key === "debuter" || key === "dashboard";
    const mod = core ? null : session.modules.find((m) => m.key === key && m.available);
    if (!core && !mod) return null;  // turned off by the administrator, or closed to this person: no name, nothing to click
    const node = el("a", { class: "sm-plot", href: core ? "#/" + key : "#/" + DA.addressOf(key), "data-key": key, "data-tip": (DA.NAV.items[key] || [])[1] || null },
      DA.markImg(key, "sm-mark"), el("span", { class: "sm-name" }, core ? DA.t("nav." + key) : mod.label));
    node.style.left = AT[key][0] + "%";
    node.style.top = AT[key][1] + "%";
    return node;
  }

  DA.siteMap = (session) => el("nav", { class: "sm", "aria-label": "Carte du chantier", "data-new": "F0.7.0-site-map" },
    DA.picture("site", 1030, 600, "sm-ground"), Object.keys(AT).map((key) => plot(key, session)));

  /* Who to ask (D-B-016): users with a job title in the access rules. Under the map of « Accueil » (out of app.js, 0.7.4). */
  DA.directory = async function (main) {
    let people = [];
    try { people = (await DA.api.get("/api/directory")).people; } catch (err) { return; }
    if (!people.length) return;
    main.append(el("section", { class: "home-directory" },
      el("h2", null, "Qui contacter ?"),
      el("p", { class: "muted" }, "Quand une question dépasse une donnée déjà documentée (jugement, décision, "
        + "arbitrage, contexte non écrit). Contact : en personne, sur site."),
      el("div", { class: "directory" }, people.map((p) => el("article", { class: "directory-card" },
        el("h3", null, p.display_name),
        el("p", { class: "dir-title" }, p.title),
        p.expertise ? el("p", null, el("strong", null, "Expertise : "), p.expertise) : null,
        p.route_when ? el("p", null, el("strong", null, "S'adresser à lui quand : "), p.route_when) : null)))));
  };
})();
