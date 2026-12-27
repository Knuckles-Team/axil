"""Garbage is collected in the thread of the window only."""

from __future__ import annotations

import gc

import pytest

from axil.utils.collector import Collector


class Knot:
    """An object that only a collection can end."""

    def __init__(self) -> None:
        self.itself = self


@pytest.mark.unit
@pytest.mark.spec("AXIL-CLIENT-R004.1")
def test_the_window_collects_and_no_other_thread_does(qapp) -> None:
    was_on = gc.isenabled()
    gc.collect()
    collector = Collector()
    try:
        assert not gc.isenabled()
        assert collector.look() == -1
        knots = [Knot() for _ in range(gc.get_threshold()[0] + 100)]
        knots.clear()
        assert collector.look() >= 0
        assert not [one for one in gc.get_objects() if isinstance(one, Knot)]
    finally:
        collector.stop()
        assert gc.isenabled()
        if not was_on:
            gc.disable()
