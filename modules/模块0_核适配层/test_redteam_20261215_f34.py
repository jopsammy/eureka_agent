# -*- coding: utf-8 -*-
"""模块0 观测/守护侧红队破坏性测试（2026-12-15 红队剧本 F 节 + 发散）。

对象：f34_hang_guard / f34_eureka_guard / f34_eureka_guard_standalone /
f34_guard_supervisor / f34_eureka_guard_standalone.watch。

约定：
- 本文件只读生产代码；GAP 用例保持 RED（断言失败），留给下一波加固转 GREEN。
- 所有路径落 tmp_path（隔离夹具风格同 test_f34_guard_resilience.py），不写真实证据根。
- 禁用真实 time_wall_grant（其 active_grant 会触碰真实 data/logs 锁文件）。
"""

from __future__ import annotations

import http.client
import json
import os
import socket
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


@pytest.fixture(autouse=True)
def _no_real_time_wall_grant(monkeypatch):
    monkeypatch.setattr(guard_mod, "_load_time_wall_grant", lambda: None)


# ---------------------------------------------------------------------------
# 夹具（隔离 tmp_path）
# ---------------------------------------------------------------------------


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


def _write_lease(tmp_path, lease_id="lease-rt"):
    (tmp_path / "kernel_instance.json").write_text(
        json.dumps(
            {
                "state": "ready",
                "actualPort": 4096,
                "kernelHost": "127.0.0.1",
                "kernelBaseUrl": "http://127.0.0.1:4096",
                "leaseId": lease_id,
            }
        ),
        encoding="utf-8",
    )


def _write_state(path, doc):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(doc, handle, ensure_ascii=False, indent=2)


def _state_doc(guard, *, registry=None, window_cache=None, root_attempts=None,
               terminated=None, extra=None):
    return {
        "schemaVersion": guard_mod.STATE_SCHEMA_VERSION,
        "kind": guard_mod.STATE_KIND,
        "guardKind": guard._state_guard_kind(),
        "savedAtMs": guard.now(),
        "instance": guard._state_instance(),
        "registry": dict(registry or {}),
        "windowCache": dict(window_cache or {}),
        "rootAttempts": dict(root_attempts or {}),
        "terminatedSessions": list(terminated or []),
        "lastTickMs": 0,
        "extra": dict(extra or {}),
    }


def _entry(session_id, **kw):
    return guard_mod.SessionEntry(session_id=session_id, **kw)


def _eureka_cfg(tmp_path, **overrides):
    values = dict(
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
    values.update(overrides)
    return e_guard.EurekaConfig(**values)


def _eureka_guard(tmp_path, clock=None, **overrides):
    clock = clock or FakeClock()
    cfg = _eureka_cfg(tmp_path, **overrides)
    client = CountingClient()
    guard = e_guard.EurekaHangGuard(
        cfg,
        clock=clock,
        client_factory=lambda base: client,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
    )
    guard._client = client
    return guard, clock, cfg


class _Mono:
    def __init__(self) -> None:
        self.t = 0.0

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += max(0.0, float(seconds))


class _SupClock:
    def __init__(self, t: float = 1000.0) -> None:
        self.t = float(t)

    def __call__(self) -> float:
        return self.t

    def wall_ms(self) -> int:
        return int(self.t * 1000)


def _sup_probe(*, alive=False, fresh=False, supervisor_alive=False):
    return {
        "present": False,
        "alive": alive,
        "fresh": fresh,
        "pid": None,
        "pidfile": "x",
        "heartbeat": {},
        "heartbeatPath": "x",
        "freshness": {"state": "fresh" if fresh else "blind"},
        "supervisorPid": None if not supervisor_alive else 555,
        "supervisorAlive": supervisor_alive,
        "supervisorPidfile": "sp",
    }


class _Resp:
    def __init__(self, *, status=200, body=b"", headers=None, error=None):
        self.status = status
        self._body = body
        self.headers = headers or {}
        self._error = error
        self.read_calls = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self, n=None):
        self.read_calls += 1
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


class _ProbeOpener:
    def __init__(self, responses):
        self.responses = list(responses)
        self.urls = []

    def open(self, url, timeout=None):
        self.urls.append(url)
        item = self.responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


# ---------------------------------------------------------------------------
# R-F01 状态文件截断/损坏/版本错/kind 错 → 干净启动不崩
# ---------------------------------------------------------------------------


def test_rf01_corrupt_matrix_clean_start_and_fresh_persist_recovers(tmp_path):
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client)
    state_path = guard.state_file_path()

    bad_docs = [
        "",
        "{broken json",
        '{"schemaVersion": "1.0.0"',  # truncated mid-object
        "[]",
        "null",
        json.dumps({"schemaVersion": "0.0.1", "kind": guard_mod.STATE_KIND, "guardKind": "f34d"}),
        json.dumps({"schemaVersion": guard_mod.STATE_SCHEMA_VERSION, "kind": "other", "guardKind": "f34d"}),
        json.dumps({"schemaVersion": guard_mod.STATE_SCHEMA_VERSION, "kind": guard_mod.STATE_KIND, "guardKind": "f34e"}),
        # 中途条目损坏（缺 sessionId）不得留下半截 registry
        json.dumps(
            {
                "schemaVersion": guard_mod.STATE_SCHEMA_VERSION,
                "kind": guard_mod.STATE_KIND,
                "guardKind": "f34d",
                "instance": guard._state_instance(),
                "registry": {
                    "ses_ok": _entry("ses_ok").to_state_dict(),
                    "bad": {"sessionId": None},
                },
            }
        ),
    ]
    for raw in bad_docs:
        with open(state_path, "w", encoding="utf-8") as handle:
            handle.write(raw)
        assert guard._restore_state() is False, "应拒绝损坏/版本错状态: %r" % raw[:60]
        assert guard.registry == {}
    assert guard.stats["state_restore_failed"] >= len(bad_docs)

    # 失败后新状态仍可正常持久化并恢复（不因旧损坏卡死）
    guard.registry["ses_fresh"] = _entry("ses_fresh", seeded_at_ms=clock.now_ms())
    assert guard._persist_state() is True
    guard2, _, _ = _guard(tmp_path, CountingClient())
    assert guard2._restore_state() is True
    assert "ses_fresh" in guard2.registry


