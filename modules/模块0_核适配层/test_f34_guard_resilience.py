# -*- coding: utf-8 -*-
"""模块0 观测/守护侧韧性测试（2026-12-15 核读面事故根治批）。

覆盖四条交付（红先证：先写测试跑 RED，再改实现跑 GREEN）：
1. guard 跨 tick 窗口/判决状态持久化（原子写、损坏容错、版本字段、重启不丢）；
2. 崩溃退避（standalone watch + F34GuardSupervisor，injectable clock/sleep）；
3. http.client.IncompleteRead / 截断响应不崩（有界重试/降级 + 响应体上限）；
4. 廉价观测（inventory 节流 + status busy_only + /healthz 优先）。

不触碰真实 test_reports 证据目录：所有路径均落 tmp_path 或隔离 run dir。
"""

from __future__ import annotations

import http.client
import json
import os
import sys
import urllib.error

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_eureka_guard as e_guard  # noqa: E402
import f34_eureka_guard_standalone as e_standalone  # noqa: E402
import f34_guard_supervisor as sup_mod  # noqa: E402
import f34_hang_guard as guard_mod  # noqa: E402


class FakeClock:
    def __init__(self, start_ms: int = 1_000_000) -> None:
        self.t = int(start_ms)

    def now_ms(self) -> int:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += int(max(0.0, float(seconds)) * 1000)

    def advance(self, ms: int) -> None:
        self.t += int(ms)


class CountingClient:
    """最小核面替身：记录调用次数/路径，供窗口解析与节流观测断言。"""

    def __init__(self) -> None:
        self.sessions_rows = []
        self.status_map = {}
        self.messages_map = {}
        self.permissions = []
        self.questions = []
        self._inventory_truncated = False
        self.list_sessions_calls = 0
        self.status_calls = 0
        self.messages_calls = []
        self.raise_on = None

    def status(self):
        self.status_calls += 1
        if self.raise_on == "status":
            raise guard_mod.KernelUnavailable(
                "GET /session/status: IncompleteRead(0 bytes read, 10 more expected)"
            )
        return dict(self.status_map)

    def list_sessions(self):
        self.list_sessions_calls += 1
        if self.raise_on == "list":
            raise guard_mod.KernelUnavailable(
                "GET /session: IncompleteRead(0 bytes read, 10 more expected)"
            )
        return list(self.sessions_rows)

    def pending_permissions(self):
        return list(self.permissions)

    def pending_questions(self):
        return list(self.questions)

    def messages(self, session_id):
        self.messages_calls.append(session_id)
        if self.raise_on == "messages":
            raise guard_mod.KernelUnavailable(
                "GET /session/%s/message: IncompleteRead(0 bytes read, 425150 more expected)"
                % session_id
            )
        return list(self.messages_map.get(session_id, []))

    def children(self, session_id):
        return []


def _cfg(tmp_path, **overrides):
    values = dict(
        lease_path=str(tmp_path / "kernel_instance.json"),
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        window_ms=3000,
        tick_ms=1000,
        grace_ms=200,
        confirm_ms=200,
        stale_factor=3,
        stream_mode=False,
        require_stream=False,
        scope_directory=None,
        long_active_alert_ms=10_000_000,
        long_active_alert_repeat_ms=10_000_000,
        verify_parent_notification=False,
    )
    values.update(overrides)
    return guard_mod.Config(**values)


def _guard(tmp_path, client, clock=None, **overrides):
    clock = clock or FakeClock()
    cfg = _cfg(tmp_path, **overrides)
    guard = guard_mod.HangGuard(
        cfg,
        clock=clock,
        client_factory=lambda base: client,
        probe_fn=lambda host, port, timeout: False,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
    )
    guard._client = client
    return guard, clock, cfg


def _session_row(session_id, parent=None, agent="eureka"):
    return {
        "id": session_id,
        "parentID": parent,
        "projectID": "proj",
        "agent": agent,
        "location": {"directory": "D:/eureka_agent"},
    }


def _task_part_message(parent_id, child_id, hang_window=1500):
    return [
        {
            "info": {"id": "msg_task"},
            "parts": [
                {
                    "type": "tool",
                    "tool": "task",
                    "state": {
                        "metadata": {"sessionId": child_id, "parentSessionId": parent_id},
                        "input": {"hangWindow": hang_window},
                    },
                }
            ],
        }
    ]


