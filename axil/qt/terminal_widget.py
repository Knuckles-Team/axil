import fcntl
import json
import os
import pty
import select
import signal
import struct
import termios

from PySide6.QtCore import QObject, QThread, Signal, Slot
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView

from axil.qt.colors import (
    ACCENT_DANGER,
    ACCENT_INFO,
    ACCENT_PRIMARY,
    ACCENT_SUCCESS,
    ACCENT_WARNING,
    BG_PRIMARY,
    BG_SECONDARY,
    FONT_SIZE,
    TEXT_MAIN,
)
from axil.qt.web_host import qwebchannel_source

# The xterm.js theme reads the generated design-token roles: the embedded
# terminal paints the one published theme.
XTERM_THEME = {
    "background": BG_PRIMARY,
    "foreground": TEXT_MAIN,
    "cursor": ACCENT_PRIMARY,
    "black": BG_SECONDARY,
    "red": ACCENT_DANGER,
    "green": ACCENT_SUCCESS,
    "yellow": ACCENT_WARNING,
    "blue": ACCENT_INFO,
    "magenta": ACCENT_PRIMARY,
    "cyan": ACCENT_INFO,
    "white": TEXT_MAIN,
}


class TerminalBridge(QObject):
    """Bridge for bidirectional communication between JS (xterm.js) and Python (PTY)."""

    input_received = Signal(str)
    resized = Signal(int, int)
    ready = Signal(int, int)

    @Slot(str)
    def send_input(self, data):
        self.input_received.emit(data)

    @Slot(int, int)
    def resize_pty(self, cols, rows):
        self.resized.emit(cols, rows)

    @Slot(int, int)
    def terminal_ready(self, cols, rows):
        self.ready.emit(cols, rows)


class PtyReaderThread(QThread):
    """Background thread to read stdout/stderr from PTY master and signal it."""

    output_received = Signal(str)

    def __init__(self, fd):
        super().__init__()
        self.fd = fd
        self.running = True

    def run(self):
        while self.running:
            try:
                # Poll PTY file descriptor for incoming data
                r, _, _ = select.select([self.fd], [], [], 0.1)
                if self.fd in r:
                    data = os.read(self.fd, 4096)
                    if not data:
                        break
                    # Send decoded output to main GUI thread
                    self.output_received.emit(data.decode("utf-8", errors="replace"))
            except (OSError, ValueError):
                break

    def stop(self):
        self.running = False
        self.wait()


