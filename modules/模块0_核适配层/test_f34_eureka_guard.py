# -*- coding: utf-8 -*-
"""F34-E 集成测试（通道 A）：fake 核 HTTP/SSE + fake U0 桥，不触真实核/dev/桥。

覆盖（C-5 统一模型）：
a) eureka 根 + 子静默 → 子终止 + 父 task part 收到 cancelReason；
b) 父收到信号后仍静默 → 下一窗口父终止、祖父收到信号（逐层上判）；
c) 一子静默 + 一子正常完成 → 两者结果都在父侧可见，不重复终止；
d) 根严格 3 窗 → 根终止 + 续跑 prompt 实际投递（fake 桥记录 payload）；
e) 非 eureka 会话 / 非本目录 → 不纳入；
f) awaiting_human / 活跃长任务 → 不终止；
g) 父通知失败 → 桥 fallback 投递并留痕；投递失败不伪造；
h) 根起搏失败 → 有界重试后耗尽事件（不伪造成功）。

红先证（两跑制）与器械自检证据 → `test_reports/f34/f34e/`。
"""

from __future__ import annotations

import json
import os
import queue
import re
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import urlparse

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_hang_guard as guard_mod  # noqa: E402
import f34_eureka_guard as e_guard  # noqa: E402
import f34_t3_criteria as t3_criteria  # noqa: E402

EVIDENCE_DIR = Path(
    os.environ.get("F34E_EVIDENCE_DIR", e_guard.DEFAULT_EVIDENCE_DIR)
)
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
RUNS_DIR = EVIDENCE_DIR / "runs"
MAIN_ACTION_EVIDENCE_DIR = EVIDENCE_DIR / "main_action"
MAIN_ACTION_EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
MAIN_ACTION_RUNS_DIR = MAIN_ACTION_EVIDENCE_DIR / "runs"
MAIN_ACTION_RUNS_DIR.mkdir(parents=True, exist_ok=True)


