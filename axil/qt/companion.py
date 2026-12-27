"""The program that does the work in a folder, and that this window shows.

``tuig --pipe`` holds the conversation, the bounds of the folder, the questions and the
sign-in. It is the same program as in the terminal, so both windows keep the same rules.
Here it only gets lines of JSON and gives some back (AXIL-CLIENT-R060).
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from collections.abc import Mapping
from concurrent.futures import Future
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, Signal

from axil.services.operations import DEFAULT_BASE_URL, is_sign_in_page

PROGRAM = "tuig"
SIGN_IN_CLIENT = "arbora-desktop"
#: How long the program has to end its turns when the window leaves.
LEAVING_MS = 5000
#: One line that is longer than this ends the program: nothing real is that long.
LONGEST_LINE = 32 * 1024 * 1024


def program() -> str | None:
    """The program beside this Python, or the one on the path."""
    beside = shutil.which(PROGRAM, path=str(Path(sys.executable).parent))
    return beside or shutil.which(PROGRAM)


def address(environment: Mapping[str, str] | None = None) -> str:
    """The arbora that this window talks to."""
    known = os.environ if environment is None else environment
    return (known.get("ARBORA_URL") or DEFAULT_BASE_URL).rstrip("/")


def program_environment() -> QProcessEnvironment:
    """The settings of this window in the words of the program."""
    environment = QProcessEnvironment.systemEnvironment()
    environment.insert("AGENT_URL", address())
    token = os.environ.get("ARBORA_TOKEN")
    if token:
        environment.insert("AGENT_BEARER_TOKEN", token)
    if not environment.value("AGENT_SIGN_IN_CLIENT"):
        environment.insert("AGENT_SIGN_IN_CLIENT", SIGN_IN_CLIENT)
    return environment


class Companion(QObject):
    """One running program and the lines to and from it."""

    #: A line of the program: its state, entries of the conversation, a message back.
    told = Signal(dict)
    #: The program is gone; the text says why, and is empty when the window ended it.
    ended = Signal(str)
    _wanted = Signal(object)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._process: QProcess | None = None
        self._rest = bytearray()
        self._numbers = 0
        self._waiting: dict[int, Future[Any]] = {}
        self._wanted.connect(self._ask_credential)

    @property
    def runs(self) -> bool:
        return self._process is not None

    def start(self, folder: str, *, resume: bool = False) -> str:
        """Start the program in a folder; the answer says why it can not."""
        self.end()
        found = program()
        if found is None:
            return (
                f"The program {PROGRAM} is not installed. It does the work in a folder."
            )
        process = QProcess(self)
        process.setProcessEnvironment(program_environment())
        process.readyReadStandardOutput.connect(self._read)
        process.finished.connect(lambda *_: self._gone(process))
        process.errorOccurred.connect(lambda *_: self._gone(process))
        self._process = process
        process.start(found, ["--pipe", folder, *(["--resume"] if resume else [])])
        return ""

    def wish(self, wish: Mapping[str, Any]) -> None:
        """Tell the program what the person did."""
        if self._process is not None:
            line = json.dumps(dict(wish)) + "\n"
            self._process.write(line.encode("utf-8"))

    async def credential(self) -> str | None:
        """The credential of the moment for this same arbora, from any thread and loop."""
        import asyncio

        if not self.runs:
            return None
        answer: Future[Any] = Future()
        self._wanted.emit(answer)
        try:
            value = await asyncio.wait_for(asyncio.wrap_future(answer), 10)
        except TimeoutError:
            return None
        return value if isinstance(value, str) else None

    def end(self) -> None:
        """End the program and its turns; it goes with this window."""
        process, self._process = self._process, None
        if process is None:
            return
        self._forget()
        process.write(b'{"do": "quit"}\n')
        process.closeWriteChannel()
        if not process.waitForFinished(LEAVING_MS):
            process.kill()
            process.waitForFinished(LEAVING_MS)
        process.deleteLater()

    def _ask_credential(self, answer: Future[Any]) -> None:
        if self._process is None:
            answer.set_result(None)
            return
        self._numbers += 1
        self._waiting[self._numbers] = answer
        self.wish({"do": "credential", "number": self._numbers})

    def _forget(self) -> None:
        self._rest.clear()
        waiting, self._waiting = self._waiting, {}
        for answer in waiting.values():
            if not answer.done():
                answer.set_result(None)

    def _read(self) -> None:
        if self._process is None:
            return
        self._rest += bytes(self._process.readAllStandardOutput().data())
        *lines, rest = bytes(self._rest).split(b"\n")
        self._rest = bytearray(rest)
        if len(self._rest) > LONGEST_LINE:
            self._process.kill()
            return
        for line in lines:
            try:
                value = json.loads(line)
            except ValueError:
                continue
            if isinstance(value, dict):
                self._line(value)

    def _line(self, value: dict[str, Any]) -> None:
        if value.get("kind") == "credential":
            answer = self._waiting.pop(int(value.get("number") or 0), None)
            if answer is not None and not answer.done():
                answer.set_result(value.get("answer"))
            return
        self.told.emit(value)

    def _gone(self, process: QProcess) -> None:
        if process is not self._process:
            return
        self._process = None
        self._forget()
        said = bytes(process.readAllStandardError().data()).decode("utf-8", "replace")
        lines = [line.strip() for line in said.splitlines() if line.strip()]
        process.deleteLater()
        self.ended.emit(lines[-1] if lines else "The program ended.")


class SignIn(QObject):
    """One sign-in in the browser of the person, with the client of this program."""

    #: The address of the sign-in page.
    page = Signal(str)
    #: Done; the text says why not, and is empty after a sign-in.
    done = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._process: QProcess | None = None

    def start(self) -> None:
        self.cancel()
        found = program()
        if found is None:
            self.done.emit(f"The program {PROGRAM} is not installed.")
            return
        process = QProcess(self)
        process.setProcessEnvironment(program_environment())
        process.readyReadStandardOutput.connect(self._read)
        process.finished.connect(lambda code, *_: self._finished(process, code))
        self._process = process
        process.start(found, ["--sign-in"])

    def cancel(self) -> None:
        process, self._process = self._process, None
        if process is not None:
            process.kill()
            process.waitForFinished(LEAVING_MS)
            process.deleteLater()

    def _read(self) -> None:
        if self._process is None:
            return
        text = bytes(self._process.readAllStandardOutput().data()).decode("utf-8")
        for word in text.split():
            if is_sign_in_page(word):
                self.page.emit(word)

    def _finished(self, process: QProcess, code: int) -> None:
        if process is not self._process:
            return
        self._process = None
        said = bytes(process.readAllStandardError().data()).decode("utf-8", "replace")
        process.deleteLater()
        reason = said.strip().splitlines()[-1:] or ["The sign-in ended."]
        self.done.emit("" if code == 0 else reason[0])