# ---------------------------------------------------------------------------
# R-F02 双 guard 同状态路径 / pidfile 竞争
# ---------------------------------------------------------------------------


def test_rf02_pidfile_live_owner_blocks_and_stale_allows_takeover(tmp_path):
    c = CountingClient()
    guard, clock, cfg = _guard(tmp_path, c)
    live_pid = os.getpid()
    # 活且同 pid 的 fresh heartbeat → 阻挡第二实例
    guard_mod.atomic_write_json(
        cfg.pidfile_path,
        {"pid": live_pid, "startedAtMs": clock.now_ms()},
    )
    guard_mod.atomic_write_json(
        cfg.heartbeat_path,
        {"pid": live_pid, "asOfMs": clock.now_ms(), "state": "running"},
    )
    assert guard._acquire_pidfile() is False
    # stale heartbeat (同 pid 但过期) → 允许接管
    guard_mod.atomic_write_json(
        cfg.heartbeat_path,
        {"pid": live_pid, "asOfMs": clock.now_ms() - 100_000, "state": "running"},
    )
    assert guard._acquire_pidfile() is True
    # release 只删自己 pid 的 pidfile
    guard_mod.atomic_write_json(cfg.pidfile_path, {"pid": 999999999})
    guard._release_pidfile()
    assert os.path.exists(cfg.pidfile_path)


def test_gap_rf02_pidfile_owner_with_different_pid_heartbeat_allows_takeover(tmp_path):
    c = CountingClient()
    guard, clock, cfg = _guard(tmp_path, c)
    # 真实 guard pidfile 含身份字段（heartbeatPath/eventsPath）；模拟 live owner 已落 pidfile
    guard_mod.atomic_write_json(
        cfg.pidfile_path,
        {
            "pid": os.getpid(),
            "startedAtMs": clock.now_ms(),
            "heartbeatPath": cfg.heartbeat_path,
            "eventsPath": cfg.events_path,
        },
    )
    # 旧进程遗留的 heartbeat（不同 pid）在 live guard 首次写 heartbeat 前存在
    guard_mod.atomic_write_json(
        cfg.heartbeat_path,
        {"pid": 424242, "asOfMs": clock.now_ms(), "state": "running"},
    )
    acquired = guard._acquire_pidfile()
    # GAP: 第二个 guard 在首个存活 guard 尚未刷心跳的窗口内拿到 pidfile
    assert acquired is False, (
        "live pidfile owner (pid=%s) was taken over because heartbeat pid differs"
        % os.getpid()
    )


def test_gap_rf02_shared_state_path_cross_guard_kind_clobbers_state(tmp_path):
    shared_state = str(tmp_path / "shared_guard_state.json")
    d_guard, clock, _ = _guard(tmp_path, CountingClient(), state_path=shared_state)
    d_guard._root_attempts["ses_root"] = 3
    assert d_guard._persist_state() is True
    d_restore_payload = {
        "schemaVersion": guard_mod.STATE_SCHEMA_VERSION,
        "kind": guard_mod.STATE_KIND,
        "guardKind": "f34d",
        "instance": d_guard._state_instance(),
        "registry": {},
        "rootAttempts": {"ses_root": 3},
    }

    e_guard_obj, _, _ = _eureka_guard(tmp_path, state_path=shared_state)
    e_guard_obj._root_repacing_attempts["ses_root"] = 2
    assert e_guard_obj._persist_state() is True

    # f34d 旧状态被 f34e 写入覆盖 → f34d 重启时静默丢状态（restore False）
    d2, _, _ = _guard(tmp_path, CountingClient(), state_path=shared_state)
    restored = d2._restore_state()
    # GAP: 同路径双 guard 应隔离（按 guardKind 分文件/命名空间）而非互相覆写
    assert restored is True, (
        "f34d state clobbered by f34e at shared path; rootAttempts expect 3, "
        "payload=%r" % d_restore_payload
    )


# ---------------------------------------------------------------------------
# R-F03 状态文件不可写 / 巨大
# ---------------------------------------------------------------------------


def test_rf03_unwritable_state_path_degrades_without_crash(tmp_path):
    # 目录占位 → os.replace/直写均失败
    dir_state = tmp_path / "state_is_dir"
    dir_state.mkdir()
    guard, clock, cfg = _guard(tmp_path, CountingClient(), state_path=str(dir_state))
    assert guard._persist_state() is False
    assert guard.stats["state_write_failures"] >= 1
    leftovers = [
        n for n in os.listdir(str(tmp_path))
        if n.startswith("state_is_dir.") and n.endswith(".tmp")
    ]
    assert leftovers == []
    # parent 是文件 → makedirs 失败，同样只降级不崩
    blocker = tmp_path / "not_a_dir"
    blocker.write_text("x", encoding="utf-8")
    guard2, _, _ = _guard(
        tmp_path, CountingClient(), events_path=str(tmp_path / "e2.jsonl"),
        state_path=str(blocker / "guard_state.json"),
    )
    assert guard2._persist_state() is False
    # tick 不因状态写失败崩溃
    decision = guard.tick(clock.now_ms())
    assert decision is not None


def test_gap_rf03_state_restore_has_no_size_or_entry_bound(tmp_path):
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client, max_sessions=5)
    registry = {}
    for i in range(200):
        sid = "ses_%03d" % i
        registry[sid] = _entry(sid, seeded_at_ms=1, last_activity_ms=1).to_state_dict()
    terminated = ["ses_term_%03d" % i for i in range(500)]
    doc = _state_doc(guard, registry=registry, terminated=terminated)
    # pad 大字段（~1MB）展示读取无尺寸上限
    doc["padding"] = "x" * (1024 * 1024)
    _write_state(guard.state_file_path(), doc)

    restored_guard, _, _ = _guard(tmp_path, CountingClient(), max_sessions=5)
    assert restored_guard._restore_state() is True
    # GAP: max_sessions 预算在 restore 路径上完全绕过（无界内存/文件体量）
    assert len(restored_guard.registry) <= 5, (
        "restored registry=%d exceeds max_sessions=5"
        % len(restored_guard.registry)
    )


# ---------------------------------------------------------------------------
# R-F04 崩溃退避：快速崩溃循环 + 短暂恢复 + 健康窗边界
# ---------------------------------------------------------------------------


