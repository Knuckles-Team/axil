"""The Qt palette is reproducible from the design-token package."""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import io
import json
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
GENERATOR_PATH = ROOT / "design-system" / "gen_qss.py"
LOCK_PATH = ROOT / "design-system" / "arbora-design-tokens.lock.json"
TOKENS_PATH = ROOT / "design-system" / "tokens.json"
COLORS_PATH = ROOT / "axil" / "qt" / "colors.py"

# The fixture payload: a minimal token document with known synthetic dark
# values, so the derivation oracle runs without a network call. The real
# payload comparison is the drift check (`gen_qss.py --check`).
FIXTURE_PAYLOAD: dict = {
    "color": {
        "background": {"$value": "#f5f5f5", "$extensions": {"dark": "#101010"}},
        "card": {"$value": "#ffffff", "$extensions": {"dark": "#202020"}},
        "primary": {"$value": "#0000ff", "$extensions": {"dark": "#00ff00"}},
        "status-success": {"$value": "#00ff00", "$extensions": {"dark": "#0000ff"}},
        "status-info": {"$value": "#00ffff", "$extensions": {"dark": "#00ffff"}},
        "status-warning": {"$value": "#ffff00", "$extensions": {"dark": "#ffff00"}},
        "destructive": {"$value": "#ff0000", "$extensions": {"dark": "#ff0000"}},
        "destructive-foreground": {
            "$value": "#ffffff",
            "$extensions": {"dark": "#220000"},
        },
        "foreground": {"$value": "#000000", "$extensions": {"dark": "#ffffff"}},
        "muted-foreground": {"$value": "#111111", "$extensions": {"dark": "#eeeeee"}},
        "border": {"$value": "#cccccc", "$extensions": {"dark": "#333333"}},
        "input": {"$value": "#dddddd", "$extensions": {"dark": "#444444"}},
        "primary-foreground": {
            "$value": "#ffffff",
            "$extensions": {"dark": "#111111"},
        },
    },
    "typography": {"text-ui": {"$value": "0.875rem"}},
}


def _generator():
    spec = importlib.util.spec_from_file_location("gen_qss", GENERATOR_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_fixture_tarball(path: Path) -> bytes:
    """Pack the fixture payload as package/tokens.json in an npm-style tarball."""
    buffer = io.BytesIO()
    data = json.dumps(FIXTURE_PAYLOAD).encode("utf-8")
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        info = tarfile.TarInfo("package/tokens.json")
        info.size = len(data)
        archive.addfile(info, io.BytesIO(data))
    blob = buffer.getvalue()
    path.write_bytes(blob)
    return blob


def _write_fixture_lock(path: Path, tarball: Path, blob: bytes) -> None:
    """Write a temporary lock whose tarball URL is the fixture file."""
    digest = base64.b64encode(hashlib.sha512(blob).digest()).decode("ascii")
    path.write_text(
        json.dumps(
            {
                "name": "@knuckles-team/arbora-design-tokens",
                "version": "0.1.0",
                "tarball": tarball.as_uri(),
                "integrity": f"sha512-{digest}",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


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
def test_pinned_lock_names_the_published_package() -> None:
    """The committed lock pins the published package at an exact version."""
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    assert lock["name"] == "@knuckles-team/arbora-design-tokens"
    assert lock["version"] == "0.1.0"
    assert lock["integrity"].startswith("sha512-")


@pytest.mark.spec("AXIL-CLIENT-R013.1")
def test_tokens_match_the_design_token_package(tmp_path: Path) -> None:
    """The generator derives the palette from the downloaded package payload."""
    module = _generator()
    tarball = tmp_path / "arbora-design-tokens-0.1.0.tgz"
    blob = _write_fixture_tarball(tarball)
    lock = tmp_path / "arbora-design-tokens.lock.json"
    _write_fixture_lock(lock, tarball, blob)

    payload = module.fetch_payload(lock)
    assert payload == FIXTURE_PAYLOAD
    document = module.sync_document(payload)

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


@pytest.mark.spec("AXIL-CLIENT-R013.2")
def test_extended_roles_and_status_hovers_match_the_package_derivations(
    tmp_path: Path,
) -> None:
    """The four extended roles read package tokens and the status hovers are
    the declared derivations of their status roles (AXIL-CLIENT-R013.2)."""
    module = _generator()
    tarball = tmp_path / "arbora-design-tokens-0.1.0.tgz"
    blob = _write_fixture_tarball(tarball)
    lock = tmp_path / "arbora-design-tokens.lock.json"
    _write_fixture_lock(lock, tarball, blob)

    payload = module.fetch_payload(lock)
    colors = module.sync_document(payload)["colors"]

    # The four extended roles read their package tokens' dark values.
    assert (
        colors["ACCENT_INFO"] == payload["color"]["status-info"]["$extensions"]["dark"]
    )
    assert (
        colors["ACCENT_WARNING"]
        == payload["color"]["status-warning"]["$extensions"]["dark"]
    )
    assert (
        colors["ACCENT_DANGER"]
        == payload["color"]["destructive"]["$extensions"]["dark"]
    )
    assert (
        colors["DANGER_TEXT"]
        == payload["color"]["destructive-foreground"]["$extensions"]["dark"]
    )

    # The status hovers are the declared derivations of their status roles.
    assert colors["ACCENT_SUCCESS_HOVER"] == module.shade(
        colors["ACCENT_SUCCESS"], 0.85
    )
    assert colors["ACCENT_DANGER_HOVER"] == module.shade(colors["ACCENT_DANGER"], 0.8)


@pytest.mark.spec("AXIL-CLIENT-R013.1")
def test_a_tampered_tarball_fails_the_pinned_integrity(tmp_path: Path) -> None:
    """A tarball whose bytes drift from the pin fails the download."""
    module = _generator()
    tarball = tmp_path / "arbora-design-tokens-0.1.0.tgz"
    blob = _write_fixture_tarball(tarball)
    lock = tmp_path / "arbora-design-tokens.lock.json"
    _write_fixture_lock(lock, tarball, blob)
    tampered = bytearray(blob)
    tampered[100] ^= 0xFF
    tarball.write_bytes(bytes(tampered))
    with pytest.raises(ValueError, match="pinned integrity"):
        module.fetch_payload(lock)
