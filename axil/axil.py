#!/usr/bin/env python3
import argparse
import importlib
import inspect
import logging
import os
import sys
import warnings
from typing import Any

from PySide6.QtCore import Qt, QTimer, Signal, Slot
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QMainWindow,
    QSplitter,
    QStackedWidget,
    QSystemTrayIcon,
    QTextEdit,
    QWidget,
)

# Suppress annoying library warnings
warnings.filterwarnings("ignore", message="Couldn't find ffmpeg or avconv.*")

# Append directories for local execution
sys.path.append(os.path.dirname(__file__))

# Local imports
from axil.qt.colors import DARK_COCKPIT_STYLE
from axil.qt.confirm_dialog import ConfirmBroker
from axil.qt.copilot_chat import CopilotChatMixin
from axil.qt.layout_setup import (
    setup_central_pane,
    setup_console_wrapper,
    setup_detail_drawer,
    setup_sidebar,
)
from axil.qt.output_wrapper import OutputWrapper
from axil.qt.specialist_deck import SpecialistDeckMixin
from axil.qt.terminal_widget import TerminalWidget
from axil.qt.views import VIEWS, place_of

# Resolve centralized log directory via the single backend seam
from axil.services.backend_adapter import backend
from axil.services.gateway_client import GatewayClient
from axil.services.operations import set_default_confirmer
from axil.utils.agent_bridge import AgentBridgeWorker
from axil.utils.collector import Collector, end_windows
from axil.utils.daemon import AxilDaemon

axil_log_dir = backend.resolve_log_dir()
axil_log_dir.mkdir(parents=True, exist_ok=True)
axil_log_path = axil_log_dir / "axil.log"

#: How long calls in the background have to end when the window leaves.
LEAVING_MS = 5000

logger = logging.getLogger("axil")
logger.setLevel(logging.DEBUG)
formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
fh = logging.FileHandler(axil_log_path)
fh.setLevel(logging.DEBUG)
fh.setFormatter(formatter)
logger.addHandler(fh)


