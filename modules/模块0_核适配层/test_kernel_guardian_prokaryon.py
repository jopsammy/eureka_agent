# -*- coding: utf-8 -*-
"""A′ W1 单测：kernel_guardian 双后端策略化（prokaryon / opencode）。

覆盖（对应 `test_reports/guardian_land/_baseline_contract.md` §3）：
- prokaryon ownership 正/负例（F1/F2/F3 矩阵）；
- opencode 策略逐字不变（扫描面 / argv / 健康 / env / 所有权）；
- 跨后端双核阻断 spawn（双向）+ 不杀 + degraded + 事件；
- half_dead（ready=false / lag 超限 / truth_db 不可写）；
- prokaryon 扫描面（`[canonical]`）与 `ports` 参数默认旧区间；
- lease payload 通过 `public/schema/kernel/kernel_sidecar.schema.json` 校验。

纪律：全部 fake spawn / health / scan；不触真实 4096 / 23336 / 8770。
"""
from __future__ import annotations

import json
import os
import sys
import types
from pathlib import Path

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))

import kernel_guardian as kg  # noqa: E402
import u0_kernel_standalone as launcher  # noqa: E402


# ---------------------------------------------------------------------------
# 装置
# ---------------------------------------------------------------------------


def make_paths(tmp_path: Path) -> kg.GuardPaths:
    return kg.GuardPaths(
        lease=str(tmp_path / "kernel_instance.json"),
        guard_record=str(tmp_path / "kernel_standalone_guard.json"),
        lock=str(tmp_path / "kernel_shared.lock"),
        launch_lock=str(tmp_path / "kernel_launch.lock"),
        reset_flag=str(tmp_path / "kernel_reset.request"),
        events=str(tmp_path / "kernel_standalone_events.log"),
        birth_dir=str(tmp_path / "kernel_birth"),
        stdout=str(tmp_path / "kernel_stdout.log"),
        stderr=str(tmp_path / "kernel_stderr.log"),
        guard_stdout=str(tmp_path / "kernel_guardian_stdout.log"),
        guard_stderr=str(tmp_path / "kernel_guardian_stderr.log"),
    )


class FakeLock:
    def acquire(self) -> bool:
        return True

    def release(self) -> None:
        return None


class FakeOwnership:
    def __init__(self, mapping=None, default: str = kg.OWNER_UNDECIDABLE) -> None:
        self.mapping = {int(k): v for k, v in (mapping or {}).items()}
        self.default = default

    def evaluate(self, pid: int) -> kg.OwnershipResult:
        verdict = self.mapping.get(int(pid), self.default)
        return kg.OwnershipResult(verdict, {"F1": "?", "F2": "?", "F3": "?"},
                                  reason="fake")


def read_events(path: str):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def prokaryon_predicate(tmp_path: Path, *, pid: int, exe: str, cmdline,
                        created=None, birth_ms=None, truth_db=None,
                        canonical_port: int = kg.PROKARYON_CANONICAL_PORT,
                        alive: bool = True):
    birth_dir = str(tmp_path / "birth")
    if birth_ms is not None:
        os.makedirs(birth_dir, exist_ok=True)
        kg.atomic_write_json(os.path.join(birth_dir, "%s.json" % pid),
                             {"pid": pid, "createdAtMs": int(birth_ms)})
    return kg.ProkaryonOwnershipPredicate(
        expected_exe=sys.executable,
        canonical_port=canonical_port,
        truth_db=truth_db,
        birth_dir=birth_dir,
        lease_reader=lambda: None,
        exe_getter=lambda _pid: exe,
        create_time_getter=lambda _pid: created,
        cmdline_getter=lambda _pid: cmdline,
        pid_alive_fn=lambda p: bool(alive) and int(p) == pid,
    )


def prokaryon_cmdline(port=kg.PROKARYON_CANONICAL_PORT, db=None):
    cmd = [sys.executable,
           os.path.join(kg.PROKARYON_MODULE_DIR, "session", "server.py"),
           "--host", "127.0.0.1", "--port", str(port)]
    if db is not None:
        cmd += ["--db", db]
    return cmd


