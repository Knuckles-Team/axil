// The entries of the shown conversation. Only what changed is made again.
"use strict";

const entryMakers = {
  person: (one) => el("div", {}, el("div", { class: "who", text: "You" }), el("div", { class: "person", text: one.text })),
  agent: (one, host) => el("div", {},
    el("div", { class: "who" }, "Agent", el("button", { text: "Copy", on: { click: () => host.copy(one.text) } })),
    el("div", { class: "answer" }, ...one.parts.map((child) => part(child, host)))),
  thought: (one) => el("details", { class: "thought" }, el("summary", { text: "Thought" }), el("div", { text: one.text })),
  note: (one) => el("div", { class: one.bad ? "note bad" : "note", text: one.text }),
  tool: (one, host) => {
    const words = one.state.split(" ")[0].toLowerCase();
    const line = [
      el("span", { class: "title", text: one.title }),
      one.came ? el("span", { class: "came", text: one.came }) : null,
      el("span", { class: `state ${words}`, text: one.state }),
      one.page ? el("button", { text: "Decide on arbora's page", title: one.page, on: { click: (event) => { event.preventDefault(); host.link(one.page); } } }) : null,
    ];
    const kind = `tool${one.below ? " below" : ""}${one.program ? " program" : ""}`;
    if (!one.details.length) return el("div", { class: kind }, el("div", { class: "line" }, ...line));
    return el("details", { class: kind }, el("summary", { class: "line" }, ...line), el("div", { class: "in" }, ...one.details.map(detailOf)));
  },
};

const makeEntry = (one, host) => {
  const made = entryMakers[one.k](one, host);
  made.classList.add("entry");
  made.hidden = Boolean(one.hidden);
  return made;
};

// Takes changed entries into `box`; an opened part stays open when it is made again.
const takeEntries = (box, news, host) => {
  if (news.whole) box.replaceChildren();
  for (const [at, one] of news.parts) {
    const made = makeEntry(one, host);
    const old = box.children[at];
    if (!old) { box.append(made); continue; }
    if (old.tagName === "DETAILS" && made.tagName === "DETAILS") made.open = old.open;
    old.replaceWith(made);
  }
  while (box.children.length > news.count) box.lastElementChild.remove();
};
