/* Dynamite - Ctrl+Z and Ctrl+Y of the visual editor (0.7.4, D-F-055). The browser only takes back what was typed: after a paste, a table or
   a panel, which the editor builds itself, its history no longer matched the page and Ctrl+Z ate other paragraphs (JSA-8). The editor
   keeps its own: a copy of the page and of the caret before each change, whatever made it. A run of typing is one step. */
(function () {
  "use strict";
  const DY = DA.dynamite;
  const MAX_STEPS = 200, MAX_NODES = 300000, PAUSE = 1200;  // what the memory of the browser holds without trouble

  function undoStack(surface, changed) {
    let past = [], future = [], run = null, at = 0;

    const path = (node, offset) => {
      const out = [offset];
      for (let n = node; n !== surface; n = n.parentNode) { if (!n) return null; out.unshift(Array.prototype.indexOf.call(n.parentNode.childNodes, n)); }
      return out;
    };
    const point = (way) => {
      let n = surface;
      for (const i of way.slice(0, -1)) { if (!n.childNodes[i]) break; n = n.childNodes[i]; }
      return [n, Math.min(way[way.length - 1], n.nodeType === 3 ? n.nodeValue.length : n.childNodes.length)];
    };
    function snapshot() {
      const sel = window.getSelection(), r = sel.rangeCount && surface.contains(sel.anchorNode) ? sel.getRangeAt(0) : null;
      return { nodes: Array.from(surface.childNodes, (n) => n.cloneNode(true)), size: surface.getElementsByTagName("*").length + 1,
        from: r && path(r.startContainer, r.startOffset), to: r && path(r.endContainer, r.endOffset) };
    }
    function restore(state) {
      surface.replaceChildren(...state.nodes.map((n) => n.cloneNode(true)));
      // a ticket copied before its answer came asks again
      surface.querySelectorAll("[data-block=ticket].dy-ticket-loading").forEach((n) => n.replaceWith(
        DY.render({ type: "doc", content: [{ type: "ticket", key: n.dataset.key }] }, { editable: true }).firstChild));
      surface.querySelectorAll(".dy-selected").forEach((n) => n.classList.remove("dy-selected"));
      surface.focus({ preventScroll: true });
      if (state.from && state.to) {
        const r = document.createRange(), sel = window.getSelection();
        r.setStart(...point(state.from));
        r.setEnd(...point(state.to));
        sel.removeAllRanges();
        sel.addRange(r);
        const near = r.startContainer.nodeType === 3 ? r.startContainer.parentElement : r.startContainer;
        if (near.scrollIntoView) near.scrollIntoView({ block: "nearest" });
      }
      run = null;
      changed();
    }

    /* before a change; kind: changes of the same kind that follow each other without a pause are one step */
    function step(kind) {
      const now = Date.now(), same = kind && kind === run && now - at < PAUSE;
      run = kind || null;
      at = now;
      if (same) return;
      past.push(snapshot());
      future = [];
      let size = past.reduce((n, s) => n + s.size, 0);
      while (past.length > 1 && (past.length > MAX_STEPS || size > MAX_NODES)) size -= past.shift().size;
    }
    function move(from, to) {
      if (!from.length) return false;
      to.push(snapshot());
      restore(from.pop());
      return true;
    }
    const undo = () => move(past, future), redo = () => move(future, past);

    surface.addEventListener("beforeinput", (ev) => {
      const kind = ev.inputType || "";
      if (kind === "historyUndo" || kind === "historyRedo") { ev.preventDefault(); if (kind === "historyUndo") undo(); else redo(); return; }
      step(/^insert(Text|CompositionText)$/.test(kind) ? "typing" : /^delete/.test(kind) && window.getSelection().isCollapsed ? "deleting" : "");
    });
    surface.addEventListener("keydown", (ev) => {
      const key = ev.key.toLowerCase();
      if ((ev.ctrlKey || ev.metaKey) && !ev.altKey && (key === "z" || key === "y")) {
        ev.preventDefault();
        ev.stopImmediatePropagation();
        if (key === "y" || ev.shiftKey) redo(); else undo();
      } else if (/^(arrow|home|end|page|tab)/.test(key)) run = null;
    });
    surface.addEventListener("pointerdown", () => { run = null; });

    return { step, undo, redo, reset: () => { past = []; future = []; run = null; } };
  }

  DY.undoStack = undoStack;
})();
