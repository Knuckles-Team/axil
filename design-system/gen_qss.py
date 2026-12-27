#!/usr/bin/env python3
"""Generate the Qt palette and cockpit stylesheet from the design-token package.

The canonical source is the published ``@knuckles-team/arbora-design-tokens``
package, pinned at an exact version (AXIL-CLIENT-R013.1). This script
downloads the pinned tarball from the npm registry, verifies it against the
sha512 integrity pinned in ``design-system/arbora-design-tokens.lock.json``,
and maps the package's dark-theme colour values onto the desktop role names
the stylesheet uses (the desktop subset: color, typography). It derives the
two declared button shades from the brand primary and the two declared
status hovers from their status roles, and reads the UI text size
from the typography group.

Two generated artifacts come out of it:

- ``design-system/tokens.json`` — the desktop role palette and text size,
  rewritten from the package payload by ``--sync``.
- ``axil/qt/colors.py`` — the role constants and the QSS stylesheet, written
  by a default run from ``design-system/tokens.json``.

``--check`` verifies both artifacts against the generator and fails naming
each stale file.

Usage:
  python3 design-system/gen_qss.py          write axil/qt/colors.py
  python3 design-system/gen_qss.py --sync  rewrite design-system/tokens.json
  python3 design-system/gen_qss.py --check fail when either artifact is stale
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import tarfile
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
LOCK_PATH = Path(__file__).with_name("arbora-design-tokens.lock.json")
TOKENS_PATH = Path(__file__).with_name("tokens.json")
OUTPUT_PATH = ROOT / "axil" / "qt" / "colors.py"

# The desktop role palette: each role reads one package token's dark-theme
# value. The order is the order of the generated constants.
ROLE_TOKENS: dict[str, tuple[str, str]] = {
    "BG_PRIMARY": ("color", "background"),
    "BG_SECONDARY": ("color", "card"),
    "ACCENT_PRIMARY": ("color", "primary"),
    "ACCENT_SUCCESS": ("color", "status-success"),
    "ACCENT_INFO": ("color", "status-info"),
    "ACCENT_WARNING": ("color", "status-warning"),
    "ACCENT_DANGER": ("color", "destructive"),
    "DANGER_TEXT": ("color", "destructive-foreground"),
    "TEXT_MAIN": ("color", "foreground"),
    "TEXT_MUTED": ("color", "muted-foreground"),
    "BORDER_COLOR": ("color", "border"),
    "EDGE_EXPIRED": ("color", "input"),
    "BUTTON_TEXT": ("color", "primary-foreground"),
}

# The two button shades are declared derivations of the brand primary: each
# channel scales by the factor and rounds to the nearest integer.
BUTTON_SHADES: dict[str, float] = {"BUTTON_HOVER": 0.9, "BUTTON_PRESSED": 0.8}

# The two status hovers are declared derivations of their status role: each
# channel scales by the factor and rounds to the nearest integer.
STATUS_SHADES: dict[str, tuple[str, float]] = {
    "ACCENT_SUCCESS_HOVER": ("ACCENT_SUCCESS", 0.85),
    "ACCENT_DANGER_HOVER": ("ACCENT_DANGER", 0.8),
}

# The role order of the generated constants: the base roles, the two declared
# button shades, the two declared status hovers, then the button text.
ROLE_ORDER: list[str] = [
    "BG_PRIMARY",
    "BG_SECONDARY",
    "ACCENT_PRIMARY",
    "ACCENT_SUCCESS",
    "ACCENT_SUCCESS_HOVER",
    "ACCENT_INFO",
    "ACCENT_WARNING",
    "ACCENT_DANGER",
    "ACCENT_DANGER_HOVER",
    "DANGER_TEXT",
    "TEXT_MAIN",
    "TEXT_MUTED",
    "BORDER_COLOR",
    "EDGE_EXPIRED",
    "BUTTON_HOVER",
    "BUTTON_PRESSED",
    "BUTTON_TEXT",
]

QSS_TEMPLATE = """QMainWindow {{
    background-color: @BG_PRIMARY@;
}}

