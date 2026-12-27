"""The conversation of the window, with a stand-in for the companion program."""

from __future__ import annotations

import asyncio
import json
import os
import threading
from pathlib import Path
from typing import Any

import httpx
import pytest
from PySide6.QtCore import QSettings
from PySide6.QtGui import QDesktopServices, QGuiApplication

from axil.axil import options
from axil.qt import companion as companion_module
from axil.qt.talk import WORLD, TalkPanel
from axil.services.operations import OperationsClient, set_credential_source

STAND_IN = Path(__file__).parent / "support" / "stand_in_tuig.py"
URL = "https://arbora.example"

QUESTION = {
    "number": 7,
    "words": "Change a.py?  +1 -1",
    "detail": {
        "change": {"added": 1, "removed": 1, "lines": [["-", 1, "a"], ["+", 1, "b"]]}
    },
    "answers": ["no", "once", "session"],
    "scope": "plain edits in this folder",
    "dangers": ["deletes files"],
    "money": False,
    "call": None,
}
BYPASS = {
    "known": True,
    "on": False,
    "allowed": True,
    "accepted": False,
    "covers": ["changes"],
    "stays": ["payments"],
    "warning": "",
    "why": "",
    "page": f"{URL}/bypass",
    "label": None,
    "can_accept": False,
    "shown": False,
}


def state(tab: dict[str, Any] | None = None, **more: Any) -> dict[str, Any]:
    one = {
        "tab": 1,
        "name": "shop",
        "folder": "/work/shop",
        "branch": "main",
        "session": "s",
        "model": "fast",
        "phase": "ready",
        "asking": None,
        "news": False,
        "plan": [],
        "queued": [],
        "elsewhere": False,
        "edits_allowed": False,
        "usage": [10, 100],
        "away": None,
        "lost": None,
        "no_model": False,
        **(tab or {}),
    }
    return {
        "kind": "state",
        "at": 1,
        "tabs": [one],
        "said": "",
        "lost": None,
        "address": URL,
        "over": None,
        "bypass": BYPASS,
        "earlier": 0,
        "needs_sign_in": False,
        **more,
    }


def entries(*parts: dict[str, Any], whole: bool = True) -> dict[str, Any]:
    pairs = [[at, one] for at, one in enumerate(parts)]
    return {
        "kind": "entries",
        "tab": 1,
        "count": len(parts),
        "whole": whole,
        "parts": pairs,
    }


def tool(title: str, **more: Any) -> dict[str, Any]:
    one = {
        "k": "tool",
        "id": title,
        "title": title,
        "program": False,
        "state": "done",
        "came": None,
        "page": None,
        "below": False,
        "hidden": False,
        "details": [],
    }
    return {**one, **more}


class Window:
    """One panel with its page, and the folder that the stand-in reads."""

    def __init__(self, qtbot, folder: Path) -> None:
        self.qtbot = qtbot
        self.folder = folder
        self.panel = TalkPanel()
        self.panel.resize(900, 700)
        qtbot.addWidget(self.panel)
        self.panel.show()

    def script(self, source: str) -> Any:
        answer: list[Any] = []
        self.panel.view.page().runJavaScript(source, WORLD, answer.append)
        self.qtbot.waitUntil(lambda: bool(answer), timeout=10000)
        return answer[0]

    def until(self, source: str) -> None:
        self.qtbot.waitUntil(lambda: self.script(source) is True, timeout=15000)

    def text(self, where: str) -> str:
        return self.script(f"document.querySelector({json.dumps(where)}).textContent")

    def click(self, where: str) -> None:
        self.script(f"document.querySelector({json.dumps(where)}).click(); 1")

    def begin(self, *says: dict[str, Any], **answers: list[dict[str, Any]]) -> None:
        lines = "\n".join(json.dumps(one) for one in says)
        (self.folder / "says.jsonl").write_text(lines, encoding="utf-8")
        (self.folder / "answers.json").write_text(json.dumps(answers))
        self.until("!document.getElementById('start').hidden && bridge !== null")
        self.panel.begin(str(self.folder))
        self.until("!document.getElementById('work').hidden")

    def heard(self) -> list[dict[str, Any]]:
        file = self.folder / "heard.jsonl"
        if not file.exists():
            return []
        return [json.loads(line) for line in file.read_text().splitlines()]

    def until_heard(self, **wish: Any) -> None:
        self.qtbot.waitUntil(lambda: wish in self.heard(), timeout=10000)


@pytest.fixture
def window(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(companion_module, "program", lambda: str(STAND_IN))
    monkeypatch.setenv("ARBORA_URL", URL)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("ARBORA_TOKEN", raising=False)
    QSettings.setPath(
        QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path / "set")
    )
    folder = tmp_path / "shop"
    folder.mkdir()
    one = Window(qtbot, folder)
    yield one
    one.panel.cleanup()


