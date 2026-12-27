"""The one typed client for Arbora's served operations.

Every call is ``POST <base>/api/v1/ops/<operation id>``. The answer is the
shared envelope: ``{"ok": true, "result": ...}`` or ``{"ok": false, "error":
{"code": ..., "details": ...}}``. A refusal keeps the served code and reason.

A write carries an idempotency key. When Arbora holds a write for the person's
word, the client hands the plan to the confirmer and sends the same parameters
with the plan reference only after a yes. It never confirms by itself.

``ARBORA_URL`` names the server. ``ARBORA_TOKEN`` carries a bearer token. Without it
the client uses the sign-in of the person that the conversation holds, for the same
server only.
"""

from __future__ import annotations

import ipaddress
import json
import logging
import os
import re
import ssl
import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import httpx

logger = logging.getLogger("axil.gateway")

DEFAULT_BASE_URL = "http://localhost:8000"
#: Hard cap for one answer.
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
DEFAULT_TIMEOUT = 30.0
CONFIRMATION_REQUIRED = "CONFIRMATION_REQUIRED"
_OP_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+$")


@dataclass(frozen=True)
class PlanRequest:
    """One write that Arbora holds until the person says yes."""

    op: str
    effect: str
    params: Mapping[str, Any]
    expires_at_ms: int | None


Confirmer = Callable[[PlanRequest], Awaitable[bool]]
_default_confirmer: Confirmer | None = None


CredentialSource = Callable[[], Awaitable[str | None]]
_credential_source: tuple[str, CredentialSource | None] = ("", None)


def set_credential_source(base_url: str, source: CredentialSource | None) -> None:
    """Name who holds the sign-in of the person, and the one arbora it is for."""
    global _credential_source
    _credential_source = (base_url.rstrip("/"), source)


def set_default_confirmer(confirmer: Confirmer | None) -> None:
    """Name the one place that asks the person about a held write."""
    global _default_confirmer
    _default_confirmer = confirmer


class ArboraError(RuntimeError):
    """A call that did not run; the message is safe to show to the person."""

    code = "UNAVAILABLE"


