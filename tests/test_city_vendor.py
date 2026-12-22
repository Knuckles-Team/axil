"""City embed vendoring tests (AXIL-CLIENT-R022.1)."""

from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import tarfile
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "vendor_city", Path(__file__).resolve().parent.parent / "scripts" / "vendor_city.py"
)
assert _SPEC is not None and _SPEC.loader is not None
vendor_city = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(vendor_city)


def _tarball(path: Path) -> None:
    files = {
        "package/dist/embed/index.html": b"<html></html>",
        "package/dist/embed/arbora-city.js": b"//js",
        "package/dist/source/operations.json": json.dumps(
            [{"op": "fleet.status"}]
        ).encode(),
    }
    with tarfile.open(path, "w:gz") as archive:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))


def _runner(
    integrity_override: str | None = None, kit_code: int = 0, keyed: bool = False
):
    def run(cmd, cwd, **_kwargs):
        if cmd[0] == "npm":
            tarball = Path(cwd) / "city.tgz"
            _tarball(tarball)
            entry = {
                "filename": tarball.name,
                "integrity": integrity_override or vendor_city.integrity_of(tarball),
            }
            meta = {vendor_city.PACKAGE: entry} if keyed else [entry]
            return subprocess.CompletedProcess(cmd, 0, json.dumps(meta), "")
        out = Path(cmd[cmd.index("--out") + 1])
        if kit_code == 0:
            out.mkdir(parents=True)
            (out / "kit.json").write_text("{}")
        return subprocess.CompletedProcess(cmd, kit_code, "", "")

    return run


def _root(tmp_path: Path) -> Path:
    (tmp_path / "pyproject.toml").write_text('[tool.axil.city]\nversion = "1.2.3"\n')
    return tmp_path


@pytest.mark.spec("AXIL-CLIENT-R022.1")
def test_vendor_unpacks_the_embed_and_refuses_a_bad_digest(tmp_path):
    root = _root(tmp_path)
    target = vendor_city.vendor(root, run=_runner())
    assert (target / "embed" / "index.html").read_text() == "<html></html>"
    assert json.loads((target / "source" / "operations.json").read_text()) == [
        {"op": "fleet.status"}
    ]
    assert (target / "kit" / "kit.json").is_file()

    with pytest.raises(
        vendor_city.VendorError, match="integrity check failed for city.tgz"
    ):
        vendor_city.vendor(root, run=_runner(integrity_override="sha512-AAAA"))

    with pytest.raises(vendor_city.VendorError, match="kit"):
        vendor_city.vendor(root, run=_runner(kit_code=3))
    assert not (root / "axil" / "web" / "city").exists()


@pytest.mark.spec("AXIL-CLIENT-R022.1")
def test_vendor_reads_the_npm_12_output_keyed_by_package_name(tmp_path):
    root = _root(tmp_path)
    target = vendor_city.vendor(root, run=_runner(keyed=True))
    assert (target / "embed" / "index.html").is_file()

    with pytest.raises(vendor_city.VendorError, match="integrity check failed"):
        vendor_city.vendor(
            root, run=_runner(integrity_override="sha512-AAAA", keyed=True)
        )


@pytest.mark.parametrize("stdout", ["", "[]", "{}", '{"error": {"code": "E404"}}'])
@pytest.mark.spec("AXIL-CLIENT-R022.1")
def test_vendor_refuses_npm_output_without_an_integrity_value(tmp_path, stdout):
    def run(cmd, **_kwargs):
        return subprocess.CompletedProcess(cmd, 0, stdout, "")

    with pytest.raises(vendor_city.VendorError, match="no tarball integrity value"):
        vendor_city.vendor(_root(tmp_path), run=run)


@pytest.mark.spec("AXIL-CLIENT-R022.1")
def test_build_wiring_pins_hook_artifacts_and_gitignore():
    root = Path(__file__).resolve().parent.parent
    import tomllib

    data = tomllib.loads((root / "pyproject.toml").read_text())
    assert data["tool"]["axil"]["city"]["version"]
    assert (
        "axil/web/city/**"
        in data["tool"]["hatch"]["build"]["targets"]["wheel"]["artifacts"]
    )
    assert data["tool"]["hatch"]["build"]["hooks"]["custom"]["path"] == "hatch_build.py"
    assert "axil/web/city/" in (root / ".gitignore").read_text().splitlines()
