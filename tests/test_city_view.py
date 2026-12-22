"""City view tests (AXIL-CLIENT-R022, R022.2, R022.4)."""

from __future__ import annotations

import json

import pytest

from axil.qt.city_widget import UNAVAILABLE_TEXT, CityWidget
from axil.services.gateway_client import GatewayClient
from tests.served import Served, client_for, ok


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
    widget = CityWidget(gateway=GatewayClient(), signed_in=True, root=root)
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

    signed_out = CityWidget(gateway=GatewayClient(), signed_in=False, root=root)
    assert '"heartbeat": false' in signed_out.host_script_source()

    missing = CityWidget(
        gateway=GatewayClient(), signed_in=True, root=tmp_path / "none"
    )
    missing.ensure_loaded()
    assert missing.view is None
    assert missing._label.text() == UNAVAILABLE_TEXT


@pytest.mark.spec("AXIL-CLIENT-R022")
def test_city_view_loads_the_vendored_embed_and_reads_through_the_gateway(
    qapp, tmp_path
):
    served = Served(fleet__status=[ok({"n": 1})])
    widget = CityWidget(gateway=client_for(served), root=_vendored(tmp_path))
    widget.bridge._operations = frozenset({"fleet.status"})
    widget.ensure_loaded()
    assert widget.view is not None
    assert json.loads(widget.bridge.invoke("fleet.status", "{}")) == {"n": 1}
    assert (
        json.loads(widget.bridge.invoke("graph.raw", "{}"))["error"]["code"]
        == "REFUSED"
    )
    assert [c[0] for c in served.calls] == ["fleet.status"]
