"""Dashboard refreshes stay off-thread and clear stale data on refusal."""

import asyncio
import subprocess
import sys
import threading

import pytest
from PySide6.QtCore import QRunnable, Qt, QThread, QThreadPool

from axil.qt import service_dashboard_worker
from axil.qt.service_dashboard import ServiceDashboardPanel


@pytest.mark.spec("AXIL-CLIENT-R001.3")
def test_dashboard_is_nonblocking_cancellable_and_ignores_late_results(qtbot):
    # The panel reads its own snapshot source, so a dashboard left alive by
    # another test can never enter this one or hold its events.
    entered = threading.Event()
    cancelled = threading.Event()
    threads = []

    async def snapshot():
        threads.append(QThread.currentThread())
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()

    panel = ServiceDashboardPanel(snapshot=snapshot)
    qtbot.addWidget(panel)
    qtbot.waitUntil(entered.is_set)
    worker = panel._fetch_worker
    assert threads[0] != panel.thread()
    panel._refresh_data()
    assert panel._fetch_worker is worker
    with qtbot.waitSignal(worker.finished):
        panel.close()
    assert cancelled.is_set()
    assert panel._fetch_worker is None
    panel._on_snapshot_ready({"layout": {"groups": []}, "data": {}})
    assert not panel._cards
    assert panel.stats_label.text() == "Loading..."


@pytest.mark.spec("AXIL-CLIENT-R001.3")
def test_close_takes_back_a_fetch_still_waiting_for_a_thread(qtbot, monkeypatch):
    # One pool thread, held by other work: the panel's fetch stays queued.
    pool = QThreadPool()
    pool.setMaxThreadCount(1)
    holding = threading.Event()
    release = threading.Event()

    class _Hold(QRunnable):
        def run(self):
            holding.set()
            release.wait()

    class _Pool:
        @staticmethod
        def globalInstance():
            return pool

    monkeypatch.setattr(service_dashboard_worker, "QThreadPool", _Pool)
    pool.start(_Hold())
    try:
        qtbot.waitUntil(holding.is_set)
        calls = []

        async def snapshot():
            calls.append(1)
            return {"layout": {"groups": []}, "data": {}}

        panel = ServiceDashboardPanel(snapshot=snapshot)
        qtbot.addWidget(panel)
        worker = panel._fetch_worker
        with qtbot.waitSignal(worker.finished):
            panel.close()
        assert panel._fetch_worker is None
        assert worker._done.is_set()
    finally:
        release.set()
        pool.waitForDone()
    assert calls == []  # the queued fetch never ran


@pytest.mark.spec("AXIL-CLIENT-R001.3")
def test_dashboard_renders_then_clears_on_refusal_and_can_retry(qtbot):
    responses = [
        {
            "layout": {
                "groups": [
                    {
                        "name": "Services",
                        "services": [
                            {"id": "svc", "name": "Service", "url": "", "visible": True}
                        ],
                    }
                ]
            },
            "data": {
                "svc": {"status": "ok", "fields": [{"label": "jobs", "value": "4"}]}
            },
        },
        RuntimeError("denied"),
        {"layout": {"groups": []}, "data": {}},
    ]

    async def snapshot():
        result = responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    panel = ServiceDashboardPanel(snapshot=snapshot)
    qtbot.addWidget(panel)
    try:
        qtbot.waitUntil(lambda: panel._fetch_worker is None)
        assert list(panel._cards) == ["svc"]
        assert "1 healthy" in panel.stats_label.text()
        panel._refresh_data()
        qtbot.waitUntil(lambda: panel._fetch_worker is None)
        assert not panel._cards
        assert "Arbora does not answer" in panel.stats_label.text()
        panel._refresh_data()
        qtbot.waitUntil(lambda: panel._fetch_worker is None)
        assert not panel._cards
        assert "0 services" in panel.stats_label.text()
    finally:
        panel.cleanup()


_QUIT_WHILE_FETCHING = """
import asyncio
import sys
import threading
import time
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from axil.qt.service_dashboard import ServiceDashboardPanel
from axil.services.backend_adapter import backend

entered = threading.Event()
cleaned = threading.Event()
async def snapshot():
    entered.set()
    try:
        await asyncio.Event().wait()
    finally:
        if sys.argv[1] == "stalled":
            await asyncio.Event().wait()
        await asyncio.sleep(0.05)
        cleaned.set()
backend.service_dashboard_snapshot = snapshot
app = QApplication([])
panel = ServiceDashboardPanel()
quit_at = []
def quit_once_fetching():
    if entered.is_set() and not quit_at:
        print("fetching", flush=True)
        quit_at.append(time.monotonic())
        app.quit()
timer = QTimer()
timer.timeout.connect(quit_once_fetching)
timer.start(5)
app.exec()
assert time.monotonic() - quit_at[0] < 2.0
if sys.argv[1] != "stalled":
    assert cleaned.is_set(), "quit abandoned cooperative HTTP cleanup"
assert panel._fetch_worker._done.is_set()
"""


@pytest.mark.spec("AXIL-CLIENT-R001.3")
@pytest.mark.parametrize("stalled_cleanup", [False, True])
def test_application_quit_bounds_fetch_cancellation(stalled_cleanup, tmp_path):
    cleanup = "stalled" if stalled_cleanup else "delayed"
    errors = tmp_path / "stderr"
    with (
        errors.open("w") as stderr,
        subprocess.Popen(
            [sys.executable, "-c", _QUIT_WHILE_FETCHING, cleanup],
            stdout=subprocess.PIPE,
            stderr=stderr,
            text=True,
        ) as process,
    ):
        try:
            # The interpreter start and the Qt import take as long as the machine
            # needs. The time limit starts with the quit; a dead child ends the read.
            assert process.stdout.readline() == "fetching\n", errors.read_text()
            process.communicate(timeout=10)
        finally:
            process.kill()
    assert process.returncode == 0, errors.read_text()


@pytest.mark.spec("AXIL-CLIENT-R001.3")
def test_finished_is_announced_on_the_ui_thread_before_the_worker_is_deleted(qtbot):
    # Emitted from the pool thread, a listener could lose the race against the deletion.
    seen = []

    async def snapshot():
        return {"layout": {"groups": []}, "data": {}}

    worker = service_dashboard_worker._FetchWorker(snapshot)
    worker.finished.connect(
        lambda: seen.append(QThread.currentThread()),
        Qt.ConnectionType.DirectConnection,
    )
    ui_thread = worker.thread()
    worker.start()
    qtbot.waitUntil(lambda: bool(seen))
    assert seen == [ui_thread]
