# -*- coding: utf-8 -*-
"""URSL plan transport (V-URSL-3 hybrid: in-process facade + IPC/HTTP).

Boundary (UM-3 / UM-4)
    - This module **only moves** a compiled ``ExecutionRequest`` to an executor
      and returns its ``ExecutionResult``; it never compiles intents, never
      computes verdicts and never writes receipts.
    - It does **not** import ``cui.*``.  The executor is always injected, so F38
      never imports module3 and module3 never imports F38.
    - The wire contract is the unified envelope produced by
      ``UndoPlan/RecoveryPlan.to_execution_request`` and validated against
      ``public/schema/undo/**`` by the tests (read-only there).

Transports
    - ``InProcessTransport``  - same-process facade (existing P2a path)
    - ``HttpPlanTransport`` / ``HttpTransportServer`` - minimal HTTP endpoint
    - ``IpcPlanTransport`` / ``IpcTransportServer``   - minimal length-prefixed
      JSON IPC endpoint (TCP loopback; no OS-specific socket assumptions)
"""

from __future__ import annotations

import json
import socket
import struct
import threading
from collections.abc import Mapping as MappingABC
from contextlib import contextmanager
from dataclasses import asdict, dataclass, is_dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Iterator, Mapping, Protocol, runtime_checkable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .dto import (
    BLOCKED_VERSION,
    EXECUTION_REQUEST_VERSION,
    PLAN_VERSION,
    RECOVERY_PLAN_VERSION,
)

EXECUTION_RESULT_VERSION = "cui.undo.execution/1"
TRANSPORT_VERSION = "eureka.undo.transport/1"
DEFAULT_HTTP_PATH = "/undo/execute"
_IPC_MAX_FRAME = 32 * 1024 * 1024

#: Structural contract of a compiled plan (mirrors ``public/schema/undo``).
_PLAN_REQUIRED = frozenset(
    {
        "v",
        "request_id",
        "session_id",
        "legs",
        "target",
        "reversible",
        "dependencies",
        "out_of_scope",
        "expected_post_image",
        "capability_id",
        "mode",
        "confirmation_required",
        "confirmation_scope",
    }
)
_PLAN_RECOVERY_EXTRA = frozenset({"recovery"})


class TransportError(ValueError):
    """Malformed envelope or transport-level failure."""


def _require_mapping(name: str, value: Any) -> Mapping[str, Any]:
    if not isinstance(value, MappingABC):
        raise TransportError(f"{name} 必须是对象，实际 {type(value).__name__}")
    return value


