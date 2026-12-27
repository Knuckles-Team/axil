"""The conversation: work in folders of this machine through arbora (AXIL-CLIENT-R060).

The page draws what the companion program says and sends back what the person does. It has
no script of its own: the drawing runs in a world that the text of a model can not reach,
nothing is loaded from anywhere, and every link leaves through this file.
"""

from __future__ import annotations

import json
import secrets
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QSettings, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineScript,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QFileDialog, QVBoxLayout, QWidget
from shiboken6 import delete, isValid

from axil.qt import colors
from axil.qt.companion import Companion, SignIn, address
from axil.qt.web_host import qwebchannel_source
from axil.services.operations import is_link, set_credential_source

PAGE = Path(__file__).resolve().parent.parent / "web" / "talk"
WORLD = QWebEngineScript.ScriptWorldId.ApplicationWorld
MOST_FOLDERS = 8
#: What the page may ask of the program; the credential and the end are not for it.
WISHES = frozenset(
    "say answer stop take show close open act choose delete filter accept off look"
    " dismiss files".split()
)
_ROLES = (
    "BG_PRIMARY BG_SECONDARY ACCENT_PRIMARY ACCENT_SUCCESS ACCENT_INFO ACCENT_WARNING"
    " ACCENT_DANGER DANGER_TEXT TEXT_MAIN TEXT_MUTED BORDER_COLOR EDGE_EXPIRED"
    " BUTTON_HOVER BUTTON_TEXT"
).split()


def page_source() -> str:
    """The page in one piece, with the colours of the window and a policy that loads nothing."""
    nonce = secrets.token_urlsafe(16)
    roles = "".join(
        f"--{role.lower().replace('_', '-')}: {getattr(colors, role)};"
        for role in _ROLES
    )
    style = (PAGE / "talk.css").read_text(encoding="utf-8")
    page = (PAGE / "talk.html").read_text(encoding="utf-8")
    page = page.replace("__NONCE__", nonce)
    sizes = f"--size: {colors.FONT_SIZE}px;"
    return page.replace("__STYLE__", f":root {{{roles}{sizes}}}\n{style}")


class TalkPage(QWebEnginePage):
    """A page that stays where it is."""

    def acceptNavigationRequest(self, url, kind, is_main_frame) -> bool:
        """Only the page itself loads; a link of a text never moves it."""
        return kind == QWebEnginePage.NavigationType.NavigationTypeTyped

    def createWindow(self, _kind):
        return None


class TalkBridge(QObject):
    """What the page can ask of the window."""

    told = Signal(str)

    def __init__(self, panel: TalkPanel) -> None:
        super().__init__(panel)
        self._panel = panel

    def tell(self, value: dict[str, Any]) -> None:
        self.told.emit(json.dumps(value))

    @Slot()
    def ready(self) -> None:
        self._panel.shown()

    @Slot(str)
    def wish(self, text: str) -> None:
        value = json.loads(text)
        if value.get("do") in WISHES:
            self._panel.companion.wish(value)

    @Slot(str, bool)
    def begin(self, folder: str, resume: bool) -> None:
        self._panel.begin(folder, resume=resume)

    @Slot()
    def folder(self) -> None:
        self._panel.choose_folder()

    @Slot(str)
    def link(self, target: str) -> None:
        if is_link(target):
            QDesktopServices.openUrl(QUrl(target, QUrl.ParsingMode.StrictMode))

    @Slot(str)
    def copy(self, text: str) -> None:
        QGuiApplication.clipboard().setText(text)

    @Slot()
    def sign_in(self) -> None:
        self._panel.sign_in.start()

    @Slot()
    def cancel_sign_in(self) -> None:
        self._panel.sign_in.cancel()
        self._panel.start_page()

    @Slot()
    def again(self) -> None:
        self._panel.again()

    @Slot()
    def leave(self) -> None:
        self._panel.leave()


def page_script() -> QWebEngineScript:
    """The drawing of the page, in a world of its own."""
    script = QWebEngineScript()
    script.setName("talk")
    parts = [
        (PAGE / name).read_text(encoding="utf-8")
        for name in ("parts.js", "entries.js", "talk.js")
    ]
    script.setSourceCode("\n".join([qwebchannel_source(), *parts]))
    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
    script.setWorldId(WORLD)
    return script


