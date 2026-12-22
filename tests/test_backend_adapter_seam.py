"""Enforce the backend-adapter seam invariant.

Axil is a client of Arbora: no module under ``axil/`` may import
``meristem``, and the adapter facade exposes the method surface the UI
relies on.
"""

import re
from pathlib import Path

import pytest

# Repo layout: <repo>/tests/this_file.py  and  <repo>/axil/<package>
PACKAGE_ROOT = Path(__file__).resolve().parent.parent / "axil"

ALLOWED: set[str] = set()

_IMPORT_RE = re.compile(r"^\s*(from meristem|import meristem)", re.M)


def _offending_files():
    offenders = []
    for path in PACKAGE_ROOT.rglob("*.py"):
        rel = path.relative_to(PACKAGE_ROOT).as_posix()
        if rel in ALLOWED:
            continue
        text = path.read_text(encoding="utf-8")
        if _IMPORT_RE.search(text):
            offenders.append(rel)
    return offenders


@pytest.mark.spec("AXIL-CLIENT-R001.1")
def test_no_module_imports_meristem():
    offenders = _offending_files()
    assert not offenders, (
        "These modules import meristem; axil is an arbora client: " f"{offenders}"
    )


def test_backend_singleton_surface():
    """The adapter exposes the method surface the UI relies on."""
    from axil.services.backend_adapter import backend

    for method in (
        "resolve_log_dir",
        "run_graph_query",
        "run_agent_workflow",
        "load_service_layout",
        "fetch_service_widget_data",
    ):
        assert callable(getattr(backend, method)), method


def test_agent_workflow_runs_on_arbora_not_in_process():
    import asyncio

    from axil.services.backend_adapter import BackendAdapter

    class _Gateway:
        async def stream_copilot_query(self, query, progress_cb=None, **_):
            return {"result": f"done: {query}"}

    adapter = BackendAdapter()
    adapter._gateway_client = _Gateway()
    result = asyncio.run(adapter.run_agent_workflow("go"))
    assert result == {"result": "done: go"}

    class _Offline(_Gateway):
        async def stream_copilot_query(self, query, progress_cb=None, **_):
            return {"result": "❌ refused", "error": "refused (PERMISSION_DENIED)"}

    adapter._gateway_client = _Offline()
    try:
        asyncio.run(adapter.run_agent_workflow("go"))
    except RuntimeError:
        pass
    else:
        raise AssertionError("an offline gateway must raise for the caller fallback")


def test_log_dir_is_axil_owned_not_legacy_meristem():
    """The log directory is the axil app dir; the legacy app name is gone."""
    source = (PACKAGE_ROOT / "services" / "backend_adapter.py").read_text("utf-8")
    assert 'user_log_path("axil"' in source
    assert 'user_log_path("meristem"' not in source