def make_prokaryon_guard(tmp_path: Path, *, health_body=None, alive=(),
                         own_scan=(), other_scan=(), spawn_fn=None,
                         truth_db=None, provider_contract=None):
    paths = make_paths(tmp_path)
    alive_set = set(int(p) for p in alive)
    spawn_calls = []
    clock = {"t": 1_000_000.0}

    def pid_alive_fn(pid):
        try:
            return int(pid) in alive_set
        except (TypeError, ValueError):
            return False

    def stop_pid_fn(pid, tree=False):
        alive_set.discard(int(pid))
        return True

    def default_spawn(port, env):
        spawn_calls.append({"port": int(port), "env": dict(env)})
        pid = 6100 + len(spawn_calls)
        alive_set.add(pid)
        return types.SimpleNamespace(pid=pid)

    def now_fn():
        return clock["t"]

    guard = kg.KernelGuardian(
        paths=paths,
        backend=kg.BACKEND_PROKARYON,
        truth_db=truth_db,
        provider_contract=provider_contract,
        spawn_fn=spawn_fn or default_spawn,
        health_fn=lambda port: health_body,
        port_scan_fn=lambda: list(own_scan),
        other_port_scan_fn=lambda: list(other_scan),
        lock=FakeLock(),
        pid_alive_fn=pid_alive_fn,
        stop_pid_fn=stop_pid_fn,
        wait_pid_dead_fn=lambda pid: not pid_alive_fn(pid),
        sleep_fn=lambda s: clock.__setitem__("t", clock["t"] + float(s)),
        now_fn=now_fn,
        poll_interval_s=5.0,
        miss_threshold=3,
        probe_window_s=5.0,
        second_kernel_scan_every=12,
        avail_mb_fn=lambda: 16384,
        rss_mb_fn=lambda: 50,
        plugin_preseed_fn=lambda *a, **k: True,
        mask_env_fn=lambda: {},
    )
    return guard, paths, spawn_calls, alive_set


# ---------------------------------------------------------------------------
# 1. prokaryon ownership 正 / 负例
# ---------------------------------------------------------------------------


def test_prokaryon_ownership_positive_f1_f2(tmp_path):
    pred = prokaryon_predicate(
        tmp_path, pid=5001, exe=sys.executable, cmdline=prokaryon_cmdline())
    result = pred.evaluate(5001)
    assert result.verdict == kg.OWNER_OURS
    assert result.fields["F1"] == "+"
    assert result.fields["F2"] == "+"
    # RED 反事实：去掉 `--port 23336` 必须降级为不可判定（不得误认）
    bad = prokaryon_predicate(
        tmp_path, pid=5002, exe=sys.executable,
        cmdline=prokaryon_cmdline(port=4096))
    assert bad.evaluate(5002).verdict == kg.OWNER_UNDECIDABLE


def test_prokaryon_ownership_negative_paths(tmp_path):
    # F1−：basename 含 opencode ⇒ foreign_kernel
    foreign = prokaryon_predicate(
        tmp_path, pid=5010, exe="C:/x/opencode.exe",
        cmdline=prokaryon_cmdline())
    assert foreign.evaluate(5010).verdict == kg.OWNER_FOREIGN_KERNEL
    # F1−：其它非本工程 exe ⇒ non_kernel
    non_kernel = prokaryon_predicate(
        tmp_path, pid=5011, exe="C:/x/other.exe", cmdline=prokaryon_cmdline())
    assert non_kernel.evaluate(5011).verdict == kg.OWNER_NON_KERNEL
    # F1+ 但 cmdline 无模块标记 / 无出生证 ⇒ undecidable（fail-closed）
    unknown = prokaryon_predicate(
        tmp_path, pid=5012, exe=sys.executable,
        cmdline=[sys.executable, "session/server.py", "--port", "23336"])
    assert unknown.evaluate(5012).verdict == kg.OWNER_UNDECIDABLE
    # F3−（出生证与创建时刻偏差 >2s）= PID 复用 ⇒ non_kernel
    reused = prokaryon_predicate(
        tmp_path, pid=5013, exe=sys.executable, cmdline=prokaryon_cmdline(),
        created=1000.0, birth_ms=2000_000)
    assert reused.evaluate(5013).verdict == kg.OWNER_NON_KERNEL


