"""Smoke test for application startup."""

import pytest

from axil.axil import Axil


@pytest.mark.unit
@pytest.mark.concept("GBOT-6.0")
def test_app_startup(qapp):
    """Verify that the Axil instance can be created and closed cleanly."""
    bot = Axil()
    assert bot is not None
    # Verify basics
    assert bot.windowTitle() == "Axil"
    bot.leave()
