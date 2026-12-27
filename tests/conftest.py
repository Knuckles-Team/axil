import os
import sys

# Ensure Qt runs offscreen in headless environments to prevent GUI aborts
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from axil.utils.collector import Collector, end_windows


@pytest.fixture(scope="session")
def qapp():
    """Share a single QApplication instance cross-tests to prevent multiple instantiation crashes."""
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    collector = Collector(app)
    yield app
    end_windows(10000)
    collector.stop()
