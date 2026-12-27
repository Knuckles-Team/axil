// The window around the conversation: tabs, question, message box, lists and the bypass.
"use strict";

const $ = (id) => document.getElementById(id);
const show = (id, on) => { $(id).hidden = !on; };
// A question that just came takes no answer yet: a click meant for something else is no yes.
const TOO_SOON_MS = 400;
let bridge = null;
let state = null;
let shownTab = null;
let question = null;
let overKey = "";
let names = { tab: null, all: [], at: 0, asked: 0 };
const drafts = new Map();

const wish = (value) => bridge.wish(JSON.stringify(value));
const act = (name) => wish({ do: "act", name });
const host = { copy: (text) => bridge.copy(text), link: (target) => bridge.link(target) };
const talk = () => state && state.tabs.find((tab) => tab.tab === state.at);
const button = (text, act, props) => el("button", { text, on: { click: act }, ...props });

// ---- pages ---------------------------------------------------------------

const page = (name) => { for (const id of ["start", "signing", "work"]) show(id, id === name); };

const showStart = (news) => {
  state = null;
  show("shade", false);
  show("start-why", Boolean(news.why));
  $("start-why").textContent = news.why;
  $("start-folders").replaceChildren(...news.folders.map((folder) => el("div", { class: "known" },
    el("div", {}, el("div", { text: folder.split("/").filter(Boolean).pop() || folder }), el("div", { class: "quiet", text: folder, title: folder })),
    button("Go on", () => bridge.begin(folder, true), { title: "The newest conversation in this folder" }),
    button("New", () => bridge.begin(folder, false), { title: "A new conversation in this folder" }))));
  page("start");
  $("start-folder").focus();
};

// ---- the head ------------------------------------------------------------

const PHASES = { opening: "opens", running: "works", stopping: "stops", away: "away", closed: "closed" };
const tabState = (tab) => tab.asking ? "asks you" : PHASES[tab.phase] || (tab.news ? "new" : "");

const showTabs = () => $("tabs").replaceChildren(...state.tabs.map((tab) => {
  const word = tabState(tab);
  const at = tab.tab === state.at;
  return el("div", { class: at ? "tab at" : "tab" },
    el("button", { role: "tab", "aria-selected": String(at), title: tab.folder, on: { click: () => wish({ do: "show", tab: tab.tab }) } },
      tab.name, word ? el("span", { class: tab.asking ? "state asks" : "state", text: word }) : null),
    button("\u00d7", () => wish({ do: "close", tab: tab.tab }), { class: "close", "aria-label": `Close ${tab.name}`, title: "Close (Ctrl+W)" }));
}));

const showPlace = (tab) => {
  $("folder").textContent = tab.folder + (tab.branch ? `  (${tab.branch})` : "");
  $("folder").title = tab.folder;
  $("model").textContent = `Model: ${tab.model || "the choice of arbora"}`;
  $("usage").textContent = tab.usage && tab.usage[1] ? `${Math.round((100 * tab.usage[0]) / tab.usage[1])} % of the context` : "";
  show("ask-again", tab.edits_allowed);
};

const showBypassSign = () => {
  const mode = state.bypass;
  $("approvals").textContent = mode.label ? "Approvals: bypass" : "Approvals: you are asked";
  show("bypass-on", Boolean(mode.label));
  $("bypass-on").classList.toggle("counts", mode.accepted);
  if (mode.label) {
    $("bypass-on").replaceChildren(el("span", { text: mode.label.replace(/: F4$/, "") }),
      mode.can_accept ? button("Look at it", () => act("bypass")) : "", button("End it now", () => wish({ do: "off" })));
  }
};

// ---- the question ----------------------------------------------------------

const ANSWERS = { no: ["No", "no"], once: ["Yes, this once", ""], session: ["Yes, in this session", ""] };

const showQuestion = (tab) => {
  const asked = tab.asking;
  const key = asked && `${tab.tab}/${asked.number}`;
  if (key === question) return;
  question = key;
  show("question", Boolean(asked));
  if (!asked) { $("question").replaceChildren(); return; }
  const buttons = asked.answers.map((answer) => button(ANSWERS[answer][0],
    () => wish({ do: "answer", tab: tab.tab, number: asked.number, answer }), { class: ANSWERS[answer][1], disabled: true }));
  $("question").replaceChildren(
    el("h2", { text: asked.words }),
    asked.dangers.length ? el("div", { class: "danger", text: `It ${asked.dangers.join(", ")}` }) : "",
    el("div", { class: "detail", tabindex: "0" }, detailOf(asked.detail)),
    el("div", { class: "row" }, ...buttons),
    el("div", { class: "scope quiet", text: asked.scope ? `Yes in this session: ${asked.scope}.` : "A yes is for this one step only." }));
  setTimeout(() => buttons.forEach((one) => { one.disabled = false; }), TOO_SOON_MS);
};

