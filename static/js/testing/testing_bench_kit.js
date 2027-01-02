/* « Banc d'essai » (0.8.0, D-F-065), continued: putting up the two scaffolds that are ready, and the file that asks every question at once. The platform calls no
   AI: the file runs on the computer of the person (modules/testing/bench_kit.py), and its results are dropped here. */
(function () {
  "use strict";

  const { api, el, toast, field } = DA;
  const B = DA.testing.bench;

  /* ---------- nothing yet ---------- */
  B.startPage = function (data, go) {
    const tower = (l) => el("section", { class: "bn-plan" }, el("h2", null, l.name), el("p", { class: "muted" }, l.what),
      el("ol", { class: "bn-plan-floors" }, l.steps.filter((s) => s.kind !== "missing").map((s, i) => [s, i]).reverse().map(([s, i]) => el("li", null, el("span", { class: "bn-no" }, String(i + 1)), B.picto(s.picto), el("span", null, s.adds)))));
    return el("div", { class: "bn-start" }, el("div", { class: "bn-plans" }, data.ready.map(tower)),
      el("p", null, "Chaque réponse connue a été vérifiée par un deuxième calcul. Vous ajouterez ensuite vos propres cas : ceux qu'aucun modèle n'a jamais lus."),
      data.can_edit ? el("button", { type: "button", class: "btn btn-primary", "data-new": "F0.8.0-bench-start", onclick: () => go(() => api.post(B.url("start")), "Les deux échafaudages sont montés.") }, "Monter les deux échafaudages")
        : el("p", { class: "muted" }, "Une personne qui peut modifier ce Space les monte en un clic."));
  };

  /* ---------- the results, sent in small parts: an answer may be long ---------- */
  async function send(file) {
    let data;
    try { data = JSON.parse(await file.text()); } catch (_e) { throw new Error("« " + file.name + " » n'est pas un fichier de résultats. Correctif : déposez « banc_resultats_… .json »."); }
    const tries = Array.isArray(data.tries) ? data.tries : [], sum = { added: 0, already: 0, older: 0, models: new Set() };
    let part = [], size = 0;
    const flush = async () => {
      if (!part.length && tries.length) return;
      const res = await api.post(B.url("import"), { file: Object.assign({}, data, { tries: part }) });
      ["added", "already", "older"].forEach((k) => { sum[k] += res[k]; });
      res.models.forEach((n) => sum.models.add(n));
      part = []; size = 0;
    };
    for (const t of tries) {
      const weight = JSON.stringify(t).length;
      if (part.length >= 200 || (part.length && size + weight > 600000)) await flush();
      part.push(t); size += weight;
    }
    await flush();
    return sum;
  }

  const said = (s) => (!s.added ? "Ce fichier était déjà là : rien n'a été compté deux fois." : s.added + " réponses ajoutées, " + s.models.size + " modèle(s).") + (s.older ? " " + s.older + " portent sur une question changée depuis : elles ne comptent pas." : "");

  B.kit = function (data, reload) {
    let close = () => {};
    const input = el("input", { type: "file", accept: ".json,application/json", class: "bn-file", "aria-label": "Fichier de résultats" });
    const drop = el("label", { class: "bn-drop" }, el("span", null, "Déposez ici « banc_resultats_… .json »"), input);
    const take = async (file) => {
      if (!file) return;
      drop.classList.add("bn-busy");
      try { const sum = await send(file); toast(said(sum), sum.added ? "success" : "info"); close(); if (reload) await reload(); else window.dispatchEvent(new HashChangeEvent("hashchange")); }
      catch (err) { toast(err.message, "error"); }
      finally { drop.classList.remove("bn-busy"); input.value = ""; }
    };
    input.addEventListener("change", () => take(input.files[0]));
    drop.addEventListener("dragover", (ev) => { ev.preventDefault(); drop.classList.add("bn-over"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("bn-over"));
    drop.addEventListener("drop", (ev) => { ev.preventDefault(); drop.classList.remove("bn-over"); take(ev.dataTransfer.files[0]); });
    const step = (n, title, text, ...kids) => el("li", null, el("span", { class: "bn-no" }, String(n)), el("div", null, el("strong", null, title), el("p", { class: "muted" }, text), ...kids));
    close = DA.modal("Essayer un modèle", el("div", { class: "bn-kit" }, el("ol", { class: "bn-steps" },
      step(1, "Téléchargez le programme", "Un seul fichier, avec toutes vos questions. Rien à installer.", el("a", { class: "btn btn-primary", href: B.url("kit"), download: "" }, "Télécharger le programme")),
      step(2, "Ouvrez-le dans Spyder, puis F5", "Il trouve seul les modèles de votre poste (Ollama, LM Studio, llama.cpp), pose chaque question 3 fois et vérifie les réponses."),
      step(3, "Déposez les résultats", "Le programme dit où il les a écrits.", drop)),
      el("details", { class: "hf-group" }, el("summary", null, "Un modèle en ligne, ou un agent ?"), el("p", null, "En ligne : écrivez son adresse en haut du programme. Un agent : écrivez sa commande."),
        el("p", null, "Un site web : ouvrez un étage, copiez la demande, puis collez la réponse.")),
      el("p", { class: "muted" }, "Rien ne sort de votre poste, sauf si vous ajoutez un modèle en ligne. Un cas marqué « reste au bureau » ne part jamais.")));
  };
  B.field = field;
})();