def test_prokaryon_ownership_truth_db_mismatch(tmp_path):
    db_a = str(tmp_path / "a.db")
    db_b = str(tmp_path / "b.db")
    ok = prokaryon_predicate(
        tmp_path, pid=5020, exe=sys.executable,
        cmdline=prokaryon_cmdline(db=db_a), truth_db=db_a)
    assert ok.evaluate(5020).verdict == kg.OWNER_OURS
    # 显式配置 truth_db 且 cmdline 的 --db 不一致 ⇒ F2− ⇒ 不可判定（不误认）
    mismatch = prokaryon_predicate(
        tmp_path, pid=5021, exe=sys.executable,
        cmdline=prokaryon_cmdline(db=db_b), truth_db=db_a)
    result = mismatch.evaluate(5021)
    assert result.fields["F2"] == "-"
    assert result.verdict == kg.OWNER_UNDECIDABLE


# ---------------------------------------------------------------------------
# 2. opencode 策略逐字不变
# ---------------------------------------------------------------------------


def test_opencode_strategy_is_unchanged():
    strategy = kg.build_strategy(
        kg.BACKEND_OPENCODE,
        kernel_bin=kg.DEFAULT_KERNEL_BIN,
        config_path="C:/cfg/opencode.json")
    assert isinstance(strategy, kg.OpencodeBackendStrategy)
    assert strategy.canonical_port == kg.CANONICAL_PORT == 4096
    assert strategy.scan_ports == list(range(4096, 4116))
    assert strategy.other_backend_ports == [kg.PROKARYON_CANONICAL_PORT]
    assert strategy.spawn_cmd(4097) == [
        kg.DEFAULT_KERNEL_BIN, "serve", "--port", "4097"]
    # 健康 / 写平面：旧行为零变化（body 非 None 即健康）
    assert strategy.accept_health({}) is True
    assert strategy.accept_health(None) is False
    assert strategy.write_plane_ok({}) == (True, None)
    # env：与 sanitize_kernel_env 逐字一致
    base_env = {"EUREKA_SPECTRUM_OFFSET": "1", "FOO": "bar"}
    assert strategy.prepare_env(base_env, 4096, {}) == kg.sanitize_kernel_env(
        base_env, 4096, "C:/cfg/opencode.json", extra={})


def test_opencode_ownership_matrix_matches_legacy(tmp_path):
    birth_dir = str(tmp_path / "birth")
    os.makedirs(birth_dir, exist_ok=True)
    pid = 6001
    kg.atomic_write_json(os.path.join(birth_dir, "%s.json" % pid),
                         {"pid": pid, "createdAtMs": 1_700_000_000_000,
                          "configPath": "C:/cfg/opencode.json"})
    kwargs = dict(
        birth_dir=birth_dir,
        lease_reader=lambda: None,
        exe_getter=lambda _pid: kg.DEFAULT_KERNEL_BIN,
        create_time_getter=lambda _pid: 1_700_000_000.0,
        cmdline_getter=lambda _pid: [kg.DEFAULT_KERNEL_BIN, "serve"],
        pid_alive_fn=lambda p: True,
    )
    legacy = kg.OwnershipPredicate(
        expected_exe=kg.DEFAULT_KERNEL_BIN, config_path="C:/cfg/opencode.json",
        **kwargs)
    strategy = kg.build_strategy(
        kg.BACKEND_OPENCODE, kernel_bin=kg.DEFAULT_KERNEL_BIN,
        config_path="C:/cfg/opencode.json")
    via_strategy = strategy.build_ownership(
        lease_reader=lambda: None, pid_alive_fn=lambda p: True)
    # 同一输入 ⇒ 同一 verdict/fields（策略化不改旧行为）
    for getter in ("exe_getter", "create_time_getter", "cmdline_getter"):
        setattr(via_strategy, getter, getattr(legacy, getter))
    via_strategy.birth_dir = legacy.birth_dir
    a = legacy.evaluate(pid)
    b = via_strategy.evaluate(pid)
    assert (a.verdict, a.fields) == (b.verdict, b.fields) == (
        kg.OWNER_OURS, {"F1": "+", "F2": "+", "F3": "+"})


# ---------------------------------------------------------------------------
# 3. 跨后端双核：双向阻断 spawn
# ---------------------------------------------------------------------------


