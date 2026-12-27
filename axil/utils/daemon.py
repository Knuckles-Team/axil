"""CONCEPT:MERISTEM-GBOT.cockpit.concept-5
System-tray daemon controller (GBOT-6.6): tray actions bound to window behavior.
"""

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from axil.qt.colors import DARK_COCKPIT_STYLE


class AxilDaemon(QObject):
    """Cockpit background tray daemon managing window states and quick actions."""

    show_requested = Signal()
    terminal_requested = Signal()
    exit_requested = Signal()
    health_check_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tray_icon = QSystemTrayIcon(self)

        # Set a default elegant icon representation
        # PySide6 can load standard theme icons as fallback
        icon = QIcon.fromTheme("system-run", QIcon.fromTheme("utilities-terminal"))
        self.tray_icon.setIcon(icon)
        self.tray_icon.setToolTip("Axil")

        # Context Menu
        self.menu = QMenu()
        self.menu.setStyleSheet(DARK_COCKPIT_STYLE)

        # Add Actions
        show_action = QAction("Show the window", self)
        show_action.triggered.connect(self.show_requested.emit)
        self.menu.addAction(show_action)

        term_action = QAction("Terminal", self)
        term_action.triggered.connect(self.terminal_requested.emit)
        self.menu.addAction(term_action)

        health_action = QAction("Check arbora", self)
        health_action.triggered.connect(self.health_check_requested.emit)
        self.menu.addAction(health_action)

        self.menu.addSeparator()

        exit_action = QAction("Leave Axil", self)
        exit_action.triggered.connect(self.exit_requested.emit)
        self.menu.addAction(exit_action)

        self.tray_icon.setContextMenu(self.menu)

    def start(self):
        """Display the system tray icon."""
        self.tray_icon.show()

    def stop(self):
        """Hide the system tray icon."""
        self.tray_icon.hide()
