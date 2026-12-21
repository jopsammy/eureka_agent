# -*- coding: utf-8 -*-
"""F34-D 集成测试（通道 A）：本地 fake HTTP/SSE 核 + fake lease，不触真实核/dev。

覆盖：冻结触发 / 活跃长任务不触发 / 仲裁注入不计活动 / 终止失败降级 /
父任务通知 / 检测器 heartbeat 新鲜度 / per-task hangWindow / launcher 无窗旗标。
每案红先证 + 器械自检证据 → `test_reports/f34/f34d/`。
"""

from __future__ import annotations

import json
import os
import queue
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_hang_guard as guard_mod  # noqa: E402
import f34_hang_guard_standalone as launcher  # noqa: E402
from test_f34_hang_guard_logic import EVIDENCE_DIR, red_green, selfcheck  # noqa: E402

RUNS_DIR = EVIDENCE_DIR / "runs"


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
        self.terminate_effect = "idle"       # idle | stay_busy | error
        self.fail_paths = set()
        self.sse_queue: "queue.Queue[dict]" = queue.Queue()
        self.sse_connections = 0
        self.request_paths = []
        self.stopping = False
        self.base_url = ""

    def add_session(self, session_id: str, parent: str | None = None, status: str = "busy") -> None:
        with self.lock:
            self.sessions[session_id] = {
                "id": session_id,
                "parentID": parent,
                "projectID": "proj",
                "agent": "eureka",
                "location": {"directory": guard_mod.WORKSPACE_ROOT},
                "time": {"created": 0, "updated": 0},
                "title": session_id,
            }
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

    def add_task_part(self, parent_id: str, child_id: str, *, hang_window: int | None = None) -> None:
        with self.lock:
            part = {
                "type": "tool",
                "tool": "task",
                "state": {
                    "status": "running",
                    "metadata": {"sessionId": child_id, "parentSessionId": parent_id},
                    "input": ({"hangWindow": hang_window} if hang_window is not None else {}),
                },
            }
            self.messages.setdefault(parent_id, []).append({"info": {"id": "msg_task"}, "parts": [part]})

    def _attach_cancel_reason(self, session_id: str, reason: dict) -> None:
        with self.lock:
            for messages in self.messages.values():
                for message in messages:
                    for part in message.get("parts", []):
                        if not isinstance(part, dict) or part.get("type") != "tool":
                            continue
                        state = part.get("state") if isinstance(part.get("state"), dict) else {}
                        metadata = state.get("metadata") if isinstance(state.get("metadata"), dict) else {}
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
        next_heartbeat = time.monotonic() + 0.2
        try:
            while not state.stopping:
                wrote = False
                try:
                    event = state.sse_queue.get(timeout=0.05)
                    payload = json.dumps(event, ensure_ascii=False)
                    self.wfile.write(("data: %s\n\n" % payload).encode("utf-8"))
                    self.wfile.flush()
                    wrote = True
                except queue.Empty:
                    pass
                if time.monotonic() >= next_heartbeat:
                    self.wfile.write(b'data: {"type":"server.heartbeat","properties":{}}\n\n')
                    self.wfile.flush()
                    next_heartbeat = time.monotonic() + 0.2
                    wrote = True
                if not wrote:
                    continue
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
        if effect == "idle":
            with state.lock:
                state.status.pop(sid, None)
                for child in state.sessions.values():
                    if child.get("parentID") == sid:
                        state.status.pop(child["id"], None)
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


@pytest.fixture
def fake_kernel():
    state = FakeKernelState()
    handler = type("FakeKernelHandlerInstance", (FakeKernelHandler,), {"state": state})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    state.base_url = "http://127.0.0.1:%d" % server.server_address[1]
    try:
        yield state
    finally:
        state.stopping = True
        server.shutdown()
        server.server_close()


def _run_dir(case: str) -> Path:
    path = RUNS_DIR / ("%s_%d" % (case, int(time.time() * 1000)))
    path.mkdir(parents=True, exist_ok=True)
    return path