def test_gap_rf04_supervisor_brief_fresh_resets_backoff(tmp_path):
    clock = _SupClock()
    launches = []
    probe = {"alive": False, "fresh": False}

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
        probe_fn=lambda p: _sup_probe(alive=probe["alive"], fresh=probe["fresh"]),
        launch_fn=_launch,
        now_fn=clock,
        wall_ms_fn=clock.wall_ms,
        retry_base_s=5.0,
        retry_max_s=80.0,
        crash_stable_s=10.0,
    )
    sup.tick(kernel_ready=True)  # launch1 @1000
    assert len(launches) == 1

    clock.t += 5.0  # 1005 rapid crash -> backoff 10
    sup.tick(kernel_ready=True)
    assert len(launches) == 1

    clock.t += 10.0  # 1015 launch2
    sup.tick(kernel_ready=True)
    assert len(launches) == 2

    clock.t += 5.0  # 1020 brief fresh heartbeat sample
    probe["alive"] = True
    probe["fresh"] = True
    sup.tick(kernel_ready=True)

    clock.t += 5.0  # 1025 dead again (rapid crash loop continues)
    probe["alive"] = False
    probe["fresh"] = False
    status = sup.tick(kernel_ready=True)
    # GAP: 单次短暂健康样本清空退避/连续失败计数，随后立即重启（无退避增长）
    assert len(launches) == 2, (
        "brief recovery cleared backoff and relaunched immediately: launches=%r status=%r"
        % (launches, status)
    )
    assert status["lastReason"] == "guard_rapid_crash_backoff", status
    assert status["consecutiveFailures"] >= 2, status


def test_gap_rf04_watch_brief_healthy_resets_crash_backoff(tmp_path):
    args = e_standalone.make_args(
        pidfile=str(tmp_path / "eureka_guard.pid"),
        heartbeat=str(tmp_path / "heartbeat.json"),
        events=str(tmp_path / "events.jsonl"),
        log=str(tmp_path / "guard.log"),
        shared_lock=str(tmp_path / "f34_shared.lock"),
        watch_interval_s=0.5,
        watch_miss_threshold=1,
        watch_max_restarts=10,
        watch_max_iterations=7,
        watch_crash_backoff_s=2.0,
        watch_crash_backoff_max_s=8.0,
        no_watch=True,
    )
    paths = e_standalone._paths_from_args(args)
    with open(paths["heartbeat"], "w", encoding="utf-8") as handle:
        json.dump({"pid": 1, "asOfMs": 1, "state": "running"}, handle)
    mono = _Mono()
    seq = [1, 0, 1, 0, 1, 0, 1]  # crash / brief healthy / crash / ...
    counter = {"i": 0}

    def status_fn(_paths):
        idx = min(counter["i"], len(seq) - 1)
        counter["i"] += 1
        return seq[idx]

    launches = []

    def _launch(a, **kw):
        launches.append(mono.now())
        return {"launched": True, "reason": "ready", "pid": 1000 + len(launches)}

    rc = e_standalone.watch(
        args,
        status_fn=status_fn,
        launch_fn=_launch,
        sleep_fn=mono.sleep,
        monotonic_fn=mono.now,
        avail_probe=lambda: 8000,
    )
    assert rc == 0
    events = _read_events(args.events + ".watch.jsonl")
    backoffs = [e.get("backoffS") for e in events if e.get("kind") == "watch_crash_backoff"]
    assert len(backoffs) >= 2, backoffs
    # GAP: 短暂健康把 crash 退避重置回 base=[2.0, 2.0, ...]
    assert backoffs[1] > backoffs[0], "brief healthy reset crash backoff: %r" % backoffs


def test_rf04_supervisor_stale_boundary_uses_wall_clock_and_grace(tmp_path):
    clock = _SupClock()
    probe = {"alive": True, "fresh": False, "sup": True}
    launches = []
    stops = []

    def _launch(args, **kw):
        launches.append(getattr(args, "force", False))
        return {"launched": True, "reason": "spawned_detached"}

    sup = sup_mod.F34GuardSupervisor(
        paths={
            "pidfile": str(tmp_path / "eureka_guard.pid"),
            "heartbeat": str(tmp_path / "heartbeat.json"),
            "events": str(tmp_path / "events.jsonl"),
            "log": str(tmp_path / "eureka_guard.log"),
            "shared_lock": str(tmp_path / "f34_shared.lock"),
        },
        probe_fn=lambda p: _sup_probe(
            alive=probe["alive"], fresh=probe["fresh"],
            supervisor_alive=probe["sup"],
        ),
        launch_fn=_launch,
        stop_fn=lambda paths: stops.append(1) or {"stopped": True},
        now_fn=clock,
        wall_ms_fn=clock.wall_ms,
        retry_base_s=5.0,
        retry_max_s=80.0,
        stale_force_after_ms=4000,
        crash_stable_s=10.0,
    )
    # t=1000 → wall 1_000_000
    s1 = sup.tick(kernel_ready=True)
    assert s1["lastReason"] == "heartbeat_stale" and not stops
    clock.t += 3.0  # stale_for 3000 < 4000
    s2 = sup.tick(kernel_ready=True)
    assert s2["lastReason"] == "heartbeat_stale" and not stops
    clock.t += 1.0  # stale_for 4000 == boundary, but supervisor alive → still wait
    s3 = sup.tick(kernel_ready=True)
    assert s3["lastReason"] == "heartbeat_stale" and not stops
    # supervisor 不在 → 越过边界后强制 stop + force launch
    probe["sup"] = False
    clock.t += 5.0
    sup.tick(kernel_ready=True)
    assert stops and launches and launches[-1] is True


# ---------------------------------------------------------------------------
# R-F05 每 tick IncompleteRead：不崩 / 有界成本 / degrade 限频
# ---------------------------------------------------------------------------