class TerminalWidget(QWebEngineView):
    """Embedded interactive terminal utilizing xterm.js inside QtWebEngine."""

    def __init__(self, parent=None):
        """Build the embedded terminal view and its bridge (GBOT-6.2 terminal widget)."""
        super().__init__(parent)
        self.fd = None
        self.child_pid = None
        self.reader_thread = None
        self.bridge = TerminalBridge()
        self.channel = QWebChannel()
        self.channel.registerObject("bridge", self.bridge)
        self.page().setWebChannel(self.channel)

        # Wire signals
        self.bridge.input_received.connect(self.write_to_pty)
        self.bridge.resized.connect(self.resize_pty)
        self.bridge.ready.connect(self.on_terminal_ready)

        # Set up our minimalist HTML layout loading xterm.js
        self.html_content = """<!DOCTYPE html>
<html>
<head>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/xterm@5.3.0/css/xterm.css"
        integrity="sha384-LJcOxlx9IMbNXDqJ2axpfEQKkAYbFjJfhXexLfiRJhjDU81mzgkiQq8rkV0j6dVh" crossorigin="anonymous" />
    <script src="https://cdn.jsdelivr.net/npm/xterm@5.3.0/lib/xterm.js"
        integrity="sha384-/nfmYPUzWMS6v2atn8hbljz7NE0EI1iGx34lJaNzyVjWGDzMv+ciUZUeJpKA3Glc" crossorigin="anonymous"></script>
    <script src="https://cdn.jsdelivr.net/npm/xterm-addon-fit@0.8.0/lib/xterm-addon-fit.js"
        integrity="sha384-AQLWHRKAgdTxkolJcLOELg4E9rE89CPE2xMy3tIRFn08NcGKPTsELdvKomqji+DL" crossorigin="anonymous"></script>
    <script>__QWEBCHANNEL__</script>
    <style>
        html, body {
            margin: 0;
            padding: 0;
            width: 100%;
            height: 100%;
            background-color: __TERMINAL_BG__;
            overflow: hidden;
        }
        #terminal {
            width: 100%;
            height: 100%;
        }
    </style>
</head>
<body>
    <div id="terminal"></div>
    <script>
        var term = new Terminal({
            cursorBlink: true,
            theme: __XTERM_THEME__,
            fontFamily: '"Cascadia Code", "Fira Code", "Courier New", monospace',
            fontSize: __FONT_SIZE__
        });
        var fitAddon = new FitAddon.FitAddon();
        term.loadAddon(fitAddon);
        term.open(document.getElementById('terminal'));
        fitAddon.fit();

        window.addEventListener('resize', function() {
            fitAddon.fit();
            if (window.bridge) {
                window.bridge.resize_pty(term.cols, term.rows);
            }
        });

        // Initialize QWebChannel
        new QWebChannel(qt.webChannelTransport, function (channel) {
            window.bridge = channel.objects.bridge;

            term.onData(function (data) {
                window.bridge.send_input(data);
            });

            window.bridge.terminal_ready(term.cols, term.rows);
        });

        function writeData(data) {
            term.write(data);
        }
    </script>
</body>
</html>
"""
        self.html_content = (
            self.html_content.replace("__XTERM_THEME__", json.dumps(XTERM_THEME))
            .replace("__TERMINAL_BG__", BG_PRIMARY)
            .replace("__FONT_SIZE__", str(FONT_SIZE))
            # A page without an address may not load it from the resources of Qt.
            .replace("__QWEBCHANNEL__", qwebchannel_source())
        )
        self.setHtml(self.html_content)

    def start_shell(self, cmd=None, args=None):
        """Fork a new PTY shell and launch the requested process command."""
        if cmd is None:
            cmd = "/bin/bash"
        if args is None:
            args = []

        # Fork PTY
        self.child_pid, self.fd = pty.fork()
        if self.child_pid == 0:
            # Child process: replace with specified command. Inherit the
            # caller's TERM when set; fall back to the 256-color default.
            os.environ.setdefault("TERM", "xterm-256color")
            try:
                os.execvp(cmd, [cmd] + args)
            except Exception as e:
                print(f"Command execution failed: {type(e).__name__}")
                os._exit(1)
        else:
            # Parent process: set non-blocking and start background PTY reader thread
            fl = fcntl.fcntl(self.fd, fcntl.F_GETFL)
            fcntl.fcntl(self.fd, fcntl.F_SETFL, fl | os.O_NONBLOCK)

            self.reader_thread = PtyReaderThread(self.fd)
            self.reader_thread.output_received.connect(self.write_to_xterm)
            self.reader_thread.start()

    @Slot(str)
    def write_to_xterm(self, text):
        # Escape backslashes and single quotes to prevent JS execution breaks
        escaped = (
            text.replace("\\", "\\\\")
            .replace("'", "\\'")
            .replace("\n", "\\n")
            .replace("\r", "\\r")
        )
        self.page().runJavaScript(f"writeData('{escaped}');")

    @Slot(str)
    def write_to_pty(self, text):
        if self.fd is not None:
            try:
                os.write(self.fd, text.encode("utf-8"))
            except OSError:
                pass

    @Slot(int, int)
    def resize_pty(self, cols, rows):
        if self.fd is not None:
            try:
                # Set PTY window size using ioctl
                s = struct.pack("HHHH", rows, cols, 0, 0)
                fcntl.ioctl(self.fd, termios.TIOCSWINSZ, s)
            except OSError:
                pass

    @Slot(int, int)
    def on_terminal_ready(self, cols, rows):
        # Resize PTY immediately
        self.resize_pty(cols, rows)

    def cleanup(self) -> None:
        """End the reader and the shell; nothing of them outlives the window."""
        if self.reader_thread:
            self.reader_thread.stop()
            self.reader_thread = None
        if self.child_pid:
            try:
                os.kill(self.child_pid, signal.SIGKILL)
                os.waitpid(self.child_pid, 0)
            except OSError:
                pass
            self.child_pid = None
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def closeEvent(self, event):
        self.cleanup()
        super().closeEvent(event)