def test_prokaryon_guard_blocks_spawn_when_opencode_kernel_present(tmp_path):
    guard, paths, spawn_calls, _ = make_prokaryon_guard(
        tmp_path, own_scan=[], other_scan=[{"port": 4096, "pid": 9001,
                                            "state": "LISTENING"}])
    guard.other_ownership = FakeOwnership({9001: kg.OWNER_OURS})
    decision = guard.startup_decision()
    assert decision["action"] == "cross_backend_kernel"
    assert guard.apply_decision(decision) is False
    assert spawn_calls == []                       # 双向阻断：不起第二核
    assert guard.state == "degraded"
    events = read_events(paths.events)
    # bridge_guardian.emit_event 落盘不含 level 字段（level 只走 log_fn）；
    # 断言 ERROR 通道见 `_raise_cross_backend` 的 level="ERROR" 实参。
    assert any(e["event"] == "cross_backend_kernel_anomaly" for e in events)


def test_opencode_guard_blocks_spawn_when_prokaryon_kernel_present(tmp_path):
    paths = make_paths(tmp_path)
    spawn_calls = []
    guard = kg.KernelGuardian(
        paths=paths,
        backend=kg.BACKEND_OPENCODE,
        spawn_fn=lambda port, env: spawn_calls.append(int(port)),
        health_fn=lambda port: None,
        port_scan_fn=lambda: [],
        other_port_scan_fn=lambda: [{"port": kg.PROKARYON_CANONICAL_PORT,
                                     "pid": 9002, "state": "LISTENING"}],
        lock=FakeLock(),
        pid_alive_fn=lambda p: False,
        stop_pid_fn=lambda pid, tree=False: True,
        wait_pid_dead_fn=lambda pid: True,
        sleep_fn=lambda s: None,
        now_fn=lambda: 1_000_000.0,
        avail_mb_fn=lambda: 16384,
        rss_mb_fn=lambda: 50,
        plugin_preseed_fn=lambda *a, **k: True,
        mask_env_fn=lambda: {},
    )
    guard.other_ownership = FakeOwnership({9002: kg.OWNER_OURS})
    decision = guard.startup_decision()
    assert decision["action"] == "cross_backend_kernel"    # F-5：不 spawn
    guard.apply_decision(decision)
    assert spawn_calls == []
    assert guard.state == "degraded"
    events = read_events(paths.events)
    assert any(e["event"] == "cross_backend_kernel_anomaly" for e in events)


# ---------------------------------------------------------------------------
# 4. half_dead（ready=false / lag 超限 / db 不可写）
# ---------------------------------------------------------------------------


def test_half_dead_ready_false():
    strategy = kg.build_strategy(kg.BACKEND_PROKARYON)
    assert strategy.accept_health({"ok": True, "ready": True}) is True
    assert strategy.accept_health({"ok": True, "ready": False}) is False
    assert strategy.accept_health({"ok": False, "ready": True}) is False


def test_half_dead_event_append_lag_exceeded(tmp_path, monkeypatch):
    """lag 超限且存在在途写积压（queue_depth>0）⇒ 真实写平面卡死，仍判 half_dead。"""
    db = tmp_path / "truth.db"
    strategy = kg.build_strategy(kg.BACKEND_PROKARYON, truth_db=str(db))
    body = {"ok": True, "ready": True,
            "counters": {"event_append_lag_ms": 40000, "queue_depth": 3}}
    ok, reason = strategy.write_plane_ok(body)
    assert ok is False and reason == "event_append_lag_ms_exceeded"
    # None（尚未 append）不得当作超限；恰等于上限通过（即便有积压）
    assert strategy.write_plane_ok(
        {"ok": True, "ready": True,
         "counters": {"event_append_lag_ms": None, "queue_depth": 5}})[0] is True
    assert strategy.write_plane_ok(
        {"ok": True, "ready": True,
         "counters": {"event_append_lag_ms": 30000, "queue_depth": 5}})[0] is True
    # env 阈值可覆盖（仍在途积压才判）
    monkeypatch.setenv("EUREKA_KERNEL_WRITE_LAG_MS_MAX", "100")
    ok2, reason2 = strategy.write_plane_ok(
        {"ok": True, "ready": True,
         "counters": {"event_append_lag_ms": 101, "queue_depth": 2}})
    assert (ok2, reason2) == (False, "event_append_lag_ms_exceeded")