def test_rf05_get_retry_bounded_and_window_degrade_rate_limited(tmp_path):
    err = http.client.IncompleteRead(b"", 425150)
    opener = _FakeOpener([err, err, err])
    client = guard_mod.KernelHTTPClient("http://127.0.0.1:9")  # default retries=1
    client._opener = opener
    with pytest.raises(guard_mod.KernelUnavailable):
        client.request("GET", "/session/status")
    assert opener.calls == 2, "default GET IncompleteRead retry bounded to 1+1"

    # /message 0 retry
    opener_m = _FakeOpener([err, _Resp(body=b"[]")])
    client_m = guard_mod.KernelHTTPClient("http://127.0.0.1:9", protocol="opencode")
    client_m._opener = opener_m
    with pytest.raises(guard_mod.KernelUnavailable):
        client_m.messages("ses_x")
    assert opener_m.calls == 1

    # window_resolve_degraded 60s 限频（per session）
    c = CountingClient()
    c.raise_on = "messages"
    guard, clock, cfg = _guard(tmp_path, c)
    entry = _entry("ses_child", parent_id="ses_parent", busy=True)
    t0 = clock.now_ms()
    assert guard._resolve_window(entry, t0) is False
    assert guard._resolve_window(entry, t0 + 1_000) is False
    assert guard._resolve_window(entry, t0 + 59_999) is False
    events = _read_events(cfg.events_path)
    deg = [e for e in events if e.get("kind") == "window_resolve_degraded"]
    assert len(deg) == 1, deg
    assert guard._resolve_window(entry, t0 + 60_000) is False
    events = _read_events(cfg.events_path)
    deg = [e for e in events if e.get("kind") == "window_resolve_degraded"]
    assert len(deg) == 2, deg


def test_gap_rf05_source_unavailable_undecidable_event_not_rate_limited(tmp_path):
    client = CountingClient()
    client.sessions_rows = [_session_row("ses_root")]
    client.raise_on = "status"
    guard, clock, cfg = _guard(tmp_path, client)
    _write_lease(tmp_path)
    base = clock.now_ms()
    for i in range(10):
        decision = guard.tick(base + i * 1000)
        assert decision.kind == "undecidable"
    events = _read_events(cfg.events_path)
    undecidable = [e for e in events if e.get("kind") == "undecidable"]
    # GAP: 持久源故障每 tick 追加一条 undecidable（无去重/限频，事件日志无界增长）
    assert len(undecidable) <= 2, (
        "undecidable degrade event emitted %d times in 10 ticks" % len(undecidable)
    )


# ---------------------------------------------------------------------------
# R-F06 /message 超大 / 慢读 / 截断
# ---------------------------------------------------------------------------


def test_rf06_content_length_and_body_over_8mb_rejected_without_retry():
    # Content-Length 超过默认 8MB 上限 → 不读 body 直接拒
    header_resp = _Resp(status=200, body=b"", headers={"Content-Length": str(8 * 1024 * 1024 + 1)})
    opener = _FakeOpener([header_resp])
    client = guard_mod.KernelHTTPClient("http://127.0.0.1:9", protocol="opencode")
    client._opener = opener
    with pytest.raises(guard_mod.SourceUnavailable) as excinfo:
        client.messages("ses_parent")
    assert "large" in str(excinfo.value).lower() or "exceed" in str(excinfo.value).lower()
    assert header_resp.read_calls == 0
    assert opener.calls == 1

    # 无 Content-Length 的流式超大 body → read(limit+1) 检测并拒
    big_resp = _Resp(status=200, body=b"[" + b"0," * 3000 + b"0]")
    opener2 = _FakeOpener([big_resp])
    client2 = guard_mod.KernelHTTPClient(
        "http://127.0.0.1:9", protocol="opencode", max_response_bytes=4096
    )
    client2._opener = opener2
    with pytest.raises(guard_mod.SourceUnavailable):
        client2.messages("ses_parent")
    assert opener2.calls == 1


def test_rf06_slow_read_timeout_no_retry_and_guard_degrades(tmp_path):
    opener = _FakeOpener([socket.timeout("timed out")])
    client = guard_mod.KernelHTTPClient("http://127.0.0.1:9")
    client._opener = opener
    with pytest.raises(guard_mod.KernelUnavailable):
        client.request("GET", "/session/status")
    assert opener.calls == 1, "timeout must not be retried/amplified"

    # guard: status 超时 → undecidable 不崩
    guard, clock, _ = _guard(tmp_path, CountingClient())
    guard._client = None
    guard._endpoint = guard_mod.Endpoint("http://127.0.0.1:9", "lease", 4096, "lease-rt")

    def _factory(base):
        c = guard_mod.KernelHTTPClient("http://127.0.0.1:9")
        c._opener = _FakeOpener([socket.timeout("timed out")])
        return c

    guard.client_factory = _factory
    _write_lease(tmp_path)
    decision = guard.tick(clock.now_ms())
    assert decision.kind == "undecidable"


# ---------------------------------------------------------------------------
# R-F07 /healthz 404/500/垃圾 JSON 与旧核回退
# ---------------------------------------------------------------------------


def test_rf07_probe_404_falls_back_and_500_degrades_and_client_invalid_json(
    tmp_path, monkeypatch
):
    err404 = urllib.error.HTTPError("http://127.0.0.1:4096/healthz", 404, "nf", {}, None)
    opener = _ProbeOpener([err404, _Resp(status=200, body=b"{}")])
    monkeypatch.setattr(guard_mod.urllib.request, "build_opener", lambda *a, **k: opener)
    assert guard_mod.default_canonical_probe("127.0.0.1", 4096, 0.5) is True
    assert opener.urls[0].endswith("/healthz")
    assert opener.urls[1].endswith("/session/status")

    err500 = urllib.error.HTTPError("http://127.0.0.1:4096/healthz", 500, "err", {}, None)
    opener2 = _ProbeOpener([err500])
    monkeypatch.setattr(guard_mod.urllib.request, "build_opener", lambda *a, **k: opener2)
    assert guard_mod.default_canonical_probe("127.0.0.1", 4096, 0.5) is False
    assert len(opener2.urls) == 1, "500 应显式降级而非继续探测"

    # client.healthz: invalid JSON → False; valid JSON → True
    c_bad = guard_mod.KernelHTTPClient("http://127.0.0.1:9")
    c_bad._opener = _FakeOpener([_Resp(status=200, body=b"garbage-not-json")])
    assert c_bad.healthz() is False
    c_ok = guard_mod.KernelHTTPClient("http://127.0.0.1:9")
    c_ok._opener = _FakeOpener([_Resp(status=200, body=b'{"ok": true}')])
    assert c_ok.healthz() is True