def _read_events(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


# ---------------------------------------------------------------------------
# 1) 状态持久化
# ---------------------------------------------------------------------------


def test_state_roundtrip_restores_window_silence_and_attempts(tmp_path):
    client = CountingClient()
    client.sessions_rows = [
        _session_row("ses_root"),
        _session_row("ses_child", "ses_root"),
    ]
    client.status_map = {
        "ses_root": {"type": "busy"},
        "ses_child": {"type": "busy"},
    }
    client.messages_map = {"ses_root": _task_part_message("ses_root", "ses_child", 1500)}
    clock = FakeClock()
    guard, _, cfg = _guard(tmp_path, client, clock)
    guard.refresh_sources(clock.now_ms())
    guard.resolve_windows(clock.now_ms())
    guard.registry["ses_child"].last_activity_ms = clock.now_ms() - 1234
    guard._root_attempts["ses_root"] = 3
    guard._persist_state()

    state_path = guard.state_file_path()
    assert os.path.exists(state_path)
    with open(state_path, "r", encoding="utf-8") as handle:
        doc = json.load(handle)
    assert doc["schemaVersion"] == guard_mod.STATE_SCHEMA_VERSION
    assert doc["kind"] == guard_mod.STATE_KIND
    assert doc["guardKind"] == "f34d"

    # 重启：新进程/新实例，同 state 路径，窗口/静默/重试计数不丢。
    client2 = CountingClient()
    guard2, _, _ = _guard(tmp_path, client2, clock)
    assert guard2._restore_state() is True
    assert "ses_child" in guard2.registry
    entry = guard2.registry["ses_child"]
    assert entry.window_resolved is True
    assert entry.window_ms == 1500
    assert entry.window_source == "task-part"
    assert entry.last_activity_ms == clock.now_ms() - 1234
    assert guard2._root_attempts["ses_root"] == 3
    assert guard2._window_cache["ses_child"][0] == 1500
    assert client2.messages_calls == [], "恢复后不应重读 /message 重置窗口"


def test_state_corrupt_or_wrong_version_is_ignored(tmp_path):
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client)
    state_path = guard.state_file_path()
    with open(state_path, "w", encoding="utf-8") as handle:
        handle.write("{broken json")
    assert guard._restore_state() is False
    assert guard.registry == {}
    assert guard.stats["state_restore_failed"] >= 1

    with open(state_path, "w", encoding="utf-8") as handle:
        json.dump(
            {"schemaVersion": "0.0.1", "kind": guard_mod.STATE_KIND, "guardKind": "f34d"},
            handle,
        )
    assert guard._restore_state() is False
    assert guard.registry == {}


def test_state_write_atomic_leaves_no_tmp_and_has_version(tmp_path):
    client = CountingClient()
    guard, _, _ = _guard(tmp_path, client)
    assert guard._persist_state() is True
    state_path = guard.state_file_path()
    assert os.path.exists(state_path)
    leftovers = [
        name for name in os.listdir(str(tmp_path)) if name.startswith("guard_state.json.")
        and name.endswith(".tmp")
    ]
    assert leftovers == []
    with open(state_path, "r", encoding="utf-8") as handle:
        doc = json.load(handle)
    assert doc.get("schemaVersion") == guard_mod.STATE_SCHEMA_VERSION


def test_eureka_state_restores_root_repacing_attempts(tmp_path):
    cfg = e_guard.EurekaConfig(
        lease_path=str(tmp_path / "kernel_instance.json"),
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        main_action_enabled=False,
        session_mapping_enabled=False,
        stream_mode=False,
        require_stream=False,
    )
    clock = FakeClock()
    client = CountingClient()
    guard = e_guard.EurekaHangGuard(
        cfg,
        clock=clock,
        client_factory=lambda base: client,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
    )
    guard._client = client
    guard._root_repacing_attempts["ses_root"] = 2
    guard._pending_repacing["ses_root"] = {"nextRetryMs": 12345}
    guard._persist_state()

    client2 = CountingClient()
    guard2 = e_guard.EurekaHangGuard(
        cfg,
        clock=clock,
        client_factory=lambda base: client2,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
    )
    guard2._client = client2
    assert guard2._restore_state() is True
    assert guard2._root_repacing_attempts["ses_root"] == 2
    assert guard2._pending_repacing["ses_root"]["nextRetryMs"] == 12345