QWidget {{
    color: @TEXT_MAIN@;
    font-family: "Outfit", "Inter", "Segoe UI", sans-serif;
    font-size: {FONT_SIZE}px;
}}

/* Side Panel styling */
QFrame#Sidebar {{
    background-color: @BG_SECONDARY@;
    border-right: 1px solid @BORDER_COLOR@;
}}

/* Dynamic agent cards */
QFrame#AgentCard {{
    background-color: @BG_SECONDARY@;
    border: 1px solid @BORDER_COLOR@;
    border-radius: 8px;
    padding: 12px;
}}

QFrame#AgentCard:hover {{
    border: 1px solid @ACCENT_PRIMARY@;
}}

/* Standard Input elements */
QLineEdit, QTextEdit {{
    background-color: @BG_PRIMARY@;
    border: 1px solid @BORDER_COLOR@;
    border-radius: 6px;
    padding: 6px 10px;
    color: @TEXT_MAIN@;
}}

QLineEdit:focus, QTextEdit:focus {{
    border: 1px solid @ACCENT_PRIMARY@;
}}

/* Push buttons */
QPushButton {{
    background-color: @ACCENT_PRIMARY@;
    color: @BUTTON_TEXT@;
    font-weight: bold;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
}}

QPushButton:hover {{
    background-color: @BUTTON_HOVER@;
}}

QPushButton:pressed {{
    background-color: @BUTTON_PRESSED@;
}}

QPushButton#SecondaryButton {{
    background-color: @BG_PRIMARY@;
    border: 1px solid @BORDER_COLOR@;
    color: @TEXT_MAIN@;
}}

QPushButton#SecondaryButton:hover {{
    border: 1px solid @ACCENT_PRIMARY@;
    color: @ACCENT_PRIMARY@;
}}

/* Navigation */
QLabel#NavTitle {{
    font-size: 18px;
    font-weight: bold;
    padding: 0px 18px 6px 18px;
}}

QLabel#NavGroup {{
    color: @TEXT_MUTED@;
    font-size: 12px;
    padding: 10px 10px 2px 10px;
}}

QLabel#NavStatus {{
    color: @TEXT_MUTED@;
    font-size: 12px;
    padding: 0px 18px;
}}

QLabel#BypassSign {{
    background-color: @ACCENT_DANGER@;
    color: @DANGER_TEXT@;
    font-weight: bold;
    padding: 8px 18px;
}}

QScrollArea#NavScroll, QScrollArea#NavScroll > QWidget > QWidget {{
    background-color: transparent;
    border: none;
}}

QPushButton#NavButton {{
    background-color: transparent;
    color: @TEXT_MAIN@;
    font-weight: normal;
    text-align: left;
    border: none;
    border-left: 3px solid transparent;
    border-radius: 4px;
    padding: 5px 10px;
}}

QPushButton#NavButton:hover {{
    background-color: @BG_PRIMARY@;
}}

QPushButton#NavButton:focus {{
    border: 1px solid @ACCENT_PRIMARY@;
}}

QPushButton#NavButton:checked {{
    background-color: @BG_PRIMARY@;
    border-left: 3px solid @ACCENT_PRIMARY@;
    font-weight: bold;
}}

/* Menu of the tray */
QMenu {{
    background-color: @BG_SECONDARY@;
    color: @TEXT_MAIN@;
    border: 1px solid @BORDER_COLOR@;
    padding: 4px;
}}

QMenu::item {{
    padding: 6px 20px;
}}

QMenu::item:selected {{
    background-color: @ACCENT_PRIMARY@;
    color: @BUTTON_TEXT@;
}}

/* Toggles & Checkboxes */
QCheckBox {{
    spacing: 8px;
}}

QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 1px solid @BORDER_COLOR@;
    background-color: @BG_PRIMARY@;
}}

QCheckBox::indicator:checked {{
    border: 1px solid @ACCENT_PRIMARY@;
    background-color: @ACCENT_PRIMARY@;
}}