def test_idle_lag_no_backlog_not_half_dead(tmp_path):
    """idle-flap 修复核心：lag 超限但 queue_depth==0（空闲无在途写）⇒ 不判写滞后。"""
    db = tmp_path / "truth.db"
    strategy = kg.build_strategy(kg.BACKEND_PROKARYON, truth_db=str(db))
    body = {"ok": True, "ready": True,
            "counters": {"event_append_lag_ms": 40000, "queue_depth": 0}}
    assert strategy.write_plane_ok(body) == (True, None)


def test_backlog_lag_still_half_dead(tmp_path):
    """lag 超限且 queue_depth>0（真实在途积压）⇒ 仍检出写平面卡死。"""
    db = tmp_path / "truth.db"
    strategy = kg.build_strategy(kg.BACKEND_PROKARYON, truth_db=str(db))
    body = {"ok": True, "ready": True,
            "counters": {"event_append_lag_ms": 40000, "queue_depth": 3}}
    assert strategy.write_plane_ok(body) == (
        False, "event_append_lag_ms_exceeded")


def test_lag_queue_depth_boundaries(tmp_path, monkeypatch):
    """边界矩阵：lag 空闲 vs 积压、None、==上限、缺失/布尔保守、顶层回退。"""
    db = tmp_path / "truth.db"
    strategy = kg.build_strategy(kg.BACKEND_PROKARYON, truth_db=str(db))
    # 60000 / depth=0 → 空闲，通过
    assert strategy.write_plane_ok(
        {"counters": {"event_append_lag_ms": 60000,
                      "queue_depth": 0}})[0] is True
    # lag=None → 通过（不论 depth）
    assert strategy.write_plane_ok(
        {"counters": {"event_append_lag_ms": None,
                      "queue_depth": 9}})[0] is True
    # lag==max(30000) 且 depth>0 → == 不超限，通过
    assert strategy.write_plane_ok(
        {"counters": {"event_append_lag_ms": 30000,
                      "queue_depth": 3}})[0] is True
    # queue_depth 缺失 + lag>max → 保守判 False（不掩盖潜在真实写故障）
    assert strategy.write_plane_ok(
        {"counters": {"event_append_lag_ms": 40000}}) == (
            False, "event_append_lag_ms_exceeded")
    # queue_depth 为布尔（非合法 int）→ 视为无法判定 → 保守 False
    assert strategy.write_plane_ok(
        {"counters": {"event_append_lag_ms": 40000,
                      "queue_depth": False}}) == (
            False, "event_append_lag_ms_exceeded")
    # counters 无 depth 时回退顶层：depth=0 → 空闲通过
    assert strategy.write_plane_ok(
        {"counters": {"event_append_lag_ms": 40000},
         "queue_depth": 0})[0] is True
    # 顶层 queue_depth>0 → 积压判死
    assert strategy.write_plane_ok(
        {"event_append_lag_ms": 40000, "queue_depth": 4}) == (
            False, "event_append_lag_ms_exceeded")
    # env 阈值覆盖：depth>0 且 lag>阈值 → False
    monkeypatch.setenv("EUREKA_KERNEL_WRITE_LAG_MS_MAX", "100")
    assert strategy.write_plane_ok(
        {"counters": {"event_append_lag_ms": 101,
                      "queue_depth": 1}}) == (
            False, "event_append_lag_ms_exceeded")
    # env 阈值覆盖：depth=0 且 lag>阈值 → 空闲通过
    assert strategy.write_plane_ok(
        {"counters": {"event_append_lag_ms": 101,
                      "queue_depth": 0}})[0] is True


def test_half_dead_truth_db_unwritable(tmp_path):
    blocker = tmp_path / "not_a_dir"
    blocker.write_text("x", encoding="utf-8")
    strategy = kg.build_strategy(kg.BACKEND_PROKARYON,
                                 truth_db=str(blocker / "truth.db"))
    ok, reason = strategy.write_plane_ok({"ok": True, "ready": True})
    assert ok is False and reason == "truth_db_dir_missing"
    # 目录可写 ⇒ 通过
    good = kg.build_strategy(kg.BACKEND_PROKARYON,
                             truth_db=str(tmp_path / "sub" / "truth.db"))
    (tmp_path / "sub").mkdir()
    assert good.write_plane_ok({"ok": True, "ready": True}) == (True, None)


