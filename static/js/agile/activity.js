/* Agile - comments and history at the foot of a ticket (out of issue.js, 0.7.4). */
(function () {
  "use strict";

  const { api, el, clear, toast } = DA;
  const A = DA.agile;

  const FIELD_LABELS = { title: "titre", description: "description", priority: "priority",
    assignee_id: "assigné", parent_id: "parent", sprint_id: "sprint", version_id: "version",
    story_points: "points", due_date: "échéance", type_id: "type", status: "status", labels: "labels",
    client_summary: "synthèse client", verified_despite: "raison du passage à « Verified »" };
  function fieldLabel(name) { return FIELD_LABELS[name] || name; }

  A.activityBlock = function (ctx, issue, editable, url, reload) {
    const commentable = A.canEdit(ctx);
    const body = el("div"), past = el("div", { hidden: true });  // 0.7.4: a look at the history leaves the comment being typed where it is
    const tabs = el("div", { class: "subtabs", role: "tablist" });
    function tab(label, drawFn, active) {
      const button = el("button", { type: "button", role: "tab", class: "subtab ag-tab" + (active ? " active" : ""),
        "aria-selected": active ? "true" : "false", onclick: () => {
          tabs.querySelectorAll(".ag-tab").forEach((b) => { b.classList.remove("active"); b.setAttribute("aria-selected", "false"); });
          button.classList.add("active");
          button.setAttribute("aria-selected", "true");
          drawFn();
          body.hidden = drawFn === history;
          past.hidden = !body.hidden;
        } }, label);
      return button;
    }
    function commentNode(cm, depth) {
      const canDelete = (!cm.external_author && cm.author_id === DA.session.user.id) || A.isAdmin(ctx);
      const node = el("article", { class: "ag-comment" },
        el("div", { class: "ag-comment-head" }, A.avatar(cm.author_name),
          el("strong", null, cm.author_name || "Ancien compte"),
          cm.is_question ? el("span", { class: "badge badge-warn" }, "Question") : null,
          cm.external_author ? el("span", { class: "badge badge-neutral" }, "Externe") : null,
          cm.requirement_ref ? el("span", { class: "ag-key" }, cm.requirement_ref) : null,
          el("span", { class: "muted" }, A.relativeDate(cm.created_at)),
          commentable ? el("button", { type: "button", class: "link-btn", onclick: () => reply(cm) }, "Répondre") : null,
          editable && A.promoteComment ? el("button", { type: "button", class: "link-btn",
            title: "Reprendre ce commentaire dans la synthèse client",
            onclick: () => A.promoteComment(issue, cm, url, reload) }, "→ Synthèse") : null,
          canDelete ? el("button", { type: "button", class: "link-btn", onclick: async () => {
            const replies = issue.comments.some((x) => x.parent_comment_id === cm.id);
            if (replies && !window.confirm("Supprimer ce commentaire et ses réponses ?")) return;
            try { await api.del(url + "/comments/" + cm.id); reload(); } catch (err) { toast(err.message, "error"); }
          } }, "Supprimer") : null),
        A.richText(cm.body));
      node.classList.add("ag-comment-depth-" + Math.min(depth, 3));
      return node;
    }
    const key = "reply-" + issue.id;
    function reply(parent) {
      const existing = document.getElementById("ag-reply-form");
      if (existing && !DA.unsaved.ask(existing)) return;
      if (existing) existing.remove();
      const area = el("textarea", { rows: 2, maxlength: 10000, placeholder: "Répondre…", "aria-label": "Réponse" });
      const form = el("form", { id: "ag-reply-form", class: "ag-comment-form ag-reply-form", onsubmit: async (ev) => {
        ev.preventDefault();
        if (!area.value.trim()) return;
        try {
          await api.post(url + "/comments", { body: area.value, parent_comment_id: parent.id });
          reload();
        } catch (err) { toast(err.message, "error"); }
      } }, area, el("div", { class: "form-actions" },
        el("button", { type: "submit", class: "btn btn-primary btn-small" }, "Répondre")));
      form.classList.add("ag-comment-depth-1");
      DA.unsaved.hold(key, form, { get: () => parent.id });
      const parentNode = commentNodes.get(parent.id);
      if (parentNode) parentNode.after(form);
      else body.append(form);
      area.focus();
    }
    let commentNodes;
    function comments() {
      clear(body);
      commentNodes = new Map();
      const byParent = new Map();
      issue.comments.forEach((cm) => {
        const key = cm.parent_comment_id || 0;
        if (!byParent.has(key)) byParent.set(key, []);
        byParent.get(key).push(cm);
      });
      (function walk(parentId, depth) {
        (byParent.get(parentId) || []).forEach((cm) => {
          const node = commentNode(cm, depth);
          commentNodes.set(cm.id, node);
          body.append(node);
          walk(cm.id, depth + 1);
        });
      })(0, 0);
      if (!issue.comments.length) body.append(el("p", { class: "muted" }, "Aucun commentaire."));
      if (commentable) {
        const area = el("textarea", { rows: 3, maxlength: 10000, placeholder: "Ajouter un commentaire…",
          "aria-label": "Nouveau commentaire" });
        const question = el("label", { class: "check" },
          el("input", { type: "checkbox", id: "ag-new-question" }), "Question");
        const ref = el("input", { type: "text", maxlength: 40, placeholder: "réf. requirement (optionnel)",
          "aria-label": "Référence de requirement externe", class: "ag-small-input" });
        body.append(el("form", { class: "ag-comment-form", onsubmit: async (ev) => {
          ev.preventDefault();
          if (!area.value.trim()) return;
          try {
            await api.post(url + "/comments", { body: area.value,
              is_question: question.firstChild.checked, requirement_ref: ref.value.trim() });
            reload();
          } catch (err) { toast(err.message, "error"); }
        } }, area, el("div", { class: "form-row" }, question, ref),
        el("div", { class: "form-actions" },
          el("button", { type: "submit", class: "btn btn-primary btn-small" }, "Commenter"))));
      }
      const open = DA.unsaved.held(key), to = open && issue.comments.find((cm) => cm.id === open);
      if (to) reply(to);  // the reply being written when the page was drawn again
    }
    function history() {
      clear(past);
      past.append(el("ul", { class: "ag-history" }, issue.history.map((h) => el("li", null,
        el("strong", null, h.user_name || "Système"), " ",
        h.field === "created" ? "a créé le ticket" : ["a modifié ", el("em", null, fieldLabel(h.field)), " : ",
          el("span", { class: "muted" }, h.old_value ?? "vide"), " → ", h.new_value ?? "vide"],
        el("span", { class: "muted ag-history-date" }, " · " + A.relativeDate(h.ts))))));
    }
    tabs.append(tab("Commentaires (" + issue.comments.length + ")", () => {}, true), tab("History", history, false));
    comments();
    return el("div", { class: "ag-block" }, tabs, body, past);
  };
})();
