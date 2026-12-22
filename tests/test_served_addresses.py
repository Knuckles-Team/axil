"""Every address and operation the program names is one Arbora publishes.

The source is read, never run. Addresses must be the operation route. When
``AXIL_ARBORA_CONTRACT`` names the OpenAPI document of an Arbora (its
``/openapi.json``), every operation id must be in it, and the parameter names
of each literal call must fit the published request schema.
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path
from typing import Any

import pytest

PACKAGE = Path(__file__).resolve().parent.parent / "axil"
ROUTE = "/api/v1/ops/"
#: Methods whose first argument is an operation id and the second its parameters.
CALLERS = frozenset({"invoke", "send", "_read", "_query"})


def _trees():
    for path in sorted(PACKAGE.rglob("*.py")):
        yield path.relative_to(PACKAGE).as_posix(), ast.parse(path.read_text("utf-8"))


def _addresses():
    for name, tree in _trees():
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                # A text of several lines is prose, not an address.
                if "/api/" in node.value and "\n" not in node.value:
                    yield name, node.value
            if isinstance(node, ast.Constant) and node.value == "/stream":
                yield name, node.value


def _calls():
    """``(file, operation, parameter names or None, open-ended)`` per literal call."""
    for name, tree in _trees():
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in CALLERS
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                continue
            keys, open_ended = None, False
            if len(node.args) > 1 and isinstance(node.args[1], ast.Dict):
                keys = {
                    k.value for k in node.args[1].keys if isinstance(k, ast.Constant)
                }
                open_ended = any(k is None for k in node.args[1].keys)
            yield name, node.args[0].value, keys, open_ended


def _request_schema(document: dict[str, Any], operation: str) -> dict[str, Any]:
    schema = document["paths"][ROUTE + operation]["post"]["requestBody"]["content"][
        "application/json"
    ]["schema"]
    if "$ref" in schema:
        schema = document["components"]["schemas"][schema["$ref"].rsplit("/", 1)[-1]]
    return schema


@pytest.mark.spec("AXIL-CLIENT-R035")
def test_every_address_is_the_operation_route() -> None:
    dead = [(name, text) for name, text in _addresses() if not text.startswith(ROUTE)]
    assert not dead, f"addresses that are not an operation: {dead}"


@pytest.mark.spec("AXIL-CLIENT-R035")
def test_the_scan_finds_the_calls() -> None:
    assert len(list(_calls())) >= 30


@pytest.mark.spec("AXIL-CLIENT-R035")
def test_every_operation_and_parameter_is_published() -> None:
    contract = os.environ.get("AXIL_ARBORA_CONTRACT")
    if not contract:
        pytest.skip("set AXIL_ARBORA_CONTRACT to the openapi.json of an arbora")
    assert contract
    document = json.loads(Path(contract).read_text("utf-8"))
    faults: list[str] = []
    for name, operation, keys, open_ended in _calls():
        if ROUTE + operation not in document["paths"]:
            faults.append(f"{name}: {operation} is not published")
            continue
        schema = _request_schema(document, operation)
        # An engine method states only a reference; the engine checks its body.
        if keys is None or set(schema.get("properties", {})) == {"path"}:
            continue
        unknown = keys - set(schema.get("properties", {}))
        if unknown and schema.get("additionalProperties") is False:
            faults.append(f"{name}: {operation} takes no {sorted(unknown)}")
        missing = set(schema.get("required", [])) - keys
        if missing and not open_ended:
            faults.append(f"{name}: {operation} needs {sorted(missing)}")
    assert not faults, "\n".join(faults)