# ---------------------------------------------------------------------------
# 2) 崩溃退避
# ---------------------------------------------------------------------------


class _Mono:
    def __init__(self) -> None:
        self.t = 0.0

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += max(0.0, float(seconds))


def test_standalone_watch_crash_backoff_grows(tmp_path):
    args = e_standalone.make_args(
        pidfile=str(tmp_path / "eureka_guard.pid"),
        heartbeat=str(tmp_path / "heartbeat.json"),
        events=str(tmp_path / "events.jsonl"),
        log=str(tmp_path / "guard.log"),
        shared_lock=str(tmp_path / "f34_shared.lock"),
        watch_interval_s=0.5,
        watch_miss_threshold=1,
        watch_max_restarts=3,
        watch_max_iterations=30,
        watch_crash_backoff_s=2.0,
        watch_crash_backoff_max_s=8.0,
        no_watch=True,
    )
    paths = e_standalone._paths_from_args(args)
    with open(paths["heartbeat"], "w", encoding="utf-8") as handle:
        json.dump({"pid": 1, "asOfMs": 1, "state": "running"}, handle)
    mono = _Mono()
    launches = []

    def _launch(a, **kw):
        launches.append(mono.now())
        return {"launched": True, "reason": "ready", "pid": 1000 + len(launches)}

    rc = e_standalone.watch(
        args,
        status_fn=lambda paths: 2,
        launch_fn=_launch,
        sleep_fn=mono.sleep,
        monotonic_fn=mono.now,
        avail_probe=lambda: 8000,
    )
    assert rc == 1
    assert len(launches) == 3
    gaps = [launches[i] - launches[i - 1] for i in range(1, len(launches))]
    assert gaps[1] > gaps[0], "崩溃重启间隔必须指数增长（old=%s gaps=%s）" % (launches, gaps)
    assert gaps[0] > args.watch_interval_s, "退避必须大于基础 tick，避免 20s 级联重启"
    events = _read_events(args.events + ".watch.jsonl")
    backoffs = [e for e in events if e.get("kind") == "watch_crash_backoff"]
    assert [e.get("backoffS") for e in backoffs] == [2.0, 4.0, 8.0]
    assert any(e.get("kind") == "watch_exhausted" for e in events)


class _SupClock:
    def __init__(self, t: float = 1000.0) -> None:
        self.t = float(t)

    def __call__(self) -> float:
        return self.t

    def wall_ms(self) -> int:
        return int(self.t * 1000)


def _sup_probe(*, alive=False, fresh=False):
    return {
        "present": False,
        "alive": alive,
        "fresh": fresh,
        "pid": None,
        "pidfile": "x",
        "heartbeat": {},
        "heartbeatPath": "x",
        "freshness": {"state": "fresh" if fresh else "blind"},
        "supervisorPid": None,
        "supervisorAlive": False,
        "supervisorPidfile": "sp",
    }


def test_f34_supervisor_rapid_crash_uses_exponential_backoff(tmp_path):
    clock = _SupClock()
    launches = []

    def _launch(args, **kw):
        launches.append(clock.t)
        return {"launched": True, "reason": "spawned_detached"}

    sup = sup_mod.F34GuardSupervisor(
        paths={
            "pidfile": str(tmp_path / "eureka_guard.pid"),
            "heartbeat": str(tmp_path / "heartbeat.json"),
            "events": str(tmp_path / "events.jsonl"),
            "log": str(tmp_path / "eureka_guard.log"),
            "shared_lock": str(tmp_path / "f34_shared.lock"),
        },
        probe_fn=lambda p: _sup_probe(alive=False, fresh=False),
        launch_fn=_launch,
        now_fn=clock,
        wall_ms_fn=clock.wall_ms,
        retry_base_s=5.0,
        retry_max_s=80.0,
        crash_stable_s=10.0,
    )
    sup.tick(kernel_ready=True)
    assert len(launches) == 1

    clock.t += 5.0  # first check after launch: guard already dead (rapid crash)
    status = sup.tick(kernel_ready=True)
    assert len(launches) == 1, "快速崩溃必须先退避，不得立即重启"
    assert status["lastReason"] == "guard_rapid_crash_backoff"
    assert status["nextAttemptInMs"] == 10_000

    clock.t += 10.0
    sup.tick(kernel_ready=True)
    assert len(launches) == 2

    clock.t += 5.0
    status = sup.tick(kernel_ready=True)
    assert len(launches) == 2
    assert status["nextAttemptInMs"] == 20_000, "连续快速崩溃退避指数增长"
    assert status["consecutiveFailures"] >= 2