def test_gap_rf07_probe_accepts_200_non_json_garbage_without_fallback(monkeypatch):
    opener = _ProbeOpener([_Resp(status=200, body=b"<html>not-eureka</html>")])
    monkeypatch.setattr(guard_mod.urllib.request, "build_opener", lambda *a, **k: opener)
    result = guard_mod.default_canonical_probe("127.0.0.1", 4096, 0.5)
    # GAP: 2xx 即判活且不校验 JSON/不回落 /session/status（假就绪 fail-open）
    assert result is False, (
        "healthz 200 garbage treated as healthy; urls=%r" % opener.urls
    )


def test_gap_rf07_client_healthz_accepts_null_json_payload():
    client = guard_mod.KernelHTTPClient("http://127.0.0.1:9")
    client._opener = _FakeOpener([_Resp(status=200, body=b"null")])
    ok = client.healthz()
    # GAP: healthz 只看 JSON 可解析，不校验响应体形状（null/字符串均判活）
    assert ok is False, "healthz accepted JSON null payload as healthy"


# ---------------------------------------------------------------------------
# R-F08 恢复 state 中 terminatedSessions：不错误抑制 / 有界
# ---------------------------------------------------------------------------


def test_rf08_restored_terminated_sessions_do_not_falsely_suppress(tmp_path):
    client = CountingClient()
    guard, clock, cfg = _guard(tmp_path, client)
    at = clock.now_ms()
    registry = {
        "ses_root": _entry("ses_root", seeded_at_ms=at - 50_000,
                           last_activity_ms=at - 50_000, busy=False).to_state_dict(),
        "ses_child": _entry(
            "ses_child", parent_id="ses_root", depth=1,
            seeded_at_ms=at - 50_000, last_activity_ms=at - 50_000,
            window_ms=1500, window_resolved=True, busy=True,
            status_type="busy",
        ).to_state_dict(),
    }
    doc = _state_doc(
        guard, registry=registry,
        terminated=["ses_other_historical", "ses_child_old_instance"],
    )
    _write_state(guard.state_file_path(), doc)
    guard2, _, _ = _guard(tmp_path, CountingClient())
    assert guard2._restore_state() is True
    decision = guard2.evaluate(at)
    assert decision.kind == "terminate" and decision.target == "ses_child", decision


def test_gap_rf08_terminated_sessions_unbounded_restore_and_growth(tmp_path):
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client, max_sessions=5)
    terminated = ["ses_term_%05d" % i for i in range(500)]
    doc = _state_doc(guard, terminated=terminated)
    _write_state(guard.state_file_path(), doc)
    guard2, _, _ = _guard(tmp_path, CountingClient(), max_sessions=5)
    assert guard2._restore_state() is True
    # GAP: terminatedSessions 无上限、不按 scope 裁剪、永不失效（持久化/内存无界）
    assert len(guard2._terminated_sessions) <= 5, (
        "terminatedSessions restored=%d with max_sessions=5"
        % len(guard2._terminated_sessions)
    )


# ---------------------------------------------------------------------------
# R-F09 持久化窗口/缓存被篡改导致错误判决
# ---------------------------------------------------------------------------


def test_gap_rf09_tampered_restored_window_negative_premature_terminate(tmp_path):
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client)
    at = clock.now_ms()
    registry = {
        "ses_root": _entry(
            "ses_root", seeded_at_ms=at, last_activity_ms=at,
            window_ms=1500, window_resolved=True, busy=False,
        ).to_state_dict(),
        "ses_child": _entry(
            "ses_child", parent_id="ses_root", depth=1,
            seeded_at_ms=at, last_activity_ms=at,
            window_ms=-1,  # 篡改：负窗口绕过 warm-up 与静默判定
            window_resolved=True, busy=True, status_type="busy",
        ).to_state_dict(),
    }
    _write_state(guard.state_file_path(), _state_doc(guard, registry=registry))
    guard2, _, _ = _guard(tmp_path, CountingClient())
    assert guard2._restore_state() is True
    assert guard2.registry["ses_child"].window_ms == -1
    decision = guard2.evaluate(at)
    # GAP: 刚活跃（at-0ms）的会话因篡改负窗口被立即判 terminate
    assert decision.kind != "terminate", (
        "tampered negative window produced premature decision: %r" % (decision,)
    )
    assert guard2.registry["ses_child"].window_ms >= guard_mod.MIN_HANG_WINDOW_MS


def test_gap_rf09_tampered_window_cache_negative_accepted(tmp_path):
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client)
    at = clock.now_ms()
    registry = {
        "ses_root": _entry("ses_root", seeded_at_ms=at, last_activity_ms=at,
                           window_ms=1500, window_resolved=True, busy=False).to_state_dict(),
        "ses_child": _entry(
            "ses_child", parent_id="ses_root", depth=1,
            seeded_at_ms=at, last_activity_ms=at,
            window_ms=1500, window_resolved=False, busy=True,
            status_type="busy",
        ).to_state_dict(),
    }
    cache = {"ses_child": {"windowMs": -7, "source": "task-part", "resolvedAtMs": at}}
    _write_state(
        guard.state_file_path(),
        _state_doc(guard, registry=registry, window_cache=cache),
    )
    guard2, _, _ = _guard(tmp_path, CountingClient())
    assert guard2._restore_state() is True
    entry = guard2.registry["ses_child"]
    resolved = guard2._resolve_window(entry, at)
    # GAP: 缓存分支不回查范围，直接接受 -7 窗口
    assert (resolved is False) or (entry.window_ms >= guard_mod.MIN_HANG_WINDOW_MS), (
        "negative cached window accepted: resolved=%r window=%r"
        % (resolved, entry.window_ms)
    )


# ---------------------------------------------------------------------------
# R-F10 状态实例绑定：events/scope/lease 校验
# ---------------------------------------------------------------------------