@pytest.mark.spec("AXIL-CLIENT-R060")
def test_a_message_goes_to_the_program_and_its_answer_shows_in_parts(window) -> None:
    link = {"t": "link", "to": "https://real.example/x", "c": ["our page"]}
    picture = {"t": "picture", "to": "https://b.example/p.png", "c": ["a cat"]}
    block = {
        "t": "block",
        "language": "python",
        "text": "x = 1",
        "lines": [[["", "x = "], ["number", "1"]]],
    }
    markup = "<img src=x onerror=alert(1)>"
    answer = {
        "k": "agent",
        "text": "all",
        "parts": [{"t": "p", "c": [markup, link, picture]}, block],
    }
    program = tool("Program", program=True, details=[{"text": "find()"}])
    call = tool("find invoices", came="26 rows", below=True)
    window.begin(
        state(),
        say=[entries({"k": "person", "text": "go"}, program, call, answer)],
    )
    window.script("$('message').value = 'go'; send(); 1")
    window.until_heard(do="say", tab=1, text="go")
    window.until("document.querySelectorAll('.entry').length === 4")
    # Markup of a text is text, a link shows its target and a picture is only named.
    assert markup in window.text(".answer")
    assert "our page (https://real.example/x)" in window.text(".answer")
    assert "Picture a cat (https://b.example/p.png)" in window.text(".answer")
    assert window.script("document.querySelectorAll('.answer img').length") == 0
    assert window.text(".c-number") == "1"
    assert "26 rows" in window.text(".tool.below")
    assert window.heard()[0]["started"] == ["--pipe", str(window.folder)]


@pytest.mark.spec("AXIL-CLIENT-R060.1")
def test_a_question_takes_only_the_answer_of_the_person(window) -> None:
    window.begin(state({"asking": QUESTION}), answer=[state()])
    window.until("!document.getElementById('question').hidden")
    shown = window.text("#question")
    assert "Change a.py?" in shown and "It deletes files" in shown
    assert "Yes in this session: plain edits in this folder." in shown
    # Nothing is chosen before, and what comes at once was meant for something else.
    focused = "document.querySelector('#question').contains(document.activeElement)"
    assert window.script(focused) is False
    assert window.script(
        "[...document.querySelectorAll('#question button')].every((b) => b.disabled)"
    )
    window.until("!document.querySelector('#question button').disabled")
    # Enter in the message box answers nothing.
    enter = "new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})"
    window.script(f"$('message').dispatchEvent({enter}); 1")
    window.click("#question button:nth-child(2)")
    window.until_heard(do="answer", tab=1, number=7, answer="once")
    assert [one for one in window.heard() if one.get("do") == "say"] == []
    window.until("document.getElementById('question').hidden")


@pytest.mark.spec("AXIL-CLIENT-R037")
def test_the_mode_is_shown_and_ends_here(window) -> None:
    signs: list[str] = []
    window.panel.bypass.connect(signs.append)
    label = "BYPASS ON, 9 min left: changes, commands and calls run without a question"
    on = {**BYPASS, "on": True, "accepted": True, "label": label}
    window.begin(
        state(bypass=on),
        act=[state(bypass={**on, "shown": True})],
        off=[state()],
    )
    window.until("!document.getElementById('bypass-on').hidden")
    assert label in window.text("#bypass-on")
    assert label in signs
    window.click("#approvals")
    window.until_heard(do="act", name="bypass")
    window.until("!document.getElementById('shade').hidden")
    panel = window.text("#over")
    assert "changes" in panel and "payments" in panel
    window.click("#over button.no")
    window.until_heard(do="off")
    window.until("document.getElementById('bypass-on').hidden")
    assert signs[-1] == ""


@pytest.mark.spec("AXIL-CLIENT-R060.2")
def test_a_model_is_chosen_from_the_list_of_arbora(window) -> None:
    items = [[0, "fast", "the default"], [3, "strong", "one"]]
    listed = {
        "title": "Choose the model",
        "kind": "models",
        "note": "",
        "typed": "",
        "items": items,
    }
    window.begin(state(), act=[state(over=listed)], choose=[state({"model": "strong"})])
    assert "fast" in window.text("#model")
    window.click("#model")
    window.until("document.querySelectorAll('#over .items > div').length === 2")
    window.click("#over .items > div:nth-child(2) button")
    window.until_heard(do="choose", at=3)
    window.until("document.getElementById('model').innerText.includes('strong')")