def test_poll_half_dead_alive_observes_no_miss_no_kill(tmp_path):
    """poll：body 200 但 ready=false 且进程存活 ⇒ emit half_dead + 升级，不计 miss、不降级/不杀。"""
    guard, paths, _, _ = make_prokaryon_guard(
        tmp_path, health_body={"ok": True, "ready": False}, alive=[7001])
    lease = kg.build_lease_payload(
        lease_id="lease-prok", guard_pid=os.getpid(), kernel_pid=7001,
        actual_port=kg.PROKARYON_CANONICAL_PORT,
        config_path=None, config_hash=None, adopted=False,
        fallback_used=False, fallback_reason=None, fallback_from=None,
        state="ready", generation=1, guard_seq=1, started_at="2026-11-20T00:00:00",
        canonical_port=kg.PROKARYON_CANONICAL_PORT,
    )
    assert kg.atomic_write_json(paths.lease, lease)
    guard._lease_into_memory(lease)
    assert guard.running is True

    assert guard.poll_once() is True
    assert guard._consec_miss == 0, "存活 pid 的 half_dead 只升级，不计 miss"
    on_disk = kg.read_lease(paths.lease)
    assert on_disk["state"] == "ready", "不得因 health miss 降级 lease"
    events = read_events(paths.events)
    assert any(e["event"] == "half_dead" for e in events)
    assert any(e["event"] == "kernel_slow_unobservable" for e in events)


# ---------------------------------------------------------------------------
# 5. 扫描面：prokaryon [canonical]；默认参数保持旧区间
# ---------------------------------------------------------------------------

_NETSTAT = """
  TCP    0.0.0.0:4096       0.0.0.0:0       LISTENING       1111
  TCP    0.0.0.0:23336      0.0.0.0:0       LISTENING       2222
  TCP    127.0.0.1:50000    127.0.0.1:23336 ESTABLISHED     3333
"""


def test_scan_ports_parameter_and_defaults():
    default_entries = kg.parse_netstat_listeners(_NETSTAT)
    assert [(e["port"], e["pid"]) for e in default_entries] == [(4096, 1111)]
    prok = kg.parse_netstat_listeners(
        _NETSTAT, ports=[kg.PROKARYON_CANONICAL_PORT])
    assert [(e["port"], e["pid"]) for e in prok] == [(23336, 2222)]
    strategy = kg.build_strategy(kg.BACKEND_PROKARYON)
    assert strategy.scan_ports == [kg.PROKARYON_CANONICAL_PORT]
    assert strategy.other_backend_ports == list(range(4096, 4116))
    # 未显式 ports 时 default_port_scan 语义 = 旧区间（同名函数签名向后兼容）
    import inspect
    sig = inspect.signature(kg.default_port_scan)
    assert sig.parameters["ports"].default is None


# ---------------------------------------------------------------------------
# 6. lease payload 通过 public schema 校验
# ---------------------------------------------------------------------------


def _validate_lease(lease: dict) -> None:
    schema_path = os.path.join(
        ROOT, "public", "schema", "kernel", "kernel_sidecar.schema.json")
    with open(schema_path, "r", encoding="utf-8") as fh:
        schema = json.load(fh)
    try:
        import jsonschema  # type: ignore
    except ImportError:  # 库缺失时手写 required/const 断言（并在此说明）
        for key in schema["required"]:
            assert key in lease, "lease 缺 required 字段: %s" % key
        assert lease["schemaVersion"] == "1.0.0"
        assert lease["kind"] == "kernel_lease"
        assert isinstance(lease["guardPid"], int) and lease["guardPid"] >= 1
        assert isinstance(lease["canonicalPort"], int)
        assert lease["state"] in ("starting", "ready", "degraded",
                                  "quiesced", "stopped")
        return
    jsonschema.validate(instance=lease, schema=schema)