def test_rf10_state_instance_events_scope_lease_mismatch_rejected(tmp_path):
    shared_state = str(tmp_path / "bound_state.json")
    client = CountingClient()
    guard, clock, cfg = _guard(
        tmp_path, client, state_path=shared_state,
        scope_directory=str(tmp_path / "scopeA"),
    )
    guard._endpoint = guard_mod.Endpoint(
        "http://127.0.0.1:4096", "lease", 4096, "lease-old", (), {}
    )
    guard.registry["ses_a"] = _entry("ses_a", seeded_at_ms=clock.now_ms())
    assert guard._persist_state() is True

    # events_path 不同 → 拒
    g_events, _, _ = _guard(
        tmp_path, CountingClient(), state_path=shared_state,
        events_path=str(tmp_path / "other_events.jsonl"),
        scope_directory=str(tmp_path / "scopeA"),
    )
    assert g_events._restore_state() is False

    # scope 不同 → 拒
    g_scope, _, _ = _guard(
        tmp_path, CountingClient(), state_path=shared_state,
        scope_directory=str(tmp_path / "scopeB"),
    )
    assert g_scope._restore_state() is False

    # leaseId 不同 → 拒；相同 → 收
    (tmp_path / "kernel_instance.json").write_text(
        json.dumps({"state": "ready", "actualPort": 4096, "leaseId": "lease-new"}),
        encoding="utf-8",
    )
    g_lease_new, _, _ = _guard(
        tmp_path, CountingClient(), state_path=shared_state,
        scope_directory=str(tmp_path / "scopeA"),
    )
    assert g_lease_new._restore_state() is False
    (tmp_path / "kernel_instance.json").write_text(
        json.dumps({"state": "ready", "actualPort": 4096, "leaseId": "lease-old"}),
        encoding="utf-8",
    )
    g_lease_same, _, _ = _guard(
        tmp_path, CountingClient(), state_path=shared_state,
        scope_directory=str(tmp_path / "scopeA"),
    )
    assert g_lease_same._restore_state() is True


def test_gap_rf10_lease_guard_bypassed_when_current_lease_missing(tmp_path):
    shared_state = str(tmp_path / "lease_state.json")
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client, state_path=shared_state)
    guard._endpoint = guard_mod.Endpoint(
        "http://127.0.0.1:4096", "lease", 4096, "lease-old", (), {}
    )
    guard._root_attempts["ses_root"] = 7
    assert guard._persist_state() is True
    # 当前 lease 文件不存在（新/故实例边界）→ saved leaseId 校验被跳过
    lease_path = tmp_path / "kernel_instance.json"
    if lease_path.exists():
        lease_path.unlink()
    guard2, _, _ = _guard(tmp_path, CountingClient(), state_path=shared_state)
    restored = guard2._restore_state()
    # GAP: saved leaseId 存在而当前 lease 不可读时仍应 fail-closed 拒绝恢复
    assert restored is False, (
        "stale state from other lease restored; rootAttempts=%r"
        % dict(guard2._root_attempts)
    )


# ---------------------------------------------------------------------------
# R-F11 裁剪泄漏：rootAttempts/terminated/alert/cache 随会话 churn 无界
# ---------------------------------------------------------------------------


def test_gap_rf11_prune_scope_leaks_guard_side_tables(tmp_path):
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client)
    at = clock.now_ms()
    guard.registry["ses_gone"] = _entry("ses_gone", seeded_at_ms=at, last_activity_ms=at)
    guard._scope_ids = {"ses_gone"}
    guard._terminated_sessions.add("ses_gone")
    guard._root_attempts["ses_gone"] = 2
    guard._window_resolve_alert_ms["ses_gone"] = at
    guard._window_cache["ses_gone"] = (1500, "task-part", at)
    # 另一个只存在于 windowCache 的孤儿键
    guard._window_cache["ses_orphan"] = (1500, "task-part", at)

    guard.ingest_inventory([], at)
    assert "ses_gone" not in guard.registry
    leaks = []
    if "ses_gone" in guard._terminated_sessions:
        leaks.append("terminated_sessions")
    if "ses_gone" in guard._root_attempts:
        leaks.append("root_attempts")
    if "ses_gone" in guard._window_resolve_alert_ms:
        leaks.append("window_resolve_alert_ms")
    if "ses_orphan" in guard._window_cache:
        leaks.append("window_cache(orphan)")
    # GAP: 这些集合不随 scope 裁剪清理，跨会话 churn 无界增长并每 tick 持久化
    assert leaks == [], "prune_scope leaked side tables: %r" % leaks


# ---------------------------------------------------------------------------
# R-F12 恢复瞬时抑制标志（questionPending）→ 永久错误抑制
# ---------------------------------------------------------------------------


def test_gap_rf12_restored_question_pending_blocks_arbitration_forever(tmp_path):
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client)
    at = clock.now_ms()
    old = at - 15_000  # 静默 10 个窗口
    registry = {
        "ses_root": _entry("ses_root", seeded_at_ms=old, last_activity_ms=old,
                           window_ms=1500, window_resolved=True, busy=False).to_state_dict(),
        "ses_child": _entry(
            "ses_child", parent_id="ses_root", depth=1,
            seeded_at_ms=old, last_activity_ms=old,
            window_ms=1500, window_resolved=True, busy=True,
            status_type="busy", question_pending=True,
        ).to_state_dict(),
    }
    _write_state(guard.state_file_path(), _state_doc(guard, registry=registry))
    guard2, _, _ = _guard(tmp_path, CountingClient())
    assert guard2._restore_state() is True
    # 重启后 stream frontier 重置，无新 question.replied 可回放，但旧标记仍 True
    guard2.ingest_status({"ses_root": "idle", "ses_child": "busy"})
    guard2.ingest_awaiting({})
    decision = guard2.evaluate(at)
    # GAP: 恢复的 questionPending 永久视同 awaiting human，静默会话永不仲裁
    assert decision.kind == "terminate" and decision.target == "ses_child", decision


# ---------------------------------------------------------------------------
# R-F13 清单失败绕过节流并跳过廉价 status
# ---------------------------------------------------------------------------


def test_gap_rf13_inventory_failure_retried_every_tick_and_skips_status(tmp_path):
    client = CountingClient()
    client.raise_on = "list"
    client.status_map = {"ses_root": {"type": "busy"}}
    guard, clock, _ = _guard(tmp_path, client, tick_ms=1000, inventory_refresh_ms=30_000)
    _write_lease(tmp_path)
    base = clock.now_ms()
    decisions = [guard.tick(base + i * 1000) for i in range(5)]
    assert all(d.kind == "undecidable" for d in decisions)
    # GAP: list_sessions 失败不推进节流时刻 → 每 tick 重拉全量 inventory；
    #      且 status（廉价观测）整 tick 被跳过（status_calls=0）。
    assert (client.status_calls == 5) or (client.list_sessions_calls <= 2), (
        "list_calls=%d status_calls=%d" % (client.list_sessions_calls, client.status_calls)
    )