def make_guard(fake_kernel: FakeKernelState, run_dir: Path, **overrides):
    lease_path = run_dir / "kernel_instance.json"
    lease = {
        "state": "ready",
        "actualPort": int(urlparse(fake_kernel.base_url).port),
        "kernelHost": "127.0.0.1",
        "kernelBaseUrl": fake_kernel.base_url,
        "leaseId": "lease-f34d-test",
    }
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    values = dict(
        lease_path=str(lease_path),
        events_path=str(run_dir / "events.jsonl"),
        heartbeat_path=str(run_dir / "heartbeat.json"),
        pidfile_path=str(run_dir / "guard.pid"),
        log_path=str(run_dir / "guard.log"),
        window_ms=400,
        tick_ms=100,
        grace_ms=100,
        confirm_ms=500,
        stale_factor=3,
        stream_mode=True,
        require_stream=True,
        scope_directory=None,
        long_active_alert_ms=10_000_000,
        long_active_alert_repeat_ms=10_000_000,
        verify_parent_notification=True,
    )
    values.update(overrides)
    config = guard_mod.Config(**values)
    guard = guard_mod.HangGuard(
        config,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
        death_evidence_provider=lambda: "test_independent_death_evidence",
    )
    return guard


def run_until(guard, predicate, timeout_s=5.0):
    start = time.monotonic()
    while time.monotonic() - start < timeout_s:
        guard.tick()
        if predicate():
            return True
        time.sleep(guard.config.tick_ms / 1000.0)
    return False


def read_events(path: Path):
    if not path.exists():
        return []
    out = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def _paths(state):
    with state.lock:
        return list(state.request_paths)


# ---------------------------------------------------------------------------
# 集成 1：冻结子会话 -> 终止 + 父通知 + 审计
# ---------------------------------------------------------------------------