def test_prokaryon_guard_writes_schema_valid_lease(tmp_path):
    contract = tmp_path / "provider_contract.json"
    contract.write_text('{"provider": "deepseek"}', encoding="utf-8")
    truth_db = tmp_path / "truth.db"
    guard, paths, _, _ = make_prokaryon_guard(
        tmp_path,
        health_body={"ok": True, "ready": True,
                     "counters": {"event_append_lag_ms": 10}},
        truth_db=str(truth_db),
        provider_contract=str(contract),
    )
    assert guard.apply_decision(
        {"action": "spawn", "port": kg.PROKARYON_CANONICAL_PORT}) is True
    lease = kg.read_lease(paths.lease)
    assert lease is not None
    assert lease["canonicalPort"] == kg.PROKARYON_CANONICAL_PORT
    assert lease["actualPort"] == kg.PROKARYON_CANONICAL_PORT
    assert lease["state"] == "ready"
    assert lease["configPath"] == str(contract)
    assert lease["configHash"] == kg.sha256_file(str(contract))
    _validate_lease(lease)     # public/schema/kernel/kernel_sidecar.schema.json


def test_prokaryon_spawn_argv_and_env(tmp_path):
    truth_db = tmp_path / "truth.db"
    contract = tmp_path / "provider_contract.json"
    guard, _, spawn_calls, _ = make_prokaryon_guard(
        tmp_path,
        health_body={"ok": True, "ready": True},
        truth_db=str(truth_db),
        provider_contract=str(contract),
    )
    # 用策略 argv 断言（不真的 Popen）
    cmd = guard.strategy.spawn_cmd(23336)
    assert cmd[:2] == [sys.executable, kg.PROKARYON_SERVER]
    assert cmd[cmd.index("--host") + 1] == "127.0.0.1"
    assert cmd[cmd.index("--port") + 1] == "23336"
    assert cmd[cmd.index("--db") + 1] == str(truth_db)
    # env：契约 §3.1 字段齐备，且不得删除/打印 key
    env = guard.strategy.prepare_env({"DEEPSEEK_API_KEY": "secret",
                                      "EUREKA_SPECTRUM_OFFSET": "1"}, 23336)
    for key in ("EUREKA_KERNEL_BACKEND", "EUREKA_KERNEL_PORT",
                "EUREKA_KERNEL_BASE_URL", "EUREKA_TRUTH_DB",
                "EUREKA_MODEL_RUNNER", "F701_MODEL_STREAM", "EUREKA_MODEL_REF",
                "EUREKA_PROVIDER_CONTRACT", "EUREKA_KERNEL_DEFAULT_MODEL",
                "EUREKA_KERNEL_MIRROR_LEGACY_LIMIT", "PYTHONPATH",
                "PYTHONUTF8", "NO_PROXY"):
        assert key in env
    assert env["EUREKA_KERNEL_BACKEND"] == "prokaryon"
    assert env["EUREKA_TRUTH_DB"] == str(truth_db)
    assert env["DEEPSEEK_API_KEY"] == "secret"     # 保留，不删
    assert "EUREKA_SPECTRUM_OFFSET" not in env
    assert spawn_calls == []                       # 纯断言，无真实 spawn


# ---------------------------------------------------------------------------
# 7. CLI：`--backend prokaryon` 被接受（RED 时 argparse 拒绝）
# ---------------------------------------------------------------------------


def test_cli_accepts_backend_prokaryon(tmp_path, capsys):
    code = kg.main([
        "--backend", "prokaryon", "--status",
        "--guard-path", str(tmp_path / "guard.json"),
        "--lease", str(tmp_path / "lease.json"),
    ])
    assert code == 0
    payload = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert payload["guardPresent"] is False
    assert payload["backend"] is None


def test_standalone_forwards_backend_args():
    args = types.SimpleNamespace(
        port=None, backend="prokaryon", truth_db="D:/db.sqlite",
        provider_contract="D:/c.json", model_ref="m", host="127.0.0.1",
        lease=None, guard_path=None, lock=None, launch_lock=None,
        reset_flag=None, events=None, birth_dir=None, stdout=None,
        stderr=None, guard_stdout=None, guard_stderr=None,
        poll_interval=None, miss_threshold=None, healthz_port=None,
        kernel_bin=None, config=None, env=[],
    )
    out = launcher._forward_args(args)
    assert "--backend" in out and "prokaryon" in out
    assert out[out.index("--truth-db") + 1] == "D:/db.sqlite"
    assert out[out.index("--provider-contract") + 1] == "D:/c.json"
    assert out[out.index("--model-ref") + 1] == "m"
    assert out[out.index("--host") + 1] == "127.0.0.1"


