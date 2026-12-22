"""A function that Arbora does not serve has no visible control."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from axil.axil import Axil
from axil.qt.data_query_panel import DataQueryPanel
from axil.qt.extraction_cockpit import ExtractionCockpitPanel
from axil.qt.federated_search_panel import FederatedSearchPanel
from axil.qt.usage_cockpit import UsageCockpitPanel


@pytest.mark.unit
@pytest.mark.spec("AXIL-CLIENT-R038")
@pytest.mark.spec("AXIL-CLIENT-R039")
@pytest.mark.spec("AXIL-CLIENT-R040")
@pytest.mark.spec("AXIL-CLIENT-R041")
@pytest.mark.spec("AXIL-CLIENT-R042")
@pytest.mark.spec("AXIL-CLIENT-R043")
@pytest.mark.spec("AXIL-CLIENT-R045")
@pytest.mark.spec("AXIL-CLIENT-R046")
def test_nothing_unserved_is_visible(qapp) -> None:
    bot = Axil()
    try:
        for name in ("btn_finance", "btn_metrics"):
            assert getattr(bot, name).isHidden(), name
        assert not getattr(bot, "btn_usage").isHidden()  # noqa: B009
    finally:
        bot.close()

    extraction = ExtractionCockpitPanel(MagicMock(), gateway=MagicMock())
    assert extraction.text_input.isHidden()
    assert extraction.btn_export.isHidden()
    assert extraction.graph.parentWidget().isHidden()
    assert not extraction.url_input.isHidden()

    usage = UsageCockpitPanel(MagicMock())
    assert usage.heatmap.isHidden()
    assert usage.session_table.isHidden()
    assert usage.traces_lbl.isHidden()
    assert not usage.model_table.isHidden()

    assert DataQueryPanel(MagicMock()).mode.isHidden()
    federated = FederatedSearchPanel(MagicMock())
    assert federated.refs_input.isHidden()
    assert federated.results_table.isColumnHidden(2)