class Axil(SpecialistDeckMixin, CopilotChatMixin, QMainWindow):
    """
    CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
    Axil Cockpit Dashboard Window.
    """

    #: The window closed for good, and not only to the tray.
    closed = Signal()

    # Window-level widgets and collaborators the mixins and layout builders
    # populate; declared here so static type-checking resolves them.
    centralSplitter: QSplitter
    sidebar: QFrame
    centralStackWidget: QStackedWidget
    term_widget: TerminalWidget
    console: QTextEdit
    stdout_wrapper: OutputWrapper
    stderr_wrapper: OutputWrapper
    lbl_bypass: QLabel
    talk_panel: Any

    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker = AgentBridgeWorker()
        self.daemon = AxilDaemon(self)
        # One dialog for every write that arbora holds for the person.
        self.confirm_broker = ConfirmBroker(self)
        set_default_confirmer(self.confirm_broker.confirm)
        self.gateway = GatewayClient()
        self.discovered_specialists = []
        self.active_agent_card = None

        self.initialize_user_interface()
        self.setup_tray_daemon()

        # Asynchronously load specialists from Knowledge Graph after application startup
        QTimer.singleShot(100, self.async_load_specialists)

    # spec: AXIL-CLIENT-R024
    def resizeEvent(self, event):
        """Keep the three cockpit regions fitted to the window width."""
        super().resizeEvent(event)
        if hasattr(self, "centralStackWidget"):
            self._apply_region_visibility()

    def _apply_region_visibility(self):
        """The activity drawer and the console stand beside the views that write
        to them, and only from 1024 px on. The rail and the view always stay, and
        no region is ever squeezed below its minimum width."""
        view = VIEWS[self.centralStackWidget.currentIndex()]
        beside = view.activity and self.width() >= 1024
        for region in ("detail_drawer", "console"):
            widget = getattr(self, region, None)
            if widget is not None:
                widget.setVisible(beside)

    def initialize_user_interface(self):
        """
        CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
        Initialize the main user interface components.
        Refactored to orchestrate sub-components.
        """
        self.setWindowTitle("Axil")
        # spec: AXIL-CLIENT-R024 — the window's floor is the phone width.
        # Without an explicit floor the splitter's content hints (the rail,
        # the stack page and the drawer each contributing their minimum
        # size hint) clamp the window far above a phone width, and a
        # 360 px window becomes unreachable.
        self.setMinimumWidth(360)
        self.resize(1200, 800)
        self.setStyleSheet(DARK_COCKPIT_STYLE)

        self.centralSplitter = QSplitter(Qt.Horizontal)

        setup_sidebar(self)
        setup_central_pane(self)
        setup_detail_drawer(self)
        setup_console_wrapper(self)
        # spec: AXIL-CLIENT-R024 — the opening geometry follows the rule.
        self._apply_region_visibility()

    def _swap_placeholder(self, index: int, new_widget: QWidget):
        placeholder = self.centralStackWidget.widget(index)
        if placeholder is None:
            return
        self.centralStackWidget.removeWidget(placeholder)
        placeholder.deleteLater()
        self.centralStackWidget.insertWidget(index, new_widget)

    def _ensure_panel_loaded(self, index: int) -> None:
        """Import and build the panel of a view when it is opened first."""
        view = VIEWS[index]
        if not view.module or getattr(self, view.panel) is not None:
            return
        panel_cls = getattr(importlib.import_module(view.module), view.panel_class)
        # Panels that accept the app gateway share the application's
        # registry-backed client; panels that don't keep a local one.
        if "gateway" in inspect.signature(panel_cls).parameters:
            panel = panel_cls(self.worker, gateway=self.gateway)
        else:
            panel = panel_cls(self.worker)
        setattr(self, view.panel, panel)
        self._swap_placeholder(index, panel)
        ensure_loaded = getattr(panel, "ensure_loaded", None)
        if callable(ensure_loaded):
            ensure_loaded()

    def switch_view(self, index: int):
        """Show one view; its button is the only checked one."""
        self._ensure_panel_loaded(index)
        self.centralStackWidget.setCurrentIndex(index)
        getattr(self, VIEWS[index].button).setChecked(True)
        self._apply_region_visibility()

        if index == place_of("term") and not self.term_widget.fd:
            self.term_widget.start_shell("tuig")

    # spec: AXIL-CLIENT-R060
    def open_conversation(self, folder: str = "", *, resume: bool = False) -> None:
        """Show the conversation, in a folder when one was named."""
        first = self.talk_panel is None
        self.switch_view(place_of("talk"))
        if first:
            self.talk_panel.bypass.connect(self.show_bypass)
            self.talk_panel.want(folder, resume=resume)

    # spec: AXIL-CLIENT-R037
    def show_bypass(self, label: str) -> None:
        """The sign of the bypass, in the window and in the tray, while it is on."""
        self.lbl_bypass.setText(label)
        self.lbl_bypass.setVisible(bool(label))
        self.daemon.tray_icon.setToolTip(f"Axil. {label}" if label else "Axil")

    def setup_tray_daemon(self):
        """Bind Daemon trays and system states."""
        self.daemon.show_requested.connect(self.showNormal)
        self.daemon.terminal_requested.connect(
            lambda: (self.showNormal(), self.switch_view(place_of("term")))
        )
        self.daemon.health_check_requested.connect(
            lambda: (
                self.showNormal(),
                self.switch_view(place_of("deck")),
                self.run_health_check(),
            )
        )
        self.daemon.exit_requested.connect(self.leave)
        self.daemon.start()

    @Slot(str, bool)
    def log_to_console(self, text, is_stdout=True):
        self.console.moveCursor(QTextCursor.MoveOperation.End)
        self.console.insertPlainText(text)

    def closeEvent(self, event):
        """Stay in the tray, or end where the desktop has no tray to come back from."""
        in_tray = QSystemTrayIcon.isSystemTrayAvailable()
        if in_tray and self.daemon.tray_icon.isVisible():
            self.hide()
            self.daemon.tray_icon.showMessage(
                "Axil",
                "Axil goes on in the tray. Leave it there.",
                QSystemTrayIcon.Information,
                2000,
            )
            event.ignore()
        else:
            self.daemon.stop()
            self.stdout_wrapper.restore()
            self.stderr_wrapper.restore()
            self.end_panels()
            event.accept()
            self.closed.emit()

    def leave(self) -> None:
        """Close for good: without its tray sign the window does not stay behind it."""
        self.daemon.stop()
        self.close()

    def end_panels(self) -> None:
        """Each panel ends what it started: threads, watches and programs."""
        self.worker.close()
        for panel in self.findChildren(QWidget):
            cleanup = getattr(panel, "cleanup", None)
            if callable(cleanup):
                cleanup()


def options(arguments: list[str]) -> argparse.Namespace:
    """What the person wrote after the name of the program."""
    parser = argparse.ArgumentParser(
        prog="axil", description="The desktop window of arbora."
    )
    parser.add_argument("folder", nargs="?", default="", help="work in this folder")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="go on with the newest conversation of the folder",
    )
    return parser.parse_args(arguments)


def axil():
    wanted = options(sys.argv[1:])
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    collector = Collector(app)
    window = Axil()
    folder = wanted.folder or (os.getcwd() if wanted.resume else "")
    window.open_conversation(folder, resume=wanted.resume)
    window.show()
    window.closed.connect(app.quit)
    app.aboutToQuit.connect(window.end_panels)
    code = app.exec()
    end_windows(LEAVING_MS)
    collector.stop()
    sys.exit(code)


def main():
    axil()


if __name__ == "__main__":
    axil()
