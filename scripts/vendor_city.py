"""Vendor the Arbora City embed into the axil wheel at build time (AXIL-CLIENT-R022.1).

Reads the pinned version from ``[tool.axil.city] version`` in ``pyproject.toml``,
packs the npm package, checks the tarball integrity value, unpacks the embed and the
operation list into ``axil/web/city/`` and runs the package's kit command, which
verifies every kit file against the release lock.
"""

from __future__ import annotations

import base64
import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from collections.abc import Callable
from pathlib import Path

PACKAGE = "@knuckles-team/arbora-city"
ROOT = Path(__file__).resolve().parent.parent


class VendorError(RuntimeError):
    """A vendoring step failed; the message names the failing file or step."""


def pinned_version(root: Path) -> str:
    """Return the pinned city package version from ``pyproject.toml``."""
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    try:
        version = data["tool"]["axil"]["city"]["version"]
    except KeyError as exc:
        raise VendorError(
            "[tool.axil.city] version is not pinned in pyproject.toml"
        ) from exc
    if not isinstance(version, str) or not version:
        raise VendorError("[tool.axil.city] version must be a non-empty string")
    return version


def integrity_of(path: Path) -> str:
    """Return the npm integrity value (sha512, base64) of a tarball."""
    digest = hashlib.sha512(path.read_bytes()).digest()
    return "sha512-" + base64.b64encode(digest).decode("ascii")


def _pack_entry(stdout: str) -> dict:
    """Return the one package entry of ``npm pack --json``.

    npm 11 and older print a list of entries; npm 12 prints an object keyed by package name.
    """
    packed = json.loads(stdout)
    entries = list(packed.values()) if isinstance(packed, dict) else packed
    return entries[0]


def _run(run: Callable[..., subprocess.CompletedProcess], cmd: list[str], cwd: Path):
    result = run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise VendorError(f"{cmd[0]} failed with exit code {result.returncode}")
    return result


def vendor(
    root: Path = ROOT,
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> Path:
    """Vendor the pinned city embed into ``<root>/axil/web/city`` and return it."""
    version = pinned_version(root)
    target = root / "axil" / "web" / "city"
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        packed = _run(run, ["npm", "pack", f"{PACKAGE}@{version}", "--json"], work)
        try:
            meta = _pack_entry(packed.stdout)
            tarball = work / meta["filename"]
            expected = meta["integrity"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise VendorError("npm pack returned no tarball integrity value") from exc
        if integrity_of(tarball) != expected:
            raise VendorError(f"integrity check failed for {tarball.name}")
        unpacked = work / "unpacked"
        unpacked.mkdir()
        with tarfile.open(tarball) as archive:
            archive.extractall(unpacked, filter="data")
        package = unpacked / "package"
        embed = package / "dist" / "embed"
        operations = package / "dist" / "source" / "operations.json"
        for needed in (embed / "index.html", operations):
            if not needed.is_file():
                raise VendorError(
                    f"missing {needed.relative_to(package)} in the package"
                )
        if target.exists():
            shutil.rmtree(target)
        (target / "source").mkdir(parents=True)
        shutil.copytree(embed, target / "embed")
        shutil.copy2(operations, target / "source" / "operations.json")
        kit = package / "dist" / "bin" / "fetch-kit.js"
        try:
            _run(run, ["node", str(kit), "--out", str(target / "kit")], work)
        except VendorError:
            shutil.rmtree(target, ignore_errors=True)
            raise VendorError(
                "arbora-city-kit failed: a kit file did not verify"
            ) from None
    return target


def main() -> int:
    """Command entry point."""
    try:
        vendor()
    except VendorError as exc:
        print(f"vendor_city: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