// ---- below the conversation -------------------------------------------------

const noticeOf = (tab) => {
  if (state.needs_sign_in) return ["You are not signed in to arbora.", button("Sign in", () => bridge.sign_in(), { class: "main" })];
  if (state.lost) return [`The connection ended: ${state.lost}`, button("Connect again", () => bridge.again()), button("Start page", () => bridge.leave())];
  if (tab.lost) return [tab.lost];
  if (tab.away) return [`The connection is away and is made again: ${tab.away}`];
  if (tab.elsewhere) return ["Another window has this conversation.", button("Go on here", () => wish({ do: "take", tab: tab.tab }))];
  if (tab.no_model) return ["The model of this conversation is gone.", button("Choose a model", () => act("model"))];
  return null;
};

const showBelow = (tab) => {
  show("plan", tab.plan.length > 0);
  $("plan").replaceChildren(...tab.plan.map((step) => el("div", {}, el("span", { class: "state", text: step.state }), el("span", { text: step.text }))));
  const notice = noticeOf(tab);
  show("notice", Boolean(notice));
  if (notice) $("notice").replaceChildren(el("div", { class: "row" }, el("span", { text: notice[0] }), ...notice.slice(1)));
  show("queue", tab.queued.length > 0);
  $("queue").textContent = `Waits for its turn: ${tab.queued.join(" / ")}`;
  const works = tab.phase === "running" || tab.phase === "stopping";
  show("stop", works);
  $("stop").disabled = tab.phase === "stopping";
  $("status").classList.toggle("working", works && !tab.asking);
  $("status").textContent = state.said || (tab.asking ? "arbora waits for your answer" : works ? (tab.phase === "stopping" ? "stops" : "works") : "");
  const empty = !$("entries").children.length;
  show("empty", empty);
  $("empty").textContent = tab.phase === "opening" ? "The conversation opens." : `What do you want to do in ${tab.folder}?`;
};

// ---- lists and panels over the conversation -----------------------------------

const closeOver = () => { overKey = ""; show("shade", false); wish({ do: "dismiss" }); $("message").focus(); };

const showItems = (box, over) => {
  const items = over.items.map(([at, name, about]) => el("div", {},
    el("button", { on: { click: () => wish({ do: "choose", at }) } }, el("span", { class: "name", text: name }), el("span", { class: "about", text: about })),
    over.kind === "sessions" ? button("Delete", () => wish({ do: "delete", at })) : null));
  if (items.length) items[0].classList.add("at");
  box.replaceChildren(...items);
};

const moveIn = (box, by) => {
  const all = [...box.children];
  const at = all.findIndex((one) => one.classList.contains("at"));
  const next = all[Math.max(0, Math.min(all.length - 1, at + by))];
  if (!next) return;
  if (all[at]) all[at].classList.remove("at");
  next.classList.add("at");
  next.scrollIntoView({ block: "nearest" });
};

const listKeys = (event) => {
  const box = $("over").querySelector(".items");
  if (event.key === "ArrowDown") moveIn(box, 1);
  else if (event.key === "ArrowUp") moveIn(box, -1);
  else if (event.key === "Enter") { const at = box.querySelector(".at button"); if (at) at.click(); }
  else return;
  event.preventDefault();
};

const showList = (over) => {
  const key = `${over.kind}/${over.title}`;
  if (overKey !== key) {
    overKey = key;
    const input = el("input", { type: "text", "aria-label": "Search", placeholder: over.kind === "folders" ? "A folder" : "Search",
      on: { input: () => wish({ do: "filter", text: input.value }), keydown: listKeys } });
    input.value = over.typed;
    $("over").replaceChildren(el("h2", { text: over.title }), input, el("div", { class: "quiet note-line" }), el("div", { class: "items" }));
    show("shade", true);
    input.focus();
  }
  $("over").querySelector(".note-line").textContent = over.note || (over.items.length ? "" : "Nothing has this name");
  showItems($("over").querySelector(".items"), over);
};

const lines = (title, all) => all.length ? el("div", {}, el("h3", { text: title }), el("ul", {}, ...all.map((text) => el("li", { text })))) : null;

