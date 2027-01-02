/* Dynamite - the short syntax of the « Source » mode: text -> page JSON (D-A-035) and page JSON -> text (out of editor.js, 0.7.4, D-F-055).
   Both ways agree: a page written out and read again is the same page (JSA-7).
   - A line that ends with « \ » goes to the next line inside the same paragraph; in a cell of a table, « <br> » does.
   - What is indented under a list item belongs to it: a list inside a list, a second paragraph, a block of code.
   - « \ » before a sign makes it plain text: \* \_ \[ … Anywhere else a « \ » is a « \ » (C:\dossier, \\serveur\partage). Written out only
     where the text would otherwise be read as a sign.
   What still cannot be written here (code that holds a « ` », say) is found by DY.sourceLoses(doc), and the editor says so. */
(function () {
  "use strict";
  const DY = DA.dynamite;

  /* Characters set apart while a text is read or written, in the private area of Unicode (E000 and E001 belong to ai_import.js) */
  const shift = (base) => (s) => Array.from(s, (c) => (c.charCodeAt(0) < 128 ? String.fromCharCode(base + c.charCodeAt(0)) : c)).join("");
  const plain = shift(0xE100);    // reading: this sign is plain text
  const sign = shift(0xE200);     // writing: this sign is syntax
  const escaped = shift(0xE300);  // writing: this sign is plain text, and needs its « \ »
  const reveal = (s) => s.replace(/[\uE100-\uE17F]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xE100));
  const SIGNS = "*_~`[]{}|#>-+.):!<";

  /* ---------- Text -> JSON ---------- */
  const INLINE = [
    "(`[^`]+`)",                                                                // 1 code
    "(\\{\\{status:(gray|blue|green|yellow|red):([^}]{1,40})\\}\\})",           // 2 status, 3 colour, 4 text
    "(\\{\\{(red|orange|green|blue|purple|gray):((?:(?!\\}\\})[\\s\\S])+)\\}\\})",  // 5 colour, 6 name, 7 inner
    "(\\*\\*\\*((?:(?!\\*\\*\\*)[\\s\\S])+)\\*\\*\\*)",                         // 8 bold and italic, 9 inner
    "(\\*\\*((?:(?!\\*\\*)[\\s\\S])+)\\*\\*)",                                  // 10 bold, 11 inner
    "(__((?:(?!__)[\\s\\S])+)__)",                                              // 12 underline, 13 inner
    "(~~((?:(?!~~)[\\s\\S])+)~~)",                                              // 14 strike, 15 inner
    "(\\*([^*\\s][^*]*)\\*)",                                                   // 16 italic, 17 inner
    "(\\[([^\\]]+)\\]\\((?:<((?:https?:\\/\\/|#\\/)[^\\s<>]*)>|((?:https?:\\/\\/|#\\/)(?:[^\\s()]|\\([^\\s()]*\\))*))\\))",  // 18 link, 19 text, 20-21 href
  ].join("|");

  /* « \* » and what stands between two « ` » are text: their signs are set apart before anything else is looked for */
  function protect(s, inCell) {
    let out = "";
    for (let i = 0; i < s.length;) {
      if (s[i] === "\\") {
        const run = /^\\+/.exec(s.slice(i))[0].length, next = s[i + run];
        if (next && SIGNS.includes(next)) {
          out += "\\".repeat(run >> 1) + (run % 2 ? plain(next) : "");
          i += run + (run % 2);
        } else { out += s.slice(i, i + run); i += run; }
      } else if (s[i] === "`" && s.indexOf("`", i + 1) > i + 1) {
        const end = s.indexOf("`", i + 1), code = s.slice(i + 1, end);
        out += "`" + plain(inCell ? code.replace(/(\\+)\|/g, (all, run) => "\\".repeat(run.length >> 1) + "|") : code) + "`";
        i = end + 1;
      } else { out += s[i]; i += 1; }
    }
    return out;
  }

  function withMark(nodes, ...marks) {
    return nodes.map((n) => (n.type === "text" ? Object.assign({}, n, { marks: (n.marks || []).concat(marks) }) : n));
  }

  function inlineOf(text) {  // text: protected
    const out = [], re = new RegExp(INLINE, "g");
    let last = 0, m;
    while ((m = re.exec(text))) {
      if (m.index > last) out.push({ type: "text", text: reveal(text.slice(last, m.index)) });
      if (m[1]) out.push({ type: "text", text: reveal(m[1].slice(1, -1)), marks: ["code"] });
      else if (m[2]) out.push({ type: "status", text: reveal(m[4]).trim(), color: m[3] });
      else if (m[5]) out.push(...withMark(inlineOf(m[7]), { type: "color", color: m[6] }));
      else if (m[8]) out.push(...withMark(inlineOf(m[9]), "bold", "italic"));
      else if (m[10]) out.push(...withMark(inlineOf(m[11]), "bold"));
      else if (m[12]) out.push(...withMark(inlineOf(m[13]), "underline"));
      else if (m[14]) out.push(...withMark(inlineOf(m[15]), "strike"));
      else if (m[16]) out.push(...withMark(inlineOf(m[17]), "italic"));
      else if (m[18]) out.push(...withMark(inlineOf(m[19]), { type: "link", href: reveal(m[20] || m[21]) }));
      last = m.index + m[0].length;
    }
    if (last < text.length) out.push({ type: "text", text: reveal(text.slice(last)) });
    return out;
  }
  const parseInline = (text) => inlineOf(protect(text));

  const TABLE_SEP = /^\|?(\s*:?-{3,}:?\s*\|)+\s*:?-{0,}:?\s*\|?$/;
  function tableCells(line) {
    const t = line.trim().replace(/^\|/, ""), cells = [""];
    for (let i = 0; i < t.length; i++) {
      if (t[i] === "|") cells.push("");
      else if (t[i] === "\\" && i + 1 < t.length) { cells[cells.length - 1] += t[i] + t[i + 1]; i += 1; }  // « \| » is a bar inside the cell
      else cells[cells.length - 1] += t[i];
    }
    if (cells.length > 1 && !cells[cells.length - 1].trim()) cells.pop();
    return cells.map((c) => inlineOf(protect(c, true).trim().replace(/\s*<br\s*\/?>\s*/gi, "\n")));
  }

  const endsWithBreak = (line) => /(?:^|[^\\])(?:\\\\)*\\$/.test(line);
  /* the lines of one paragraph: a space between two of them, or a new line after « \ » */
  function joined(lines) {
    return lines.map((line, i) => {
      if (i === lines.length - 1) return line;
      if (!endsWithBreak(line)) return line + " ";
      const run = /\\+$/.exec(line)[0].length;
      return line.slice(0, -run) + "\\".repeat(run >> 1) + "\n";
    }).join("");
  }

  const MARKER = /^([-*]|\d+[.)])(\s+|$)/;
  const blank = (line) => !line.trim();
  const indent = (line) => /^[\t ]*/.exec(line)[0].replace(/\t/g, "    ").length;
  function outdent(line, columns) {
    let i = 0;
    for (let n = 0; n < columns && (line[i] === " " || line[i] === "\t"); i += 1) n += line[i] === "\t" ? 4 : 1;
    return line.slice(i);
  }

  const FENCE = /^(`{3,})\s*[\w+#.-]{0,20}$/;
  /* one list, from lines[i]: [block, the line after it]. A blank line ends it, except before the next step of a numbered list (its
     number goes on; a block of code between the two belongs to the step above) */
  function listAt(lines, i) {
    const base = indent(lines[i]), ordered = /^\d/.test(lines[i].trim()), items = [];
    const next = (k) => { let n = k; while (n < lines.length && blank(lines[n])) n += 1; return n; };
    function nextStep(k, number) {
      let n = next(k);
      const fence = n < lines.length && FENCE.exec(lines[n].trim());
      if (fence) {
        for (n += 1; n < lines.length && lines[n].trim() !== fence[1];) n += 1;
        n = next(n + 1);
      }
      const m = n < lines.length && indent(lines[n]) >= base && indent(lines[n]) < base + 2 && MARKER.exec(lines[n].trim());
      return m && /^\d/.test(m[1]) && parseInt(m[1], 10) > number ? n : 0;
    }
    while (i < lines.length && !blank(lines[i]) && indent(lines[i]) < base + 2) {
      const m = MARKER.exec(lines[i].trim());
      if (!m || /^\d/.test(m[1]) !== ordered) break;
      const inner = [lines[i].trim().slice(m[0].length)], offset = m[1].length + 1;
      let cut = 0;
      for (i += 1; i < lines.length; i += 1) {
        if (blank(lines[i])) {
          const n = next(i);
          if (n === lines.length || indent(lines[n]) < base + 2) {
            const step = ordered ? nextStep(i, parseInt(m[1], 10)) : 0;
            if (step) { inner.push(...lines.slice(i, step)); i = step; }
            break;
          }
        } else if (indent(lines[i]) < base + 2) break;
        else if (!cut) cut = Math.min(indent(lines[i]), base + offset);
        inner.push(outdent(lines[i], cut || base + offset));
      }
      items.push(inner[0] ? parseBlocks(inner, true) : parseBlocks(inner.slice(1)));
    }
    return [{ type: ordered ? "ordered_list" : "bullet_list", items }, i];
  }

  /* textFirst: the first line is text whatever it looks like (the line of a list item) */
  function parseBlocks(lines, textFirst) {
    const out = [];
    let para = [];
    const flush = () => {
      if (para.length) out.push({ type: "paragraph", content: parseInline(joined(para)) });
      para = [];
    };
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      const t = line.trim();
      let m;
      if (!t) { flush(); continue; }
      if (textFirst && i === 0) { para.push(t); continue; }
      if ((m = t.match(/^(`{3,})\s*([\w+#.-]{0,20})$/))) {
        flush();
        const code = [], left = indent(line);
        for (i++; i < lines.length && lines[i].trim() !== m[1]; i++) code.push(left ? outdent(lines[i], left) : lines[i]);
        out.push({ type: "code", lang: m[2] || "", text: code.join("\n") });
      } else if ((m = t.match(/^:::(info|note|warning|success)$/i))) {
        flush();
        const inner = [];
        let depth = 1, fence = null;
        for (i++; i < lines.length; i++) {
          const x = lines[i].trim(), f = /^(`{3,})/.exec(x);
          if (fence) { if (x === fence) fence = null; }
          else if (f) fence = f[1];
          else if (/^:::(info|note|warning|success)$/i.test(x)) depth++;
          else if (x === ":::" && --depth === 0) break;
          inner.push(lines[i]);
        }
        out.push({ type: "panel", kind: m[1].toLowerCase(), content: parseBlocks(inner) });
      } else if ((m = t.match(/^\[\[([A-Za-z][A-Za-z0-9]{1,9}-\d+)\]\]$/))) {
        flush();
        out.push({ type: "ticket", key: m[1].toUpperCase() });
      } else if (/^\[\[(toc|tdm|table des matières)\]\]$/i.test(t)) {
        flush();
        out.push({ type: "toc" });
      } else if (/^\[\[(sous-pages|children)\]\]$/i.test(t)) {
        flush();
        out.push({ type: "children" });
      } else if (t.startsWith("|")) {
        flush();
        const rows = [];
        let header = false;
        for (; i < lines.length && lines[i].trim().startsWith("|"); i++) {
          if (rows.length === 1 && !header && TABLE_SEP.test(lines[i].trim())) { header = true; continue; }
          rows.push(tableCells(lines[i]));
        }
        i--;
        out.push({ type: "table", header, rows });
      } else if ((m = t.match(/^!\[((?:\\\]|[^\]]){0,300})\]\(image:(\d{1,12})\)$/))) {
        flush();
        out.push({ type: "image", id: Number(m[2]), alt: reveal(protect(m[1])).trim() });
      } else if (/^(-{3,}|\*{3,})$/.test(t)) {
        flush();
        out.push({ type: "rule" });
      } else if ((m = t.match(/^(#{1,3})\s+(.*)$/))) {
        flush();
        const title = [m[2]];
        while (endsWithBreak(title[title.length - 1]) && i + 1 < lines.length && !blank(lines[i + 1])) { i += 1; title.push(lines[i].trim()); }
        out.push({ type: "heading", level: m[1].length, content: parseInline(joined(title)) });
      } else if (/^>/.test(t)) {
        flush();
        const inner = [];
        for (; i < lines.length && /^>/.test(lines[i].trim()); i++) inner.push(lines[i].trimStart().replace(/^>\s?/, ""));
        i--;
        out.push({ type: "quote", content: parseBlocks(inner) });
      } else if ((m = MARKER.exec(t)) && (m[2] || (i + 1 < lines.length && !blank(lines[i + 1]) && indent(lines[i + 1]) >= indent(line) + 2))) {
        flush();
        const [list, after] = listAt(lines, i);
        out.push(list);
        i = after - 1;
      } else {
        para.push(t);
      }
    }
    flush();
    return out;
  }

  function parse(text) { return { type: "doc", content: parseBlocks(String(text || "").split(/\r?\n/)) }; }

  /* ---------- one way to say a page, to compare two of them ---------- */
  const markName = (mark) => (typeof mark === "string" ? mark : mark.type + ":" + (mark.href || mark.color || ""));
  function sameInline(nodes) {  // spaces at the edge of a line, and bold or italic on a space, are not seen
    const out = [];
    (nodes || []).forEach((n) => {
      if (n.type === "status") { out.push(["[" + n.color + ":" + n.text.trim() + "]", "status"]); return; }
      const marks = [...new Set((n.marks || []).map(markName))].sort();
      Array.from((n.text || "").replace(/\u00A0/g, " ")).forEach((c) => out.push([c, c === "\n" ? "" : c === " " ? marks.filter((m) => m !== "bold" && m !== "italic").join(",") : marks.join(",")]));
    });
    const edge = (i) => i < 0 || i >= out.length || out[i][0] === "\n";
    for (let i = 0; i < out.length;) if (/^\s$/.test(out[i][0]) && out[i][0] !== "\n" && edge(i - 1)) out.splice(i, 1); else i += 1;
    for (let i = out.length - 1; i >= 0; i -= 1) if (/^\s$/.test(out[i][0]) && (out[i][0] !== "\n" || i === out.length - 1) && edge(i + 1)) out.splice(i, 1);
    while (out.length && out[0][0] === "\n") out.shift();
    const runs = [];
    out.forEach(([c, m]) => { const last = runs[runs.length - 1]; if (last && last[1] === m && m !== "status") last[0] += c; else runs.push([c, m]); });
    return runs;
  }
  function sameBlock(b) {
    if (b.type === "paragraph" || b.type === "heading") return [b.type, b.level || 0, sameInline(b.content)];
    if (b.items) return [b.type, b.items.map(sameBlocks).filter((it) => it.length)];
    if (b.type === "quote" || b.type === "panel") return [b.type, b.kind || "", sameBlocks(b.content)];
    if (b.type === "table") return [b.type, !!b.header, b.rows.map((row) => row.map(sameInline))];
    return [b.type, b.lang || "", b.text || "", b.key || "", b.id || 0, (b.alt || "").trim()];
  }
  const sameBlocks = (blocks) => (blocks || []).map(sameBlock).filter((b) => (b[0] !== "paragraph" && b[0] !== "heading") || b[2].length).filter((b) => !/_list$/.test(b[0]) || b[1].length);
  const same = (a, b) => JSON.stringify(sameBlocks(a)) === JSON.stringify(sameBlocks(b));

  /* ---------- JSON -> text ---------- */
  const SHORT_HREF = /^(?:[^\s()]|\([^\s()]*\))*$/;
  const MARK_ORDER = ["code", "bold", "italic", "underline", "strike", "color", "link"];  // from the text outwards
  const LINE_START = /^(?:[-*](?=\s|$)|\d+[.)](?=\s|$)|#{1,3}\s|>|\||:::|```|-{3,}$|\*{3,}$|\[\[|!\[)/;
  const AMBIGUOUS = /[*_~`[\]{}<]/g;

  function wrapped(whole, mark) {  // the new lines at its edges stay out of the signs: a « * » alone at the start of a line would open a list
    const [, before, s, after] = /^(\s*\n)?([\s\S]*?)(\n\s*)?$/.exec(whole);
    return (before || "") + (s ? marked(s, mark) : "") + (after || "");
  }
  function marked(s, mark) {
    if (mark === "code") return s.split("\n").map((line) => (line ? sign("`" + line + "`") : "")).join("\n");
    if (mark === "bold") return s.trim() ? sign("**") + s + sign("**") : s;
    if (mark === "italic") return s.trim() ? /^\s*/.exec(s)[0] + sign("*") + s.trimStart() + sign("*") : s;
    if (mark === "underline") return sign("__") + s + sign("__");
    if (mark === "strike") return sign("~~") + s + sign("~~");
    if (mark && mark.type === "color") return sign("{{" + mark.color + ":") + s + sign("}}");
    if (mark && mark.type === "link") return sign("[") + s + sign("](" + (SHORT_HREF.test(mark.href) ? mark.href : "<" + mark.href + ">") + ")");
    return s;
  }
  /* which: the text nodes whose signs get their « \ »; starts: so do the signs that open a line; inCell: so does each « | » */
  function signed(nodes, which, starts, inCell) {
    const order = (mark) => MARK_ORDER.indexOf(typeof mark === "string" ? mark : mark.type);
    const s = nodes.map((n) => {
      if (n.type === "status") return sign("{{status:" + n.color + ":" + n.text + "}}");
      const marks = (n.marks || []).slice().sort((a, b) => order(a) - order(b)), code = marks.includes("code");
      const text = !inCell ? n.text : code ? n.text.replace(/(\\*)\|/g, "$1$1\\|") : n.text.replace(/\|/g, escaped);
      return marks.reduce(wrapped, which(n) && !code ? text.replace(AMBIGUOUS, escaped) : text);
    }).join("");
    return s.split("\n").map((l) => l.trim()).map((line, i) => {
      const m = (starts(i) || line.startsWith(":::")) && LINE_START.exec(line);
      if (!m) return line;
      const at = /^\d/.test(line) ? m[0].length - 1 : 0;
      return line.slice(0, at) + escaped(line[at]) + line.slice(at + 1);
    }).join("\n");
  }
  function written(s, newline) {
    return s.replace(/(\\*)([\s\S]|$)/g, (all, run, c) => {
      const code = c.charCodeAt(0);
      if (c === "\n") return run + run + newline;
      if (code >= 0xE300 && code < 0xE380) return run + run + "\\" + String.fromCharCode(code - 0xE300);
      if (code >= 0xE200 && code < 0xE280) { const real = String.fromCharCode(code - 0xE200); return (real === "\\" ? run : run + run) + real; }
      return (c && SIGNS.includes(c) ? run + run : run) + c;
    });
  }
  /* no space and no new line at either end of a paragraph, a title or a cell */
  function trimmed(nodes) {
    const out = (nodes || []).filter((n) => n.type === "status" || n.text).map((n) => Object.assign({}, n));
    while (out.length && out[0].type === "text" && !(out[0].text = out[0].text.trimStart())) out.shift();
    while (out.length && out[out.length - 1].type === "text" && !(out[out.length - 1].text = out[out.length - 1].text.trimEnd())) out.pop();
    return out;
  }
  /* the lightest writing that reads back the same: no « \ » at all, then at the start of the lines, then where a node needs it, then everywhere */
  function lightest(nodes, back, options) {
    const o = Object.assign({ newline: "\\\n", starts: () => true }, options);
    const content = trimmed(nodes), never = () => false;
    const faulty = (n) => !back(written(signed([n], never, o.starts, o.inCell), o.newline), [n]);
    const ways = [[never, never], [never, o.starts], [faulty, o.starts], [() => true, o.starts]];
    let text = "";
    for (const [which, starts] of ways) {
      text = written(signed(content, which, starts, o.inCell), o.newline);
      if (back(text, content)) break;
    }
    return text;
  }

  const paragraph = (b, first) => lightest(b.content, (s, nodes) => same(parseBlocks(s.split("\n"), first), [{ type: "paragraph", content: nodes }]), first ? { starts: (i) => i > 0 } : null);
  const heading = (b) => "#".repeat(b.level) + " " + lightest(b.content, (s, nodes) => same(parseBlocks(("# " + s).split("\n")), [{ type: "heading", level: 1, content: nodes }]), { starts: () => false });
  const cell = (nodes) => lightest(nodes, (s, want) => { const got = tableCells("| " + s + " |"); return got.length === 1 && JSON.stringify(sameInline(got[0])) === JSON.stringify(sameInline(want)); },
    { newline: "<br>", starts: () => false, inCell: true });

  const full = (items) => items.map((it) => it.filter((b) => sameBlocks([b]).length)).filter((it) => it.length);
  function item(blocks, marker) {
    const pad = " ".repeat(marker.length + 1), inside = (s) => s.split("\n").map((l) => (l ? pad + l : l)).join("\n");
    const text = blocks[0].type === "paragraph", rest = text ? blocks.slice(1) : blocks;
    const head = text ? marker + " " + inside(paragraph(blocks[0], true)).slice(pad.length) : marker;
    if (!rest.length) return head;
    return head + (text && !rest[0].items ? "\n\n" : "\n") + inside(serializeBlocks(rest));
  }

  function table(b) {
    const line = (row) => "| " + row.map(cell).join(" | ") + " |";
    // a second row made of « --- » would be read as the line under a header
    const out = b.rows.map((row, i) => { const s = line(row); return i === 1 && !b.header && TABLE_SEP.test(s) ? "| \\" + s.slice(2) : s; });
    if (b.header) out.splice(1, 0, "| " + b.rows[0].map(() => "---").join(" | ") + " |");
    return out.join("\n");
  }

  function serializeBlocks(nodes) {
    return (nodes || []).filter((b) => sameBlocks([b]).length).map((b) => {
      switch (b.type) {
        case "paragraph": return paragraph(b);
        case "heading": return heading(b);
        case "bullet_list": return full(b.items).map((it) => item(it, "-")).join("\n");
        case "ordered_list": return full(b.items).map((it, i) => item(it, (i + 1) + ".")).join("\n");
        case "quote": return serializeBlocks(b.content).split("\n").map((l) => (l ? "> " + l : ">")).join("\n");
        case "code": {
          const longest = (b.text.match(/^\s*`{3,}/gm) || []).reduce((n, s) => Math.max(n, s.trim().length), 2), fence = "`".repeat(longest + 1);
          return fence + (b.lang || "") + "\n" + b.text + "\n" + fence;
        }
        case "rule": return "---";
        case "panel": return ":::" + b.kind + "\n" + serializeBlocks(b.content) + "\n:::";
        case "ticket": return "[[" + b.key + "]]";
        case "image": return "![" + (b.alt || "").replace(/\]/g, "\\]") + "](image:" + b.id + ")";
        case "toc": return "[[toc]]";
        case "children": return "[[sous-pages]]";
        case "table": return table(b);
        default: return "";
      }
    }).filter(Boolean).join("\n\n");
  }

  function serialize(doc) { return serializeBlocks((doc || {}).content); }

  /* ---------- what « Source » would change in this page ---------- */
  function words(b) {
    if (b.items) return b.items.map((it) => it.map(words).join(" ")).join(" ");
    if (b.rows) return b.rows.map((row) => row.map((c) => words({ content: c })).join(" ")).join(" ");
    if (Array.isArray(b.content)) return b.content.map((n) => (n.content || n.items || n.rows ? words(n) : n.text || n.key || "")).join("");
    return b.text || b.alt || b.key || "";
  }
  /* null: nothing. Else the words of the first block that would not come back the same */
  function sourceLoses(doc) {
    const blocks = ((doc || {}).content || []).filter((b) => sameBlocks([b]).length);
    if (same(parse(serialize(doc)).content, blocks)) return null;
    const bad = blocks.find((b) => !same(parse(serializeBlocks([b])).content, [b])) || blocks[0];
    return words(bad).replace(/\s+/g, " ").trim().slice(0, 90) || "…";
  }

  const pageWords = (doc) => ((doc || {}).content || []).map(words).join(" ").replace(/\s+/g, " ").trim().slice(0, 90);

  Object.assign(DY, { parse, serialize, sourceLoses, pageWords });
})();