# ---------------------------------------------------------------------------
# 3) IncompleteRead / 截断响应
# ---------------------------------------------------------------------------


class _FakeResponse:
    def __init__(self, *, status=200, body=b"", headers=None, error=None):
        self.status = status
        self._body = body
        self.headers = headers or {}
        self._error = error

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self, n=None):
        if self._error is not None:
            raise self._error
        if n is None or n < 0:
            return self._body
        return self._body[:n]


class _FakeOpener:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def open(self, request, timeout=None):
        self.calls += 1
        if not self.responses:
            raise AssertionError("unexpected extra HTTP attempt")
        item = self.responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


def test_incomplete_read_is_bounded_retry_then_unavailable():
    err = http.client.IncompleteRead(b"", 425150)
    opener = _FakeOpener([err, err, _FakeResponse(body=b'{"ok": true}')])
    client = guard_mod.KernelHTTPClient(
        "http://127.0.0.1:9", max_incomplete_retries=2
    )
    client._opener = opener
    assert client.request("GET", "/session/status") == {"ok": True}
    assert opener.calls == 3

    opener2 = _FakeOpener([err, err, err])
    client2 = guard_mod.KernelHTTPClient(
        "http://127.0.0.1:9", max_incomplete_retries=2
    )
    client2._opener = opener2
    with pytest.raises(guard_mod.KernelUnavailable) as excinfo:
        client2.request("GET", "/session/status")
    assert opener2.calls == 3
    assert "IncompleteRead" in str(excinfo.value)


def test_messages_does_not_retry_incomplete_read_and_guard_degrades(tmp_path):
    err = http.client.IncompleteRead(b"", 425150)
    opener = _FakeOpener([err, _FakeResponse(body=b"[]")])
    client = guard_mod.KernelHTTPClient(
        "http://127.0.0.1:9", max_incomplete_retries=5, protocol="opencode"
    )
    client._opener = opener
    with pytest.raises(guard_mod.KernelUnavailable):
        client.messages("ses_parent")
    assert opener.calls == 1, "巨量 /message 不做重试放大，直接降级"

    guard, clock, cfg = _guard(tmp_path, client, FakeClock())
    client._opener = _FakeOpener([err])
    guard.registry["ses_child"] = guard_mod.SessionEntry(
        session_id="ses_child", parent_id="ses_parent", busy=True
    )
    entry = guard.registry["ses_child"]
    assert guard._resolve_window(entry, clock.now_ms()) is False
    assert entry.window_resolved is False
    assert guard.stats["window_resolve_errors"] >= 1
    events = _read_events(cfg.events_path)
    assert any(e.get("kind") == "window_resolve_degraded" for e in events)


def test_response_body_size_limit_enforced():
    body = b'{"a":"' + (b"x" * 5000) + b'"}'
    opener = _FakeOpener([_FakeResponse(body=body)])
    client = guard_mod.KernelHTTPClient(
        "http://127.0.0.1:9", max_response_bytes=512
    )
    client._opener = opener
    with pytest.raises(guard_mod.SourceUnavailable) as excinfo:
        client.request("GET", "/session/ses_x/message")
    assert "large" in str(excinfo.value).lower() or "exceed" in str(excinfo.value).lower()
    assert opener.calls == 1


def test_guard_tick_degrades_undecidable_on_incomplete_read_source(tmp_path):
    client = CountingClient()
    client.sessions_rows = [_session_row("ses_root")]
    client.raise_on = "status"
    guard, clock, _ = _guard(tmp_path, client, FakeClock())
    decision = guard.tick()
    assert decision.kind == "undecidable"
    # 下一 tick 源恢复后继续运行（进程未崩、状态未清零）
    client.raise_on = None
    decision2 = guard.tick()
    assert decision2.kind in ("none", "undecidable")


