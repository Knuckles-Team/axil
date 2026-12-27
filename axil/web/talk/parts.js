// The text of a model as elements. Every text goes in as text and never as markup.
"use strict";

const el = (tag, props, ...children) => {
  const made = document.createElement(tag);
  for (const [name, value] of Object.entries(props || {})) {
    if (name === "on") for (const [event, act] of Object.entries(value)) made.addEventListener(event, act);
    else if (name in made && typeof value !== "string") made[name] = value;
    else if (name === "text") made.textContent = value;
    else if (name === "class") made.className = value;
    else made.setAttribute(name, value);
  }
  made.append(...children.filter((child) => child !== null && child !== undefined));
  return made;
};

const codeLines = (lines) => {
  const pre = el("pre");
  lines.forEach((line, at) => {
    if (at) pre.append("\n");
    for (const [kind, text] of line) pre.append(kind ? el("span", { class: `c-${kind}`, text }) : text);
  });
  return pre;
};

const PLAIN = { p: "p", quote: "blockquote", item: "li", em: "em", strong: "strong", del: "del", row: "tr", cell: "td" };

// Makes the elements of one part. `host` holds what a click asks for: link and copy.
const part = (one, host, inHead) => {
  if (typeof one === "string") return document.createTextNode(one);
  const inside = (head) => (one.c || []).map((child) => part(child, host, head));
  switch (one.t) {
    case "h": return el(`h${Math.min(6, Math.max(1, one.level))}`, {}, ...inside());
    case "code": return el("code", { text: one.text });
    case "br": return el("br");
    case "hr": return el("hr");
    case "task": return document.createTextNode(one.done ? "[x] " : "[ ] ");
    case "list": {
      const list = el(one.first === null ? "ul" : "ol", {}, ...inside());
      if (one.first !== null) list.start = one.first;
      return list;
    }
    case "table": return el("div", { class: "wide" }, el("table", {}, ...inside()));
    case "head": return el("tr", {}, ...inside(true));
    case "cell": return el(inHead ? "th" : "td", {}, ...inside());
    case "block": return el("div", { class: "code" },
      el("div", { class: "who" }, el("span", { text: one.language || "text" }),
        el("button", { text: "Copy", on: { click: () => host.copy(one.text) } })),
      codeLines(one.lines));
    case "link": return link(one, inside(), host);
    case "picture": return el("span", { class: "target" }, "Picture ", ...inside(), ` (${one.to})`);
    default: return el(PLAIN[one.t] || "span", {}, ...inside());
  }
};

// The real target stands beside a link whose words say something else.
const link = (one, words, host) => {
  const opens = /^https?:\/\//i.test(one.to);
  const made = opens
    ? el("a", { href: "#", title: one.to, on: { click: (event) => { event.preventDefault(); host.link(one.to); } } }, ...words)
    : el("span", {}, ...words);
  return made.textContent === one.to ? made : el("span", {}, made, el("span", { class: "target", text: ` (${one.to})` }));
};

const changeLines = (change) => el("div", { class: "change" }, ...change.lines.map(([mark, number, text]) => {
  const kind = { "+": "added", "-": "removed", "~": "quiet" }[mark] || "";
  return el("div", { class: kind }, el("span", { class: "number", text: number === null || number === undefined ? "" : String(number) }),
    el("span", { class: "mark", text: mark === "~" ? "" : mark }), el("span", { text: mark === "~" ? text || "..." : text }));
}));

const detailOf = (detail) => detail.change ? changeLines(detail.change) : el("pre", { text: detail.text });
