"""The UI layer paints only generated design-token roles."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
QT_DIR = ROOT / "axil" / "qt"
GENERATED = QT_DIR / "colors.py"

# A raw colour literal: '#' followed by 3, 4, 6 or 8 hex digits.
RAW_COLOUR = re.compile(
    r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})\b"
)


@pytest.mark.spec("AXIL-CLIENT-R013.2")
@pytest.mark.unit
def test_no_panel_file_carries_a_raw_colour_literal() -> None:
    """Every colour in `axil/qt/` is a generated role constant or a declared
    derivation of one: the scan over the panel sources (the generated module
    itself excluded) names each file and line carrying a raw literal."""
    offenders: list[str] = []
    for path in sorted(QT_DIR.glob("*.py")):
        if path == GENERATED:
            continue
        text = path.read_text(encoding="utf-8")
        for match in RAW_COLOUR.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            offenders.append(f"{path.relative_to(ROOT)}:{line}: {match.group(0)}")
    assert not offenders, "raw colour literals in the UI layer:\n" + "\n".join(
        offenders
    )
