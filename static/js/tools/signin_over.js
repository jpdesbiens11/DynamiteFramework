/* A session that expires while someone works (0.7.4, D-F-055): the sign-in form comes over the page instead of replacing it. Below, the
   page is neither shown nor reachable. The same person signs in again and finds it as it was, text included; for somebody else it is
   drawn afresh. app.js draws the form in DA.over.open() and asks DA.over.close(user) what to do next. */
(function () {
  "use strict";
  const { el } = DA;
  let cover = null;

  function open(who) {
    if (cover) return cover.node;
    const under = [...document.body.children].filter((n) => n.tagName !== "SCRIPT" && n.id !== "toasts");
    cover = { node: el("div", { class: "signin-over" }), who, under, x: window.scrollX, y: window.scrollY, focus: document.activeElement };
    under.forEach((n) => n.classList.add("under-signin"));
    document.body.append(cover.node);
    return cover.node;
  }

  /* true: the page is as it was left and there is nothing to draw */
  function close(user) {
    if (!cover) return false;
    const was = cover, same = !!user && user.id === was.who.id;
    cover = null;
    was.node.remove();
    was.under.forEach((n) => n.classList.remove("under-signin"));
    if (!same) {  // what the other person had open does not pass on
      DA.unsaved.forget(null);
      document.querySelectorAll("body > .modal-backdrop, body > .kept-text").forEach((n) => n.remove());
      return false;
    }
    window.scrollTo(was.x, was.y);
    if (!DA.unsaved.any()) return false;
    if (was.focus && was.focus.isConnected) was.focus.focus({ preventScroll: true });
    window.dispatchEvent(new CustomEvent("da:signed-in"));
    DA.toast("Vous revoilà : votre page est comme vous l'aviez laissée, texte compris.", "success");
    return true;
  }

  DA.over = { open, close, on: () => !!cover };
})();
