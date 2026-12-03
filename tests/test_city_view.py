"""City view tests (AXIL-CLIENT-R022, R022.2, R022.4)."""

from __future__ import annotations

import json

import pytest

from axil.qt.city_widget import PLAN_EXPIRED_TEXT, UNAVAILABLE_TEXT, CityWidget
from axil.services.operation_registry import build_registry

DIGEST = "c" * 64


class _Gateway:
    def __init__(self):
        self.operation_registry = build_registry(
            [{"operation": "fleet.status", "digest": DIGEST}]
        )
        self.calls: list[dict] = []
        self.result: dict = {"status": "ok"}

    async def invoke_operation(
        self, operation, digest, *, path, method="POST", payload=None
    ):
        self.calls.append({"operation": operation, "payload": payload})
        return self.result


def _vendored(tmp_path):
    (tmp_path / "embed").mkdir()
    (tmp_path / "embed" / "index.html").write_text("<html><body>city</body></html>")
    (tmp_path / "kit").mkdir()
    (tmp_path / "source").mkdir()
    (tmp_path / "source" / "operations.json").write_text(
        json.dumps([{"op": "fleet.status"}])
    )
    return tmp_path


@pytest.mark.spec("AXIL-CLIENT-R022.2")
def test_city_widget_injects_the_host_and_loads_lazily(qapp, tmp_path):
    root = _vendored(tmp_path)
    widget = CityWidget(gateway=_Gateway(), signed_in=True, root=root)
    assert widget.view is None  # nothing loads before first navigation

    source = widget.host_script_source()
    assert "window.arboraCityHost" in source
    assert "kitBaseUrl" in source and "file://" in source
    assert (
        '"heartbeat": true' in source
        and '"edits": true' in source
        and '"dispatch": true' in source
    )

    widget.ensure_loaded()
    assert widget.view is not None
    first = widget.view
    widget.ensure_loaded()
    assert widget.view is first

    signed_out = CityWidget(gateway=_Gateway(), signed_in=False, root=root)
    assert '"heartbeat": false' in signed_out.host_script_source()

    missing = CityWidget(gateway=_Gateway(), signed_in=True, root=tmp_path / "none")
    missing.ensure_loaded()
    assert missing.view is None
    assert missing._label.text() == UNAVAILABLE_TEXT


@pytest.mark.spec("AXIL-CLIENT-R022.4")
def test_confirm_sends_execute_and_cancel_sends_nothing(qapp, tmp_path):
    gateway = _Gateway()
    widget = CityWidget(gateway=gateway, signed_in=True, root=_vendored(tmp_path))
    widget.bridge._operations = frozenset({"fleet.status"})
    notices: list[str] = []
    widget._notify = notices.append
    payload = json.dumps(
        {"op": "fleet.status", "summary": "Save the layout", "plan_ref": "p-1"}
    )

    widget._confirm_dialog = lambda summary: False
    widget._on_confirm(payload)
    assert gateway.calls == []

    asked: list[str] = []
    widget._confirm_dialog = lambda summary: asked.append(summary) or True
    widget._on_confirm(payload)
    assert asked == ["Save the layout"]
    assert gateway.calls == [
        {"operation": "fleet.status", "payload": {"plan_ref": "p-1", "execute": True}}
    ]
    assert notices == []

    gateway.result = {"error": "expired", "code": "PLAN_EXPIRED"}
    widget._on_confirm(payload)
    assert notices == [PLAN_EXPIRED_TEXT]


@pytest.mark.spec("AXIL-CLIENT-R022")
def test_city_view_loads_the_vendored_embed_and_reads_through_the_gateway(
    qapp, tmp_path
):
    gateway = _Gateway()
    widget = CityWidget(gateway=gateway, root=_vendored(tmp_path))
    widget.bridge._operations = frozenset({"fleet.status"})
    widget.ensure_loaded()
    assert widget.view is not None
    assert json.loads(widget.bridge.invoke("fleet.status", "{}")) == {"status": "ok"}
    assert (
        json.loads(widget.bridge.invoke("graph.raw", "{}"))["error"]["code"]
        == "REFUSED"
    )
    assert [c["operation"] for c in gateway.calls] == ["fleet.status"]