const showBypass = (mode) => {
  const key = `bypass/${JSON.stringify(mode)}`;
  if (overKey === key) return;
  overKey = key;
  let words = "Arbora asks you before each change, command and call.";
  if (!mode.known) words = mode.why || "Arbora has not told it yet.";
  else if (!mode.allowed) words = "An administrator of arbora has not allowed the bypass.";
  else if (mode.label) words = mode.label.replace(/: F4$/, "");
  const row = el("div", { class: "row" },
    mode.can_accept ? button("Use it in this window", () => wish({ do: "accept", yes: true })) : null,
    mode.on && mode.accepted ? button("Do not use it in this window", () => wish({ do: "accept", yes: false })) : null,
    mode.on ? button("End it now", () => wish({ do: "off" }), { class: "no" }) : null,
    mode.page && mode.allowed ? button("Open arbora's page", () => bridge.link(mode.page), { title: mode.page }) : null,
    button("Look again", () => wish({ do: "look" })), button("Close", closeOver));
  $("over").replaceChildren(el("h2", { text: "Bypass of approvals" }), el("div", { class: "text" }, el("p", { text: words }),
    mode.warning ? el("p", { class: "quiet", text: mode.warning }) : null, lines("It covers", mode.covers), lines("You are always asked", mode.stays),
    mode.page && mode.allowed ? el("p", { class: "quiet", text: "It is switched on only at arbora's page, after a fresh sign-in. The bounds of the folder stay." }) : null), row);
  show("shade", true);
  row.lastElementChild.focus();
};

const KEYS = [["Enter", "Send. Shift+Enter makes a new line"], ["Esc", "Stop the running turn, or close a list"], ["F2", "Earlier conversations"], ["F3", "Choose the model"],
  ["F4", "Bypass of approvals"], ["F5", "Ask again before every edit"], ["F7", "Work in another folder"], ["F8", "Go to the question; Tab goes to its answers"],
  ["Ctrl+T", "New conversation"], ["Ctrl+W", "Close this conversation"], ["Alt+Left, Alt+Right", "The conversation beside this one"], ["Ctrl+P or /", "All actions"], ["@", "Name a file"]];

const showHelp = () => {
  overKey = "help";
  const close = button("Close", closeOver);
  $("over").replaceChildren(el("h2", { text: "Keys" }), el("dl", { class: "text" }, ...KEYS.flatMap(([key, words]) => [el("dt", { text: key }), el("dd", { text: words })])), el("div", { class: "row" }, close));
  show("shade", true);
  close.focus();
};

const showOver = () => {
  if (state.over) showList(state.over);
  else if (state.bypass.shown) showBypass(state.bypass);
  else if (overKey && overKey !== "help") { overKey = ""; show("shade", false); $("message").focus(); }
};

// ---- the message box -----------------------------------------------------------

const fit = () => { const box = $("message"); box.style.height = "auto"; box.style.height = `${box.scrollHeight + 2}px`; };

const send = () => {
  const text = $("message").value;
  if (!text.trim() || !talk()) return;
  wish({ do: "say", tab: state.at, text });
  $("message").value = "";
  fit();
  follow = true;
};

const wordAt = () => {
  const box = $("message");
  const before = box.value.slice(0, box.selectionStart);
  const found = /(?:^|\s)@(\S*)$/.exec(before);
  return found && { from: before.length - found[1].length - 1, to: before.length, text: found[1].toLowerCase() };
};

const showNames = () => {
  const word = wordAt();
  const fits = word && names.tab === state.at ? names.all.filter((name) => name.toLowerCase().includes(word.text)).slice(0, 12) : [];
  show("names", fits.length > 0);
  $("names").replaceChildren(...fits.map((name) => el("button", { role: "option", text: name, on: { click: () => takeName(name) } })));
  if (fits.length) $("names").firstElementChild.classList.add("at");
};

const takeName = (name) => {
  const box = $("message");
  const word = wordAt();
  if (word) box.setRangeText(`${name} `, word.from, word.to, "end");
  show("names", false);
  box.focus();
};

const typed = () => {
  fit();
  if (!talk()) return;
  if ($("message").value === "/") { $("message").value = ""; act("actions"); return; }
  if (!wordAt()) { show("names", false); return; }
  if (names.tab !== state.at || Date.now() - names.asked > 10000) {
    names = { tab: state.at, all: names.tab === state.at ? names.all : [], asked: Date.now() };
    wish({ do: "files", number: state.at });
  }
  showNames();
};

