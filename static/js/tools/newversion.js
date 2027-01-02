/* A page opened before an update (0.7.2, D-F-053): every answer of the server names its version. When it changes, the person is told, and
   the page is loaded again at the next change of page, never while something is being typed. */
(function () {
  "use strict";
  let mine = null, told = false;

  function leave() {
    if (DA.api.pending()) setTimeout(leave, 200); else location.reload();  // what the page saves on leaving goes first
  }

  DA.sawVersion = (version) => {
    if (!version || told) return;
    if (!mine) { mine = version; return; }
    if (version === mine) return;
    told = true;
    DA.toast("Version " + version + " installée. Cette page la prendra au prochain changement de page.", "success");
    const next = () => {
      if (DA.unsaved.any()) return;  // 0.7.4: the page was only drawn again, and text is waiting on it
      window.removeEventListener("hashchange", next);
      setTimeout(leave, 200);
    };
    window.addEventListener("hashchange", next);
  };
})();