def _require_text(name: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TransportError(f"{name} 必须是非空字符串，实际 {value!r}")
    return value


def _json_default(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    if isinstance(value, (set, frozenset, tuple)):
        return list(value)
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return value.to_dict()
    raise TypeError(f"not JSON serializable: {type(value).__name__}")


def encode_envelope(envelope: Mapping[str, Any]) -> bytes:
    return json.dumps(
        dict(envelope), ensure_ascii=False, sort_keys=True, default=_json_default
    ).encode("utf-8")


def decode_envelope(payload: bytes) -> Mapping[str, Any]:
    try:
        value = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TransportError(f"invalid JSON envelope: {exc}") from exc
    return _require_mapping("envelope", value)


@dataclass(frozen=True)
class ExecutionRequest:
    """Unified request envelope (``cui.undo.request/1``).

    Required unified fields: ``plan`` / ``request_intent_key`` / ``undo_key`` /
    ``receipt_id``.  Optional envelope fields (``capability_key`` /
    ``cognitive`` / ``undecidable`` / ``session_ops`` / ``priority``) are carried
    verbatim without interpretation.
    """

    plan: Mapping[str, Any]
    request_intent_key: str
    undo_key: str
    receipt_id: str
    envelope: Mapping[str, Any]

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "ExecutionRequest":
        envelope = _require_mapping("ExecutionRequest", data)
        version = str(envelope.get("v") or "")
        if version != EXECUTION_REQUEST_VERSION:
            raise TransportError(
                f"ExecutionRequest.v 必须是 {EXECUTION_REQUEST_VERSION}，实际 {version!r}"
            )
        plan = _require_mapping("ExecutionRequest.plan", envelope.get("plan"))
        plan_version = str(plan.get("v") or "")
        if plan_version not in (PLAN_VERSION, RECOVERY_PLAN_VERSION):
            raise TransportError(f"非法 plan.v: {plan_version!r}")
        allowed_plan_keys = set(_PLAN_REQUIRED)
        if plan_version == RECOVERY_PLAN_VERSION:
            allowed_plan_keys |= set(_PLAN_RECOVERY_EXTRA)
        missing_plan = sorted(_PLAN_REQUIRED - set(plan))
        if missing_plan:
            raise TransportError(f"plan 缺字段: {missing_plan}")
        unknown_plan = sorted(set(plan) - allowed_plan_keys)
        if unknown_plan:
            raise TransportError(f"plan 含未知字段: {unknown_plan}")
        legs = _require_mapping("plan.legs", plan.get("legs"))
        if set(legs) != {"session", "artifact"}:
            raise TransportError("plan.legs 必须恰含 session/artifact")
        try:
            session_leg = {str(item) for item in (legs.get("session") or ())}
            artifact_leg = {str(item) for item in (legs.get("artifact") or ())}
        except TypeError as exc:
            raise TransportError("plan.legs.session/artifact 必须是字符串列表") from exc
        if session_leg & artifact_leg:
            raise TransportError("plan.legs.session 与 artifact 不得相交")
        required = {str(item) for item in (plan.get("reversible") or ())}
        required |= {str(item) for item in (plan.get("dependencies") or ())}
        covered = session_leg | artifact_leg
        if covered != required:
            raise TransportError(
                "plan.legs 必须覆盖 R ∪ D(R) 且不得多出："
                f"missing={sorted(required - covered)} extra={sorted(covered - required)}"
            )
        target = _require_mapping("plan.target", plan.get("target"))
        for key in ("seq", "root", "coverage"):
            if key not in target:
                raise TransportError(f"plan.target 缺字段 {key!r}")
        profile = str(envelope.get("profile") or "")
        if profile not in ("undo", "recovery"):
            raise TransportError(f"非法 profile: {profile!r}")
        return cls(
            plan=plan,
            request_intent_key=_require_text(
                "request_intent_key", envelope.get("request_intent_key")
            ),
            undo_key=_require_text("undo_key", envelope.get("undo_key")),
            receipt_id=_require_text("receipt_id", envelope.get("receipt_id")),
            envelope=envelope,
        )

    def to_mapping(self) -> dict[str, Any]:
        return dict(self.envelope)


@dataclass(frozen=True)
class ExecutionResult:
    """Unified result envelope (``cui.undo.execution/1`` or BlockedOutcome)."""

    status: str
    envelope: Mapping[str, Any]

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "ExecutionResult":
        envelope = _require_mapping("ExecutionResult", data)
        version = str(envelope.get("v") or "")
        if version not in (EXECUTION_RESULT_VERSION, BLOCKED_VERSION):
            raise TransportError(
                f"ExecutionResult.v 必须是 {EXECUTION_RESULT_VERSION} 或 {BLOCKED_VERSION}，"
                f"实际 {version!r}"
            )
        status = str(envelope.get("status") or "")
        allowed = (
            {"blocked"}
            if version == BLOCKED_VERSION
            else {"applied", "noop", "partial", "confirmed", "failed", "cancelled"}
        )
        if status not in allowed:
            raise TransportError(f"非法 ExecutionResult.status: {status!r}")
        legs = envelope.get("legs")
        if legs is not None:
            legs = _require_mapping("ExecutionResult.legs", legs)
            for name in ("session", "artifact"):
                if name in legs:
                    _require_mapping(f"ExecutionResult.legs.{name}", legs[name])
        return cls(status=status, envelope=envelope)

    def to_mapping(self) -> dict[str, Any]:
        return dict(self.envelope)


@runtime_checkable
class PlanTransport(Protocol):
    """Move one compiled execution request to an executor."""

    def execute(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        ...


Executor = Callable[[Mapping[str, Any]], Mapping[str, Any]]


def _execute_validated(executor: Executor, request: Mapping[str, Any]) -> dict[str, Any]:
    parsed = ExecutionRequest.from_mapping(request)
    # A fresh dict keeps the wire envelope immutable for the caller.
    raw = json.loads(encode_envelope(parsed.to_mapping()))
    result = executor(raw)
    result = _require_mapping("execution result", result)
    ExecutionResult.from_mapping(result)
    return json.loads(encode_envelope(result))


class InProcessTransport:
    """Same-process facade: the existing P2a → F38 in-process path."""

    def __init__(self, executor: Executor) -> None:
        if not callable(executor):
            raise TransportError("executor 必须可调用")
        self._executor = executor

    def execute(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        return _execute_validated(self._executor, request)


def _read_http_body(handler: BaseHTTPRequestHandler) -> bytes:
    length = handler.headers.get("Content-Length")
    if length is None:
        raise TransportError("missing Content-Length")
    try:
        size = int(length)
    except ValueError as exc:
        raise TransportError("invalid Content-Length") from exc
    if size < 0 or size > _IPC_MAX_FRAME:
        raise TransportError("request body too large")
    return handler.rfile.read(size)


def _make_http_handler(executor: Executor, path: str) -> type[BaseHTTPRequestHandler]:
    class _Handler(BaseHTTPRequestHandler):
        server_version = "URSLTransport/1"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _write_json(self, status: int, payload: Mapping[str, Any]) -> None:
            body = encode_envelope(payload)
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            if self.path.rstrip("/") == "/healthz":
                self._write_json(200, {"status": "ok", "transport": "http"})
                return
            self._write_json(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            if self.path.rstrip("/") != path.rstrip("/"):
                self._write_json(404, {"error": "not found"})
                return
            try:
                payload = decode_envelope(_read_http_body(self))
                result = _execute_validated(executor, payload)
            except TransportError as exc:
                self._write_json(400, {"error": str(exc)})
                return
            except Exception as exc:  # noqa: BLE001 - transport reports, not judges
                self._write_json(500, {"error": f"{type(exc).__name__}: {exc}"})
                return
            self._write_json(200, result)

    return _Handler


class HttpTransportServer:
    """Minimal HTTP endpoint that only forwards envelopes to the executor."""

    def __init__(
        self,
        executor: Executor,
        *,
        host: str = "127.0.0.1",
        port: int = 0,
        path: str = DEFAULT_HTTP_PATH,
    ) -> None:
        self._executor = executor
        self._host = host
        self._port = port
        self._path = path if path.startswith("/") else "/" + path
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> "HttpTransportServer":
        handler = _make_http_handler(self._executor, self._path)
        self._server = ThreadingHTTPServer((self._host, self._port), handler)
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="ursl-http-transport",
            daemon=True,
        )
        self._thread.start()
        return self

    @property
    def address(self) -> tuple[str, int]:
        if self._server is None:
            raise TransportError("HttpTransportServer not started")
        host, port = self._server.server_address[:2]
        return str(host), int(port)

    @property
    def endpoint(self) -> str:
        host, port = self.address
        return f"http://{host}:{port}{self._path}"

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread is not None:
            self._thread.join(timeout=5.0)
            self._thread = None

    def __enter__(self) -> "HttpTransportServer":
        return self.start()

    def __exit__(self, *exc_info: Any) -> None:
        self.stop()


class HttpPlanTransport:
    """HTTP client for the minimal transport endpoint."""

    def __init__(self, endpoint: str, *, timeout: float = 5.0) -> None:
        if not isinstance(endpoint, str) or not endpoint.startswith(("http://", "https://")):
            raise TransportError(f"非法 HTTP endpoint: {endpoint!r}")
        self._endpoint = endpoint
        self._timeout = float(timeout)

    def execute(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        parsed = ExecutionRequest.from_mapping(request)
        body = encode_envelope(parsed.to_mapping())
        http_request = Request(
            self._endpoint,
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        try:
            with urlopen(http_request, timeout=self._timeout) as response:
                payload = response.read()
        except HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8")
            except Exception:  # noqa: BLE001
                detail = ""
            raise TransportError(f"HTTP {exc.code}: {detail}") from exc
        except URLError as exc:
            raise TransportError(f"HTTP transport error: {exc.reason}") from exc
        result = decode_envelope(payload)
        ExecutionResult.from_mapping(result)
        return dict(result)


def _recv_exact(sock: socket.socket, size: int) -> bytes:
    chunks: list[bytes] = []
    remaining = size
    while remaining > 0:
        chunk = sock.recv(remaining)
        if not chunk:
            raise TransportError("IPC connection closed mid-frame")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _send_frame(sock: socket.socket, payload: bytes) -> None:
    if len(payload) > _IPC_MAX_FRAME:
        raise TransportError("IPC frame too large")
    sock.sendall(struct.pack("!I", len(payload)) + payload)


def _recv_frame(sock: socket.socket) -> bytes:
    header = _recv_exact(sock, 4)
    (size,) = struct.unpack("!I", header)
    if size > _IPC_MAX_FRAME:
        raise TransportError("IPC frame too large")
    return _recv_exact(sock, size)


class IpcTransportServer:
    """Minimal length-prefixed JSON IPC endpoint (TCP loopback)."""

    def __init__(
        self,
        executor: Executor,
        *,
        host: str = "127.0.0.1",
        port: int = 0,
    ) -> None:
        self._executor = executor
        self._host = host
        self._port = port
        self._socket: socket.socket | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def start(self) -> "IpcTransportServer":
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self._host, self._port))
        server.listen(8)
        server.settimeout(0.2)
        self._socket = server
        self._thread = threading.Thread(
            target=self._serve,
            name="ursl-ipc-transport",
            daemon=True,
        )
        self._thread.start()
        return self

    @property
    def address(self) -> tuple[str, int]:
        if self._socket is None:
            raise TransportError("IpcTransportServer not started")
        host, port = self._socket.getsockname()[:2]
        return str(host), int(port)

    def _serve(self) -> None:
        assert self._socket is not None
        while not self._stop.is_set():
            try:
                conn, _ = self._socket.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(
                target=self._handle_connection,
                args=(conn,),
                name="ursl-ipc-conn",
                daemon=True,
            ).start()

    def _handle_connection(self, conn: socket.socket) -> None:
        try:
            conn.settimeout(5.0)
            try:
                payload = _recv_frame(conn)
                request = decode_envelope(payload)
                result = _execute_validated(self._executor, request)
                response = encode_envelope(result)
            except TransportError as exc:
                response = encode_envelope(
                    {"v": "eureka.undo.transport/1", "status": "error", "error": str(exc)}
                )
            except Exception as exc:  # noqa: BLE001
                response = encode_envelope(
                    {
                        "v": "eureka.undo.transport/1",
                        "status": "error",
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )
            try:
                _send_frame(conn, response)
            except OSError:
                pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def stop(self) -> None:
        self._stop.set()
        if self._socket is not None:
            try:
                self._socket.close()
            except OSError:
                pass
            self._socket = None
        if self._thread is not None:
            self._thread.join(timeout=5.0)
            self._thread = None

    def __enter__(self) -> "IpcTransportServer":
        return self.start()

    def __exit__(self, *exc_info: Any) -> None:
        self.stop()


class IpcPlanTransport:
    """IPC client: one connection + one length-prefixed JSON frame per call."""

    def __init__(self, host: str = "127.0.0.1", port: int = 0, *, timeout: float = 5.0) -> None:
        self._host = host
        self._port = int(port)
        self._timeout = float(timeout)

    def execute(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        parsed = ExecutionRequest.from_mapping(request)
        payload = encode_envelope(parsed.to_mapping())
        try:
            with socket.create_connection(
                (self._host, self._port), timeout=self._timeout
            ) as sock:
                sock.settimeout(self._timeout)
                _send_frame(sock, payload)
                response = _recv_frame(sock)
        except (OSError, TimeoutError) as exc:
            raise TransportError(f"IPC transport error: {exc}") from exc
        result = decode_envelope(response)
        ExecutionResult.from_mapping(result)
        return dict(result)


@contextmanager
def serve_http(executor: Executor, *, host: str = "127.0.0.1", port: int = 0) -> Iterator[HttpTransportServer]:
    server = HttpTransportServer(executor, host=host, port=port).start()
    try:
        yield server
    finally:
        server.stop()


@contextmanager
def serve_ipc(executor: Executor, *, host: str = "127.0.0.1", port: int = 0) -> Iterator[IpcTransportServer]:
    server = IpcTransportServer(executor, host=host, port=port).start()
    try:
        yield server
    finally:
        server.stop()


__all__ = [
    "DEFAULT_HTTP_PATH",
    "EXECUTION_RESULT_VERSION",
    "TRANSPORT_VERSION",
    "ExecutionRequest",
    "ExecutionResult",
    "HttpPlanTransport",
    "HttpTransportServer",
    "InProcessTransport",
    "IpcPlanTransport",
    "IpcTransportServer",
    "PlanTransport",
    "TransportError",
    "decode_envelope",
    "encode_envelope",
    "serve_http",
    "serve_ipc",
]
