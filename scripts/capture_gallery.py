"""Photograph the window for the README and the documentation (AXIL-CLIENT-R064).

The real window runs without a screen and talks to a stand-in of arbora on this machine.
Every name and number is made up. No account, server or stored sign-in is used.

  python scripts/capture_gallery.py           take every picture again
  python scripts/capture_gallery.py --check   fail when a picture is not the noted one
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PICTURES = ROOT / "docs" / "assets" / "screenshots"
MANIFEST = PICTURES / "manifest.json"
DATA = Path(__file__).with_name("gallery_data.json")
COMPANION = ROOT / "tests" / "support" / "stand_in_tuig.py"
#: The views that the gallery shows, in the order of the documentation.
SHOWN = ("talk", "deck", "fleet", "dashboard", "usage", "gallery", "world")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def faults() -> list[str]:
    """What is wrong with the kept pictures; nothing when all is well."""
    noted = json.loads(MANIFEST.read_text(encoding="utf-8"))["pictures"]
    wrong = [f"{name}: not in the manifest" for name in SHOWN if name not in noted]
    for name, known in noted.items():
        path = PICTURES / f"{name}.png"
        if not path.is_file():
            wrong.append(f"{name}: no picture")
        elif digest(path) != known:
            wrong.append(f"{name}: another picture than the noted one")
    return wrong


def stand_in() -> ThreadingHTTPServer:
    """Arbora's operation route on this machine, with the made-up answers."""
    answers = json.loads(DATA.read_text(encoding="utf-8"))["operations"]

    class Route(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            asked = self.rfile.read(int(self.headers.get("content-length") or 0))
            op = self.path.rsplit("/", 1)[-1]
            if op == "ecosystem.widgets.read":
                op += ":" + json.loads(asked)["widget"]
            known = op in answers
            error = {"code": "NOT_FOUND", "message": "", "details": {}}
            body = {"ok": known, "meta": {}, "result": answers.get(op), "error": error}
            text = json.dumps(body).encode()
            self.send_response(200 if known else 404)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(text)))
            self.end_headers()
            self.wfile.write(text)

        def log_message(self, format: str, *args: object) -> None:
            """Say nothing."""

    server = ThreadingHTTPServer(("127.0.0.1", 0), Route)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def alone(home: Path, url: str) -> None:
    """Give this process a home of its own and the stand-in as its only arbora."""
    for name in [one for one in os.environ if one.startswith(("ARBORA_", "AGENT_"))]:
        del os.environ[name]
    os.environ.update(
        HOME=str(home),
        XDG_CONFIG_HOME=str(home / "config"),
        ARBORA_URL=url,
        QT_QPA_PLATFORM="offscreen",
        QTWEBENGINE_DISABLE_SANDBOX="1",
        QTWEBENGINE_CHROMIUM_FLAGS="--disable-gpu",
    )
    sys.path.insert(0, str(ROOT))


def conversation(folder: Path) -> None:
    """What the stand-in of the companion says in the folder of the picture."""
    says = json.loads(DATA.read_text(encoding="utf-8"))["conversation"]
    folder.mkdir()
    lines = "\n".join(json.dumps(one) for one in says)
    (folder / "says.jsonl").write_text(lines, encoding="utf-8")
    (folder / "answers.json").write_text("{}", encoding="utf-8")


def photograph(home: Path) -> None:
    """Open each view in the real window and keep what it paints."""
    from PySide6.QtCore import QEventLoop, QTimer
    from PySide6.QtWidgets import QApplication

    def wait(milliseconds: int) -> None:
        loop = QEventLoop()
        QTimer.singleShot(milliseconds, loop.quit)
        loop.exec()

    app = QApplication.instance() or QApplication(["axil"])
    from axil.axil import Axil
    from axil.qt import companion
    from axil.qt.views import place_of
    from axil.qt.world_panel import WorldPanel

    companion.program = lambda: str(COMPANION)
    folder = home / "garden-shop"
    conversation(folder)
    window = Axil()
    window.resize(1280, 800)
    window.show()
    wait(1500)
    PICTURES.mkdir(parents=True, exist_ok=True)
    for name in SHOWN:
        if name == "talk":
            window.open_conversation(str(folder))
            wait(5000)
        window.switch_view(place_of(name))
        page = window.centralStackWidget.currentWidget()
        if isinstance(page, WorldPanel):
            page.run_query()
        wait(2500)
        window.grab().save(str(PICTURES / f"{name}.png"))
    window.leave()
    app.processEvents()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        wrong = faults()
        print("\n".join(wrong) or "the gallery is the noted one")
        return int(bool(wrong))
    server = stand_in()
    with tempfile.TemporaryDirectory() as home:
        alone(Path(home), f"http://127.0.0.1:{server.server_address[1]}")
        photograph(Path(home))
    noted = {name: digest(PICTURES / f"{name}.png") for name in SHOWN}
    taken = time.strftime("%Y-%m-%d", time.gmtime())
    text = json.dumps({"taken": taken, "data": "made up", "pictures": noted}, indent=2)
    MANIFEST.write_text(text + "\n", encoding="utf-8")
    sys.stdout.flush()
    # The browser parts of Qt end badly without a screen; the pictures are on the disk.
    os._exit(0)


if __name__ == "__main__":
    raise SystemExit(main())
