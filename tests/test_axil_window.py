from pathlib import Path

import pytest
from PySide6.QtWidgets import QLineEdit, QSystemTrayIcon, QVBoxLayout

from axil.axil import Axil
from axil.qt.terminal_widget import TerminalBridge, TerminalWidget
from axil.qt.tool_guard import ToolGuardDialog
from axil.qt.views import VIEWS, place_of
from axil.qt.widget_mapper import AgentControlPanel
from axil.utils.agent_bridge import AgentBridgeWorker

ROOT = Path(__file__).parents[1]


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.0")
def test_genius_bot_window_instantiation(qapp):
    """Verify that the main Axil cockpit window instantiates successfully."""
    bot = Axil()
    assert bot is not None
    assert bot.windowTitle() == "Axil"
    assert bot.width() == 1200
    assert bot.height() == 800
    bot.leave()


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.2")
@pytest.mark.spec("AXIL-CLIENT-R007")
@pytest.mark.concept("GBOT-3.0")
def test_terminal_widget_instantiation(qapp):
    """Verify that our hybrid terminal emulator instantiates correctly."""
    term = TerminalWidget()
    assert term is not None
    assert isinstance(term.bridge, TerminalBridge)
    term.close()


@pytest.mark.unit
@pytest.mark.spec("AXIL-CLIENT-R007")
def test_keys_of_the_terminal_reach_the_bridge(qapp, qtbot):
    """The page connects to the window although it has no address of its own."""
    term = TerminalWidget()
    qtbot.addWidget(term)
    told: list[bool] = []

    def ask() -> bool:
        term.page().runJavaScript(
            "typeof QWebChannel === 'function'", 0, lambda one: told.append(bool(one))
        )
        return any(told)

    qtbot.waitUntil(ask, timeout=30000)


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.3")
def test_tool_guard_dialog_instantiation(qapp):
    """Verify that our secure execution guard modal instantiates with sample parameters."""
    dialog = ToolGuardDialog("test_tool", {"arg1": "val1", "arg2": 42})
    assert dialog is not None
    assert dialog.windowTitle() == "Action Authorization Required"
    assert (
        "test_tool" in dialog.args_viewer.toPlainText()
        or "arg1" in dialog.args_viewer.toPlainText()
    )
    dialog.close()


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.1")
def test_agent_control_panel_instantiation(qapp):
    """Verify that a dynamic agent control card compiles correctly from specialist schemas."""
    worker = AgentBridgeWorker()
    agent_data = {
        "name": "Data Explorer",
        "description": "Scrapes and parses structured repositories.",
        "skills": ["scrape_web", "git_operations"],
        "type": "specialist",
    }
    panel = AgentControlPanel(agent_data, worker)
    assert panel is not None
    assert "scrape_web" in panel.inputs or "task_query" in panel.inputs
    panel.close()


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.1")
@pytest.mark.spec("AXIL-CLIENT-R011")
@pytest.mark.concept("GBOT-2.0")
def test_agent_control_panel_builds_one_input_per_skill(qapp):
    """Characterize AgentControlPanel.__init__'s capability-form branch:
    a `skills` list produces exactly one QLineEdit per skill, keyed by
    skill name in `panel.inputs`."""
    worker = AgentBridgeWorker()
    agent_data = {
        "name": "Data Explorer",
        "skills": ["scrape_web", "git_operations", "summarize"],
    }
    panel = AgentControlPanel(agent_data, worker)
    assert set(panel.inputs.keys()) == {"scrape_web", "git_operations", "summarize"}
    for widget in panel.inputs.values():
        assert isinstance(widget, QLineEdit)
    panel.close()


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.1")
def test_agent_control_panel_skips_reparenting_when_layout_has_no_parent_widget(
    qapp, monkeypatch
):
    """`_add_capability_field` guards `QLayout.parentWidget()` returning
    `None` (its PySide6 stub is `QWidget | None`): previously an
    unconditional `addWidget(layout_obj.parentWidget())` would hand Qt's
    strict-typed binding a `None` argument where a `QWidget` is required.
    Simulate the no-parent-widget case directly and confirm construction
    no longer raises and the capability form still completes."""
    worker = AgentBridgeWorker()
    agent_data = {"name": "Data Explorer", "skills": ["scrape_web"]}

    monkeypatch.setattr(QVBoxLayout, "parentWidget", lambda self: None)
    panel = AgentControlPanel(agent_data, worker)
    assert "scrape_web" in panel.inputs
    panel.close()


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.1")
@pytest.mark.spec("AXIL-CLIENT-R011")
def test_agent_control_panel_parses_comma_separated_capabilities_string(qapp):
    """Characterize the `capabilities` (str) fallback path used when
    `skills` is absent/empty: a comma-separated string is split and
    stripped into individual capability names."""
    worker = AgentBridgeWorker()
    agent_data = {
        "name": "Comma Agent",
        "capabilities": "alpha,  beta ,gamma",
    }
    panel = AgentControlPanel(agent_data, worker)
    assert set(panel.inputs.keys()) == {"alpha", "beta", "gamma"}
    panel.close()


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.1")
@pytest.mark.spec("AXIL-CLIENT-R011")
def test_agent_control_panel_parses_list_capabilities(qapp):
    """Characterize the `capabilities` (list) fallback path."""
    worker = AgentBridgeWorker()
    agent_data = {"name": "List Agent", "capabilities": ["one", "two"]}
    panel = AgentControlPanel(agent_data, worker)
    assert set(panel.inputs.keys()) == {"one", "two"}
    panel.close()


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.1")
@pytest.mark.spec("AXIL-CLIENT-R011")
def test_agent_control_panel_falls_back_to_task_query_when_no_capabilities(qapp):
    """Characterize the no-capabilities-at-all fallback: a single
    `task_query` free-text input."""
    worker = AgentBridgeWorker()
    agent_data = {"name": "Bare Agent"}
    panel = AgentControlPanel(agent_data, worker)
    assert set(panel.inputs.keys()) == {"task_query"}
    panel.close()


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.1")
@pytest.mark.spec("AXIL-CLIENT-R011.1")
def test_run_specialist_reports_the_failure_when_the_workflow_raises(
    qapp, qtbot, monkeypatch
):
    """A failed specialist workflow reaches the operator as a failure.

    The card must never fabricate a success result when the served
    workflow raises: the exception travels through the worker error
    path and the card emits `execution_failed` naming the real failure
    (AXIL-CLIENT-R011.1, research D-6).
    """
    worker = AgentBridgeWorker()
    panel = AgentControlPanel(
        {"name": "Data Explorer", "skills": ["scrape_web"]}, worker
    )
    panel.inputs["scrape_web"].setText("example catalog")

    failures: list[tuple[str, str]] = []
    finishes: list[tuple[str, dict]] = []
    panel.execution_failed.connect(lambda name, trace: failures.append((name, trace)))
    panel.execution_finished.connect(lambda name, res: finishes.append((name, res)))

    async def offline_workflow(query, progress_cb=None, **_):
        raise RuntimeError("arbora produced no workflow output")

    monkeypatch.setattr(
        "axil.services.backend_adapter.backend.run_agent_workflow", offline_workflow
    )

    panel.run_specialist()
    qtbot.waitUntil(lambda: bool(failures), timeout=5000)

    assert not finishes, "a failed run must not emit a finished result"
    name, trace = failures[0]
    assert name == "Data Explorer"
    assert "RuntimeError" in trace, "the card must report the real failure"
    assert "executed successfully" not in trace
    panel.close()


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.0")
@pytest.mark.spec("AXIL-CLIENT-R008")
@pytest.mark.spec("AXIL-CLIENT-R007")
def test_switch_view_lazily_loads_every_panel_and_styles_sidebar(qapp):
    """For every view the stack follows the switch, its panel is built exactly
    once and takes the place of the placeholder, only its button is checked, and
    the terminal view starts its shell exactly once. Runs under the offscreen QPA
    platform (tests/conftest.py)."""
    bot = Axil()

    for index, view in enumerate(VIEWS):
        bot.switch_view(index)
        assert bot.centralStackWidget.currentIndex() == index
        if view.module:
            panel = getattr(bot, view.panel)
            assert panel is not None, f"the panel of {view.key} was not loaded"
            # Placeholder QWidget was swapped out for the real panel.
            assert bot.centralStackWidget.widget(index) is panel
        checked = [one.key for one in VIEWS if getattr(bot, one.button).isChecked()]
        assert checked == [view.key]

    # Re-visiting an already-loaded view must not replace the panel instance.
    first_graph_panel = bot.graph_panel
    bot.switch_view(place_of("graph"))
    assert bot.graph_panel is first_graph_panel

    bot.leave()