/* Tab Styling */
QTabWidget::pane {{
    border: none;
    background-color: @BG_PRIMARY@;
}}

QTabBar::tab {{
    background-color: @BG_SECONDARY@;
    border: 1px solid @BORDER_COLOR@;
    border-bottom: none;
    padding: 8px 16px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    color: @TEXT_MUTED@;
}}

QTabBar::tab:selected, QTabBar::tab:hover {{
    background-color: @BG_PRIMARY@;
    color: @TEXT_MAIN@;
    border-top: 2px solid @ACCENT_PRIMARY@;
}}

/* ScrollBars */
QScrollBar:vertical {{
    border: none;
    background-color: @BG_PRIMARY@;
    width: 10px;
    margin: 0px;
}}

QScrollBar::handle:vertical {{
    background-color: @BORDER_COLOR@;
    min-height: 20px;
    border-radius: 5px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: @ACCENT_PRIMARY@;
}}
"""


def load_lock(path: Path = LOCK_PATH) -> dict[str, str]:
    """Read and validate the pinned package lock beside this generator."""
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError("the design-token lock must be a token object")
    for field in ("name", "version", "tarball", "integrity"):
        value = document.get(field)
        if not isinstance(value, str) or not value:
            raise ValueError(f"the design-token lock has no {field}")
    return document


def verify_integrity(data: bytes, integrity: str) -> None:
    """Fail unless the tarball bytes hash to the pinned sha512 integrity."""
    algorithm, _, pinned = integrity.partition("-")
    if algorithm != "sha512":
        raise ValueError(
            f"the pinned integrity is {algorithm}; only sha512 is accepted"
        )
    actual = base64.b64encode(hashlib.sha512(data).digest()).decode("ascii")
    if not hmac.compare_digest(actual, pinned):
        raise ValueError("the design-token tarball does not match the pinned integrity")


def fetch_payload(path: Path = LOCK_PATH) -> dict[str, Any]:
    """Download the pinned tarball, verify its integrity, return the payload."""
    lock = load_lock(path)
    with urllib.request.urlopen(lock["tarball"], timeout=30) as response:
        data = response.read()
    verify_integrity(data, lock["integrity"])
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        member = archive.extractfile("package/tokens.json")
        if member is None:
            raise ValueError("the design-token tarball carries no package/tokens.json")
        document = json.loads(member.read().decode("utf-8"))
    if not isinstance(document, dict):
        raise ValueError("the design-token payload must be a token object")
    for group in ("color", "typography"):
        if not isinstance(document.get(group), dict) or not document[group]:
            raise ValueError(f"the design-token payload has no {group} group")
    return document


def dark_value(payload: dict[str, Any], group: str, name: str) -> str:
    """One token's dark-theme value (its light value when no override exists)."""
    token = payload[group].get(name)
    if not isinstance(token, dict):
        raise ValueError(f"the design-token payload has no {group}.{name} token")
    value = token.get("$value")
    if not isinstance(value, str):
        raise ValueError(f"token {group}.{name} has no literal value")
    override = token.get("$extensions", {}).get("dark", value)
    if not isinstance(override, str):
        raise ValueError(f"token {group}.{name} has a non-string dark override")
    return override.lower()


def shade(color: str, factor: float) -> str:
    """One declared derivation: each channel scales and rounds to the nearest."""
    channels = (int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16))
    scaled = [min(255, max(0, round(channel * factor))) for channel in channels]
    return "#{:02x}{:02x}{:02x}".format(*scaled)


def rem_to_px(value: str) -> int:
    """Convert one rem dimension to a whole px number (1rem = 16px)."""
    if not value.endswith("rem"):
        raise ValueError(
            f"dimension {value} is not rem; the desktop subset consumes rem only"
        )
    return round(float(value[: -len("rem")]) * 16)