class Folders:
    """The folders of the last conversations, the newest first."""

    def __init__(self) -> None:
        self._settings = QSettings("arbora", "axil")

    def known(self) -> list[str]:
        """Those that are still there."""
        kept: Any = self._settings.value("folders", [])
        kept = [kept] if isinstance(kept, str) else list(kept or [])
        return [folder for folder in kept if Path(folder).is_dir()]

    def remember(self, folder: str) -> None:
        others = [known for known in self.known() if known != folder]
        self._settings.setValue("folders", [folder, *others][:MOST_FOLDERS])


class TalkPanel(QWidget):
    """The first view of the window: a start page, then the conversations."""

    #: The words of the bypass while it is on, for the sign in the tray.
    bypass = Signal(str)

    def __init__(self, worker: object | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self._folder = ""
        self._resume = False
        self._asked: set[int] = set()
        self._folders = Folders()
        self.companion = Companion(self)
        self.sign_in = SignIn(self)
        self.bridge = TalkBridge(self)
        self.companion.told.connect(self._told)
        self.companion.ended.connect(self.start_page)
        self.sign_in.page.connect(self._sign_in_page)
        self.sign_in.done.connect(self._signed_in)
        set_credential_source(address(), self.companion.credential)

        # Without a name the profile keeps nothing on the disk.
        self._profile = QWebEngineProfile(self)
        self.view = QWebEngineView(self)
        page = TalkPage(self._profile, self.view)
        page.setBackgroundColor(colors.BG_PRIMARY)
        channel = QWebChannel(page)
        channel.registerObject("talk", self.bridge)
        page.setWebChannel(channel, WORLD)
        page.scripts().insert(page_script())
        self.view.setPage(page)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)
        self.view.setHtml(page_source())

    # ---- the start page ----------------------------------------------------

    def shown(self) -> None:
        """The page stands: show the conversation that was wanted, or where to begin."""
        if self._folder:
            self.begin(self._folder, resume=self._resume)
        else:
            self.start_page()

    def start_page(self, why: str = "") -> None:
        self.bypass.emit("")
        self.bridge.tell(
            {"kind": "start", "folders": self._folders.known(), "why": why}
        )

    def want(self, folder: str, *, resume: bool = False) -> None:
        """The folder that this window was started with."""
        self._folder, self._resume = folder, resume

    def choose_folder(self) -> None:
        first = self._folder or next(iter(self._folders.known()), str(Path.home()))
        folder = QFileDialog.getExistingDirectory(self, "Work in a folder", first)
        if not folder:
            return
        if self.companion.runs:
            self.companion.wish({"do": "open", "folder": folder})
            self._folders.remember(folder)
        else:
            self.begin(folder)

    def begin(self, folder: str, *, resume: bool = False) -> None:
        """Start the program in a folder."""
        path = Path(folder)
        if not path.is_dir():
            self.start_page("There is no such folder")
            return
        self._folder, self._resume = str(path.resolve()), resume
        self.bridge.tell({"kind": "begin", "folder": self._folder})
        why = self.companion.start(self._folder, resume=resume)
        if why:
            self.start_page(why)
        else:
            self._folders.remember(self._folder)

    def again(self) -> None:
        """A new connection after the old one ended, with the conversation of the folder."""
        self.begin(self._folder, resume=True)

    def leave(self) -> None:
        self.companion.end()
        self.start_page()

    # ---- what the program and the sign-in say ------------------------------

    def _told(self, value: dict[str, Any]) -> None:
        if value.get("kind") == "copy":
            QGuiApplication.clipboard().setText(str(value.get("text") or ""))
            return
        if value.get("kind") == "state":
            self._watch(value)
        self.bridge.tell(value)

    def _watch(self, state: dict[str, Any]) -> None:
        """Call the person when a new question waits, and keep the sign of the bypass."""
        label = (state.get("bypass") or {}).get("label")
        self.bypass.emit(str(label or ""))
        asked = {
            int(tab["asking"]["number"])
            for tab in state.get("tabs") or []
            if tab.get("asking")
        }
        if asked - self._asked:
            QApplication.alert(self.window())
        self._asked = asked

    def _sign_in_page(self, page: str) -> None:
        self.bridge.tell({"kind": "signing", "page": page})
        QDesktopServices.openUrl(QUrl(page, QUrl.ParsingMode.StrictMode))

    def _signed_in(self, why: str) -> None:
        if why:
            self.start_page(why)
        elif self._folder:
            self.again()
        else:
            self.start_page()

    def cleanup(self) -> None:
        """The window closes: end the turns and the program."""
        self.sign_in.cancel()
        self.companion.end()
        set_credential_source("", None)
        # The view and its page end now, before the profile that they use.
        if isValid(self.view):
            delete(self.view)