@pytest.mark.spec("AXIL-CLIENT-R060.3")
def test_a_lost_message_comes_back_and_a_lost_connection_is_named(window) -> None:
    back = {"kind": "back", "tab": 1, "text": "my words"}
    window.begin(state({"away": "no network", "phase": "away"}), back)
    window.until("document.getElementById('message').value === 'my words'")
    assert "no network" in window.text("#notice")
    # The program ends: the start page says why and opens the folder again.
    process = window.panel.companion._process
    process.kill()
    window.until("!document.getElementById('start').hidden")
    assert "The program ended." in window.text("#start-why")
    assert str(window.folder) in window.text("#start-folders")
    window.click(".known button")
    again = {"started": ["--pipe", str(window.folder), "--resume"]}
    window.qtbot.waitUntil(lambda: again in window.heard(), timeout=10000)


@pytest.mark.spec("AXIL-CLIENT-R061")
def test_a_person_signs_in_with_the_client_of_this_window(window, monkeypatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(
        QDesktopServices, "openUrl", lambda url: opened.append(url.toString())
    )
    window.begin(state(needs_sign_in=True, lost="Sign in with: tuig --sign-in"))
    window.until("!document.getElementById('notice').hidden")
    window.click("#notice button")
    # After the sign-in the folder goes on with its conversation.
    again = {"started": ["--pipe", str(window.folder), "--resume"]}
    window.qtbot.waitUntil(lambda: again in window.heard(), timeout=10000)
    assert opened == ["https://identity.example/sign?state=1"]
    assert Path.home().joinpath("client").read_text() == "arbora-desktop"


@pytest.mark.spec("AXIL-CLIENT-R061")
def test_the_views_use_the_sign_in_for_the_same_arbora_only(window) -> None:
    window.begin(state())
    callers: list[tuple[str, str | None]] = []

    def answer(request: httpx.Request) -> httpx.Response:
        callers.append((request.url.host, request.headers.get("authorization")))
        return httpx.Response(200, json={"ok": True, "result": {}})

    def ask(url: str) -> None:
        client = OperationsClient(url, transport=httpx.MockTransport(answer))
        asyncio.run(client.invoke("fleet.status"))

    for url in (URL, "https://other.example"):
        thread = threading.Thread(target=ask, args=(url,))
        thread.start()
        window.qtbot.waitUntil(lambda one=thread: not one.is_alive(), timeout=10000)
    assert callers == [
        ("arbora.example", "Bearer token-2"),
        ("other.example", None),
    ]
    window.panel.cleanup()
    ask(URL)
    assert callers[-1] == ("arbora.example", None)
    set_credential_source("", None)


@pytest.mark.spec("AXIL-CLIENT-R060.4")
def test_the_page_loads_nothing_and_stays_where_it_is(window, monkeypatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(
        QDesktopServices, "openUrl", lambda url: opened.append(url.toString())
    )
    window.begin(state())
    page = window.panel.view.page()
    # Neither a script of the page nor a file from elsewhere: only the own world draws.
    window.script(
        "const s = document.createElement('script'); s.textContent = 'window.ran = 1';"
        "document.body.append(s); const i = document.createElement('img');"
        "window.failed = 0; i.onerror = () => { window.failed = 1; };"
        "i.src = 'http://127.0.0.1:9/x.png'; document.body.append(i); 1"
    )
    window.until("window.failed === 1")
    ran: list[Any] = []
    page.runJavaScript("String(window.ran)", 0, ran.append)
    window.qtbot.waitUntil(lambda: bool(ran), timeout=10000)
    assert ran == ["undefined"]
    before = page.url()
    window.script("location.href = 'https://elsewhere.example/'; 1")
    window.qtbot.wait(300)
    assert page.url() == before
    # A link leaves only as an address of the web.
    for target in ("file:///etc/passwd", "javascript:1", "https://real.example/x"):
        window.panel.bridge.link(target)
    assert opened == ["https://real.example/x"]
    # The page can not ask for the credential or end the program.
    window.script("wish({do: 'credential', number: 1}); wish({do: 'quit'}); 1")
    window.script("wish({do: 'look'}); 1")
    window.until_heard(do="look")
    assert {one.get("do") for one in window.heard()} == {None, "look"}


@pytest.mark.spec("AXIL-CLIENT-R060")
def test_without_the_program_the_start_page_says_what_is_missing(
    window, monkeypatch
) -> None:
    window.until("bridge !== null")
    monkeypatch.setattr(companion_module, "program", lambda: None)
    window.panel.begin(str(window.folder))
    window.until("!document.getElementById('start-why').hidden")
    assert "tuig is not installed" in window.text("#start-why")
    assert QGuiApplication.clipboard() is not None


@pytest.mark.spec("AXIL-CLIENT-R060")
def test_the_start_names_a_folder_and_the_newest_conversation() -> None:
    wanted = options(["/work/shop", "--resume"])
    assert (wanted.folder, wanted.resume) == ("/work/shop", True)
    assert options([]).folder == ""