class Refused(ArboraError):
    """Arbora answered and refused, with its own code and reason."""

    def __init__(
        self,
        code: str,
        reason: str,
        *,
        status: int = 0,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(f"refused ({code}): {reason}")
        self.code = code
        self.reason = reason
        self.status = status
        self.details = dict(details or {})


class Unreachable(ArboraError):
    """No served answer arrived."""


class Cancelled(ArboraError):
    """The person read the plan and said no; nothing was changed."""

    code = "CANCELLED"

    def __init__(self, op: str) -> None:
        super().__init__(f"{op} was not confirmed; nothing was changed")


def failure(error: ArboraError) -> dict[str, Any]:
    """The mapping a panel renders for a call that did not run."""
    value: dict[str, Any] = {"error": str(error), "code": error.code}
    if isinstance(error, Refused):
        value["refused"] = True
        value["reason"] = error.reason
    elif isinstance(error, Unreachable):
        value["offline"] = True
    return value


def endpoint_is_invalid(url: str) -> bool:
    """Reject non-http(s) schemes, userinfo, query strings and fragments."""
    parsed = urlsplit(str(url).strip())
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        return True
    if parsed.username is not None or parsed.password is not None:
        return True
    return bool(parsed.query) or bool(parsed.fragment)


def is_local_host(host: str) -> bool:
    """True when `host` names loopback, a private address or a .local host."""
    if host in {"localhost", "127.0.0.1", "[::1]", "::1"}:
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host.endswith(".local")
    return address.is_loopback or address.is_link_local or address.is_private


def is_link(target: str) -> bool:
    """Whether a link may open in the browser of the person."""
    parsed = urlsplit(target)
    return parsed.scheme in {"http", "https"} and bool(parsed.hostname)


def is_sign_in_page(page: str) -> bool:
    """Whether a sign-in may open there: over TLS, or on this machine or network."""
    parsed = urlsplit(page)
    host = parsed.hostname or ""
    return parsed.scheme == "https" or (parsed.scheme == "http" and is_local_host(host))


def plaintext_requires_optin(url: str, allow_insecure_http: bool) -> bool:
    """True when a plaintext endpoint needs an explicit opt-in flag."""
    if allow_insecure_http:
        return False
    parsed = urlsplit(str(url).strip())
    return parsed.scheme.lower() == "http" and not is_local_host(
        (parsed.hostname or "").lower().rstrip(".")
    )


def _new_key() -> str:
    return uuid.uuid4().hex


async def _bounded_body(
    response: httpx.Response, *, limit: int = MAX_RESPONSE_BYTES
) -> bytes:
    declared = response.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > limit:
        raise Unreachable("the answer of arbora exceeded its size limit")
    body = bytearray()
    async for chunk in response.aiter_bytes():
        body.extend(chunk)
        if len(body) > limit:
            raise Unreachable("the answer of arbora exceeded its size limit")
    return bytes(body)


def value_of(result: Any) -> dict[str, Any]:
    """The mapping inside a ``{"value": ...}`` result, or an empty one."""
    value = result.get("value") if isinstance(result, Mapping) else None
    return dict(value) if isinstance(value, Mapping) else {}


def _refusal(status: int, error: Mapping[str, Any]) -> Refused:
    details = error.get("details")
    details = details if isinstance(details, Mapping) else {}
    code = str(error.get("code") or "REFUSED")
    reason = details.get("reason") or error.get("message") or code
    next_step = details.get("next_step")
    if next_step:
        reason = f"{reason}. {next_step}"
    return Refused(code, str(reason), status=status, details=details)


def _result(status: int, body: bytes) -> Any:
    """The result of one envelope, or the refusal it states."""
    try:
        envelope = json.loads(body)
    except ValueError:
        envelope = None
    if not isinstance(envelope, Mapping) or not isinstance(envelope.get("ok"), bool):
        raise Unreachable(f"arbora gave no operation answer (HTTP {status})")
    if envelope["ok"] and 200 <= status < 300:
        return envelope.get("result")
    error = envelope.get("error")
    if not isinstance(error, Mapping):
        raise Unreachable(f"arbora gave no operation answer (HTTP {status})")
    raise _refusal(status, error)


class OperationsClient:
    """Call served operations; one HTTP client per call, so any event loop works."""

    def __init__(
        self,
        base_url: str | None = None,
        *,
        token: str | None = None,
        confirm: Confirmer | None = None,
        allow_insecure_http: bool = False,
        timeout: float = DEFAULT_TIMEOUT,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        base_url = base_url or os.environ.get("ARBORA_URL") or DEFAULT_BASE_URL
        if endpoint_is_invalid(base_url):
            raise ValueError("Arbora endpoint is invalid")
        if plaintext_requires_optin(base_url, allow_insecure_http):
            raise ValueError("Plaintext Arbora transport requires explicit opt-in")
        self.base_url = str(base_url).rstrip("/")
        self._token = token if token is not None else os.environ.get("ARBORA_TOKEN")
        self._confirm = confirm
        self._timeout = timeout
        self.transport = transport

    async def invoke(
        self,
        op: str,
        params: Mapping[str, Any] | None = None,
        *,
        write: bool = False,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        ask: bool = True,
    ) -> Any:
        """Run one operation and return its result.

        ``ask=False`` is for background reads, which never open a dialog.

        Raises :class:`Refused`, :class:`Unreachable` or :class:`Cancelled`.
        """
        body = dict(params or {})
        key = idempotency_key or (_new_key() if write else None)
        try:
            return await self.send(op, body, key=key, timeout=timeout)
        except Refused as held:
            confirm = (self._confirm or _default_confirmer) if ask else None
            if held.code != CONFIRMATION_REQUIRED or confirm is None:
                raise
            key = key or _new_key()
            plan, body = await self.plan_of(op, body, held, key=key, timeout=timeout)
            request = PlanRequest(
                op=op,
                effect=str(plan.details.get("effect") or "write"),
                params=dict(params or {}),
                expires_at_ms=plan.details.get("expires_at_ms"),
            )
            if not await confirm(request):
                raise Cancelled(op) from None
            return await self.send(
                op,
                body,
                key=key,
                plan_ref=str(plan.details["plan_ref"]),
                timeout=timeout,
            )

    async def _credential(self) -> str | None:
        """The given token, or the sign-in of the person when it is for this arbora."""
        base_url, source = _credential_source
        if self._token or source is None or base_url != self.base_url:
            return self._token
        return await source()

    async def plan_of(
        self,
        op: str,
        body: dict[str, Any],
        held: Refused,
        *,
        key: str,
        timeout: float | None = None,
    ) -> tuple[Refused, dict[str, Any]]:
        """The refusal that names the plan, and the parameters that belong to it."""
        if held.details.get("plan_ref"):
            return held, body
        planned = {**body, "require_plan": True}
        try:
            await self.send(op, planned, key=key, timeout=timeout)
        except Refused as second:
            if second.code == CONFIRMATION_REQUIRED and second.details.get("plan_ref"):
                return second, planned
            raise
        raise held

    async def send(
        self,
        op: str,
        params: Mapping[str, Any],
        *,
        key: str | None = None,
        plan_ref: str | None = None,
        timeout: float | None = None,
    ) -> Any:
        """One request, with no confirmation step."""
        if not _OP_ID.fullmatch(op):
            raise Refused("INVALID_ARGUMENT", f"{op!r} is not an operation id")
        headers = {"Accept": "application/json"}
        if key:
            headers["Idempotency-Key"] = key
        if plan_ref:
            headers["Arbora-Plan-Ref"] = plan_ref
        token = await self._credential()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        verify: ssl.SSLContext | bool = (
            ssl.create_default_context()
            if self.base_url.startswith("https://")
            else True
        )
        try:
            async with (
                httpx.AsyncClient(
                    base_url=self.base_url,
                    timeout=httpx.Timeout(timeout or self._timeout, connect=10.0),
                    verify=verify,
                    transport=self.transport,
                    follow_redirects=False,
                ) as client,
                client.stream(
                    "POST", f"/api/v1/ops/{op}", json=dict(params), headers=headers
                ) as response,
            ):
                body = await _bounded_body(response)
                status = response.status_code
        except ArboraError:
            raise
        except Exception as error:  # a transport fault never reaches the Qt loop
            logger.warning(
                "Arbora call failed: operation=%s error_type=%s",
                op,
                type(error).__name__,
            )
            raise Unreachable(
                f"arbora is not reachable at {self.base_url} ({type(error).__name__})"
            ) from error
        return _result(status, body)