def _append(name: str, payload: dict, evidence_dir: Path | None = None) -> None:
    directory = Path(evidence_dir) if evidence_dir else EVIDENCE_DIR
    directory.mkdir(parents=True, exist_ok=True)
    with open(directory / name, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def _jsonable(value):
    if isinstance(value, (str, int, float, bool, type(None))):
        return value
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return repr(value)


def red_green(case: str, observed, expected, wrong, evidence_dir: Path | None = None) -> None:
    """两跑制：反事实断言必须 AssertionError，正向断言必须通过。"""
    assert wrong != expected, "test bug: counterfactual must differ from expectation"
    try:
        assert observed == wrong
    except AssertionError:
        _append(
            "red_green.jsonl",
            {
                "case": case,
                "mode": "RED",
                "observed": _jsonable(observed),
                "counterfactual": _jsonable(wrong),
                "assertion": "observed == counterfactual",
                "result": "AssertionError (expected)",
                "at": time.time(),
            },
            evidence_dir=evidence_dir,
        )
    else:
        raise AssertionError(
            "red-first proof failed: counterfactual assertion did not fail for %s" % case
        )
    assert observed == expected, "%s: observed=%r expected=%r" % (
        case,
        observed,
        expected,
    )
    _append(
        "red_green.jsonl",
        {
            "case": case,
            "mode": "GREEN",
            "observed": _jsonable(observed),
            "expected": _jsonable(expected),
            "result": "passed",
            "at": time.time(),
        },
        evidence_dir=evidence_dir,
    )


def selfcheck(case: str, evidence_dir: Path | None = None, **checks) -> None:
    failed = {k: v for k, v in checks.items() if not v}
    assert not failed, "instrument self-check failed for %s: %s" % (case, failed)
    _append(
        "selfcheck.jsonl",
        {"case": case, "checks": checks, "result": "passed", "at": time.time()},
        evidence_dir=evidence_dir,
    )


# ---------------------------------------------------------------------------
# Fake kernel（HTTP + SSE）
# ---------------------------------------------------------------------------


class FakeKernelState:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.sessions = {}
        self.status = {}
        self.messages = {}
        self.permissions = []
        self.questions = []
        self.terminate_calls = []
        self.terminate_effect = "idle"  # idle | no_notify | stay_busy | error
        self.fail_paths = set()
        self.sse_queue: "queue.Queue[dict]" = queue.Queue()
        self.sse_connections = 0
        self.request_paths = []
        self.stopping = False
        self.base_url = ""

    def add_session(
        self,
        session_id: str,
        parent: str | None = None,
        status: str = "busy",
        *,
        agent: str = "eureka",
        directory: str | None = None,
    ) -> None:
        with self.lock:
            self.sessions[session_id] = {
                "id": session_id,
                "parentID": parent,
                "projectID": "proj",
                "agent": agent,
                "location": {"directory": directory or guard_mod.WORKSPACE_ROOT},
                "time": {"created": 0, "updated": 0},
                "title": session_id,
            }
            if status == "idle":
                self.status.pop(session_id, None)
            else:
                self.status[session_id] = {"type": status}

    def set_status(self, session_id: str, status: str) -> None:
        with self.lock:
            if status == "idle":
                self.status.pop(session_id, None)
            else:
                self.status[session_id] = {"type": status}

    def emit(self, event: dict) -> None:
        self.sse_queue.put(event)

    def snapshot_status(self) -> dict:
        with self.lock:
            return json.loads(json.dumps(self.status))

    def snapshot_sessions(self) -> list:
        with self.lock:
            return json.loads(json.dumps(list(self.sessions.values())))

    def add_task_part(
        self,
        parent_id: str,
        child_id: str,
        *,
        status: str = "running",
        hang_window: int | None = None,
    ) -> None:
        with self.lock:
            part = {
                "type": "tool",
                "tool": "task",
                "state": {
                    "status": status,
                    "metadata": {"sessionId": child_id, "parentSessionId": parent_id},
                    "input": (
                        {"hangWindow": hang_window} if hang_window is not None else {}
                    ),
                },
            }
            self.messages.setdefault(parent_id, []).append(
                {"info": {"id": "msg_task"}, "parts": [part]}
            )

    def complete_task_part(self, parent_id: str, child_id: str) -> None:
        with self.lock:
            for message in self.messages.get(parent_id, []):
                for part in message.get("parts", []):
                    if not isinstance(part, dict) or part.get("type") != "tool":
                        continue
                    state = part.get("state") if isinstance(part.get("state"), dict) else {}
                    metadata = (
                        state.get("metadata") if isinstance(state.get("metadata"), dict) else {}
                    )
                    if metadata.get("sessionId") == child_id:
                        state["status"] = "completed"
                        state["output"] = "done"

    def _attach_cancel_reason(self, session_id: str, reason: dict) -> None:
        with self.lock:
            for messages in self.messages.values():
                for message in messages:
                    for part in message.get("parts", []):
                        if not isinstance(part, dict) or part.get("type") != "tool":
                            continue
                        state = part.get("state") if isinstance(part.get("state"), dict) else {}
                        metadata = (
                            state.get("metadata")
                            if isinstance(state.get("metadata"), dict)
                            else {}
                        )
                        if metadata.get("sessionId") == session_id:
                            metadata["cancelReason"] = dict(reason)


class FakeKernelHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    state: FakeKernelState

    def log_message(self, fmt, *args):  # noqa: A003 - silence test server
        return

    def _json(self, status: int, payload) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def _sse(self) -> None:
        state = self.state
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.flush()
        with state.lock:
            state.sse_connections += 1
        next_heartbeat = time.monotonic() + 0.1
        try:
            while not state.stopping:
                try:
                    event = state.sse_queue.get(timeout=0.05)
                    payload = json.dumps(event, ensure_ascii=False)
                    self.wfile.write(("data: %s\n\n" % payload).encode("utf-8"))
                    self.wfile.flush()
                except queue.Empty:
                    pass
                if time.monotonic() >= next_heartbeat:
                    self.wfile.write(
                        b'data: {"type":"server.heartbeat","properties":{}}\n\n'
                    )
                    self.wfile.flush()
                    next_heartbeat = time.monotonic() + 0.1
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            self.close_connection = True

    def do_GET(self):  # noqa: N802
        state = self.state
        parsed = urlparse(self.path)
        path = parsed.path
        with state.lock:
            state.request_paths.append(("GET", path))
            if path in state.fail_paths:
                return self._json(503, {"error": "injected"})
        if path == "/api/event":
            return self._sse()
        if path == "/session/status":
            return self._json(200, state.snapshot_status())
        if path == "/session":
            return self._json(200, state.snapshot_sessions())
        if path == "/permission":
            with state.lock:
                return self._json(200, list(state.permissions))
        if path == "/question":
            with state.lock:
                return self._json(200, list(state.questions))
        match = re.match(r"^/session/([^/]+)/children$", path)
        if match:
            sid = match.group(1)
            with state.lock:
                children = [s for s in state.sessions.values() if s.get("parentID") == sid]
            return self._json(200, children)
        match = re.match(r"^/session/([^/]+)/message$", path)
        if match:
            sid = match.group(1)
            with state.lock:
                return self._json(200, list(state.messages.get(sid, [])))
        match = re.match(r"^/session/([^/]+)$", path)
        if match:
            sid = match.group(1)
            with state.lock:
                info = state.sessions.get(sid)
            if info is None:
                return self._json(404, {"error": "not found"})
            return self._json(200, info)
        return self._json(404, {"error": "unknown path"})

    def do_POST(self):  # noqa: N802
        state = self.state
        parsed = urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except ValueError:
            payload = {}
        with state.lock:
            state.request_paths.append(("POST", path))
            if path in state.fail_paths:
                return self._json(503, {"error": "injected"})
        match = re.match(r"^/session/([^/]+)/terminate$", path)
        if not match:
            return self._json(404, {"error": "unknown path"})
        sid = match.group(1)
        with state.lock:
            state.terminate_calls.append({"sessionId": sid, "payload": payload})
            effect = state.terminate_effect
            info = state.sessions.get(sid)
        if effect == "error":
            return self._json(500, {"error": "terminate boom"})
        reason = {
            "reason": "hung",
            "sessionId": sid,
            "silenceMs": int(payload.get("silenceMs") or 0),
            "owner": {
                "projectId": (info or {}).get("projectID", "proj"),
                "agent": (info or {}).get("agent"),
                "treeRootId": (info or {}).get("parentID") or sid,
            },
            "source": "arbiter",
        }
        if effect in {"idle", "no_notify"}:
            with state.lock:
                state.status.pop(sid, None)
                for child in state.sessions.values():
                    if child.get("parentID") == sid:
                        state.status.pop(child["id"], None)
            if effect == "idle":
                state._attach_cancel_reason(sid, reason)
        return self._json(
            200,
            {
                "sessionId": sid,
                "mode": "subtree",
                "accepted": True,
                "requestedAt": guard_mod.now_ms(),
                "cancelReason": reason,
            },
        )


# ---------------------------------------------------------------------------
# Fake U0 bridge（记录 prompt payload）
# ---------------------------------------------------------------------------


class FakeBridgeState:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.prompts = []
        self.fail = False
        self.fail_status = 500
        self.base_url = ""
        # f35（2026-11-09）：POST /api/u6/signal 观测面（root_pacing 白名单）
        self.signals = []
        self.signal_tokens = []
        self.mode_token = None
        self.signal_status = 200


class FakeBridgeHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    state: FakeBridgeState

    def log_message(self, fmt, *args):  # noqa: A003 - silence test server
        return

    def _json(self, status: int, payload) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def do_GET(self):  # noqa: N802
        if urlparse(self.path).path == "/healthz":
            return self._json(200, {"data": {"ready": True}})
        return self._json(404, {"error": "unknown path"})

    def do_POST(self):  # noqa: N802
        state = self.state
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except ValueError:
            payload = {}
        if path == "/api/u6/signal":
            token = self.headers.get("X-Eureka-Mode-Token")
            with state.lock:
                state.signal_tokens.append(token)
                token_ok = state.mode_token is None or token == state.mode_token
                signal_status = state.signal_status
                if token_ok and 200 <= signal_status < 300:
                    state.signals.append(dict(payload))
            if not token_ok:
                return self._json(403, {"error": {"name": "ModeControlForbidden"}})
            if not (200 <= signal_status < 300):
                return self._json(signal_status, {"error": "bridge injected failure"})
            return self._json(200, {"data": {"delivered": True, "signal_id": payload.get("signal_id")}})
        match = re.match(r"^/api/session/([^/]+)/prompt$", path)
        if not match:
            return self._json(404, {"error": "unknown path"})
        sid = match.group(1)
        with state.lock:
            state.prompts.append({"sessionId": sid, "payload": payload})
            fail = state.fail
            status = state.fail_status
        if fail:
            return self._json(status, {"error": "bridge injected failure"})
        return self._json(200, {"data": {"accepted": True, "sessionID": sid}})


# ---------------------------------------------------------------------------
# Fake Cherry main action server（C-2-B：主进程优先动作）
# ---------------------------------------------------------------------------


class FakeMainActionState:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.token = "f34e-main-action-token"
        self.terminate_calls = []
        self.parent_message_calls = []
        self.arbitration_calls = []
        self.arbitration_status = 200
        self.terminate_status = 200
        self.parent_message_status = 200
        self.parent_message_delivered = True
        self.parent_message_reason = None
        self.terminate_delay_s = 0.0
        self.terminate_response = None
        # 2026-11-03 ③：同一 idempotencyKey 的重取立即返回主进程幂等缓存。
        self.terminate_keys = set()
        self.terminate_cached_response = None
        self.on_terminate = None
        self.base_url = ""


class FakeMainActionHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    state: FakeMainActionState

    def log_message(self, fmt, *args):  # noqa: A003 - silence test server
        return

    def _json(self, status: int, payload) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def do_POST(self):  # noqa: N802
        state = self.state
        if self.headers.get("Authorization") != "Bearer " + state.token:
            return self._json(401, {"ok": False, "error": {"code": "unauthorized"}})
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except ValueError:
            return self._json(400, {"ok": False, "error": {"code": "invalid_json"}})
        if path == "/terminate":
            with state.lock:
                state.terminate_calls.append(dict(payload))
                delay = state.terminate_delay_s
                key = payload.get("idempotencyKey")
                cached = None
                if isinstance(key, str) and key:
                    if key in state.terminate_keys:
                        cached = state.terminate_cached_response
                    state.terminate_keys.add(key)
            # 同 key 重取：主进程幂等缓存立即返回（不重复跑停止链）。
            if cached is not None:
                return self._json(200, cached)
            with state.lock:
                status = state.terminate_status
                response = state.terminate_response
                callback = state.on_terminate
            if status != 200:
                return self._json(
                    status,
                    {
                        "ok": False,
                        "error": {
                            "code": (
                                "forbidden" if status == 403 else "injected_error"
                            ),
                            "message": "terminate injected status %d" % status,
                        },
                    },
                )
            # 主进程先执行停止链，再回响应（timeout 只丢响应，不丢副作用）。
            if callback is not None:
                callback(dict(payload))
            if delay:
                time.sleep(delay)
            if response is not None:
                return self._json(200, response)
            return self._json(
                200,
                {
                    "ok": True,
                    "result": {
                        "ok": True,
                        "state": "idle",
                        "scope": payload.get("scope"),
                    },
                },
            )
        if path == "/arbitration":
            with state.lock:
                state.arbitration_calls.append(dict(payload))
                status = state.arbitration_status
            if status != 200:
                return self._json(
                    status,
                    {
                        "ok": False,
                        "error": {
                            "code": "injected_error",
                            "message": "arbitration injected status %d" % status,
                        },
                    },
                )
            return self._json(200, {"ok": True})
        if path == "/parent-message":
            with state.lock:
                state.parent_message_calls.append(dict(payload))
                status = state.parent_message_status
                delivered = state.parent_message_delivered
                reason = state.parent_message_reason
            if status != 200:
                return self._json(
                    status,
                    {
                        "ok": False,
                        "error": {
                            "code": "injected_error",
                            "message": "parent-message injected status %d" % status,
                        },
                    },
                )
            return self._json(
                200,
                {
                    "ok": True,
                    "result": {
                        "delivered": delivered,
                        **({"reason": reason} if reason else {}),
                    },
                },
            )
        return self._json(404, {"ok": False, "error": {"code": "not_found"}})


# ---------------------------------------------------------------------------
# fixtures / helpers
# ---------------------------------------------------------------------------


def _serve(handler_cls, state):
    handler = type("HandlerInstance", (handler_cls,), {"state": state})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, "http://127.0.0.1:%d" % server.server_address[1]


@pytest.fixture
def fake_kernel():
    state = FakeKernelState()
    server, _, base_url = _serve(FakeKernelHandler, state)
    state.base_url = base_url
    try:
        yield state
    finally:
        state.stopping = True
        server.shutdown()
        server.server_close()


@pytest.fixture
def fake_bridge():
    state = FakeBridgeState()
    server, _, base_url = _serve(FakeBridgeHandler, state)
    state.base_url = base_url
    try:
        yield state
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def fake_main_action():
    state = FakeMainActionState()
    server, _, base_url = _serve(FakeMainActionHandler, state)
    state.base_url = base_url
    try:
        yield state
    finally:
        server.shutdown()
        server.server_close()


def _run_dir(case: str) -> Path:
    path = RUNS_DIR / ("%s_%d" % (case, int(time.time() * 1000)))
    path.mkdir(parents=True, exist_ok=True)
    return path


def _main_action_run_dir(case: str) -> Path:
    path = MAIN_ACTION_RUNS_DIR / ("%s_%d" % (case, int(time.time() * 1000)))
    path.mkdir(parents=True, exist_ok=True)
    return path


def _write_sidecar(
    run_dir: Path,
    fake_bridge: FakeBridgeState,
    mode_token_path: str | None = None,
) -> Path:
    path = run_dir / "bridge_instance.json"
    record = {
        "schemaVersion": "1.0.0",
        "ready": True,
        "pid": 4242,
        "bridgeHost": "127.0.0.1",
        "bridgePort": int(urlparse(fake_bridge.base_url).port),
        "kernelBaseUrl": "",
    }
    if mode_token_path:
        record["modeControlTokenPath"] = mode_token_path
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


def _write_main_action_sidecar(
    run_dir: Path, fake_main_action: FakeMainActionState
) -> Path:
    path = run_dir / "f34e_main_action.json"
    path.write_text(
        json.dumps(
            {
                "schemaVersion": "1.0.0",
                "kind": "f34e_main_action",
                "baseUrl": fake_main_action.base_url,
                "token": fake_main_action.token,
                "pid": 4343,
                "startedAt": "2026-10-21T18:00:00.000Z",
                "startedAtMs": 1792580000000,
            }
        ),
        encoding="utf-8",
    )
    return path


_DEFAULT_TEST_DEATH = object()


def make_guard(
    fake_kernel: FakeKernelState,
    fake_bridge: FakeBridgeState,
    run_dir: Path,
    *,
    bridge_mode_token_path: str | None = None,
    death_evidence_provider=_DEFAULT_TEST_DEATH,
    **overrides,
):
    if death_evidence_provider is _DEFAULT_TEST_DEATH:
        death_evidence_provider = lambda: "test_independent_death_evidence"
    lease_path = run_dir / "kernel_instance.json"
    lease_path.write_text(
        json.dumps(
            {
                "state": "ready",
                "actualPort": int(urlparse(fake_kernel.base_url).port),
                "kernelHost": "127.0.0.1",
                "kernelBaseUrl": fake_kernel.base_url,
                "leaseId": "lease-f34e-test",
            }
        ),
        encoding="utf-8",
    )
    sidecar = _write_sidecar(run_dir, fake_bridge, mode_token_path=bridge_mode_token_path)
    values = dict(
        lease_path=str(lease_path),
        events_path=str(run_dir / "events.jsonl"),
        heartbeat_path=str(run_dir / "heartbeat.json"),
        pidfile_path=str(run_dir / "eureka_guard.pid"),
        log_path=str(run_dir / "eureka_guard.log"),
        window_ms=400,
        tick_ms=100,
        grace_ms=100,
        confirm_ms=500,
        stale_factor=10,
        stream_mode=True,
        require_stream=True,
        scope_directory=None,
        long_active_alert_ms=10_000_000,
        long_active_alert_repeat_ms=10_000_000,
        verify_parent_notification=True,
        bridge_sidecar_path=str(sidecar),
        bridge_prompt_timeout_s=1.0,
        main_action_enabled=False,
        main_action_sidecar_path=str(run_dir / "f34e_main_action.json"),
        main_action_timeout_s=1.0,
        repacing_retry_ms=150,
        # G2 统一退役后旧 terminate 开关不再启用终止；既有「终止机制」单测经
        # 默认注入的独立死亡证据 provider 抵达同一清理链路。
        transport_terminate_retired=True,
    )
    values.update(overrides)
    config = e_guard.EurekaConfig(**values)
    return e_guard.EurekaHangGuard(
        config,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
        death_evidence_provider=death_evidence_provider,
    )


def run_until(guard, predicate, timeout_s=6.0):
    start = time.monotonic()
    while time.monotonic() - start < timeout_s:
        guard.tick()
        if predicate():
            return True
        time.sleep(guard.config.tick_ms / 1000.0)
    return False


def read_events(path: Path) -> list:
    if not path.exists():
        return []
    out = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def task_parts(state: FakeKernelState, parent_id: str) -> list:
    with state.lock:
        parts = []
        for message in state.messages.get(parent_id, []):
            for part in message.get("parts", []):
                if isinstance(part, dict) and part.get("type") == "tool":
                    parts.append(part)
        return parts


def part_cancel_reason(part: dict) -> dict:
    state = part.get("state") if isinstance(part.get("state"), dict) else {}
    metadata = state.get("metadata") if isinstance(state.get("metadata"), dict) else {}
    return metadata.get("cancelReason") or {}


def terminate_ids(state: FakeKernelState) -> list:
    with state.lock:
        return [call["sessionId"] for call in state.terminate_calls]


def bridge_prompts(state: FakeBridgeState) -> list:
    with state.lock:
        return list(state.prompts)


def main_action_terminate_calls(state: FakeMainActionState) -> list:
    with state.lock:
        return list(state.terminate_calls)


def main_action_parent_calls(state: FakeMainActionState) -> list:
    with state.lock:
        return list(state.parent_message_calls)


def main_action_arbitration_calls(state: FakeMainActionState) -> list:
    with state.lock:
        return list(state.arbitration_calls)


def events_of(events: list, kind: str) -> list:
    return [event for event in events if event.get("kind") == kind]


# ---------------------------------------------------------------------------
# a) 子静默 -> 终止 + 父 task part 收到 cancelReason
# ---------------------------------------------------------------------------


def test_child_silent_terminates_and_parent_receives_signal(fake_kernel, fake_bridge):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    run_dir = _run_dir("E-a-child")
    guard = make_guard(fake_kernel, fake_bridge, run_dir)
    try:
        hit = run_until(guard, lambda: len(fake_kernel.terminate_calls) > 0)
        red_green("E-a termination happened", hit, True, False)
        red_green(
            "E-a deepest child targeted",
            terminate_ids(fake_kernel),
            ["ses_child"],
            ["ses_root"],
        )
        events = read_events(Path(guard.config.events_path))
        final = [
            e
            for e in events
            if e.get("kind") == "arbitration" and e.get("status") == "terminated"
        ]
        notifications = [e for e in events if e.get("kind") == "parent_notification"]
        fallbacks = [
            e for e in events if e.get("kind") == "parent_notification_fallback"
        ]
        red_green(
            "E-a confirmed idle",
            final[-1]["result"]["confirmed"] if final else None,
            True,
            False,
        )
        delivered = notifications[-1]["delivered"] if notifications else None
        red_green(
            "E-a parent task part carries cancelReason (not missing)",
            delivered,
            True,
            False,
        )
        red_green("E-a fallback not needed", len(fallbacks), 0, 1)
        parts = task_parts(fake_kernel, "ses_root")
        cancel = part_cancel_reason(parts[0]) if parts else {}
        red_green(
            "E-a cancelReason session binding",
            cancel.get("sessionId"),
            "ses_child",
            "ses_root",
        )
        selfcheck(
            "E-a",
            terminate_received=terminate_ids(fake_kernel),
            parent_task_part_present=bool(parts),
            parent_task_part_cancel_reason=cancel,
            bridge_prompt_count=len(bridge_prompts(fake_bridge)) == 0,
            parent_messages_fetched=any(
                p == ("GET", "/session/ses_root/message")
                for p in list(fake_kernel.request_paths)
            ),
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# b) 父仍静默 -> 下一窗口父终止，祖父收到信号（逐层上判）
# ---------------------------------------------------------------------------


def test_parent_still_silent_escalates_to_grandparent(fake_kernel, fake_bridge):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_mid", "ses_root")
    fake_kernel.add_session("ses_leaf", "ses_mid")
    fake_kernel.add_task_part("ses_root", "ses_mid")
    fake_kernel.add_task_part("ses_mid", "ses_leaf")
    run_dir = _run_dir("E-b-escalate")
    guard = make_guard(fake_kernel, fake_bridge, run_dir, window_ms=300, grace_ms=100)
    try:
        hit = run_until(
            guard,
            lambda: set(terminate_ids(fake_kernel)) >= {"ses_leaf", "ses_mid"},
            timeout_s=8.0,
        )
        red_green("E-b escalation happened", hit, True, False)
        red_green(
            "E-b leaf before parent (deepest eligible)",
            terminate_ids(fake_kernel),
            ["ses_leaf", "ses_mid"],
            ["ses_mid", "ses_leaf"],
        )
        root_parts = task_parts(fake_kernel, "ses_root")
        mid_cancel = part_cancel_reason(root_parts[0]) if root_parts else {}
        red_green(
            "E-b grandparent receives parent cancel signal",
            mid_cancel.get("sessionId"),
            "ses_mid",
            "ses_leaf",
        )
        selfcheck(
            "E-b",
            terminate_order=terminate_ids(fake_kernel),
            grandparent_task_part_cancel_reason=mid_cancel,
            child_task_part_cancel_reason=(
                part_cancel_reason(task_parts(fake_kernel, "ses_mid")[0])
                if task_parts(fake_kernel, "ses_mid")
                else {}
            ),
            bridge_prompt_count=len(bridge_prompts(fake_bridge)) == 0,
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# c) 一子静默 + 一子正常完成 -> 两结果都在父侧可见，不重复终止
# ---------------------------------------------------------------------------


def test_one_child_completed_is_visible_and_not_terminated_twice(fake_kernel, fake_bridge):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_silent", "ses_root")
    fake_kernel.add_session("ses_done", "ses_root", status="idle")
    fake_kernel.add_task_part("ses_root", "ses_silent")
    fake_kernel.add_task_part("ses_root", "ses_done", status="completed")
    run_dir = _run_dir("E-c-mixed")
    guard = make_guard(fake_kernel, fake_bridge, run_dir)
    try:
        hit = run_until(guard, lambda: "ses_silent" in terminate_ids(fake_kernel))
        red_green("E-c silent child terminated", hit, True, False)
        run_until(guard, lambda: False, timeout_s=0.3)
        ids = terminate_ids(fake_kernel)
        red_green("E-c completed child never terminated", ids.count("ses_done"), 0, 1)
        red_green("E-c silent child terminated exactly once", ids.count("ses_silent"), 1, 2)
        parts = task_parts(fake_kernel, "ses_root")
        by_child = {
            part_cancel_reason(part).get("sessionId") or
            (part.get("state", {}).get("metadata", {}) or {}).get("sessionId"): part
            for part in parts
        }
        done_part = by_child.get("ses_done") or {}
        done_state = done_part.get("state") if isinstance(done_part, dict) else {}
        silent_part = by_child.get("ses_silent") or {}
        red_green(
            "E-c completed child result visible at parent",
            (done_state or {}).get("status"),
            "completed",
            "running",
        )
        red_green(
            "E-c terminated child result visible at parent",
            part_cancel_reason(silent_part).get("sessionId"),
            "ses_silent",
            None,
        )
        selfcheck(
            "E-c",
            parent_task_part_count=len(parts),
            completed_part_status=(done_state or {}).get("status"),
            silent_part_cancel_reason=part_cancel_reason(silent_part),
            terminate_ids=ids,
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# d) 根严格 3 窗 -> 根终止 + 续跑 prompt 实际投递
# ---------------------------------------------------------------------------


def test_root_strict_terminates_and_repaces_via_bridge(fake_kernel, fake_bridge):
    fake_kernel.add_session("ses_root")
    run_dir = _run_dir("E-d-root-repace")
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        window_ms=250,
        root_strict_windows=3,
        max_root_attempts=42,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                e.get("kind") == "root_repacing_result" and e.get("delivered")
                for e in read_events(Path(guard.config.events_path))
            ),
            timeout_s=8.0,
        )
        red_green("E-d root repaced", hit, True, False)
        red_green("E-d root termination", terminate_ids(fake_kernel), ["ses_root"], [])
        prompts = bridge_prompts(fake_bridge)
        red_green("E-d bridge prompt count", len(prompts), 1, 0)
        payload = prompts[0]["payload"] if prompts else {}
        text = ((payload.get("prompt") or {}).get("text")) if payload else None
        red_green(
            "E-d continuation prompt text",
            text,
            e_guard.CONTINUATION_TEXT,
            "重启会话",
        )
        red_green(
            "E-d continuation agent",
            payload.get("agent"),
            "eureka",
            None,
        )
        events = read_events(Path(guard.config.events_path))
        root_arb = [e for e in events if e.get("kind") == "root_arbitration"]
        results = [e for e in events if e.get("kind") == "root_repacing_result"]
        red_green(
            "E-d no perfect-replay claim",
            results[-1].get("perfectReplay") if results else None,
            False,
            True,
        )
        selfcheck(
            "E-d",
            terminate_received=terminate_ids(fake_kernel),
            bridge_prompt_session=prompts[0]["sessionId"] if prompts else None,
            bridge_prompt_payload=payload,
            root_arbitration_repacing=(root_arb[-1].get("repacing") if root_arb else None),
            root_repacing_attempts=dict(guard._root_repacing_attempts),
            heartbeat_kind=(
                json.loads(Path(guard.config.heartbeat_path).read_text(encoding="utf-8"))
                .get("kind")
                if Path(guard.config.heartbeat_path).exists()
                else None
            ),
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# e) 非 eureka / 非本目录 -> 不纳入
# ---------------------------------------------------------------------------


def test_non_eureka_and_out_of_scope_excluded(fake_kernel, fake_bridge):
    fake_kernel.add_session("ses_eu_root", agent="eureka")
    fake_kernel.add_session("ses_eu_child", "ses_eu_root", agent="general")
    fake_kernel.add_session("ses_other_root", agent="build")
    fake_kernel.add_session("ses_other_child", "ses_other_root", agent="general")
    fake_kernel.add_session(
        "ses_foreign_root", agent="eureka", directory="C:/elsewhere/f34e"
    )
    fake_kernel.add_session("ses_foreign_child", "ses_foreign_root", agent="general")
    fake_kernel.add_task_part("ses_eu_root", "ses_eu_child")
    fake_kernel.add_task_part("ses_other_root", "ses_other_child")
    fake_kernel.add_task_part("ses_foreign_root", "ses_foreign_child")
    run_dir = _run_dir("E-e-scope")
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        scope_directory=guard_mod.WORKSPACE_ROOT,
    )
    try:
        hit = run_until(guard, lambda: "ses_eu_child" in terminate_ids(fake_kernel))
        red_green("E-e eureka child terminated", hit, True, False)
        ids = terminate_ids(fake_kernel)
        others = [sid for sid in ids if sid != "ses_eu_child"]
        red_green("E-e non-eureka/foreign never terminated", others, [], ["ses_other_child"])
        red_green(
            "E-e registry contains only eureka tree",
            sorted(guard.registry),
            ["ses_eu_child", "ses_eu_root"],
            ["ses_foreign_child", "ses_other_child"],
        )
        selfcheck(
            "E-e",
            registry_keys=sorted(guard.registry),
            eureka_roots=sorted(guard.eureka_root_ids),
            terminate_ids=ids,
            bridge_prompt_count=len(bridge_prompts(fake_bridge)) == 0,
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# f) awaiting_human / 活跃长任务 -> 不终止
# ---------------------------------------------------------------------------


def test_awaiting_human_and_active_long_task_are_exempt(fake_kernel, fake_bridge):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_waiting", "ses_root")
    fake_kernel.add_session("ses_active", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_waiting")
    fake_kernel.add_task_part("ses_root", "ses_active")
    fake_kernel.permissions.append({"sessionID": "ses_waiting", "id": "per_1"})
    stop = threading.Event()

    def emitter():
        while not stop.is_set():
            fake_kernel.emit(
                {
                    "type": "message.part.delta",
                    "properties": {"sessionID": "ses_active", "delta": "tick"},
                }
            )
            time.sleep(0.08)

    thread = threading.Thread(target=emitter, daemon=True)
    thread.start()
    run_dir = _run_dir("E-f-exempt")
    guard = make_guard(fake_kernel, fake_bridge, run_dir, window_ms=400)
    try:
        run_until(guard, lambda: False, timeout_s=1.8)
        red_green("E-f no termination", terminate_ids(fake_kernel), [], ["ses_waiting"])
        red_green(
            "E-f activity observed",
            guard.stats["activity_events"] > 0,
            True,
            False,
        )
        waiting = guard.registry.get("ses_waiting")
        red_green("E-f awaiting detected", bool(waiting and waiting.awaiting), True, False)
        selfcheck(
            "E-f",
            no_termination=terminate_ids(fake_kernel) == [],
            activity_events=guard.stats["activity_events"],
            awaiting_sources=(waiting.awaiting_sources if waiting else ()),
            bridge_prompt_count=len(bridge_prompts(fake_bridge)) == 0,
        )
    finally:
        stop.set()
        thread.join(timeout=1.0)
        guard._stop_stream()


# ---------------------------------------------------------------------------
# g) 父通知失败 -> 桥 fallback 投递并留痕
# ---------------------------------------------------------------------------


def test_parent_notification_failure_emits_structured_projection_only(
    fake_kernel, fake_bridge
):
    """V10.3 H2=E：父 task part 无 cancelReason 时只发结构化投影，零 user message。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    fake_kernel.terminate_effect = "no_notify"
    run_dir = _run_dir("E-g-projection")
    guard = make_guard(fake_kernel, fake_bridge, run_dir)
    try:
        hit = run_until(
            guard,
            lambda: any(
                e.get("kind") == "parent_notification_skipped"
                for e in read_events(Path(guard.config.events_path))
            ),
        )
        red_green("E-g projection emitted", hit, True, False)
        events = read_events(Path(guard.config.events_path))
        notifications = [e for e in events if e.get("kind") == "parent_notification"]
        skipped = events_of(events, "parent_notification_skipped")
        skipped_event = skipped[-1] if skipped else {}
        red_green(
            "E-g original parent verification failed",
            notifications[-1]["delivered"] if notifications else None,
            False,
            True,
        )
        red_green(
            "E-g no parent prompt fallback event",
            len(events_of(events, "parent_notification_fallback")),
            0,
            1,
        )
        red_green(
            "E-g parent projection via structured terminal",
            skipped_event.get("via"),
            e_guard.PARENT_SIGNAL_MODE,
            "bridge_prompt",
        )
        red_green(
            "E-g zero user messages",
            skipped_event.get("userMessagesAdded"),
            0,
            1,
        )
        red_green(
            "E-g bridge prompt count",
            len(bridge_prompts(fake_bridge)),
            0,
            1,
        )
        red_green(
            "E-g record absent reported truthfully",
            skipped_event.get("recordAbsent"),
            True,
            False,
        )
        red_green(
            "E-g parent state unknown without record",
            skipped_event.get("parentState"),
            "unknown",
            "cancelled",
        )
        red_green(
            "E-g no forged terminal without record",
            "terminal" in skipped_event,
            False,
            True,
        )
        selfcheck(
            "E-g",
            skip_event=skipped_event,
            bridge_prompts=len(bridge_prompts(fake_bridge)) == 0,
            terminate_received=terminate_ids(fake_kernel),
            projection_mode=skipped_event.get("parentProjection"),
        )
    finally:
        guard._stop_stream()


def test_parent_projection_never_uses_bridge_even_when_bridge_fails(
    fake_kernel, fake_bridge
):
    """V10.3 H2=E：桥不可用也不得尝试父 prompt（路径已删除，而非降级）。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    fake_kernel.terminate_effect = "no_notify"
    fake_bridge.fail = True
    fake_bridge.fail_status = 500
    run_dir = _run_dir("E-g2-projection-no-bridge")
    guard = make_guard(fake_kernel, fake_bridge, run_dir)
    try:
        hit = run_until(
            guard,
            lambda: any(
                e.get("kind") == "parent_notification_skipped"
                for e in read_events(Path(guard.config.events_path))
            ),
        )
        red_green("E-g2 projection emitted", hit, True, False)
        events = read_events(Path(guard.config.events_path))
        skipped_event = events_of(events, "parent_notification_skipped")[-1]
        red_green(
            "E-g2 no fallback event",
            len(events_of(events, "parent_notification_fallback")),
            0,
            1,
        )
        red_green(
            "E-g2 bridge never invoked (even failing bridge)",
            len(bridge_prompts(fake_bridge)),
            0,
            1,
        )
        red_green(
            "E-g2 projection is not delivered (no user message)",
            skipped_event.get("delivered"),
            False,
            True,
        )
        selfcheck(
            "E-g2",
            skip_event=skipped_event,
            bridge_prompts=len(bridge_prompts(fake_bridge)) == 0,
            parent_task_part_without_cancel=(
                not part_cancel_reason(task_parts(fake_kernel, "ses_root")[0])
                if task_parts(fake_kernel, "ses_root")
                else False
            ),
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# g3) 桥 sidecar 缺失 -> 只 WARN，不猜 8770
# ---------------------------------------------------------------------------


def test_missing_bridge_sidecar_warns_without_port_guessing(tmp_path):
    warnings = []
    client = e_guard.BridgePromptClient(
        str(tmp_path / "missing_bridge_instance.json"),
        timeout_s=0.5,
        warn=warnings.append,
    )
    outcome = client.send_prompt("ses_parent", "hello")
    red_green("E-g3 missing sidecar not delivered", outcome.get("delivered"), False, True)
    red_green(
        "E-g3 missing sidecar state",
        outcome.get("state"),
        "bridge_unavailable",
        "accepted",
    )
    red_green("E-g3 warning emitted", len(warnings), 1, 0)
    red_green("E-g3 warning is WARN", "WARN" in warnings[0], True, False)
    selfcheck(
        "E-g3",
        warning=warnings[0] if warnings else None,
        outcome=outcome,
        no_8770_guess="8770" not in json.dumps(outcome),
    )


# ---------------------------------------------------------------------------
# f35（2026-11-09）：root_pacing 跨支线接线（加法式；失败不影响起搏主流程）
# ---------------------------------------------------------------------------


def _root_pacing_signal(session_id: str = "ses_root", attempt: int = 1) -> dict:
    return {
        "signal_id": "root-pacing:%s:%d:1700000000000" % (session_id, attempt),
        "signal_type": "notification",
        "level": "L2",
        "session_id": session_id,
        "parent_session_id": None,
        "payload": {"kind": "root_pacing", "attempt": attempt, "root_session_id": session_id},
        "created_at": "2026-11-09T00:00:00+00:00",
    }


def test_bridge_prompt_client_publishes_u6_signal_with_machine_token(fake_bridge, tmp_path):
    token_file = tmp_path / "bridge_mode_token"
    token_file.write_text("f34e-mode-token", encoding="utf-8")
    fake_bridge.mode_token = "f34e-mode-token"
    sidecar = _write_sidecar(tmp_path, fake_bridge, mode_token_path=str(token_file))
    client = e_guard.BridgePromptClient(str(sidecar), timeout_s=1.0)
    signal = _root_pacing_signal()

    outcome = client.publish_signal(signal)

    red_green("F35 publish delivered", outcome.get("delivered"), True, False)
    red_green("F35 publish state", outcome.get("state"), "accepted", "http_error")
    red_green("F35 publish signal count", len(fake_bridge.signals), 1, 0)
    red_green(
        "F35 publish token header",
        fake_bridge.signal_tokens[-1] if fake_bridge.signal_tokens else None,
        "f34e-mode-token",
        None,
    )
    if fake_bridge.signals:
        red_green(
            "F35 publish payload kind",
            (fake_bridge.signals[0].get("payload") or {}).get("kind"),
            "root_pacing",
            None,
        )
        red_green(
            "F35 publish session id",
            fake_bridge.signals[0].get("session_id"),
            "ses_root",
            None,
        )
        red_green(
            "F35 publish no content",
            "content" in (fake_bridge.signals[0].get("payload") or {}),
            False,
            True,
        )
    selfcheck(
        "F35-bridge-publish",
        delivered=outcome.get("delivered") is True,
        one_signal=len(fake_bridge.signals) == 1,
        token_forwarded="f34e-mode-token" in fake_bridge.signal_tokens,
    )


def test_bridge_prompt_client_publish_signal_requires_token(fake_bridge, tmp_path):
    # sidecar without modeControlTokenPath => no token, no guessing, no network payload.
    sidecar = _write_sidecar(tmp_path, fake_bridge)
    client = e_guard.BridgePromptClient(str(sidecar), timeout_s=1.0)

    outcome = client.publish_signal(_root_pacing_signal())

    red_green("F35 no token not delivered", outcome.get("delivered"), False, True)
    red_green("F35 no token state", outcome.get("state"), "token_unavailable", "accepted")
    red_green("F35 no token no signal", len(fake_bridge.signals), 0, 1)
    selfcheck(
        "F35-bridge-no-token",
        not_delivered=outcome.get("delivered") is False,
        no_signal=len(fake_bridge.signals) == 0,
    )


def test_bridge_prompt_client_publish_signal_http_error(fake_bridge, tmp_path):
    token_file = tmp_path / "bridge_mode_token"
    token_file.write_text("f34e-mode-token", encoding="utf-8")
    fake_bridge.mode_token = "f34e-mode-token"
    fake_bridge.signal_status = 500
    sidecar = _write_sidecar(tmp_path, fake_bridge, mode_token_path=str(token_file))
    client = e_guard.BridgePromptClient(str(sidecar), timeout_s=1.0)

    outcome = client.publish_signal(_root_pacing_signal())

    red_green("F35 http_error not delivered", outcome.get("delivered"), False, True)
    red_green("F35 http_error state", outcome.get("state"), "http_error", "accepted")
    red_green("F35 http_error status", outcome.get("httpStatus"), 500, 200)
    selfcheck(
        "F35-bridge-http-error",
        not_delivered=outcome.get("delivered") is False,
        status_500=outcome.get("httpStatus") == 500,
    )


def test_root_repacing_publishes_root_pacing_only_on_delivered(fake_kernel, fake_bridge):
    """delivered=true 才发布；失败/重试不发布；发布失败不打断起搏主流程。"""
    run_dir = _run_dir("E-f35-root-pacing-publish")
    guard = make_guard(fake_kernel, fake_bridge, run_dir, max_root_attempts=5, repacing_retry_ms=50)
    published = []

    def _record(signal):
        published.append(dict(signal))
        return {"delivered": True, "state": "accepted"}

    with mock.patch.object(
        guard.bridge, "send_prompt", return_value={"delivered": True, "state": "accepted"}
    ), mock.patch.object(guard.bridge, "publish_signal", side_effect=_record):
        ok = guard._attempt_root_repacing(
            "ses_root", 1700000000000, cause="root_terminated", silence_ms=10
        )
    red_green("F35 delivered attempt", ok, True, False)
    red_green("F35 publish count on delivered", len(published), 1, 0)
    if published:
        signal = published[0]
        red_green("F35 signal_type", signal.get("signal_type"), "notification", None)
        red_green(
            "F35 payload kind",
            (signal.get("payload") or {}).get("kind"),
            "root_pacing",
            None,
        )
        red_green("F35 signal session_id", signal.get("session_id"), "ses_root", None)
        red_green(
            "F35 attempt in payload",
            (signal.get("payload") or {}).get("attempt"),
            1,
            0,
        )
        red_green(
            "F35 signal_id shape",
            str(signal.get("signal_id", "")).startswith("root-pacing:ses_root:1:"),
            True,
            False,
        )
        red_green(
            "F35 created_at present",
            isinstance(signal.get("created_at"), str) and bool(signal.get("created_at")),
            True,
            False,
        )

    # 失败投递：不得发布（重试路径同理：只有 delivered=true 才发布）。
    published.clear()
    with mock.patch.object(
        guard.bridge, "send_prompt", return_value={"delivered": False, "state": "http_error"}
    ), mock.patch.object(guard.bridge, "publish_signal", side_effect=_record):
        ok2 = guard._attempt_root_repacing("ses_root2", 1700000000001, cause="root_terminated")
    red_green("F35 failed attempt not delivered", ok2, False, True)
    red_green("F35 publish count on failed", len(published), 0, 1)

    # 发布失败：起搏仍成功返回 True（信号失败不阻断主流程）。
    with mock.patch.object(
        guard.bridge, "send_prompt", return_value={"delivered": True, "state": "accepted"}
    ), mock.patch.object(
        guard.bridge, "publish_signal", side_effect=RuntimeError("signal boom")
    ):
        ok3 = guard._attempt_root_repacing("ses_root3", 1700000000002, cause="root_terminated")
    red_green("F35 publish failure does not break repacing", ok3, True, False)
    red_green(
        "F35 publish failure counted",
        guard.stats.get("root_pacing_signal_failed", 0) >= 1,
        True,
        False,
    )
    selfcheck(
        "F35-guard-publish",
        failed_publishes_none=len(published) == 0,
        failed_attempt_returns_false=ok2 is False,
        publish_failure_keeps_repacing=ok3 is True,
    )


# ---------------------------------------------------------------------------
# h) 根起搏失败 -> 有界重试后耗尽
# ---------------------------------------------------------------------------


def test_root_repacing_failure_exhausts_budget(fake_kernel, fake_bridge):
    fake_kernel.add_session("ses_root")
    fake_bridge.fail = True
    run_dir = _run_dir("E-h-root-exhausted")
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        window_ms=250,
        max_root_attempts=2,
        repacing_retry_ms=100,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                e.get("kind") == "root_repacing_exhausted"
                for e in read_events(Path(guard.config.events_path))
            ),
            timeout_s=8.0,
        )
        red_green("E-h exhaustion event", hit, True, False)
        events = read_events(Path(guard.config.events_path))
        results = [e for e in events if e.get("kind") == "root_repacing_result"]
        exhausted = [e for e in events if e.get("kind") == "root_repacing_exhausted"]
        red_green("E-h attempts bounded", len(results), 2, 3)
        red_green(
            "E-h no fabricated success",
            any(e.get("delivered") for e in results),
            False,
            True,
        )
        red_green(
            "E-h exhaustion action",
            exhausted[-1].get("action") if exhausted else None,
            "escalate_human",
            "continue",
        )
        selfcheck(
            "E-h",
            attempts=dict(guard._root_repacing_attempts),
            result_events=len(results),
            exhausted_event=exhausted[-1] if exhausted else None,
            bridge_prompts=bridge_prompts(fake_bridge),
            pending_cleared=sorted(guard._pending_repacing) == [],
        )
    finally:
        guard._stop_stream()

# ---------------------------------------------------------------------------
# C-2-B：主进程动作优先（fake Cherry main action server）
# ---------------------------------------------------------------------------


def test_main_action_terminate_preferred_over_kernel(
    fake_kernel, fake_bridge, fake_main_action
):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    run_dir = _main_action_run_dir("E-m1-main-terminate")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)

    def on_terminate(payload):
        session_id = str(payload.get("sessionId") or "")
        info = fake_kernel.sessions.get(session_id) or {}
        reason = {
            "reason": "hung",
            "sessionId": session_id,
            "silenceMs": int(payload.get("silenceMs") or 0),
            "owner": {
                "projectId": info.get("projectID", "proj"),
                "agent": info.get("agent"),
                "treeRootId": info.get("parentID") or session_id,
            },
            "source": "arbiter",
        }
        with fake_kernel.lock:
            fake_kernel.status.pop(session_id, None)
            for child in fake_kernel.sessions.values():
                if child.get("parentID") == session_id:
                    fake_kernel.status.pop(child["id"], None)
        fake_kernel._attach_cancel_reason(session_id, reason)

    fake_main_action.on_terminate = on_terminate
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "main_action_ok"
                for event in read_events(Path(guard.config.events_path))
            ),
        )
        red_green(
            "E-m1 main action confirmed",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        calls = main_action_terminate_calls(fake_main_action)
        red_green(
            "E-m1 terminate routed to main action",
            [call.get("sessionId") for call in calls],
            ["ses_child"],
            [],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m1 kernel terminate not called",
            terminate_ids(fake_kernel),
            [],
            ["ses_child"],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m1 main action actor is parent",
            calls[0].get("actorSessionId") if calls else None,
            "ses_root",
            "ses_child",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m1 main action scope",
            calls[0].get("scope") if calls else None,
            "subtree",
            "node",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        terminated = [
            event
            for event in events
            if event.get("kind") == "arbitration"
            and event.get("status") == "terminated"
        ]
        red_green(
            "E-m1 terminatedBy marks main process path",
            ((terminated[-1].get("result") or {}).get("terminatedBy") if terminated else None),
            "cherry_main_action",
            "f34d_hang_guard",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m1 no fallback on success",
            len(events_of(events, "main_action_fallback")),
            0,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        arbitration_calls = main_action_arbitration_calls(fake_main_action)
        arbitration_statuses = [str(call.get("status")) for call in arbitration_calls]
        red_green(
            "E-m1 arbitration event routed to main action",
            "terminated" in arbitration_statuses,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m1 arbitration payload keeps root id",
            (
                arbitration_calls[-1].get("rootSessionId")
                if arbitration_calls
                else None
            ),
            "ses_root",
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m1",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            main_action_calls=len(calls) == 1,
            kernel_terminate_calls=terminate_ids(fake_kernel) == [],
            terminated_event_terminated_by=(
                (terminated[-1].get("result") or {}).get("terminatedBy")
                if terminated
                else None
            )
            == "cherry_main_action",
            sidecar_exists=sidecar.exists(),
            kernel_status_idle="ses_child" not in fake_kernel.snapshot_status(),
            arbitration_calls=len(arbitration_calls) > 0,
            arbitration_terminated="terminated" in arbitration_statuses,
        )
    finally:
        guard._stop_stream()


def test_main_action_terminate_propagates_terminal_record(
    fake_kernel, fake_bridge, fake_main_action
):
    """R2-1：主进程 /terminate 返回 record 时，f34 在 terminate 事件/结果 add-only 透传；
    无 record 时不伪造。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    record = {
        "frameId": "trm_f34_0001",
        "idempotencyKey": "term:ses_child:req_f34",
        "targetSessionId": "ses_child",
        "parentSessionId": "ses_root",
        "scope": "subtree",
        "affected": [],
        "actor": "human",
        "state": "cancelled",
        "cause": "human_terminated",
        "requestedAt": "2026-10-24T03:00:00.000Z",
        "confirmedAt": "2026-10-24T03:00:01.000Z",
        "evidence": [
            {"kind": "action_receipt", "id": "act:trm_f34_0001", "source": "main", "at": "2026-10-24T03:00:00.000Z"},
            {"kind": "idle_confirm", "id": "idle:ses_child:1", "source": "kernel", "at": "2026-10-24T03:00:01.000Z"},
        ],
        "note": None,
        "tags": [],
        "reasonCode": None,
    }
    fake_main_action.terminate_response = {
        "ok": True,
        "result": {"ok": True, "state": "cancelled", "scope": "subtree", "record": record},
    }
    run_dir = _main_action_run_dir("E-m1r-record")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)

    def on_terminate(payload):
        session_id = str(payload.get("sessionId") or "")
        with fake_kernel.lock:
            fake_kernel.status.pop(session_id, None)
            for child in fake_kernel.sessions.values():
                if child.get("parentID") == session_id:
                    fake_kernel.status.pop(child["id"], None)

    fake_main_action.on_terminate = on_terminate
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "main_action_ok"
                for event in read_events(Path(guard.config.events_path))
            ),
        )
        red_green(
            "E-m1r main action confirmed",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        ok_events = [
            e
            for e in events_of(events, "main_action_ok")
            if e.get("action") == "terminate"
        ]
        propagated = ok_events[-1].get("record") if ok_events else None
        red_green(
            "E-m1r record propagated to terminate event",
            (propagated or {}).get("frameId"),
            "trm_f34_0001",
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m1r record state/cause preserved",
            ((propagated or {}).get("actor"), (propagated or {}).get("state"), (propagated or {}).get("cause")),
            ("human", "cancelled", "human_terminated"),
            ("system", "failed", "timeout"),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m1r",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            ok_event_present=len(ok_events) == 1,
            record_present=isinstance(propagated, dict),
            frame_id=((propagated or {}).get("frameId") == "trm_f34_0001"),
        )
    finally:
        guard._stop_stream()


def test_root_main_action_emits_root_record_and_kernel_session_terminal(
    fake_kernel, fake_bridge, fake_main_action
):
    """f34 C-f34-3：eureka 根 guard 主行动 ⇒ RootTerminalRecord + 根三路同帧。

    根记录：scope=root / parentSessionId=null / actor=guard / state=failed / cause=arbitrated。
    三路（root 重定义）：
      ① main_action_ok.record.frameId
      ② arbitration.cancelReason.terminal.frameId
      ③ root_kernel_session_terminal.terminal.frameId（核 session-level cancelReason 锚 +
         同帧守卫投影；父 task part = N/A）
    """
    fake_kernel.add_session("ses_root")
    record = {
        "frameId": "trm_root_0001",
        "idempotencyKey": "term:ses_root:req_root",
        "targetSessionId": "ses_root",
        "parentSessionId": None,
        "scope": "root",
        "affected": [],
        "actor": "guard",
        "state": "failed",
        "cause": "arbitrated",
        "requestedAt": "2026-11-04T14:00:00.000Z",
        "confirmedAt": "2026-11-04T14:00:01.000Z",
        "evidence": [
            {"kind": "action_receipt", "id": "act:trm_root_0001", "source": "main", "at": "2026-11-04T14:00:00.000Z"},
            {"kind": "idle_confirm", "id": "idle:ses_root:1", "source": "kernel", "at": "2026-11-04T14:00:01.000Z"},
        ],
        "note": None,
        "tags": ["root"],
        "reasonCode": None,
    }
    fake_main_action.terminate_response = {
        "ok": True,
        "result": {"ok": True, "state": "failed", "scope": "subtree", "record": record},
    }
    run_dir = _main_action_run_dir("E-root-m1r")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)

    def on_terminate(payload):
        session_id = str(payload.get("sessionId") or "")
        with fake_kernel.lock:
            fake_kernel.status.pop(session_id, None)

    fake_main_action.on_terminate = on_terminate
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        window_ms=250,
        root_strict_windows=3,
        max_root_attempts=42,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "root_kernel_session_terminal"
                for event in read_events(Path(guard.config.events_path))
            ),
            timeout_s=8.0,
        )
        red_green(
            "E-root root kernel session terminal emitted",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        ok_events = [
            e for e in events_of(events, "main_action_ok") if e.get("action") == "terminate"
        ]
        propagated = (ok_events[-1].get("record") if ok_events else None) or {}
        anchor_events = events_of(events, "root_kernel_session_terminal")
        anchor = anchor_events[-1] if anchor_events else {}
        arbitration = [
            e
            for e in events_of(events, "arbitration")
            if e.get("status") == "terminated"
        ]
        cancel_terminal = (
            ((arbitration[-1].get("cancelReason") or {}).get("terminal"))
            if arbitration
            else None
        ) or {}
        red_green(
            "E-root record scope/parent/actor",
            (propagated.get("scope"), propagated.get("parentSessionId"), propagated.get("actor")),
            ("root", None, "guard"),
            ("subtree", "ses_root", "human"),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-root three-way frame #1/#2",
            (propagated.get("frameId"), cancel_terminal.get("frameId")),
            ("trm_root_0001", "trm_root_0001"),
            (None, None),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-root three-way frame #3 (kernel session terminal)",
            (anchor.get("frameId"), (anchor.get("terminal") or {}).get("frameId")),
            ("trm_root_0001", "trm_root_0001"),
            (None, None),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-root kernel anchor native/attach honesty",
            (anchor.get("nativeTerminalPresent"), anchor.get("terminalOrigin"), anchor.get("parentTaskPart")),
            (False, "guard_projection_attached", "N/A"),
            (True, "kernel_native", None),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-root parentSessionId null (not empty/self)",
            (anchor.get("terminal") or {}).get("parentSessionId"),
            None,
            "ses_root",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-root real kernel terminate called",
            [c.get("sessionId") for c in fake_kernel.terminate_calls],
            ["ses_root"],
            [],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-root",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            main_action_ok_present=len(ok_events) == 1,
            record_present=isinstance(propagated, dict) and bool(propagated),
            anchor_present=bool(anchor),
            kernel_terminate_calls=len(fake_kernel.terminate_calls),
        )
    finally:
        guard._stop_stream()


def test_main_action_terminate_without_record_does_not_forge(
    fake_kernel, fake_bridge, fake_main_action
):
    """R2-1 负例：主进程无 record 时 f34 不得伪造（不写 record 字段）。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    run_dir = _main_action_run_dir("E-m1n-no-record")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)

    def on_terminate(payload):
        session_id = str(payload.get("sessionId") or "")
        with fake_kernel.lock:
            fake_kernel.status.pop(session_id, None)
            for child in fake_kernel.sessions.values():
                if child.get("parentID") == session_id:
                    fake_kernel.status.pop(child["id"], None)

    fake_main_action.on_terminate = on_terminate
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "main_action_ok"
                for event in read_events(Path(guard.config.events_path))
            ),
        )
        red_green(
            "E-m1n main action confirmed",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        ok_events = [
            e
            for e in events_of(events, "main_action_ok")
            if e.get("action") == "terminate"
        ]
        red_green(
            "E-m1n no forged record",
            "record" in (ok_events[-1] if ok_events else {}),
            False,
            True,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m1n",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            ok_event_present=len(ok_events) == 1,
            no_record_key="record" not in (ok_events[-1] if ok_events else {}),
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# R2-4 / T3：原子终止帧父投影（有 record -> 父 prompt fallback 退役）
# ---------------------------------------------------------------------------


def _r24_record() -> dict:
    return {
        "frameId": "trm_f34_r24_0001",
        "idempotencyKey": "term:ses_child:req_r24",
        "targetSessionId": "ses_child",
        "parentSessionId": "ses_root",
        "scope": "subtree",
        "affected": [],
        "actor": "human",
        "state": "cancelled",
        "cause": "human_terminated",
        "requestedAt": "2026-10-24T04:00:00.000Z",
        "confirmedAt": "2026-10-24T04:00:01.000Z",
        "evidence": [
            {
                "kind": "action_receipt",
                "id": "act:trm_f34_r24_0001",
                "source": "main",
                "at": "2026-10-24T04:00:00.000Z",
            },
            {
                "kind": "idle_confirm",
                "id": "idle:ses_child:1",
                "source": "kernel",
                "at": "2026-10-24T04:00:01.000Z",
            },
        ],
        "note": None,
        "tags": [],
        "reasonCode": None,
    }


def _clear_statuses(fake_kernel, payload):
    session_id = str(payload.get("sessionId") or "")
    with fake_kernel.lock:
        fake_kernel.status.pop(session_id, None)
        for child in fake_kernel.sessions.values():
            if child.get("parentID") == session_id:
                fake_kernel.status.pop(child["id"], None)


def test_terminal_projection_retires_parent_prompt_fallback(
    fake_kernel, fake_bridge, fake_main_action
):
    """R2-4 / T3：record 存在 ⇒ terminal 子集进 cancelReason / terminate 结果/事件，
    父 prompt fallback 不调用（结构化终止投影已具备）；child 不得带 synthetic 标记。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    record = _r24_record()
    fake_main_action.terminate_response = {
        "ok": True,
        "result": {
            "ok": True,
            "state": "cancelled",
            "scope": "subtree",
            "record": record,
        },
    }
    run_dir = _main_action_run_dir("E-r24-terminal-projection")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)
    fake_main_action.on_terminate = lambda payload: _clear_statuses(
        fake_kernel, payload
    )
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    captured: dict = {}
    original_post = guard._post_terminate

    def spy(entry, decision, at_ms, result):
        captured["result"] = dict(result)
        return original_post(entry, decision, at_ms, result)

    guard._post_terminate = spy  # type: ignore[method-assign]
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "parent_notification_skipped"
                for event in read_events(Path(guard.config.events_path))
            ),
        )
        red_green(
            "E-r24 skip event emitted",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        skipped = events_of(events, "parent_notification_skipped")[-1]
        red_green(
            "E-r24 skipped terminal frameId",
            (skipped.get("terminal") or {}).get("frameId"),
            record["frameId"],
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24 skipped parentState (kernel record attribution preserved)",
            skipped.get("parentState"),
            "cancelled",
            "unknown",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        skipped_terminal = skipped.get("terminal") or {}
        red_green(
            "E-r24 guard terminal attribution closed set",
            (
                skipped_terminal.get("actor"),
                skipped_terminal.get("state"),
                skipped_terminal.get("cause"),
            ),
            ("guard", "failed", "arbitrated"),
            ("human", "cancelled", "human_terminated"),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24 kernel record attribution not forged",
            (
                ((skipped.get("terminalAttribution") or {}).get("record") or {}).get(
                    "actor"
                ),
                ((skipped.get("terminalAttribution") or {}).get("record") or {}).get(
                    "state"
                ),
                ((skipped.get("terminalAttribution") or {}).get("record") or {}).get(
                    "cause"
                ),
            ),
            ("human", "cancelled", "human_terminated"),
            ("guard", "failed", "arbitrated"),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24 attribution mismatch surfaced",
            (skipped.get("terminalAttribution") or {}).get("mismatch"),
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24 fallback retired condition",
            skipped.get("fallbackRetiredCondition"),
            e_guard.FALLBACK_RETIRED_CONDITION,
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        ok_events = [
            e
            for e in events_of(events, "main_action_ok")
            if e.get("action") == "terminate"
        ]
        red_green(
            "E-r24 main_action_ok terminal frameId",
            ((ok_events[-1].get("terminal") if ok_events else {}) or {}).get("frameId"),
            record["frameId"],
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        terminated = [
            e
            for e in events_of(events, "arbitration")
            if e.get("status") == "terminated"
        ]
        terminated_result = (terminated[-1].get("result") or {}) if terminated else {}
        red_green(
            "E-r24 terminated result terminal frameId",
            (terminated_result.get("terminal") or {}).get("frameId"),
            record["frameId"],
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24 cancelReason terminal frameId",
            ((terminated[-1].get("cancelReason") or {}).get("terminal") or {}).get(
                "frameId"
            )
            if terminated
            else None,
            record["frameId"],
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24 terminate_session result carries terminal",
            (captured.get("result", {}).get("terminal") or {}).get("frameId"),
            record["frameId"],
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24 arbitration result terminal attribution",
            (
                (terminated_result.get("terminal") or {}).get("actor"),
                (terminated_result.get("terminal") or {}).get("state"),
                (terminated_result.get("terminal") or {}).get("cause"),
            ),
            ("guard", "failed", "arbitrated"),
            ("human", "cancelled", "human_terminated"),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24 parent fallback not called (main action)",
            main_action_parent_calls(fake_main_action),
            [],
            [{"sessionId": "ses_root"}],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24 parent fallback not called (bridge)",
            bridge_prompts(fake_bridge),
            [],
            [{"sessionId": "ses_root"}],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24 child events carry no syntheticContinuation",
            any("syntheticContinuation" in event for event in events),
            False,
            True,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-r24",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            skip_event=len(events_of(events, "parent_notification_skipped")) == 1,
            terminal_present=isinstance(skipped.get("terminal"), dict),
            parent_fallback_zero=len(main_action_parent_calls(fake_main_action)) == 0,
            bridge_prompts_zero=len(bridge_prompts(fake_bridge)) == 0,
        )
    finally:
        guard._stop_stream()


def test_record_absent_emits_projection_without_prompt(
    fake_kernel, fake_bridge, fake_main_action
):
    """V10.3 H2=E 负例：无 record ⇒ 仍只发结构化投影（recordAbsent /
    parentState=unknown），不得伪造已终止、不得补发父 prompt。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    run_dir = _main_action_run_dir("E-r24-record-absent")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)
    fake_main_action.on_terminate = lambda payload: _clear_statuses(
        fake_kernel, payload
    )
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "parent_notification_skipped"
                for event in read_events(Path(guard.config.events_path))
            ),
        )
        red_green(
            "E-r24b projection retained",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        fallback = events_of(events, "parent_notification_skipped")[-1]
        red_green(
            "E-r24b recordAbsent",
            fallback.get("recordAbsent"),
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24b parentState unknown (not forged terminated)",
            fallback.get("parentState"),
            "unknown",
            "cancelled",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24b no terminal key without record",
            "terminal" in fallback,
            False,
            True,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24b fallback retired condition annotated",
            fallback.get("fallbackRetiredCondition"),
            e_guard.FALLBACK_RETIRED_CONDITION,
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24b no legacy fallback event",
            len(events_of(events, "parent_notification_fallback")),
            0,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24b zero parent message calls",
            len(main_action_parent_calls(fake_main_action)),
            0,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-r24b",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            no_parent_prompt=len(main_action_parent_calls(fake_main_action)) == 0,
            no_forged_terminal="terminal" not in fallback,
            bridge_prompts=len(bridge_prompts(fake_bridge)) == 0,
        )
    finally:
        guard._stop_stream()


def test_root_repacing_marks_synthetic_continuation(fake_kernel, fake_bridge):
    """R2-4 / H4=A：仅 root 自身 continuation 标 syntheticContinuation=true，
    newTurn=false 且 originSource=synthetic_inherited（只落事件，不写渲染层 VM）。"""
    fake_kernel.add_session("ses_root")
    run_dir = _run_dir("E-r24-root-synthetic")
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        window_ms=250,
        root_strict_windows=3,
        max_root_attempts=42,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "root_repacing_result"
                and event.get("delivered")
                for event in read_events(Path(guard.config.events_path))
            ),
            timeout_s=8.0,
        )
        red_green(
            "E-r24c root repaced",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        attempts = events_of(events, "root_repacing_attempt")
        results = events_of(events, "root_repacing_result")
        red_green(
            "E-r24c attempt syntheticContinuation",
            attempts[-1].get("syntheticContinuation") if attempts else None,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24c attempt newTurn=false",
            attempts[-1].get("newTurn") if attempts else None,
            False,
            True,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24c attempt originSource",
            attempts[-1].get("originSource") if attempts else None,
            "synthetic_inherited",
            "unassigned",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-r24c result syntheticContinuation",
            results[-1].get("syntheticContinuation") if results else None,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-r24c",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            root_attempt_present=bool(attempts),
            root_result_delivered=bool(results and results[-1].get("delivered")),
        )
    finally:
        guard._stop_stream()


def test_cancel_sources_include_human_idempotent():
    """R2-4 幂等口径：R2-1 已把 human 加入 CANCEL_SOURCES，本叶不重复改语义。"""
    red_green(
        "E-r24d cancel sources include human",
        "human" in guard_mod.CANCEL_SOURCES,
        True,
        False,
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
    )
    red_green(
        "E-r24d legacy sources retained",
        {"arbiter", "engine", "interrupted"}.issubset(guard_mod.CANCEL_SOURCES),
        True,
        False,
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
    )


def test_main_action_http_error_falls_back_to_kernel(
    fake_kernel, fake_bridge, fake_main_action
):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    fake_main_action.terminate_status = 500
    run_dir = _main_action_run_dir("E-m2-main-http-error")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    try:
        hit = run_until(guard, lambda: "ses_child" in terminate_ids(fake_kernel))
        red_green(
            "E-m2 kernel fallback terminated",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        fallbacks = events_of(events, "main_action_fallback")
        fallback = fallbacks[-1] if fallbacks else {}
        red_green(
            "E-m2 fallback cause",
            fallback.get("cause"),
            "http_error",
            "sidecar_missing",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m2 fallback http status",
            fallback.get("httpStatus"),
            500,
            200,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m2 main action still attempted first",
            len(main_action_terminate_calls(fake_main_action)),
            1,
            0,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        terminated = [
            event
            for event in events
            if event.get("kind") == "arbitration"
            and event.get("status") == "terminated"
        ]
        red_green(
            "E-m2 kernel path keeps terminatedBy",
            ((terminated[-1].get("result") or {}).get("terminatedBy") if terminated else None),
            "f34d_hang_guard",
            "cherry_main_action",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m2 no fabricated main ok",
            len(events_of(events, "main_action_ok")),
            0,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m2",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            main_action_calls=len(main_action_terminate_calls(fake_main_action)) == 1,
            kernel_terminate_calls=terminate_ids(fake_kernel) == ["ses_child"],
            fallback_cause=fallback.get("cause") == "http_error",
            fallback_http_status=fallback.get("httpStatus") == 500,
        )
    finally:
        guard._stop_stream()


def test_main_action_gate_rejection_is_recorded_then_kernel_fallback(
    fake_kernel, fake_bridge, fake_main_action
):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    fake_main_action.terminate_status = 403
    run_dir = _main_action_run_dir("E-m2b-main-gate-reject")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    try:
        hit = run_until(guard, lambda: "ses_child" in terminate_ids(fake_kernel))
        red_green(
            "E-m2b kernel fallback after gate reject",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        fallbacks = events_of(events, "main_action_fallback")
        fallback = fallbacks[-1] if fallbacks else {}
        red_green(
            "E-m2b gate rejection http status recorded",
            fallback.get("httpStatus"),
            403,
            200,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m2b gate rejection code recorded",
            fallback.get("errorCode"),
            "forbidden",
            "injected_error",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m2b gate rejection not swallowed into success",
            len(events_of(events, "main_action_ok")),
            0,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m2b",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            kernel_terminate_calls=terminate_ids(fake_kernel) == ["ses_child"],
            fallback_http_status=fallback.get("httpStatus") == 403,
            fallback_error_code=fallback.get("errorCode") == "forbidden",
        )
    finally:
        guard._stop_stream()


def test_main_action_missing_sidecar_falls_back_to_kernel(fake_kernel, fake_bridge):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    run_dir = _main_action_run_dir("E-m3-main-sidecar-missing")
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(run_dir / "missing_f34e_main_action.json"),
        main_action_timeout_s=0.5,
    )
    try:
        hit = run_until(guard, lambda: "ses_child" in terminate_ids(fake_kernel))
        red_green(
            "E-m3 kernel fallback terminated",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        fallbacks = events_of(events, "main_action_fallback")
        fallback = fallbacks[-1] if fallbacks else {}
        red_green(
            "E-m3 missing sidecar cause",
            fallback.get("cause"),
            "sidecar_missing",
            "http_error",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m3 kernel terminate still called",
            terminate_ids(fake_kernel),
            ["ses_child"],
            [],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m3",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            fallback_cause=fallback.get("cause") == "sidecar_missing",
            kernel_terminate_calls=terminate_ids(fake_kernel) == ["ses_child"],
            main_action_attempts=len(events_of(events, "main_action_attempt")) == 1,
        )
    finally:
        guard._stop_stream()


def test_main_action_timeout_falls_back_to_kernel(
    fake_kernel, fake_bridge, fake_main_action
):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    fake_main_action.terminate_delay_s = 0.8
    run_dir = _main_action_run_dir("E-m4-main-timeout")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=0.2,
    )
    try:
        hit = run_until(guard, lambda: "ses_child" in terminate_ids(fake_kernel))
        red_green(
            "E-m4 kernel fallback after timeout",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        fallbacks = events_of(events, "main_action_fallback")
        fallback = fallbacks[-1] if fallbacks else {}
        red_green(
            "E-m4 timeout cause",
            fallback.get("cause"),
            "timeout",
            "http_error",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m4 timeout did not fabricate ok",
            len(events_of(events, "main_action_ok")),
            0,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m4",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            fallback_cause=fallback.get("cause") == "timeout",
            kernel_terminate_calls=terminate_ids(fake_kernel) == ["ses_child"],
            # 2026-11-03 ③：timeout 后同 key 重取一次；重取仍超时才回落核直连。
            main_action_calls=len(main_action_terminate_calls(fake_main_action)) == 2,
        )
    finally:
        guard._stop_stream()


def test_kernel_fallback_emits_projection_not_parent_prompt(
    fake_kernel, fake_bridge, fake_main_action
):
    """主行动失败回核直连后仍只发结构化投影：零 parent message（主进程/桥都不调）。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    fake_kernel.terminate_effect = "no_notify"
    fake_main_action.terminate_status = 500
    run_dir = _main_action_run_dir("E-m5-kernel-projection")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "parent_notification_skipped"
                for event in read_events(Path(guard.config.events_path))
            ),
        )
        red_green(
            "E-m5 projection emitted after kernel fallback",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        skipped = events_of(events, "parent_notification_skipped")[-1]
        red_green(
            "E-m5 main action parent message never called",
            len(main_action_parent_calls(fake_main_action)),
            0,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m5 bridge never used for parent message",
            len(bridge_prompts(fake_bridge)),
            0,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m5 zero user messages",
            skipped.get("userMessagesAdded"),
            0,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        terminated = [
            event
            for event in events
            if event.get("kind") == "arbitration"
            and event.get("status") == "terminated"
        ]
        red_green(
            "E-m5 kernel path keeps terminatedBy",
            ((terminated[-1].get("result") or {}).get("terminatedBy") if terminated else None),
            "f34d_hang_guard",
            "cherry_main_action",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m5",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            parent_message_calls=len(main_action_parent_calls(fake_main_action)) == 0,
            bridge_prompts=len(bridge_prompts(fake_bridge)) == 0,
            skip_event=skipped,
            kernel_terminate=terminate_ids(fake_kernel) == ["ses_child"],
        )
    finally:
        guard._stop_stream()


def test_main_action_timeout_reconciles_record_without_parent_prompt(
    fake_kernel, fake_bridge, fake_main_action
):
    """GN-004 ③：主行动超时但已产生 record ⇒ 同 key 重取判成功；
    不回落核直连、不补发父消息。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    record = _r24_record()
    fake_main_action.terminate_delay_s = 0.8
    fake_main_action.on_terminate = lambda payload: _clear_statuses(
        fake_kernel, payload
    )
    fake_main_action.terminate_cached_response = {
        "ok": True,
        "result": {
            "ok": True,
            "state": "cancelled",
            "scope": "subtree",
            "record": record,
        },
    }
    run_dir = _main_action_run_dir("E-m7-timeout-reconcile")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=0.2,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "main_action_reconciled"
                for event in read_events(Path(guard.config.events_path))
            ),
        )
        red_green(
            "E-m7 timeout reconciled via idempotency cache",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        red_green(
            "E-m7 no kernel direct terminate after reconcile",
            terminate_ids(fake_kernel),
            [],
            ["ses_child"],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m7 zero parent fallback calls",
            main_action_parent_calls(fake_main_action),
            [],
            [{"parentSessionId": "ses_root"}],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m7 zero bridge prompts",
            bridge_prompts(fake_bridge),
            [],
            [{"sessionId": "ses_root"}],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m7 no main_action_fallback event",
            len(events_of(events, "main_action_fallback")),
            0,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        calls = main_action_terminate_calls(fake_main_action)
        red_green(
            "E-m7 first attempt + same-key reconcile",
            len(calls),
            2,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m7 idempotency key shared",
            calls[0].get("idempotencyKey") if calls else None,
            calls[1].get("idempotencyKey") if len(calls) > 1 else None,
            "different",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        terminated = [
            event
            for event in events
            if event.get("kind") == "arbitration"
            and event.get("status") == "terminated"
        ]
        terminal = ((terminated[-1].get("result") or {}).get("terminal") or {}) if terminated else {}
        red_green(
            "E-m7 reconciled terminal frameId",
            terminal.get("frameId"),
            record["frameId"],
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m7 reconciled terminal attribution",
            (terminal.get("actor"), terminal.get("state"), terminal.get("cause")),
            ("guard", "failed", "arbitrated"),
            ("human", "cancelled", "human_terminated"),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m7",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            reconciled_event=len(events_of(events, "main_action_reconciled")) == 1,
            parent_message_calls=len(main_action_parent_calls(fake_main_action)) == 0,
            bridge_prompts=len(bridge_prompts(fake_bridge)) == 0,
            kernel_terminate_calls=terminate_ids(fake_kernel) == [],
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# 2026-11-03（模块0-20261103-04）：核 ses_* → Cherry 会话 id 映射接入
# ---------------------------------------------------------------------------


def _write_agents_db(run_dir: Path, rows) -> Path:
    path = run_dir / "agents.db"
    con = sqlite3.connect(str(path))
    try:
        con.execute(
            "CREATE TABLE sessions ("
            "id TEXT PRIMARY KEY NOT NULL, "
            "agent_session_id TEXT DEFAULT '', "
            "parent_session_id TEXT, "
            "updated_at TEXT)"
        )
        for cherry_id, kernel_id, parent_id in rows:
            con.execute(
                "INSERT INTO sessions (id, agent_session_id, parent_session_id, updated_at) "
                "VALUES (?, ?, ?, ?)",
                (cherry_id, kernel_id, parent_id, "2026-11-03T00:00:00.000Z"),
            )
        con.commit()
    finally:
        con.close()
    return path


def test_main_action_uses_mapped_cherry_session_id(
    fake_kernel, fake_bridge, fake_main_action
):
    """映射命中：主行动收到 Cherry 目标/父会话 id，record 回流并可求值归因。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    run_dir = _main_action_run_dir("E-m8-mapped")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)
    db = _write_agents_db(
        run_dir,
        [
            ("session_root", "ses_root", None),
            ("session_child", "ses_child", "session_root"),
        ],
    )
    record = {
        "frameId": "trm_f34_map_0001",
        "targetSessionId": "session_child",
        "parentSessionId": "session_root",
        "actor": "human",
        "state": "cancelled",
        "cause": "human_terminated",
        "confirmedAt": "2026-11-03T00:00:01.000Z",
    }
    fake_main_action.terminate_response = {
        "ok": True,
        "result": {"ok": True, "state": "cancelled", "scope": "subtree", "record": record},
    }

    def on_terminate(payload):
        with fake_kernel.lock:
            fake_kernel.status.pop("ses_child", None)
            fake_kernel.status.pop("ses_root", None)

    fake_main_action.on_terminate = on_terminate
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
        agents_db_paths=[str(db)],
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "main_action_ok"
                for event in read_events(Path(guard.config.events_path))
            ),
        )
        red_green(
            "E-m8 main action confirmed via mapped ids",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        calls = main_action_terminate_calls(fake_main_action)
        red_green(
            "E-m8 main action sessionId is Cherry id",
            calls[0].get("sessionId") if calls else None,
            "session_child",
            "ses_child",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m8 main action actor is Cherry parent id",
            calls[0].get("actorSessionId") if calls else None,
            "session_root",
            "ses_root",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        attempts = events_of(events, "main_action_attempt")
        red_green(
            "E-m8 attempt carries mapping source",
            attempts[-1].get("mappingSource") if attempts else None,
            str(db),
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m8 no mapping_missing event",
            len(events_of(events, "main_action_mapping_missing")),
            0,
            1,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        terminated = [
            event
            for event in events
            if event.get("kind") == "arbitration"
            and event.get("status") == "terminated"
        ]
        terminal = ((terminated[-1].get("result") or {}).get("terminal") or {}) if terminated else {}
        red_green(
            "E-m8 terminal target is Cherry id",
            terminal.get("targetSessionId"),
            "session_child",
            "ses_child",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m8 terminal attribution guard/failed/arbitrated",
            (terminal.get("actor"), terminal.get("state"), terminal.get("cause")),
            ("guard", "failed", "arbitrated"),
            ("human", "cancelled", "human_terminated"),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m8",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            mapped_session_id=(calls[0].get("sessionId") if calls else None)
            == "session_child",
            mapped_actor_id=(calls[0].get("actorSessionId") if calls else None)
            == "session_root",
            kernel_terminate_calls=terminate_ids(fake_kernel) == [],
            terminal_frame=terminal.get("frameId") == record["frameId"],
        )
    finally:
        guard._stop_stream()


def test_main_action_mapping_missing_is_honest(
    fake_kernel, fake_bridge, fake_main_action
):
    """映射失败：跳过主行动、核直连兜底、recordAbsent/parentState=unknown、登记 mapping_missing。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    run_dir = _main_action_run_dir("E-m9-mapping-missing")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)
    db = _write_agents_db(run_dir, [("session_other", "ses_other", None)])
    fake_kernel.terminate_effect = "no_notify"
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
        agents_db_paths=[str(db)],
    )
    try:
        hit = run_until(guard, lambda: len(terminate_ids(fake_kernel)) > 0)
        red_green(
            "E-m9 kernel fallback still terminates",
            hit,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m9 main action skipped on mapping missing",
            main_action_terminate_calls(fake_main_action),
            [],
            [{"sessionId": "ses_child"}],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        mapping_events = events_of(events, "main_action_mapping_missing")
        red_green(
            "E-m9 mapping_missing registered",
            len(mapping_events),
            1,
            0,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m9 mapping reason honest",
            mapping_events[0].get("mappingReason") if mapping_events else None,
            "mapping_missing:not_found",
            None,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        skipped = events_of(events, "parent_notification_skipped")
        red_green(
            "E-m9 parent projection recordAbsent",
            skipped[-1].get("recordAbsent") if skipped else None,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m9 parent projection parentState unknown",
            skipped[-1].get("parentState") if skipped else None,
            "unknown",
            "cancelled",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m9 parent projection mappingMissing",
            skipped[-1].get("mappingMissing") if skipped else None,
            True,
            False,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m9 zero parent prompt calls",
            main_action_parent_calls(fake_main_action),
            [],
            [{"parentSessionId": "ses_root"}],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        terminated = [
            event
            for event in events
            if event.get("kind") == "arbitration"
            and event.get("status") == "terminated"
        ]
        result = terminated[-1].get("result") or {} if terminated else {}
        red_green(
            "E-m9 result honest mapping fields",
            (
                result.get("mappingMissing"),
                result.get("recordAbsent"),
                result.get("parentState"),
                result.get("honestPath"),
            ),
            (True, True, "unknown", "mapping_missing"),
            (False, False, "cancelled", None),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m9",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            kernel_terminate_calls=terminate_ids(fake_kernel) == ["ses_child"],
            main_action_calls=len(main_action_terminate_calls(fake_main_action)) == 0,
            mapping_missing=len(mapping_events) == 1,
            parent_prompt_zero=len(main_action_parent_calls(fake_main_action)) == 0,
        )
    finally:
        guard._stop_stream()


def test_main_action_unconfigured_mapping_keeps_legacy_kernel_ids(
    fake_kernel, fake_bridge, fake_main_action
):
    """未配置映射源：保持既有行为（核 id 直传），不产生 mapping 事件。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    run_dir = _main_action_run_dir("E-m10-legacy-ids")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)

    def on_terminate(payload):
        with fake_kernel.lock:
            fake_kernel.status.pop("ses_child", None)
            fake_kernel.status.pop("ses_root", None)

    fake_main_action.on_terminate = on_terminate
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "main_action_ok"
                for event in read_events(Path(guard.config.events_path))
            ),
        )
        calls = main_action_terminate_calls(fake_main_action)
        red_green(
            "E-m10 legacy path confirmed",
            (hit, calls[0].get("sessionId") if calls else None),
            (True, "ses_child"),
            (False, "session_child"),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        events = read_events(Path(guard.config.events_path))
        red_green(
            "E-m10 no mapping events when unconfigured",
            (
                len(events_of(events, "main_action_mapping_missing")),
                len(events_of(events, "main_action_attempt")),
            ),
            (0, 1),
            (1, 0),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# f34 T3-4 / T3-1（2026-11-03）：驱动源标记 + 逐层终止计量
# ---------------------------------------------------------------------------


def test_main_action_terminate_payload_declares_guard_driver(
    fake_kernel, fake_bridge, fake_main_action
):
    """T3-4：守卫 → 主进程 `/terminate` 必须显式声明 `driver="guard"`。

    主进程据此构造 `guard/failed/arbitrated` 的权威 TerminalRecord；缺省（human）
    路径不带该键，保持既有语义。
    """
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    run_dir = _main_action_run_dir("E-m11-driver-guard")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)

    def on_terminate(payload):
        with fake_kernel.lock:
            fake_kernel.status.pop("ses_child", None)
            fake_kernel.status.pop("ses_root", None)

    fake_main_action.on_terminate = on_terminate
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "main_action_ok"
                for event in read_events(Path(guard.config.events_path))
            ),
        )
        calls = main_action_terminate_calls(fake_main_action)
        red_green(
            "E-m11 guard driver declared on terminate payload",
            (hit, calls[0].get("driver") if calls else None),
            (True, e_guard.GUARD_DRIVER),
            (False, None),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m11",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            main_action_called=len(calls) == 1,
            driver_guard=(calls[0].get("driver") == "guard") if calls else False,
            kernel_direct_terminate=terminate_ids(fake_kernel) == [],
        )
    finally:
        guard._stop_stream()


def test_guard_attributed_record_yields_mismatch_false(
    fake_kernel, fake_bridge, fake_main_action
):
    """T3-4：真实 record 已是 guard 归因时，守卫投影与 record 同值 ⇒ mismatch=False。"""
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    record = {
        "frameId": "trm_t3_4_guard",
        "idempotencyKey": "term:ses_child:t3-4",
        "targetSessionId": "ses_child",
        "parentSessionId": "ses_root",
        "scope": "subtree",
        "affected": [],
        "actor": "guard",
        "state": "failed",
        "cause": "arbitrated",
        "requestedAt": "2026-11-03T14:00:00.000Z",
        "confirmedAt": "2026-11-03T14:00:01.000Z",
        "evidence": [
            {"kind": "action_receipt", "id": "act:trm_t3_4_guard", "source": "main",
             "at": "2026-11-03T14:00:00.000Z"},
            {"kind": "idle_confirm", "id": "idle:ses_child:1", "source": "kernel",
             "at": "2026-11-03T14:00:01.000Z"},
        ],
        "note": None,
        "tags": [],
        "reasonCode": None,
    }
    fake_main_action.terminate_response = {
        "ok": True,
        "result": {"ok": True, "state": "failed", "scope": "subtree", "record": record},
    }
    run_dir = _main_action_run_dir("E-m12-mismatch-false")
    sidecar = _write_main_action_sidecar(run_dir, fake_main_action)

    def on_terminate(payload):
        with fake_kernel.lock:
            fake_kernel.status.pop("ses_child", None)
            fake_kernel.status.pop("ses_root", None)

    fake_main_action.on_terminate = on_terminate
    guard = make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        main_action_enabled=True,
        main_action_sidecar_path=str(sidecar),
        main_action_timeout_s=1.0,
    )
    try:
        hit = run_until(
            guard,
            lambda: any(
                event.get("kind") == "arbitration"
                and event.get("status") == "terminated"
                for event in read_events(Path(guard.config.events_path))
            ),
        )
        events = read_events(Path(guard.config.events_path))
        terminated = [
            event
            for event in events
            if event.get("kind") == "arbitration"
            and event.get("status") == "terminated"
        ]
        term = terminated[-1] if terminated else {}
        result = term.get("result") or {}
        attr = result.get("terminalAttribution") or {}
        guard_terminal = result.get("terminal") or {}
        red_green(
            "E-m12 guard record attribution closed set",
            (
                (attr.get("record") or {}).get("actor"),
                (attr.get("record") or {}).get("state"),
                (attr.get("record") or {}).get("cause"),
            ),
            ("guard", "failed", "arbitrated"),
            ("human", "cancelled", "human_terminated"),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m12 mismatch false when record == guard projection",
            attr.get("mismatch"),
            False,
            True,
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "E-m12 guard projection actor/state/cause",
            (
                guard_terminal.get("actor"),
                guard_terminal.get("state"),
                guard_terminal.get("cause"),
            ),
            ("guard", "failed", "arbitrated"),
            ("human", "cancelled", "human_terminated"),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "E-m12",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            terminated_event=bool(term),
            frame_id=guard_terminal.get("frameId") == "trm_t3_4_guard",
            mismatch_present="mismatch" in attr,
            mismatch_false=attr.get("mismatch") is False,
        )
    finally:
        guard._stop_stream()


def _tree_terminated_verdict(events, target_id, sessions):
    return t3_criteria.judge_t3_1(events, target_id, sessions=sessions)


def test_t3_1_target_subtree_layers_reach_target_depth(fake_kernel, fake_bridge):
    """T3-1 严格口径：目标子树（target + 后代）按层去重，层数 >= target_depth。

    链 root(depth0) → mid(1) → target(2) → leaf(3)，全部挂起。
    守卫自最深层起逐层终止（leaf 先、target 后），因此 target 子树内覆盖
    layer 1（leaf）与 layer 0（target）⇒ 2 层 >= depth2。
    同父兄弟的终止（旧 tree-wide 凑数）不计入。
    """
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_mid", "ses_root")
    fake_kernel.add_session("ses_target", "ses_mid")
    fake_kernel.add_session("ses_leaf", "ses_target")
    fake_kernel.add_task_part("ses_root", "ses_mid")
    fake_kernel.add_task_part("ses_mid", "ses_target")
    fake_kernel.add_task_part("ses_target", "ses_leaf")
    run_dir = _run_dir("T3-1-subtree-layers-depth2")
    guard = make_guard(fake_kernel, fake_bridge, run_dir, window_ms=300, grace_ms=100)

    def terminated_events():
        return [
            event
            for event in read_events(Path(guard.config.events_path))
            if event.get("kind") == "arbitration"
            and event.get("status") == "terminated"
        ]

    try:
        run_until(
            guard,
            lambda: {"ses_leaf", "ses_target", "ses_mid"}
            <= {event.get("sessionId") for event in terminated_events()},
            timeout_s=12.0,
        )
        events = terminated_events()
        sessions = fake_kernel.snapshot_sessions()
        verdict = _tree_terminated_verdict(events, "ses_target", sessions)
        red_green(
            "T3-1 target subtree layers >= target depth",
            (verdict.get("ok"), verdict.get("subtree_terminated_layers")),
            (True, 2),
            (False, 1),
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "T3-1 deepest-first (leaf before target)",
            [event.get("sessionId") for event in events][:2],
            ["ses_leaf", "ses_target"],
            ["ses_target", "ses_leaf"],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        red_green(
            "T3-1 ancestor termination is outside target subtree",
            verdict.get("excluded_terminated_session_ids"),
            ["ses_mid"],
            [],
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        )
        selfcheck(
            "T3-1",
            evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
            terminated_event=bool(events),
            target_depth=verdict.get("target_depth") == 2,
            subtree_layers=verdict.get("subtree_terminated_layers") == 2,
            required_min=verdict.get("required_min") == 2,
            kernel_terminate_calls=bool(terminate_ids(fake_kernel)),
        )
    finally:
        guard._stop_stream()


def test_t3_1_tree_wide_sibling_terminations_do_not_pass():
    """反例（旧 artifact 形态）：target + 同父兄弟各 1 条终止。

    tree-wide 计数 = 2（旧口径会判绿），但目标子树仅 target 1 层；
    新口径必须判**不成立**（红先证）。
    """
    sessions = [
        {"id": "ses_root", "parentID": None},
        {"id": "ses_mid", "parentID": "ses_root"},
        {"id": "ses_target", "parentID": "ses_mid"},
        {"id": "ses_sibling", "parentID": "ses_mid"},
        {"id": "ses_c1", "parentID": "ses_target"},
        {"id": "ses_c2", "parentID": "ses_target"},
    ]
    events = [
        {"kind": "arbitration", "status": "terminated", "sessionId": "ses_target"},
        {"kind": "arbitration", "status": "terminated", "sessionId": "ses_sibling"},
    ]
    verdict = t3_criteria.judge_t3_1(events, "ses_target", sessions=sessions)
    red_green(
        "T3-1 rejects tree-wide sibling terminations",
        (verdict.get("ok"), verdict.get("subtree_terminated_layers"), verdict.get("required_min")),
        (False, 1, 2),
        (True, 2, 2),
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
    )
    assert verdict.get("excluded_terminated_session_ids") == ["ses_sibling"]
    selfcheck(
        "T3-1-tree-wide-reject",
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        evaluable=verdict.get("evaluable") is True,
        subtree_ids=sorted(verdict.get("subtree_ids") or [])
        == ["ses_c1", "ses_c2", "ses_target"],
        sibling_excluded=verdict.get("excluded_terminated_session_ids") == ["ses_sibling"],
    )


def test_t3_2_delivered_true_and_zero_deltas():
    """T3-2 新口径：delivered=true + parent/root delta=0 + 零 parent_message 调用。

    `skipped` 仅记录，不参与判定（旧 skipped>=1 口径作废）。
    """
    events = [
        {"kind": "parent_notification", "delivered": True},
        {"kind": "parent_notification_skipped", "delivered": False},
    ]
    verdict = t3_criteria.judge_t3_2(events, parent_delta=0, root_delta=0)
    red_green(
        "T3-2 delivered + zero deltas",
        (verdict.get("ok"), verdict.get("delivered_count"), verdict.get("skipped_count")),
        (True, 1, 1),
        (False, 1, 1),
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
    )
    assert verdict.get("parent_message_calls") == 0
    failed = t3_criteria.judge_t3_2(
        [{"kind": "parent_notification", "delivered": False}],
        parent_delta=0,
        root_delta=0,
    )
    assert failed.get("ok") is False
    skipped_only = t3_criteria.judge_t3_2(
        [{"kind": "parent_notification_skipped", "delivered": False}],
        parent_delta=0,
        root_delta=0,
    )
    assert skipped_only.get("ok") is False
    nonzero = t3_criteria.judge_t3_2(
        [{"kind": "parent_notification", "delivered": True}],
        parent_delta=1,
        root_delta=0,
    )
    assert nonzero.get("ok") is False
    selfcheck(
        "T3-2",
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        skipped_only_not_green=skipped_only.get("ok") is False,
        nonzero_delta_not_green=nonzero.get("ok") is False,
    )


def test_t3_1_per_layer_min_two_evidence():
    """T3-1 严格口径：逐层每层 >= 2 条独立证据（不是子树总数 >= 2）。

    - layer0（target）: arbitration + kernel_terminal + projection = 3；
    - layer1（c1/c2）: 2 会话各 1 面 = 2 ⇒ 两层均达标 ⇒ ok。
    反例：把 layer1 收敛成单会话单面（arbitration=1，kernel/projection=0），
    子树总证据 = 4（>=2）但 layer1 只有 1 条 ⇒ 必须判不成立；
    旧口径（子树终止层数 >= depth）此时仍判绿，正是要排除的「总数凑绿」。
    """
    sessions = [
        {"id": "ses_root", "parentID": None},
        {"id": "ses_mid", "parentID": "ses_root"},
        {"id": "ses_target", "parentID": "ses_mid"},
        {"id": "ses_c1", "parentID": "ses_target"},
        {"id": "ses_c2", "parentID": "ses_target"},
    ]
    events = [
        {"kind": "arbitration", "status": "terminated", "sessionId": "ses_target"},
        {"kind": "arbitration", "status": "terminated", "sessionId": "ses_c1"},
        {"kind": "arbitration", "status": "terminated", "sessionId": "ses_c2"},
    ]
    full_faces = t3_criteria.evidence_faces_from_rows(
        events,
        kernel_terminal_ids=("ses_target", "ses_c1", "ses_c2"),
        projection_ids=("ses_target",),
    )
    verdict = t3_criteria.judge_t3_1_layered(
        events, "ses_target", sessions=sessions, evidence_faces=full_faces
    )
    red_green(
        "T3-1 per-layer >=2 evidence (full)",
        (verdict.get("ok"), [row["evidence_total"] for row in verdict.get("layers") or []]),
        (True, [3, 4]),
        (False, [3, 4]),
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
    )

    thin_events = [
        {"kind": "arbitration", "status": "terminated", "sessionId": "ses_target"},
        {"kind": "arbitration", "status": "terminated", "sessionId": "ses_c1"},
    ]
    thin_faces = t3_criteria.evidence_faces_from_rows(
        thin_events,
        kernel_terminal_ids=("ses_target",),
        projection_ids=("ses_target",),
    )
    thin = t3_criteria.judge_t3_1_layered(
        thin_events, "ses_target", sessions=sessions, evidence_faces=thin_faces
    )
    totals = [row["evidence_total"] for row in thin.get("layers") or []]
    red_green(
        "T3-1 total=4 but layer1=1 must not pass",
        (thin.get("ok"), totals, thin.get("under_min_layers"), thin.get("legacy", {}).get("ok")),
        (False, [3, 1], [1], True),
        (True, [3, 1], [1], True),
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
    )
    selfcheck(
        "T3-1-per-layer",
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        required_layers=verdict.get("required_layers") == [0, 1],
        target_resolved=all(
            row.get("sessions") for row in verdict.get("layers") or []
        ),
        evidence_sources_present=(
            (full_faces.get("arbitration") and full_faces.get("kernel_terminal")
             and full_faces.get("projection")) is not None
        ),
    )


def test_t3_2_fallback_bare_parent_message_rejected():
    """T3-2 严格口径：delivered + 零裸父消息；fallback 不得顶替。

    `parent_notification_fallback` 出现（即走旧「裸父消息」通道）⇒ 判不成立，
    即使 delivered=true 且双 delta=0。`forbid_fallback=False` 仅作对照。
    """
    clean = [{"kind": "parent_notification", "delivered": True}]
    ok = t3_criteria.judge_t3_2(clean, parent_delta=0, root_delta=0)
    red_green(
        "T3-2 delivered + zero bare parent message",
        (ok.get("ok"), ok.get("fallback_count"), ok.get("parent_message_calls")),
        (True, 0, 0),
        (False, 0, 0),
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
    )

    fallback = clean + [
        {"kind": "parent_notification_fallback", "delivered": True, "via": "parent_prompt"},
        {"kind": "main_action_attempt", "action": "parent_message"},
    ]
    bad = t3_criteria.judge_t3_2(fallback, parent_delta=0, root_delta=0)
    red_green(
        "T3-2 fallback bare-parent-message is rejected",
        (bad.get("ok"), bad.get("fallback_gate"), bad.get("fallback_count"),
         bad.get("parent_message_calls")),
        (False, False, 1, 1),
        (True, False, 1, 1),
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
    )
    lenient = t3_criteria.judge_t3_2(
        clean + [{"kind": "parent_notification_fallback", "delivered": True}],
        parent_delta=0,
        root_delta=0,
        forbid_fallback=False,
    )
    assert lenient.get("ok") is True, "gate must be the discriminator (forbid_fallback=False)"
    selfcheck(
        "T3-2-fallback-gate",
        evidence_dir=MAIN_ACTION_EVIDENCE_DIR,
        clean_green=ok.get("ok") is True,
        fallback_rejected=bad.get("ok") is False,
        gate_is_discriminator=lenient.get("ok") is True,
    )


# ---------------------------------------------------------------------------
# E-INV：inventory 预算按 eureka 作用域计量（raw 超限不整 tick 报废）
# ---------------------------------------------------------------------------


def test_eureka_inventory_raw_over_budget_scoped_tree_still_paces(
    fake_kernel, fake_bridge, tmp_path
):
    """全量 522 > 500，但 eureka 树只有 2 条 -> 不降级、正常识别 eureka 根。"""
    fake_kernel.add_session("ses_root", status="idle", agent="eureka")
    fake_kernel.add_session("ses_child", "ses_root", status="idle", agent="eureka")
    for i in range(520):
        fake_kernel.add_session("ses_other_%d" % i, status="idle", agent="other")
    run_dir = _run_dir("E-inv-raw-over")
    guard = make_guard(fake_kernel, fake_bridge, run_dir, max_sessions=500)
    try:
        guard.tick()
        red_green("E-INV raw total", guard._inventory_status["inventoryTotal"] > 500, True, False)
        red_green("E-INV scoped count", guard._inventory_status["scopedCount"], 2, 522)
        red_green("E-INV not degraded", guard._inventory_status["degraded"], False, True)
        red_green("E-INV eureka root", sorted(guard.eureka_root_ids), ["ses_root"], [])
        selfcheck("E-INV-raw", observed_scope=True, not_degraded=True)
    finally:
        guard._stop_stream()


def test_eureka_inventory_eureka_scope_over_budget_suppresses_terminate(
    fake_kernel, fake_bridge, tmp_path
):
    """降级且目标子树不可读（子 c1 未入 registry）-> 不终止（fail-closed）+ 显式告警。"""
    fake_kernel.add_session("ses_root", status="busy", agent="eureka")
    fake_kernel.add_session("ses_c0", "ses_root", status="busy", agent="eureka")
    fake_kernel.add_session("ses_c1", "ses_c0", status="busy", agent="eureka")
    fake_kernel.add_session("ses_c2", "ses_root", status="busy", agent="eureka")
    run_dir = _run_dir("E-inv-scope-over")
    # ingested subset = [root, c0]; c0's full subtree also has c1 (unreadable).
    guard = make_guard(fake_kernel, fake_bridge, run_dir, max_sessions=2)
    try:
        suppressed = run_until(
            guard,
            lambda: any(
                e.get("kind") == "inventory_over_budget"
                and e.get("action") == "suppress_terminate"
                for e in read_events(Path(guard.config.events_path))
            ),
            timeout_s=6.0,
        )
        red_green("E-INV suppress event", suppressed, True, False)
        red_green("E-INV no kill", len(fake_kernel.terminate_calls), 0, 1)
        red_green("E-INV degraded", guard._inventory_status["degraded"], True, False)
        selfcheck("E-INV-over", suppressed=True, no_kill=True, degraded=True)
    finally:
        guard._stop_stream()


def test_eureka_inventory_degraded_still_paces_fully_readable_subtree(
    fake_kernel, fake_bridge, tmp_path
):
    """降级但目标子树完全可读（leaf 无未读子）-> 允许终止/起搏（不整片抑制）。

    eureka 树 4 > max_sessions=2 -> degraded；但 leaf 子树仅含自身且在 registry，
    故其终止（及后续根起搏链）不被误抑制。
    """
    fake_kernel.add_session("ses_root", status="busy", agent="eureka")
    fake_kernel.add_session("ses_leaf", "ses_root", status="busy", agent="eureka")
    fake_kernel.add_session("ses_big", status="busy", agent="eureka")
    fake_kernel.add_session("ses_bigchild", "ses_big", status="busy", agent="eureka")
    run_dir = _run_dir("E-inv-readable")
    # ingested subset = [root, leaf]; leaf subtree fully readable, big subtree not.
    guard = make_guard(fake_kernel, fake_bridge, run_dir, max_sessions=2)
    try:
        killed = run_until(
            guard,
            lambda: len(fake_kernel.terminate_calls) > 0,
            timeout_s=6.0,
        )
        red_green("E-INV readable kill happens", killed, True, False)
        red_green(
            "E-INV readable target is leaf",
            fake_kernel.terminate_calls[-1]["sessionId"] if fake_kernel.terminate_calls else None,
            "ses_leaf",
            None,
        )
        red_green("E-INV readable degraded", guard._inventory_status["degraded"], True, False)
        events = read_events(Path(guard.config.events_path))
        red_green(
            "E-INV readable no suppress",
            any(
                e.get("kind") == "inventory_over_budget"
                and e.get("action") == "suppress_terminate"
                for e in events
            ),
            False,
            True,
        )
        selfcheck("E-INV-readable", killed=True, degraded=True, not_suppressed=True)
    finally:
        guard._stop_stream()