# ---------------------------------------------------------------------------
# R-F14 廉价观测：inventory 节流边界 / busy_only / 旧核回退语义
# ---------------------------------------------------------------------------


def test_rf14_inventory_throttle_boundaries_and_zero_interval(tmp_path):
    client = CountingClient()
    client.sessions_rows = [_session_row("ses_root")]
    client.status_map = {"ses_root": {"type": "busy"}}
    guard, clock, _ = _guard(tmp_path, client, tick_ms=1000, inventory_refresh_ms=30_000)
    _write_lease(tmp_path)
    t0 = clock.now_ms()
    guard.tick(t0)
    guard.tick(t0 + 29_999)  # 差 1ms 不刷新
    guard.tick(t0 + 30_000)  # 恰边界刷新
    guard.tick(t0 + 1_000)   # 时钟回退 → 视为需要刷新（容错）
    guard.tick(t0 + 2_000)   # 回退后新基准内不刷新
    assert client.list_sessions_calls == 3, client.list_sessions_calls
    assert client.status_calls == 5

    # inventory_refresh_ms=0 → 每 tick 刷新
    c2 = CountingClient()
    c2.sessions_rows = [_session_row("ses_root")]
    g2, clock2, _ = _guard(
        tmp_path, c2, tick_ms=1000, inventory_refresh_ms=0,
        events_path=str(tmp_path / "events2.jsonl"),
        lease_path=str(tmp_path / "kernel_instance2.json"),
    )
    (tmp_path / "kernel_instance2.json").write_text(
        json.dumps({"state": "ready", "actualPort": 4096, "leaseId": "lease-2"}),
        encoding="utf-8",
    )
    g2.tick(clock2.now_ms())
    g2.tick(clock2.now_ms() + 1000)
    assert c2.list_sessions_calls == 2


def test_rf14_busy_only_query_and_old_kernel_status_shape(tmp_path):
    calls = []

    def _request(method, path, **kwargs):
        calls.append((method, path, kwargs))
        if path == "/session/status":
            return {"ses_a": "busy", "ses_b": {"type": "idle"}}
        return []

    client = guard_mod.KernelHTTPClient("http://127.0.0.1:9")
    client.request = _request
    status = client.status()
    assert status == {"ses_a": "busy", "ses_b": {"type": "idle"}}
    assert calls[0][2].get("query") == {"busy_only": "1"}

    # 旧核忽略 busy_only 返回全量 status：ingest_status 正确计 busy 并清 idle question
    client2 = CountingClient()
    guard, clock, _ = _guard(tmp_path, client2)
    guard.registry["ses_a"] = _entry("ses_a", question_pending=True)
    guard.registry["ses_b"] = _entry("ses_b", question_pending=True)
    guard.ingest_status(status)
    assert guard.registry["ses_a"].busy is True
    assert guard.registry["ses_b"].busy is False
    assert guard.registry["ses_b"].question_pending is False

    # 非对象 /session/status → SourceUnavailable
    c_list = guard_mod.KernelHTTPClient("http://127.0.0.1:9")
    c_list._opener = _FakeOpener([_Resp(status=200, body=b"[]")])
    with pytest.raises(guard_mod.SourceUnavailable):
        c_list.status()


# ---------------------------------------------------------------------------
# R-F15 guard tick 异常吞掉 / 状态写失败隔离
# ---------------------------------------------------------------------------


def test_rf15_run_loop_swallows_tick_exceptions_and_keeps_state(tmp_path):
    client = CountingClient()
    clock = FakeClock()
    cfg = _cfg(tmp_path, max_iterations=3, tick_ms=10)

    def _boom(_at_ms=None):
        raise ValueError("boom-in-tick")

    guard = guard_mod.HangGuard(
        cfg,
        clock=clock,
        client_factory=lambda base: client,
        probe_fn=lambda host, port, timeout: False,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
    )
    guard.tick = _boom
    rc = guard.run()
    assert rc == 0
    assert guard.stats["tick_errors"] == 3
    events = _read_events(cfg.events_path)
    # G5/R-F05 加固：同 reason 持续 tick_error 限频（burst=2）+ 计数保留
    tick_events = [e for e in events if e.get("kind") == "tick_error"]
    assert len(tick_events) == guard_mod.DEGRADE_EVENT_BURST == 2, tick_events
    assert guard.stats["tick_error_events_suppressed"] == 1
    assert any(e.get("kind") == "stopped" for e in events)
    assert not os.path.exists(cfg.pidfile_path), "pidfile released in finally"


def test_rf15_persist_state_exception_is_isolated_from_tick(tmp_path):
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client)

    def _raise_path():
        raise RuntimeError("state path boom")

    guard.state_file_path = _raise_path
    assert guard._persist_state() is False
    assert guard.stats["state_write_failures"] >= 1
    # tick 仍正常返回（状态落盘失败不打断观测）
    decision = guard.tick(clock.now_ms())
    assert decision is not None


# ---------------------------------------------------------------------------
# R-F16 无 instance 元数据的 state 可混入任意实例
# ---------------------------------------------------------------------------


def test_gap_rf16_state_without_instance_metadata_restores_into_any_guard(tmp_path):
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client)
    registry = {
        "ses_x": _entry(
            "ses_x", seeded_at_ms=clock.now_ms(), last_activity_ms=clock.now_ms(),
            window_ms=1500, window_resolved=True,
        ).to_state_dict(),
    }
    doc = {
        "schemaVersion": guard_mod.STATE_SCHEMA_VERSION,
        "kind": guard_mod.STATE_KIND,
        "guardKind": "f34d",
        "registry": registry,
        "rootAttempts": {"ses_x": 9},
        "terminatedSessions": [],
        "windowCache": {},
    }
    _write_state(guard.state_file_path(), doc)
    guard2, _, _ = _guard(tmp_path, CountingClient())
    restored = guard2._restore_state()
    # GAP: instance 缺失时 eventsPath/scope/lease 三项校验全部跳过，跨实例混用
    assert restored is False, (
        "state without instance metadata accepted; rootAttempts=%r"
        % dict(guard2._root_attempts)
    )


