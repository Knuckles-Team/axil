#!/usr/bin/env python
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _distribution_version

from axil.axil import Axil, axil

"""
axil

The unified cockpit dashboard for our multi-agent ecosystem.
"""

try:
    __version__ = _distribution_version("axil")
except PackageNotFoundError:  # a source checkout that was never installed
    __version__ = "0.0.0+unknown"
__author__ = "Project Maintainers"
__credits__ = "Project Maintainers"

__all__ = ["axil", "Axil"]