def test_run_loop_catches_tick_exception_and_continues(tmp_path):
    client = CountingClient()
    clock = FakeClock()
    cfg = _cfg(
        tmp_path,
        max_iterations=2,
        tick_ms=10,
        state_persist=False,
    )
    guard = guard_mod.HangGuard(
        cfg,
        clock=clock,
        client_factory=lambda base: client,
        probe_fn=lambda host, port, timeout: False,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
    )

    def _boom(_at_ms=None):
        raise http.client.IncompleteRead(b"", 425150)

    guard.tick = _boom
    rc = guard.run()
    assert rc == 0
    assert guard.stats["tick_errors"] == 2
    events = _read_events(cfg.events_path)
    assert len([e for e in events if e.get("kind") == "tick_error"]) == 2
    assert any(e.get("kind") == "stopped" for e in events)


# ---------------------------------------------------------------------------
# 4) 廉价观测
# ---------------------------------------------------------------------------


def test_inventory_is_throttled_but_status_every_tick(tmp_path):
    client = CountingClient()
    client.sessions_rows = [_session_row("ses_root")]
    client.status_map = {"ses_root": {"type": "busy"}}
    (tmp_path / "kernel_instance.json").write_text(
        json.dumps(
            {
                "state": "ready",
                "actualPort": 4096,
                "kernelHost": "127.0.0.1",
                "kernelBaseUrl": "http://127.0.0.1:4096",
                "leaseId": "lease-resilience",
            }
        ),
        encoding="utf-8",
    )
    guard, clock, _ = _guard(
        tmp_path,
        client,
        FakeClock(1_000_000),
        tick_ms=1000,
        inventory_refresh_ms=30_000,
    )
    guard.tick(1_000_000)
    guard.tick(1_001_000)
    guard.tick(1_002_000)
    assert client.list_sessions_calls == 1, "inventory 不应每 tick 全量拉取"
    assert client.status_calls == 3, "status(busy_only) 每 tick 观测"
    guard.tick(1_031_000)
    assert client.list_sessions_calls == 2, "到达节流间隔后刷新 inventory"


def test_client_status_uses_busy_only_and_messages_bounded():
    calls = []

    def _request(method, path, **kwargs):
        calls.append((method, path, kwargs))
        if path == "/session/status":
            return {"ses": "busy"}
        return []

    client = guard_mod.KernelHTTPClient("http://127.0.0.1:9")
    client.request = _request
    assert client.status() == {"ses": "busy"}
    assert calls[0][1] == "/session/status"
    assert calls[0][2].get("query") == {"busy_only": "1"}

    client.protocol_requested = "opencode"
    client._protocol_detected = "opencode"
    client.messages("ses_x")
    method, path, kwargs = calls[-1]
    assert path == "/session/ses_x/message"
    assert kwargs.get("retries") == 0
    assert kwargs.get("max_bytes") == client.max_response_bytes
    assert client.healthz() in (True, False)


class _ProbeOpener:
    def __init__(self, responses):
        self.responses = list(responses)
        self.urls = []

    def open(self, url, timeout=None):
        self.urls.append(url)
        item = self.responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        return _FakeResponse(status=item)


def test_default_probe_prefers_healthz_and_falls_back(monkeypatch):
    opener = _ProbeOpener([200])
    monkeypatch.setattr(
        guard_mod.urllib.request, "build_opener", lambda *a, **k: opener
    )
    assert guard_mod.default_canonical_probe("127.0.0.1", 4096, 0.5) is True
    assert len(opener.urls) == 1
    assert opener.urls[0].endswith("/healthz")

    err404 = urllib.error.HTTPError(
        "http://127.0.0.1:4096/healthz", 404, "not found", {}, None
    )
    opener2 = _ProbeOpener([err404, 200])
    monkeypatch.setattr(
        guard_mod.urllib.request, "build_opener", lambda *a, **k: opener2
    )
    assert guard_mod.default_canonical_probe("127.0.0.1", 4096, 0.5) is True
    assert opener2.urls[0].endswith("/healthz")
    assert opener2.urls[1].endswith("/session/status")