@pytest.mark.unit
@pytest.mark.spec("AXIL-CLIENT-R062")
def test_no_view_shows_what_nobody_served(qapp):
    """The window has no view that made its numbers up or acted past arbora."""
    gone = {"telemetry", "workflow", "security", "infra"}
    assert not gone & {view.key for view in VIEWS}
    sources = "".join(
        path.read_text(encoding="utf-8")
        for path in (ROOT / "axil").rglob("*.py")
        if path.name != "packaging_cli.py"
    )
    for past_arbora in ('"docker"', "'docker'", '"kubectl"', '"systemctl"'):
        assert past_arbora not in sources, past_arbora


@pytest.mark.spec("AXIL-CLIENT-R024")
@pytest.mark.unit
@pytest.mark.concept("GBOT-6.0")
def test_window_regions_respond_to_the_width(qapp):
    """R024: the cockpit window keeps its regions at every width.

    Below 1024 px the activity drawer yields and the rail and the stack
    fill the window; at and above 1024 px all three regions show beside a view
    that writes to the drawer, and the conversation has the room for itself. No region
    is squeezed below its minimum width and the regions never overflow the
    window. Runs under the offscreen QPA platform (tests/conftest.py).
    """
    bot = Axil()
    bot.show()
    bot.switch_view(place_of("deck"))
    for _ in range(5):
        qapp.processEvents()
    for width, height, drawer_visible in (
        (360, 640, False),  # phone
        (1024, 768, True),  # 4:3 tablet
        (2560, 1440, True),  # widescreen
    ):
        bot.resize(width, height)
        for _ in range(5):
            qapp.processEvents()
        assert bot.width() == width
        assert bot.detail_drawer.isVisible() is drawer_visible, width
        assert bot.console.isVisible() is drawer_visible, width
        # The navigation rail always stays: it is the only navigation.
        assert bot.sidebar.isVisible(), width
        assert bot.sidebar.width() >= 180, width
        # The content stack keeps a usable width at every size.
        assert bot.centralStackWidget.width() >= 150, width
        # The regions fit the window: no overflow, nothing collapsed.
        total = (
            bot.sidebar.width()
            + bot.centralStackWidget.width()
            + bot.detail_drawer.width()
        )
        assert total <= width, width
    bot.switch_view(place_of("term"))
    assert not bot.detail_drawer.isVisible()
    assert not bot.console.isVisible()
    bot.leave()


