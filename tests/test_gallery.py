"""The pictures of the README and the documentation are the ones that were taken."""

from __future__ import annotations

import importlib.util
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location(
    "capture_gallery", ROOT / "scripts" / "capture_gallery.py"
)
assert SPEC is not None and SPEC.loader is not None
gallery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gallery)


@pytest.mark.spec("AXIL-CLIENT-R064")
def test_the_shown_pictures_are_the_noted_ones() -> None:
    assert gallery.faults() == []
    page = (ROOT / "docs" / "screenshots.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    named = re.compile(r"assets/screenshots/(\w+)\.png")
    assert set(named.findall(page)) == set(gallery.SHOWN)
    assert {"talk", "fleet"} <= set(named.findall(readme)) <= set(gallery.SHOWN)


@pytest.mark.spec("AXIL-CLIENT-R064")
def test_a_changed_or_missing_picture_is_found(tmp_path, monkeypatch) -> None:
    shutil.copytree(gallery.PICTURES, tmp_path / "kept")
    monkeypatch.setattr(gallery, "PICTURES", tmp_path / "kept")
    (tmp_path / "kept" / "talk.png").write_bytes(b"another")
    (tmp_path / "kept" / "fleet.png").unlink()
    assert gallery.faults() == [
        "talk: another picture than the noted one",
        "fleet: no picture",
    ]
