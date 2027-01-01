"""Every view looks the same: one head, one stylesheet, plain words."""

from __future__ import annotations

import pytest
from PySide6.QtWidgets import QLabel

from axil.axil import Axil
from axil.qt.views import VIEWS, place_of
from axil.qt.widget_mapper import task_words
from axil.qt.words import counted, short_number, state_words

#: These views paint a page of their own, and the terminal starts a program.
OWN_PAGE = {"talk", "term", "city"}
SHOWN = [view for view in VIEWS if view.served and view.key not in OWN_PAGE]


def light_share(window: Axil) -> float:
    """The share of light points of a grid over the window."""
    picture = window.grab().toImage()
    points = [
        picture.pixelColor(x, y).lightness()
        for x in range(0, picture.width(), 9)
        for y in range(0, picture.height(), 9)
    ]
    return sum(one > 200 for one in points) / len(points)


@pytest.mark.spec("AXIL-CLIENT-R062.1")
def test_every_view_has_its_head_and_no_light_surface(qapp, monkeypatch) -> None:
    monkeypatch.setenv("ARBORA_URL", "http://127.0.0.1:9")
    window = Axil()
    window.show()
    widths = set()
    for view in SHOWN:
        window.switch_view(place_of(view.key))
        qapp.processEvents()
        page = window.centralStackWidget.currentWidget()
        title = page.findChild(QLabel, "ViewTitle")
        assert title is not None and title.text() == view.label, view.key
        about = page.findChild(QLabel, "ViewAbout")
        assert about is not None and about.text() == view.about != "", view.key
        assert light_share(window) < 0.02, view.key
        widths.add(window.sidebar.width())
    assert len(widths) == 1, "the navigation moved"
    window.leave()


@pytest.mark.spec("AXIL-CLIENT-R062.1")
def test_words_numbers_and_tasks_read_as_a_person_says_them() -> None:
    assert state_words("input-required") == "waits for you"
    assert state_words("something-new") == "something-new"
    assert state_words(None) == "not known"
    assert [short_number(one) for one in (None, 999, 1500, 9_170_000)] == [
        "0",
        "999",
        "1.5k",
        "9.2M",
    ]
    assert counted(1, "approval waits", "approvals wait") == "1 approval waits"
    assert task_words({"task_query": "Plan the week"}) == "Plan the week"
    assert task_words({"place": "garden", "day": "", "size": "3"}) == (
        "place: garden\nsize: 3"
    )
    assert task_words({"task_query": ""}) == ""
