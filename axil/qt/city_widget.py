"""The cockpit's Arbora City view (AXIL-CLIENT-R022.2 and R022.4)."""

from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QFile, QIODevice, QUrl
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEngineScript
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QLabel, QMessageBox, QStackedLayout, QWidget

from axil.qt.city_bridge import CityBridge
from axil.services.gateway_client import GatewayClient

CITY_ROOT = Path(__file__).resolve().parent.parent / "web" / "city"
UNAVAILABLE_TEXT = "City view unavailable: package not vendored"
PLAN_EXPIRED_TEXT = "The plan expired; save again."

_HOST_SCRIPT = """
(function () {
  var ready = new Promise(function (resolve) {
    new QWebChannel(qt.webChannelTransport, function (channel) {
      resolve(channel.objects.cityBridge);
    });
  });
  window.arboraCityHost = {
    transport: {
      invoke: function (op, params) {
        return ready.then(function (bridge) {
          return new Promise(function (resolve, reject) {
            bridge.invoke(op, JSON.stringify(params || {}), function (text) {
              var value = JSON.parse(text);
              if (value && value.error) { reject(value.error); } else { resolve(value); }
            });
          });
        });
      }
    },
    kitBaseUrl: %(kit)s,
    capabilities: %(caps)s
  };
  window.addEventListener('arbora-city:confirm', function (event) {
    ready.then(function (bridge) { bridge.confirm(JSON.stringify(event.detail || {})); });
  });
  window.dispatchEvent(new Event('arbora-city:host'));
})();
"""


def _qwebchannel_source() -> str:
    handle = QFile(":/qtwebchannel/qwebchannel.js")
    if not handle.open(QIODevice.OpenModeFlag.ReadOnly):
        return ""
    try:
        return bytes(handle.readAll().data()).decode("utf-8")
    finally:
        handle.close()


class CityWidget(QWidget):
    """Hosts the vendored city embed in a web view and loads it on first navigation."""

    def __init__(
        self,
        worker: object | None = None,
        *,
        gateway: GatewayClient,
        signed_in: bool | None = None,
        root: Path = CITY_ROOT,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._root = root
        if signed_in is None:
            registry = gateway.operation_registry
            signed_in = registry is not None and bool(registry.entries)
        self._signed_in = signed_in
        self._loaded = False
        self.bridge = CityBridge(gateway, operations=None)
        self.bridge.confirm_requested.connect(self._on_confirm)
        self._label = QLabel("")
        self.view: QWebEngineView | None = None
        layout = QStackedLayout(self)
        layout.addWidget(self._label)
        self._layout = layout
        self._channel = QWebChannel()
        self._channel.registerObject("cityBridge", self.bridge)

    @property
    def index_file(self) -> Path:
        return self._root / "embed" / "index.html"

    def host_script_source(self) -> str:
        """Return the source injected into the page before it runs."""
        kit = QUrl.fromLocalFile(str(self._root / "kit") + "/").toString()
        caps = json.dumps(
            {
                "heartbeat": self._signed_in,
                "edits": self._signed_in,
                "dispatch": self._signed_in,
            }
        )
        return _qwebchannel_source() + _HOST_SCRIPT % {
            "kit": json.dumps(kit),
            "caps": caps,
        }

    def ensure_loaded(self) -> None:
        """Load the embed once; show a notice if it was not vendored."""
        if self._loaded:
            return
        self._loaded = True
        if not self.index_file.is_file():
            self._label.setText(UNAVAILABLE_TEXT)
            return
        view = QWebEngineView()
        script = QWebEngineScript()
        script.setName("arboraCityHost")
        script.setSourceCode(self.host_script_source())
        script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
        script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        view.page().scripts().insert(script)
        view.page().setWebChannel(self._channel)
        self._layout.addWidget(view)
        self._layout.setCurrentWidget(view)
        self.view = view
        view.load(QUrl.fromLocalFile(str(self.index_file)))

    def _confirm_dialog(self, summary: str) -> bool:
        box = QMessageBox(self)
        box.setText(summary)
        confirm = box.addButton("Confirm", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is confirm

    def _notify(self, text: str) -> None:
        QMessageBox.information(self, "Arbora City", text)

    def _on_confirm(self, payload_json: str) -> None:
        """Confirm a planned write natively, then resend it with execute set."""
        try:
            payload = json.loads(payload_json)
            op, plan_ref = payload["op"], payload["plan_ref"]
            summary = str(payload.get("summary", ""))
        except (ValueError, KeyError, TypeError):
            return
        if not self._confirm_dialog(summary):
            return
        reply = json.loads(
            self.bridge.invoke(op, json.dumps({"plan_ref": plan_ref, "execute": True}))
        )
        error = reply.get("error") if isinstance(reply, dict) else None
        if error and error.get("detail") == "PLAN_EXPIRED":
            self._notify(PLAN_EXPIRED_TEXT)
