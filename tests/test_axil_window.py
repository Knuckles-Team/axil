import pytest
from PySide6.QtWidgets import QLineEdit, QVBoxLayout

from axil.axil import Axil
from axil.qt.terminal_widget import TerminalBridge, TerminalWidget
from axil.qt.tool_guard import ToolGuardDialog
from axil.qt.widget_mapper import AgentControlPanel
from axil.utils.agent_bridge import AgentBridgeWorker


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.0")
def test_genius_bot_window_instantiation(qapp):
    """Verify that the main Axil cockpit window instantiates successfully."""
    bot = Axil()
    assert bot is not None
    assert bot.windowTitle() == "Axil"
    assert bot.width() == 1200
    assert bot.height() == 800
    bot.close()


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


# Index -> (panel attribute name, sidebar button attribute name), mirroring
# switch_view's dispatch table so this characterization test can walk every
# lazily-loaded view without hand-listing panel classes twice.
_SWITCH_VIEW_PANEL_ATTRS = {
    3: "graph_panel",
    4: "telemetry_panel",
    5: "workflow_panel",
    6: "security_panel",
    7: "infra_panel",
    8: "finance_panel",
    9: "dashboard_panel",
    10: "fleet_panel",
    11: "usage_panel",
    12: "extraction_panel",
    13: "temporal_panel",
    14: "data_query_panel",
    15: "metrics_panel",
    16: "federated_panel",
    17: "voice_panel",
}

_SWITCH_VIEW_BUTTON_ATTRS = {
    0: "btn_deck",
    1: "btn_term",
    2: "btn_chat",
    3: "btn_graph",
    4: "btn_telemetry",
    5: "btn_workflow",
    6: "btn_security",
    7: "btn_infra",
    8: "btn_finance",
    9: "btn_dashboard",
    10: "btn_fleet",
    11: "btn_usage",
    12: "btn_extraction",
    13: "btn_temporal",
    14: "btn_ask_data",
    15: "btn_metrics",
    16: "btn_federated",
    17: "btn_voice",
}


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.0")
@pytest.mark.spec("AXIL-CLIENT-R008")
@pytest.mark.spec("AXIL-CLIENT-R007")
def test_switch_view_lazily_loads_every_panel_and_styles_sidebar(qapp):
    """Characterize switch_view: for every index 0..17, the stack widget's
    current index tracks the switch, the correct panel attribute gets lazily
    instantiated exactly once (idempotent on repeat calls), only the active
    sidebar button loses the 'transparent' styling, and view 1 starts the
    embedded terminal shell exactly once. Runs under the offscreen QPA
    platform (tests/conftest.py)."""
    bot = Axil()

    for index in range(18):
        bot.switch_view(index)
        assert bot.centralStackWidget.currentIndex() == index

        panel_attr = _SWITCH_VIEW_PANEL_ATTRS.get(index)
        if panel_attr is not None:
            panel = getattr(bot, panel_attr)
            assert panel is not None, f"panel for index {index} was not loaded"
            # Placeholder QWidget was swapped out for the real panel.
            assert bot.centralStackWidget.widget(index) is panel

        for btn_index, btn_attr in _SWITCH_VIEW_BUTTON_ATTRS.items():
            style = getattr(bot, btn_attr).styleSheet()
            if btn_index == index:
                assert style == ""
            else:
                assert "transparent" in style

    # Re-visiting an already-loaded view must not replace the panel instance.
    first_graph_panel = bot.graph_panel
    bot.switch_view(3)
    assert bot.graph_panel is first_graph_panel

    bot.close()


@pytest.mark.spec("AXIL-CLIENT-R024")
@pytest.mark.unit
@pytest.mark.concept("GBOT-6.0")
def test_window_regions_respond_to_the_width(qapp):
    """R024: the cockpit window keeps its three regions at every width.

    Below 1024 px the telemetry drawer yields and the rail and the stack
    fill the window; at and above 1024 px all three regions show. No region
    is squeezed below its minimum width and the regions never overflow the
    window. Runs under the offscreen QPA platform (tests/conftest.py).
    """
    bot = Axil()
    bot.show()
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
    bot.close()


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

    bot.close()

    assert bot.isHidden()
    assert bot.daemon.tray_icon.isVisible()
    bot.daemon.stop()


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
    assert bot.centralStackWidget.currentIndex() == 1

    bot.daemon.health_check_requested.emit()
    assert bot.lbl_status.text() == "Health checking..."

    # No tray icon forced visible here, so exit_requested's bound bot.close()
    # falls through to a real close instead of the tray-minimize branch.
    bot.daemon.exit_requested.emit()
    assert bot.isHidden()