def test_integration_frozen_child_terminates_and_notifies_parent(fake_kernel):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    run_dir = _run_dir("I-frozen")
    guard = make_guard(fake_kernel, run_dir)
    try:
        hit = run_until(guard, lambda: len(fake_kernel.terminate_calls) > 0, timeout_s=5.0)
        red_green("I-frozen termination happened", hit, True, False)
        red_green(
            "I-frozen target is deepest child",
            fake_kernel.terminate_calls[-1]["sessionId"] if fake_kernel.terminate_calls else None,
            "ses_child",
            "ses_root",
        )
        red_green(
            "I-frozen terminate mode",
            fake_kernel.terminate_calls[-1]["payload"].get("mode") if fake_kernel.terminate_calls else None,
            "subtree",
            "self",
        )
        events = read_events(Path(guard.config.events_path))
        final = [e for e in events if e.get("kind") == "arbitration" and e.get("status") == "terminated"]
        notifications = [e for e in events if e.get("kind") == "parent_notification"]
        red_green("I-frozen confirmed idle", final[-1]["result"]["confirmed"] if final else None, True, False)
        red_green("I-frozen parent notified", len(notifications), 1, 0)
        red_green("I-frozen delivery verified", notifications[-1]["delivered"] if notifications else None, True, False)
        paths = _paths(fake_kernel)
        selfcheck(
            "I-frozen",
            sse_seen=any(p == ("GET", "/api/event") for p in paths),
            status_seen=any(p == ("GET", "/session/status") for p in paths),
            inventory_seen=any(p == ("GET", "/session") for p in paths),
            awaiting_seen=any(p == ("GET", "/permission") for p in paths) and any(p == ("GET", "/question") for p in paths),
            parent_messages_seen=any(p == ("GET", "/session/ses_root/message") for p in paths),
            children_verified=any(p == ("GET", "/session/ses_child/children") for p in paths),
            terminate_post_seen=any(p == ("POST", "/session/ses_child/terminate") for p in paths),
            sse_connected=fake_kernel.sse_connections > 0,
            frames_consumed=guard.stream_state.snapshot()["frames"] > 0,
            heartbeat_written=Path(guard.config.heartbeat_path).exists(),
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# 集成 2：活跃长任务（真实 SSE delta）不触发
# ---------------------------------------------------------------------------


def test_integration_active_child_stream_is_exempt(fake_kernel):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    stop = threading.Event()

    def emitter():
        while not stop.is_set():
            fake_kernel.emit(
                {"type": "message.part.delta", "properties": {"sessionID": "ses_child", "delta": "tick"}}
            )
            time.sleep(0.08)

    thread = threading.Thread(target=emitter, daemon=True)
    thread.start()
    run_dir = _run_dir("I-active")
    guard = make_guard(fake_kernel, run_dir)
    try:
        run_until(guard, lambda: False, timeout_s=1.6)
        red_green("I-active no termination", len(fake_kernel.terminate_calls), 0, 1)
        red_green("I-active activity observed", guard.stats["activity_events"] > 0, True, False)
        selfcheck(
            "I-active",
            sse_connected=fake_kernel.sse_connections > 0,
            deltas_consumed=guard.stats["activity_events"] > 0,
            child_still_busy=guard.registry.get("ses_child").busy if guard.registry.get("ses_child") else False,
        )
    finally:
        stop.set()
        thread.join(timeout=1.0)
        guard._stop_stream()


# ---------------------------------------------------------------------------
# 集成 3：仲裁注入 / 生命周期事件不计活动（窗口不被重置）
# ---------------------------------------------------------------------------


def test_integration_arbiter_injection_does_not_reset_window(fake_kernel):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    stop = threading.Event()

    def noise_emitter():
        while not stop.is_set():
            fake_kernel.emit(
                {
                    "type": "message.part.updated",
                    "properties": {
                        "sessionID": "ses_child",
                        "part": {"type": "text", "metadata": {"arbiter": True}},
                    },
                }
            )
            fake_kernel.emit({"type": "session.status", "properties": {"sessionID": "ses_child", "status": {"type": "busy"}}})
            fake_kernel.emit({"type": "session.updated", "properties": {"sessionID": "ses_child", "info": {}}})
            fake_kernel.emit(
                {
                    "type": "message.part.updated",
                    "properties": {
                        "sessionID": "ses_child",
                        "part": {
                            "type": "tool",
                            "state": {
                                "status": "error",
                                "metadata": {"cancelReason": {"source": "arbiter"}},
                            },
                        },
                    },
                }
            )
            time.sleep(0.06)

    thread = threading.Thread(target=noise_emitter, daemon=True)
    thread.start()
    run_dir = _run_dir("I-arbiter-noise")
    guard = make_guard(fake_kernel, run_dir)
    try:
        hit = run_until(guard, lambda: len(fake_kernel.terminate_calls) > 0, timeout_s=4.0)
        red_green("I-arbiter noise still terminates frozen child", hit, True, False)
        red_green(
            "I-arbiter noise not counted as activity",
            guard.stats["activity_events"],
            0,
            1,
        )
        selfcheck(
            "I-arbiter-noise",
            noise_frames_seen=guard.stream_state.snapshot()["frames"] > 0,
            terminate_target=fake_kernel.terminate_calls[-1]["sessionId"] == "ses_child" if fake_kernel.terminate_calls else False,
        )
    finally:
        stop.set()
        thread.join(timeout=1.0)
        guard._stop_stream()


# ---------------------------------------------------------------------------
# 集成 4：terminate 失败 -> 降级（不自称成功）
# ---------------------------------------------------------------------------


def test_integration_terminate_failure_degrades(fake_kernel):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")
    fake_kernel.terminate_effect = "error"
    run_dir = _run_dir("I-terminate-error")
    guard = make_guard(fake_kernel, run_dir)
    try:
        hit = run_until(
            guard,
            lambda: any(
                e.get("kind") == "arbitration" and e.get("result", {}).get("escalated")
                for e in read_events(Path(guard.config.events_path))
            ),
            timeout_s=5.0,
        )
        red_green("I-failure degrade event", hit, True, False)
        events = read_events(Path(guard.config.events_path))
        finals = [
            e
            for e in events
            if e.get("kind") == "arbitration" and e.get("result", {}).get("escalated")
        ]
        red_green("I-failure confirmed false", finals[-1]["result"]["confirmed"] if finals else None, False, True)
        red_green(
            "I-failure state unconfirmed",
            finals[-1]["result"]["state"] if finals else None,
            "unconfirmed",
            "idle",
        )
        selfcheck(
            "I-failure",
            terminate_attempted=len(fake_kernel.terminate_calls) >= 1,
            failure_counted=guard.stats["terminate_failures"] >= 1,
            no_success_claim=all("confirmed" not in e.get("result", {}) or not e["result"]["confirmed"] for e in finals),
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# 集成 5：per-task hangWindow（HTTP 端到端 + N7 审计）
# ---------------------------------------------------------------------------


def test_integration_per_task_hang_window_shortens_window(fake_kernel):
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child", hang_window=1500)
    run_dir = _run_dir("I-n7")
    guard = make_guard(fake_kernel, run_dir, window_ms=5000)  # 默认 5s，特批 1.5s（D-3 下限 1000ms）
    try:
        hit = run_until(guard, lambda: len(fake_kernel.terminate_calls) > 0, timeout_s=3.5)
        red_green("I-N7 per-task window triggers before default", hit, True, False)
        events = read_events(Path(guard.config.events_path))
        audits = [e for e in events if e.get("kind") == "n7_audit"]
        red_green("I-N7 audit written", bool(audits), True, False)
        red_green(
            "I-N7 audit window",
            audits[-1].get("hang_window_ms") if audits else None,
            1500,
            5000,
        )
        selfcheck(
            "I-N7",
            child_window=guard.registry["ses_child"].window_ms == 1500,
            terminate_target=fake_kernel.terminate_calls[-1]["sessionId"] == "ses_child",
            audit_source=audits[-1].get("source") == "task-part" if audits else False,
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# 集成 6：heartbeat 新鲜度（fresh -> blind）
# ---------------------------------------------------------------------------


def test_integration_heartbeat_freshness(fake_kernel):
    fake_kernel.add_session("ses_root")
    run_dir = _run_dir("I-freshness")
    guard = make_guard(fake_kernel, run_dir, window_ms=5000)
    try:
        hit = run_until(guard, lambda: Path(guard.config.heartbeat_path).exists(), timeout_s=2.0)
        red_green("I-freshness heartbeat exists", hit, True, False)
        fresh = guard_mod.check_freshness(
            guard.config.heartbeat_path, tick_ms=guard.config.tick_ms, stale_factor=3
        )
        red_green("I-freshness fresh state", fresh["state"], "fresh", "blind")
        stale = guard_mod.check_freshness(
            guard.config.heartbeat_path,
            tick_ms=guard.config.tick_ms,
            stale_factor=3,
            at_ms=guard_mod.now_ms() + guard.config.tick_ms * 4,
        )
        red_green("I-freshness stale -> blind", stale["state"], "blind", "fresh")
        selfcheck(
            "I-freshness",
            age=fresh.get("ageMs") is not None,
            policy="never" in stale.get("policy", "") or "blind" in stale.get("policy", ""),
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# launcher：无窗旗标 / status / stop 精确 PID
# ---------------------------------------------------------------------------


def test_launcher_watch_respawns_then_exhausts(tmp_path):
    import argparse

    args = argparse.Namespace(
        pidfile=str(tmp_path / "guard.pid"),
        heartbeat=str(tmp_path / "heartbeat.json"),
        events=str(tmp_path / "events.jsonl"),
        tick_ms=100,
        stale_factor=3,
        watch_interval_s=0.0,
        watch_miss_threshold=1,
        watch_max_restarts=2,
        watch_deadline_s=10.0,
        watch_max_iterations=10,
        python=sys.executable,
        force=False,
    )
    launches = []

    def fake_launch(forced, *, wait_ready_s=0.0, python=None):
        launches.append({"force": forced.force, "wait": wait_ready_s, "python": python})
        return {"launched": True, "pid": 1000 + len(launches), "force": forced.force}

    exit_code = launcher.watch(
        args,
        status_fn=lambda paths: 2,
        launch_fn=fake_launch,
        sleep_fn=lambda seconds: None,
        monotonic_fn=lambda: 0.0,
    )
    red_green("launcher watch exhausts restart budget", exit_code, 1, 0)
    red_green("launcher watch respawn count", len(launches), 2, 3)
    red_green("launcher watch forces exact-pid replace", all(item["force"] for item in launches), True, False)
    watch_events = read_events(Path(args.events + ".watch.jsonl"))
    selfcheck(
        "launcher-watch",
        respawn_events=len([e for e in watch_events if e.get("kind") == "watch_respawn"]) == 2,
        exhausted=any(e.get("kind") == "watch_exhausted" for e in watch_events),
        no_window_respawn=all(
            launcher.DETACHED_FLAGS & flag
            for flag in (
                launcher.CREATE_NO_WINDOW,
                launcher.DETACHED_PROCESS,
                launcher.CREATE_NEW_PROCESS_GROUP,
            )
        ),
    )


def test_launcher_detached_flags_and_status(tmp_path):
    import argparse

    args = argparse.Namespace(
        lease=str(tmp_path / "lease.json"),
        events=str(tmp_path / "events.jsonl"),
        heartbeat=str(tmp_path / "heartbeat.json"),
        pidfile=str(tmp_path / "guard.pid"),
        log=str(tmp_path / "guard.log"),
        window_ms=900000,
        tick_ms=5000,
        grace_ms=30000,
        confirm_ms=5000,
        root_mode="strict",
        max_root_attempts=42,
        scope_directory=None,
        scope_project_id=None,
        root_session_id=None,
        max_iterations=0,
        deadline_s=0.0,
        rss_limit_mb=1024,
        min_avail_mb=6144,
        no_stream=False,
        allow_missing_stream=False,
        dry_run=False,
    )
    kwargs = launcher.build_detached_popen_kwargs(
        env={"A": "B"}, stdout_handle=None, stderr_handle=None
    )
    flags = kwargs["creationflags"]
    red_green(
        "launcher flags",
        (
            bool(flags & launcher.DETACHED_PROCESS),
            bool(flags & launcher.CREATE_NEW_PROCESS_GROUP),
            bool(flags & launcher.CREATE_NO_WINDOW),
            kwargs["close_fds"],
        ),
        (True, True, True, True),
        (False, False, False, False),
    )
    command = launcher.build_guard_command(args)
    red_green("launcher command points to detector", os.path.basename(command[2]), "f34_hang_guard.py", "kernel_guardian.py")

    # status：heartbeat 新鲜 + pid = 当前进程
    heartbeat = tmp_path / "heartbeat.json"
    heartbeat.write_text(
        json.dumps({"asOfMs": guard_mod.now_ms(), "seq": 1, "pid": os.getpid(), "state": "running"}),
        encoding="utf-8",
    )
    pidfile = tmp_path / "guard.pid"
    pidfile.write_text(json.dumps({"pid": os.getpid()}), encoding="utf-8")
    exit_code = launcher.status(
        {
            "pidfile": str(pidfile),
            "heartbeat": str(heartbeat),
            "tick_ms": 5000,
            "stale_factor": 3,
        },
        json_output=True,
    )
    red_green("launcher status exit", exit_code, 0, 2)

    # stop：pid 不存在 -> 只清理 pidfile，绝不按名杀
    dead_pidfile = tmp_path / "dead.pid"
    dead_pidfile.write_text(json.dumps({"pid": 999_999}), encoding="utf-8")
    before = set(os.listdir(tmp_path))
    exit_code = launcher.stop(str(dead_pidfile), json_output=True)
    red_green("launcher stop dead pid", exit_code, 2, 0)
    selfcheck(
        "launcher",
        no_window_flags=all(
            flags & flag
            for flag in (
                launcher.DETACHED_PROCESS,
                launcher.CREATE_NEW_PROCESS_GROUP,
                launcher.CREATE_NO_WINDOW,
            )
        ),
        stop_dead_pid_exit=exit_code == 2,
        pidfile_removed=not dead_pidfile.exists(),
        no_extra_files=set(os.listdir(tmp_path)) - before == set(),
    )
