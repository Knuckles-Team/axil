"""The Qt palette is reproducible from the design-token package."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
GENERATOR_PATH = ROOT / "design-system" / "gen_qss.py"
TOKENS_PATH = ROOT / "design-system" / "tokens.json"
PAYLOAD_PATH = ROOT / "vendor" / "design-tokens" / "tokens.json"
COLORS_PATH = ROOT / "axil" / "qt" / "colors.py"


def _generator():
    spec = importlib.util.spec_from_file_location("gen_qss", GENERATOR_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.spec("AXIL-CLIENT-R013")
def test_colors_match_generated_output() -> None:
    """The checked-in module must be byte-identical to generator output."""
    assert COLORS_PATH.read_text(encoding="utf-8") == _generator().render()


@pytest.mark.spec("AXIL-CLIENT-R013")
def test_hand_edited_color_constant_is_detected() -> None:
    """Changing a generated token makes the checked-in output stale."""
    current = COLORS_PATH.read_text(encoding="utf-8")
    edited = current.replace('BG_PRIMARY = "#121c17"', 'BG_PRIMARY = "#000000"', 1)
    assert edited != _generator().render()


@pytest.mark.spec("AXIL-CLIENT-R013.1")
def test_tokens_match_the_design_token_package() -> None:
    """The role palette is the package's dark values, derived as declared."""
    module = _generator()
    payload = json.loads(PAYLOAD_PATH.read_text(encoding="utf-8"))
    document = module.sync_document(module.load_payload())

    # The committed tokens file is byte-identical to the generator's sync.
    assert TOKENS_PATH.read_text(encoding="utf-8") == module.render_document(document)

    # Independent oracle: the roles read the package's dark-theme values.
    colors = document["colors"]
    assert colors["BG_PRIMARY"] == payload["color"]["background"]["$extensions"]["dark"]
    assert colors["BG_SECONDARY"] == payload["color"]["card"]["$extensions"]["dark"]
    assert (
        colors["ACCENT_PRIMARY"] == payload["color"]["primary"]["$extensions"]["dark"]
    )
    assert (
        colors["ACCENT_SUCCESS"]
        == payload["color"]["status-success"]["$extensions"]["dark"]
    )
    assert colors["TEXT_MAIN"] == payload["color"]["foreground"]["$extensions"]["dark"]
    assert (
        colors["TEXT_MUTED"]
        == payload["color"]["muted-foreground"]["$extensions"]["dark"]
    )
    assert colors["BORDER_COLOR"] == payload["color"]["border"]["$extensions"]["dark"]
    assert colors["EDGE_EXPIRED"] == payload["color"]["input"]["$extensions"]["dark"]
    assert (
        colors["BUTTON_TEXT"]
        == payload["color"]["primary-foreground"]["$extensions"]["dark"]
    )

    # The button shades are the declared derivations of the brand primary.
    primary = colors["ACCENT_PRIMARY"]
    assert colors["BUTTON_HOVER"] == module.shade(primary, 0.9)
    assert colors["BUTTON_PRESSED"] == module.shade(primary, 0.8)

    # The text size is the package's UI type size in px (1rem = 16px).
    assert document["typography"]["font_size_px"] == 14
    assert payload["typography"]["text-ui"]["$value"] == "0.875rem"
