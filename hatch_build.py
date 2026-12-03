"""Hatch build hook: vendor the Arbora City embed before the wheel is built."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class CustomBuildHook(BuildHookInterface):
    """Run ``scripts/vendor_city.py::vendor`` before building."""

    def initialize(self, version, build_data):
        if version != "standard":
            return  # editable installs for development do not vendor
        script = Path(self.root) / "scripts" / "vendor_city.py"
        spec = importlib.util.spec_from_file_location("vendor_city", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.vendor(Path(self.root))