def sync_document(payload: dict[str, Any]) -> dict[str, Any]:
    """The desktop token document derived from the package payload."""
    colors = {
        role: dark_value(payload, group, name)
        for role, (group, name) in ROLE_TOKENS.items()
    }
    primary = colors["ACCENT_PRIMARY"]
    for role, factor in BUTTON_SHADES.items():
        colors[role] = shade(primary, factor)
    for role, (base, factor) in STATUS_SHADES.items():
        colors[role] = shade(colors[base], factor)
    ordered = {role: colors[role] for role in ROLE_ORDER}
    font_size = rem_to_px(dark_value(payload, "typography", "text-ui"))
    return {"colors": ordered, "typography": {"font_size_px": font_size}}


def render_document(document: dict[str, Any]) -> str:
    """The deterministic JSON text of one token document."""
    return json.dumps(document, indent=2) + "\n"


def load_colors(path: Path = TOKENS_PATH) -> dict[str, str]:
    """Read and validate the named color tokens."""
    document = json.loads(path.read_text(encoding="utf-8"))
    colors = document.get("colors")
    if not isinstance(colors, dict) or not colors:
        raise ValueError("tokens.json must contain a non-empty colors object")
    if any(
        not isinstance(name, str) or not isinstance(value, str)
        for name, value in colors.items()
    ):
        raise ValueError("design tokens must map string names to string values")
    return colors


def load_font_size(path: Path = TOKENS_PATH) -> int:
    """Read and validate the UI text size in px."""
    document = json.loads(path.read_text(encoding="utf-8"))
    typography = document.get("typography")
    font_size = typography.get("font_size_px") if isinstance(typography, dict) else None
    if not isinstance(font_size, int):
        raise ValueError("tokens.json must carry a typography.font_size_px integer")
    return font_size


def render(colors: dict[str, str] | None = None, font_size: int | None = None) -> str:
    """Render the deterministic Python module consumed by Qt panels."""
    if colors is None:
        colors = load_colors()
    if font_size is None:
        font_size = load_font_size()
    qss = QSS_TEMPLATE
    for name in colors:
        qss = qss.replace(f"@{name}@", "{" + name + "}")
    if "@" in qss:
        raise ValueError("stylesheet references an undefined design token")
    constants = "\n".join(f'{name} = "{value}"' for name, value in colors.items())
    constants += f"\nFONT_SIZE = {font_size}"
    return (
        "# AUTO-GENERATED by design-system/gen_qss.py from design-system/tokens.json.\n"
        "# Do not edit by hand: run `python3 design-system/gen_qss.py`.\n"
        "# Arbora desktop dark palette: the role colours are the published\n"
        "# @knuckles-team/arbora-design-tokens package's dark-theme values; the\n"
        "# button shades are declared per-channel derivations of the brand primary;\n"
        "# the text size is the package's UI type size.\n"
        f"{constants}\n\n"
        "# Premium QSS Stylesheet\n"
        'DARK_COCKPIT_STYLE = f"""\n'
        f"{qss}\n"
        '"""\n'
    )


def main() -> int:
    """Write the generated artifacts, or check that they are current."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="fail when a generated file is stale"
    )
    parser.add_argument(
        "--sync",
        action="store_true",
        help="rewrite design-system/tokens.json from the package payload",
    )
    args = parser.parse_args()
    payload = fetch_payload()
    if args.sync:
        TOKENS_PATH.write_text(
            render_document(sync_document(payload)), encoding="utf-8"
        )
        print(f"synced {TOKENS_PATH}")
        return 0
    stale: list[Path] = []
    expected = render()
    current = OUTPUT_PATH.read_text(encoding="utf-8") if OUTPUT_PATH.exists() else None
    if current != expected:
        stale.append(OUTPUT_PATH)
    expected_tokens = render_document(sync_document(payload))
    current_tokens = (
        TOKENS_PATH.read_text(encoding="utf-8") if TOKENS_PATH.exists() else None
    )
    if current_tokens != expected_tokens:
        stale.append(TOKENS_PATH)
    if args.check:
        for path in stale:
            print(f"stale generated file: {path}")
        return 1 if stale else 0
    OUTPUT_PATH.write_text(expected, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
