import asyncio
import inspect
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QCoreApplication, QObject, QRunnable, QThreadPool, Signal

from axil.services.operations import ArboraError


def _takes_progress(func: Callable[..., Any]) -> bool:
    """Whether ``func`` can receive the ``progress_cb`` keyword."""
    parameters = inspect.signature(func).parameters
    return "progress_cb" in parameters or any(
        p.kind is inspect.Parameter.VAR_KEYWORD for p in parameters.values()
    )


class AgentBridgeSignals(QObject):
    """Signals for reporting agent run outcomes to the main UI thread."""

    started = Signal()
    finished = Signal(dict)
    error = Signal(str)
    progress = Signal(str)


class AgentRunnable(QRunnable):
    """QRunnable wrapper to execute async meristem routines in PySide thread pools."""

    def __init__(self, async_func: Callable[[], Any], *args, **kwargs):
        super().__init__()
        self.signals = AgentBridgeSignals()
        self.async_func = async_func
        self.args = args
        self.kwargs = kwargs

    def run(self):
        """Execute the asynchronous callback inside a background event loop."""
        self.signals.started.emit()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            # Inject the progress signal emitter as progress_cb keyword argument if needed
            if "progress_cb" not in self.kwargs and _takes_progress(self.async_func):
                self.kwargs["progress_cb"] = self.signals.progress.emit
            # Execute async operation
            result = loop.run_until_complete(self.async_func(*self.args, **self.kwargs))
            if isinstance(result, dict):
                self.signals.finished.emit(result)
            else:
                self.signals.finished.emit({"status": "success", "result": str(result)})
        except ArboraError as exc:
            self.signals.error.emit(str(exc))
        except Exception as exc:
            self.signals.error.emit(f"Agent task failed ({type(exc).__name__})")
        finally:
            loop.close()


class AgentBridgeWorker:
    """Orchestrates threading and scheduling for agent execution."""

    def __init__(self):
        self.thread_pool = QThreadPool.globalInstance()
        # The application owns it: a collection in a pool thread must not end it.
        self._signal_owner = QObject(QCoreApplication.instance())
        self._closed = False

    def close(self) -> None:
        """The window is gone: what still comes back reaches nobody."""
        self._closed = True

    def _while_open(self, callback: Callable[..., None]) -> Callable[..., None]:
        def call(*values: Any) -> None:
            if not self._closed:
                callback(*values)

        return call

    def run_agent_task(
        self,
        async_func: Callable[[], Any],
        on_finished: Callable[[dict], None],
        on_error: Callable[[str], None] | None = None,
        on_started: Callable[[], None] | None = None,
        on_progress: Callable[[str], None] | None = None,
        *args,
        **kwargs,
    ):
        """Submit an asynchronous task to be run inside the global QThreadPool."""
        runnable = AgentRunnable(async_func, *args, **kwargs)
        # Keep queued signals alive after QThreadPool auto-deletes the runnable.
        runnable.signals.setParent(self._signal_owner)

        # Connect signals
        if on_started is not None:
            runnable.signals.started.connect(self._while_open(on_started))
        if on_finished is not None:
            runnable.signals.finished.connect(self._while_open(on_finished))
        if on_error is not None:
            runnable.signals.error.connect(self._while_open(on_error))
        if on_progress is not None:
            runnable.signals.progress.connect(self._while_open(on_progress))

        runnable.signals.finished.connect(runnable.signals.deleteLater)
        runnable.signals.error.connect(runnable.signals.deleteLater)
        self.thread_pool.start(runnable)
