"""CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
Cockpit layout construction for the Axil window.

Builds the window's four layout regions on behalf of the window: the left
navigation sidebar, the central stacked pane (the views of
``axil/qt/views.py``), the right activity drawer, and the
bottom console with its stream wrappers. Each builder mutates the
window's widget attributes so the window class stays a thin orchestrator.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from axil.qt.colors import (
    ACCENT_PRIMARY,
    BG_PRIMARY,
    BG_SECONDARY,
    BORDER_COLOR,
    TEXT_MUTED,
)
from axil.qt.output_wrapper import OutputWrapper
from axil.qt.terminal_widget import TerminalWidget
from axil.qt.view_head import view_head
from axil.qt.views import VIEWS


# spec: AXIL-CLIENT-R008
def _add_nav_group(window, layout, group):
    """One heading and the buttons of its views."""
    layout.addWidget(_label(group, name="NavGroup"))
    for place, view in enumerate(VIEWS):
        if view.group != group:
            continue
        button = QPushButton(view.label)
        button.setObjectName("NavButton")
        button.setCheckable(True)
        button.setAutoExclusive(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda _checked=False, i=place: window.switch_view(i))
        setattr(window, view.button, button)
        layout.addWidget(button)
        # spec: AXIL-CLIENT-R050
        button.setVisible(view.served)


def setup_sidebar(window):
    """CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
    Setup the left navigation sidebar."""
    window.sidebar = QFrame()
    window.sidebar.setObjectName("Sidebar")
    window.sidebar.setMinimumWidth(180)
    window.sidebar.setMaximumWidth(220)
    outer = QVBoxLayout(window.sidebar)
    outer.setContentsMargins(0, 12, 0, 10)
    outer.setSpacing(6)
    outer.addWidget(_label("Axil", name="NavTitle"))

    views = QWidget()
    layout = QVBoxLayout(views)
    layout.setContentsMargins(8, 0, 8, 0)
    layout.setSpacing(1)
    # Every button is a child of one widget, so exactly one of them is checked.
    for group in dict.fromkeys(view.group for view in VIEWS):
        _add_nav_group(window, layout, group)
    layout.addStretch()
    scroll = QScrollArea()
    scroll.setObjectName("NavScroll")
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setWidget(views)
    outer.addWidget(scroll, 1)

    window.lbl_bypass = _label("", name="BypassSign")
    window.lbl_bypass.setWordWrap(True)
    window.lbl_bypass.hide()
    outer.addWidget(window.lbl_bypass)
    window.lbl_status = _label("Ready", name="NavStatus")
    window.lbl_status.setWordWrap(True)
    outer.addWidget(window.lbl_status)
    window.centralSplitter.addWidget(window.sidebar)


def _label(text, style="", name=""):
    label = QLabel(text)
    label.setObjectName(name)
    if style:
        label.setStyleSheet(style)
    return label


def _setup_deck(window):
    """The scrolling deck of the agent cards."""
    window.deck_scroll = QScrollArea()
    window.deck_scroll.setWidgetResizable(True)
    window.deck_scroll.setStyleSheet(
        "QScrollArea { border: none; background: transparent; }"
    )
    window.deck_container = QWidget()
    window.deck_layout = QVBoxLayout(window.deck_container)
    window.deck_layout.setSpacing(16)
    window.deck_layout.setContentsMargins(0, 8, 8, 0)
    window.deck_scroll.setWidget(window.deck_container)
    page = QWidget()
    lines = QVBoxLayout(page)
    lines.setContentsMargins(20, 20, 20, 20)
    lines.addWidget(view_head("deck"))
    lines.addWidget(window.deck_scroll, 1)
    return page


def setup_central_pane(window):
    """CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
    Setup the main central content stacked widget."""
    window.centralStackWidget = QStackedWidget()
    window.term_widget = TerminalWidget()
    window._setup_copilot_chat()
    built = {
        "deck": _setup_deck(window),
        "term": window.term_widget,
        "chat": window.chat_container,
    }
    # A view without a widget gets its panel when the person opens it first.
    for view in VIEWS:
        if view.module:
            setattr(window, view.panel, None)
        window.centralStackWidget.addWidget(built.get(view.key) or QWidget())
    window.centralSplitter.addWidget(window.centralStackWidget)


def setup_detail_drawer(window):
    """CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
    Setup the right slide-out telemetry detail drawer."""
    window.detail_drawer = QFrame()
    window.detail_drawer.setObjectName("Drawer")
    # spec: AXIL-CLIENT-R024 — no structural minimum: the drawer's share comes
    # from the splitter distribution (capped at 400 px below), and it yields
    # entirely below 1024 px. A minimum here would raise the window's minimum
    # width above a phone width and make 360 px unreachable.
    window.detail_drawer.setMaximumWidth(400)

    drawer_layout = QVBoxLayout(window.detail_drawer)
    drawer_layout.setContentsMargins(15, 20, 15, 20)
    drawer_layout.setSpacing(12)

    drawer_title = _label(
        "Activity",
        f"font-size: 14px; font-weight: bold; color: {ACCENT_PRIMARY};",
    )
    drawer_layout.addWidget(drawer_title)

    drawer_layout.addWidget(_label("What the agents and checks said"))
    window.telemetry_log = QTextEdit()
    window.telemetry_log.setReadOnly(True)
    window.telemetry_log.setStyleSheet(
        f"background-color: {BG_PRIMARY}; border-radius: 6px; font-family: monospace; font-size: 11px;"
    )
    drawer_layout.addWidget(window.telemetry_log)

    drawer_layout.addWidget(_label("The steps of the last run"))
    window.graph_display = QLabel("No run has told its steps yet.")
    window.graph_display.setWordWrap(True)
    window.graph_display.setStyleSheet(
        f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; border-radius: 6px; padding: 10px; font-family: monospace; font-size: 11px;"
    )
    drawer_layout.addWidget(window.graph_display)

    window.centralSplitter.addWidget(window.detail_drawer)


def setup_console_wrapper(window):
    """CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
    Setup the bottom global terminal logger."""
    # Splitter sizing ratio: 15% sidebar, 50% central view, 35% right drawer
    window.centralSplitter.setSizes([200, 600, 360])
    # Only the view takes and gives space, so the navigation stays where it is.
    for region, share in enumerate((0, 1, 0)):
        window.centralSplitter.setStretchFactor(region, share)

    window.console = QTextEdit()
    window.console.setReadOnly(True)
    window.console.setMaximumHeight(150)
    window.console.setStyleSheet(
        f"background-color: {BG_PRIMARY}; color: {TEXT_MUTED}; border: none; font-family: monospace; font-size: 11px;"
    )

    window.stdout_wrapper = OutputWrapper(window, True)
    window.stdout_wrapper.outputWritten.connect(window.log_to_console)
    window.stderr_wrapper = OutputWrapper(window, False)
    window.stderr_wrapper.outputWritten.connect(window.log_to_console)

    main_layout = QVBoxLayout()
    main_layout.addWidget(window.centralSplitter)
    main_layout.addWidget(window.console)
    main_layout.setContentsMargins(0, 0, 0, 0)
    main_layout.setSpacing(0)

    container = QWidget()
    container.setLayout(main_layout)
    window.setCentralWidget(container)