# ---------------------------------------------------------------------------
# 加固波回归（2026-12-15 hardening；覆盖新增契约，防止只治标）
# ---------------------------------------------------------------------------


def test_hardening_rf02_sidecar_preserves_both_guard_kinds(tmp_path):
    shared_state = str(tmp_path / "shared_guard_state.json")
    d_guard, clock, _ = _guard(tmp_path, CountingClient(), state_path=shared_state)
    d_guard._root_attempts["ses_root"] = 3
    assert d_guard._persist_state() is True
    e_obj, _, _ = _eureka_guard(tmp_path, state_path=shared_state)
    e_obj._root_repacing_attempts["ses_root"] = 2
    assert e_obj._persist_state() is True
    assert os.path.exists(shared_state)
    assert os.path.exists(shared_state + ".f34e.json")

    d2, _, _ = _guard(tmp_path, CountingClient(), state_path=shared_state)
    assert d2._restore_state() is True
    assert d2._root_attempts["ses_root"] == 3
    e2, _, _ = _eureka_guard(tmp_path, state_path=shared_state)
    assert e2._restore_state() is True
    assert e2._root_repacing_attempts["ses_root"] == 2


def test_hardening_rf07_probe_garbage_falls_back_to_valid_status(monkeypatch):
    garbage = _Resp(status=200, body=b"<html>not-eureka</html>")
    valid = _Resp(status=200, body=b'{"ses": "busy"}')
    opener = _ProbeOpener([garbage, valid])
    monkeypatch.setattr(guard_mod.urllib.request, "build_opener", lambda *a, **k: opener)
    assert guard_mod.default_canonical_probe("127.0.0.1", 4096, 0.5) is True
    assert len(opener.urls) == 2
    assert opener.urls[0].endswith("/healthz")
    assert opener.urls[1].endswith("/session/status")


def test_hardening_rf04_watch_sustained_healthy_clears_backoff(tmp_path):
    args = e_standalone.make_args(
        pidfile=str(tmp_path / "eureka_guard.pid"),
        heartbeat=str(tmp_path / "heartbeat.json"),
        events=str(tmp_path / "events.jsonl"),
        log=str(tmp_path / "guard.log"),
        shared_lock=str(tmp_path / "f34_shared.lock"),
        watch_interval_s=1.0,
        watch_miss_threshold=1,
        watch_max_restarts=10,
        watch_max_iterations=5,
        watch_crash_backoff_s=2.0,
        watch_crash_backoff_max_s=8.0,
        watch_healthy_reset_s=2.0,
        no_watch=True,
    )
    paths = e_standalone._paths_from_args(args)
    with open(paths["heartbeat"], "w", encoding="utf-8") as handle:
        json.dump({"pid": 1, "asOfMs": 1, "state": "running"}, handle)
    mono = _Mono()
    seq = [1, 0, 0, 0, 1]  # crash -> sustained healthy -> crash again
    counter = {"i": 0}

    def status_fn(_paths):
        idx = min(counter["i"], len(seq) - 1)
        counter["i"] += 1
        return seq[idx]

    def _launch(a, **kw):
        return {"launched": True, "reason": "ready", "pid": 1000}

    rc = e_standalone.watch(
        args,
        status_fn=status_fn,
        launch_fn=_launch,
        sleep_fn=mono.sleep,
        monotonic_fn=mono.now,
        avail_probe=lambda: 8000,
    )
    assert rc == 0
    events = _read_events(args.events + ".watch.jsonl")
    backoffs = [e.get("backoffS") for e in events if e.get("kind") == "watch_crash_backoff"]
    assert backoffs == [2.0, 2.0], backoffs


def test_hardening_rf05_undecidable_periodic_aggregation(tmp_path):
    client = CountingClient()
    client.raise_on = "status"
    guard, clock, cfg = _guard(tmp_path, client)
    _write_lease(tmp_path)
    t0 = clock.now_ms()
    for i in range(70):
        guard.tick(t0 + i * 1000)
    events = _read_events(cfg.events_path)
    undecidable = [e for e in events if e.get("kind") == "undecidable"]
    assert len(undecidable) == 3, undecidable
    assert undecidable[-1].get("aggregated") is True
    assert undecidable[-1].get("suppressedSinceLast") == 59
    assert guard.stats["undecidable"] == 70
    assert guard.stats["undecidable_events_suppressed"] > 0


def test_hardening_rf13_inventory_failure_recovers_after_interval(tmp_path):
    client = CountingClient()
    client.raise_on = "list"
    guard, clock, _ = _guard(tmp_path, client, tick_ms=1000, inventory_refresh_ms=30_000)
    _write_lease(tmp_path)
    t0 = clock.now_ms()
    assert guard.tick(t0).kind == "undecidable"
    assert guard.tick(t0 + 1000).kind == "undecidable"
    assert client.list_sessions_calls == 1
    assert client.status_calls == 2
    client.raise_on = None
    decision = guard.tick(t0 + 30_000)
    assert decision.kind == "none", decision
    assert client.list_sessions_calls == 2
    assert guard._inventory_error is None


def test_hardening_rf03_state_oversize_and_missing_instance_fields(tmp_path):
    client = CountingClient()
    guard, clock, _ = _guard(tmp_path, client, max_state_bytes=1024)
    doc = _state_doc(guard)
    doc["padding"] = "x" * 4096
    _write_state(guard.state_file_path(), doc)
    g2, _, _ = _guard(tmp_path, CountingClient(), max_state_bytes=1024)
    assert g2._restore_state() is False
    assert g2.stats["state_restore_oversize"] >= 1

    # instance 存在但缺 eventsPath → fail-closed
    guard3, clock3, _ = _guard(tmp_path, CountingClient(), events_path=str(tmp_path / "e3.jsonl"))
    doc3 = _state_doc(guard3)
    del doc3["instance"]["eventsPath"]
    _write_state(guard3.state_file_path(), doc3)
    g4, _, _ = _guard(tmp_path, CountingClient(), events_path=str(tmp_path / "e3.jsonl"))
    assert g4._restore_state() is False