# ---------------------------------------------------------------------------
# 12. 2026-12-29 review #42: POSIX pid=0 placeholder must fail-closed
# ---------------------------------------------------------------------------


def test_evaluate_pid_zero_is_undecidable_not_non_kernel(tmp_path):
    # pid<=0 means "owner pid unavailable" (POSIX non-root psutil returns None):
    # it must be UNDECIDABLE (fail-closed), never NON_KERNEL.
    pred = prokaryon_predicate(
        tmp_path, pid=0, exe=sys.executable, cmdline=prokaryon_cmdline())
    result = pred.evaluate(0)
    assert result.verdict == kg.OWNER_UNDECIDABLE
    assert result.reason == "pid_unavailable"
    assert pred.evaluate(-5).verdict == kg.OWNER_UNDECIDABLE


def test_identify_pid_zero_preflight_undecidable(tmp_path):
    guard, _, _, _ = make_prokaryon_guard(tmp_path)
    assert guard._identify(0).verdict == kg.OWNER_UNDECIDABLE


def test_lease_is_valid_ignores_pid_zero_owner_placeholder(tmp_path):
    # A LISTEN scan entry with pid=0 ("could not see the owner") must not be
    # treated as a mismatch against the live lease pid.
    truth_db = str(tmp_path / "truth.db")
    contract = tmp_path / "provider_contract.json"
    contract.write_text('{"provider": "deepseek"}', encoding="utf-8")
    guard, paths, _, _ = make_prokaryon_guard(
        tmp_path,
        health_body={"ok": True, "ready": True,
                     "counters": {"event_append_lag_ms": 10}},
        own_scan=[{"port": kg.PROKARYON_CANONICAL_PORT, "pid": 0,
                   "state": "LISTENING"}],
        alive=[4242],
        truth_db=truth_db,
        provider_contract=str(contract),
    )
    lease = {
        "kind": kg.LEASING_KIND, "state": "ready",
        "pid": 4242, "actualPort": kg.PROKARYON_CANONICAL_PORT,
    }
    assert guard.lease_is_valid(lease) is True
    # A real (non-zero) different owner still fails the check.
    guard2, _, _, _ = make_prokaryon_guard(
        tmp_path,
        health_body={"ok": True, "ready": True},
        own_scan=[{"port": kg.PROKARYON_CANONICAL_PORT, "pid": 9999,
                   "state": "LISTENING"}],
        alive=[4242],
        truth_db=truth_db,
        provider_contract=str(contract),
    )
    assert guard2.lease_is_valid(lease) is False


def test_default_port_scan_posix_keeps_pid_zero_placeholder(monkeypatch):
    if os.name == "nt":
        pytest.skip("POSIX branch only")
    import types as _types

    class _FakeConn:
        def __init__(self, port, pid):
            self.status = "LISTEN"
            self.laddr = _types.SimpleNamespace(port=port)
            self.pid = pid

    fake = _types.SimpleNamespace(
        net_connections=lambda kind="tcp": [
            _FakeConn(23336, None),
            _FakeConn(23336, None),
            _FakeConn(4096, 1111),
            _FakeConn(50000, 3333),
        ]
    )
    monkeypatch.setitem(sys.modules, "psutil", fake)
    entries = kg.default_port_scan(ports=[23336])
    assert entries == [{"port": 23336, "pid": 0, "state": "LISTENING"}]
    default_entries = kg.default_port_scan(ports=None)
    assert [(e["port"], e["pid"]) for e in default_entries] == [(4096, 1111)]


def test_default_port_scan_posix_timeout_returns_none(monkeypatch):
    if os.name == "nt":
        pytest.skip("POSIX branch only")
    import time as _time
    import types as _types

    fake = _types.SimpleNamespace(
        net_connections=lambda kind="tcp": (_time.sleep(1.0) or [])
    )
    monkeypatch.setitem(sys.modules, "psutil", fake)
    assert kg.default_port_scan(timeout_s=0.05, ports=[23336]) is None


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
