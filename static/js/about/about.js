/* « About »: what Dynamite | Framework is, where it comes from and who made it, for every signed-in account.
   Static page: the sign-in illustration, the key facts, the story of the tool and its author's signature.
   Text built with el(), never innerHTML. */
(function () {
  "use strict";
  const { el, clear } = DA;

  const FACTS = [["Python", "bibliothèque standard seulement"], ["0", "ressource externe, aucun CDN"],
    ["1 serveur", "le vôtre"], ["2026", "pensé et construit avec Claude, d'Anthropic"]];

  // [text, class or null]
  const TEXT = [
    ["Dynamite | Framework sert à transformer une entreprise un processus à la fois. Headframe tient les processus, leurs outils et "
      + "leurs agents IA, les gains et les risques ; Diamond, les fonctions, leurs concepts et leur DFMEA ; Goldmine, Exploration, Agile, Dynamite, Testing, Tools, Training et Timesheet "
      + "font le travail autour."],
    ["Les processus sont l'échafaudage. Ce qui monte au milieu, c'est ce qu'on construit pour un client : un logiciel, une carte, une "
      + "machine, ou les trois."],
    ["Il vient de DynamiteAgile, l'atelier de conception de produit du même auteur : son noyau, ses thèmes et ses outils. "
      + "Les deux plateformes sont séparées ; celle-ci travaille un étage plus haut, au niveau de l'entreprise."],
    ["Trois idées le guident. Une fonction à la fois, la plus rentable d'abord. Une action n'est pas une preuve : c'est l'essai qui "
      + "dit qu'un risque est contrôlé. Et la satisfaction des employés et des clients est la clé de la réussite."],
    ["Il est 100 % personnalisable : chaque équipe l'adapte à ses besoins, à son domaine et à ses mots."],
    ["Une bonne transformation commence par la bonne question : « pour qui ? », avant « avec quelle IA ? ».", "ab-quote"],
  ];

  function render(main) {
    clear(main);
    main.append(el("article", { class: "ab-page", "aria-labelledby": "ab-title" },
      el("div", { class: "ab-art" }, el("img", { src: "/img/sketch/hero.svg", alt: "", width: 520, height: 380 })),
      el("p", { class: "ab-kicker" }, "Dynamite | Framework · logiciel libre · processus et co-intelligence"),
      el("h1", { id: "ab-title" }, "L'échafaudage de ce que vous construisez"),
      el("ul", { class: "ab-facts", "aria-label": "L'outil en bref" }, FACTS.map(([big, small]) =>
        el("li", { class: "ab-fact" }, el("strong", null, big), el("span", null, small)))),
      el("div", { class: "ab-text" }, TEXT.map(([p, cls]) => el("p", { class: cls || null }, p))),
      el("footer", { class: "ab-sign" }, el("p", { class: "ab-sign-name" }, "Jean-Philippe Desbiens"),
        el("p", { class: "ab-sign-role" }, "Auteur de Dynamite | Framework")),
      el("p", { class: "ab-note" }, "Version de l'outil : " + (((DA.session || {}).about || {}).version || "—") + "."),
      el("p", { class: "ab-note" }, "Logiciel libre sous licence MIT (fichier LICENSE) : "
        + "utilisez-le, modifiez-le et redistribuez-le librement, en gardant la mention de l'auteur.")));
  }

  DA.registerModule("about", render);
})();