@pytest.mark.spec("AXIL-CLIENT-R010.1")
@pytest.mark.unit
@pytest.mark.concept("GBOT-6.6")
def test_close_event_hides_window_instead_of_exiting_while_tray_is_active(
    qapp, monkeypatch
):
    """R010: closing the main window minimizes it to the tray instead of
    exiting the process while the tray daemon remains active."""
    bot = Axil()
    bot.show()
    monkeypatch.setattr(bot.daemon.tray_icon, "isVisible", lambda: True)
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", lambda: True)

    bot.close()

    assert bot.isHidden()
    assert bot.daemon.tray_icon.isVisible()
    monkeypatch.undo()
    bot.leave()


@pytest.mark.spec("AXIL-CLIENT-R010.1")
@pytest.mark.unit
@pytest.mark.concept("GBOT-6.6")
def test_tray_actions_trigger_their_bound_window_behavior(qapp):
    """R010: each tray action (show/terminal/health-check/exit) triggers its
    bound window behavior via the daemon's signals."""
    bot = Axil()
    bot.hide()

    bot.daemon.show_requested.emit()
    assert bot.isVisible()

    bot.daemon.terminal_requested.emit()
    assert bot.centralStackWidget.currentIndex() == place_of("term")

    bot.daemon.health_check_requested.emit()
    assert bot.lbl_status.text() == "Health checking..."

    closed: list[bool] = []
    bot.closed.connect(lambda: closed.append(True))
    bot.daemon.tray_icon.show()
    bot.daemon.exit_requested.emit()
    assert bot.isHidden()
    assert closed, "leaving through the tray only hid the window"


@pytest.mark.unit
@pytest.mark.spec("AXIL-CLIENT-R010.1")
def test_without_a_tray_closing_the_window_ends_it(qapp, monkeypatch):
    """A window that hides where no tray is would never come back."""
    bot = Axil()
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", lambda: False)
    ended: list[bool] = []
    bot.closed.connect(lambda: ended.append(True))
    bot.show()
    bot.close()
    assert ended == [True]