const messageKeys = (event) => {
  if (event.isComposing) return;
  const open = !$("names").hidden;
  if (open && (event.key === "ArrowDown" || event.key === "ArrowUp")) { moveIn($("names"), event.key === "ArrowDown" ? 1 : -1); event.preventDefault(); return; }
  if (open && (event.key === "Enter" || event.key === "Tab")) { $("names").querySelector(".at").click(); event.preventDefault(); return; }
  if (event.key === "Enter" && !event.shiftKey) { send(); event.preventDefault(); }
};

// ---- the view of the newest text --------------------------------------------------

let follow = true;
const toEnd = () => { const log = $("log"); log.scrollTop = log.scrollHeight; };
const scrolled = () => {
  const log = $("log");
  follow = log.scrollHeight - log.scrollTop - log.clientHeight < 48;
  show("newest", !follow);
};

// ---- news ----------------------------------------------------------------------------

const showState = (news) => {
  state = news;
  page("work");
  const tab = talk();
  if (!tab) return;
  if (shownTab !== state.at) {
    drafts.set(shownTab, $("message").value);
    $("message").value = drafts.get(state.at) || "";
    shownTab = state.at;
    follow = true;
    fit();
    if ($("shade").hidden) $("message").focus();
  }
  showTabs();
  showPlace(tab);
  showBypassSign();
  showQuestion(tab);
  showBelow(tab);
  showOver();
  if (follow) toEnd();
};

const NEWS = {
  start: showStart,
  begin: () => { shownTab = null; question = null; overKey = ""; drafts.clear(); $("entries").replaceChildren(); $("question").replaceChildren(); show("shade", false); },
  signing: (news) => { $("signing-page").textContent = news.page; page("signing"); $("signing-copy").onclick = () => bridge.copy(news.page); },
  state: showState,
  entries: (news) => { takeEntries($("entries"), news, host); show("empty", !news.count); if (follow) toEnd(); },
  back: (news) => {
    const known = news.tab === shownTab ? $("message").value : drafts.get(news.tab) || "";
    const text = known ? `${news.text}\n${known}` : news.text;
    if (news.tab === shownTab) { $("message").value = text; fit(); } else drafts.set(news.tab, text);
  },
  files: (news) => { if (news.number === names.tab) { names.all = news.answer; showNames(); } },
};

// ---- keys --------------------------------------------------------------------------------

const ACTION_KEYS = { F2: "sessions", F3: "model", F4: "bypass", F5: "ask", "Ctrl+t": "new", "Ctrl+w": "close", "Ctrl+p": "actions", "Alt+ArrowLeft": "previous", "Alt+ArrowRight": "next" };

const escape = () => {
  if (!$("shade").hidden) closeOver();
  else if (!$("names").hidden) show("names", false);
  else if (!$("stop").hidden) $("stop").click();
};

const OWN_KEYS = { F1: showHelp, F7: () => bridge.folder(), F8: () => $("question").focus(), Escape: escape };

document.addEventListener("keydown", (event) => {
  if (!state) return;
  const key = `${event.ctrlKey || event.metaKey ? "Ctrl+" : ""}${event.altKey ? "Alt+" : ""}${event.key}`;
  if (OWN_KEYS[key]) OWN_KEYS[key]();
  else if (ACTION_KEYS[key]) act(ACTION_KEYS[key]);
  else return;
  event.preventDefault();
});

const clicks = {
  "start-folder": () => bridge.folder(), "signing-cancel": () => bridge.cancel_sign_in(), new: () => act("new"), "ask-again": () => act("ask"),
  model: () => act("model"), approvals: () => act("bypass"), more: () => act("actions"), newest: () => { follow = true; toEnd(); show("newest", false); },
  stop: () => wish({ do: "stop", tab: state.at }), send,
};
for (const [id, act] of Object.entries(clicks)) $(id).addEventListener("click", act);
$("shade").addEventListener("mousedown", (event) => { if (event.target === $("shade")) closeOver(); });
$("message").addEventListener("input", typed);
$("message").addEventListener("keydown", messageKeys);
$("log").addEventListener("scroll", scrolled, { passive: true });

new QWebChannel(qt.webChannelTransport, (channel) => {
  bridge = channel.objects.talk;
  bridge.told.connect((text) => { const news = JSON.parse(text); if (NEWS[news.kind]) NEWS[news.kind](news); });
  bridge.ready();
});
