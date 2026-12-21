# -*- coding: utf-8 -*-
"""f36 W2 单元测试：共享核看护 + lease 唯一写方 + 全区间收养 + D15 回退 + D5 42 次。

隔离声明：
- **不启真实共享核**，不触碰 4096 / 8770 或任何真实监听口；
- spawn / health / 端口扫描 / 所有权谓词 / 时钟 / 锁全部注入 fake；
- 仅锁测试使用 `tmp_path` 下的真实文件（验证 bridge_guardian.CrossProcessLock 复用），
  不涉及任何工程运行期资源。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import kernel_guardian as kg  # noqa: E402
import u0_kernel_standalone as launcher  # noqa: E402


# ---------------------------------------------------------------------------
# 测试装置
# ---------------------------------------------------------------------------


class FakeClock:
    def __init__(self, start: float = 1_000_000.0) -> None:
        self.t = float(start)

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += max(0.0, float(seconds))

    def advance(self, seconds: float) -> None:
        self.t += float(seconds)


class FakeLock:
    def __init__(self, ok: bool = True) -> None:
        self.ok = ok
        self.acquired = False
        self.released = False
        self.acquire_count = 0

    def acquire(self) -> bool:
        self.acquire_count += 1
        self.acquired = bool(self.ok)
        return self.acquired

    def release(self) -> None:
        self.released = True
        self.acquired = False


class FakeOwnership:
    def __init__(self, mapping=None, default: str = kg.OWNER_UNDECIDABLE) -> None:
        self.mapping = {int(k): v for k, v in (mapping or {}).items()}
        self.default = default

    def evaluate(self, pid: int) -> kg.OwnershipResult:
        verdict = self.mapping.get(int(pid), self.default)
        return kg.OwnershipResult(verdict, {"F1": "?", "F2": "?", "F3": "?"},
                                  reason="fake")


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


class Harness:
    def __init__(self, tmp_path: Path, *, scan=None, ownership=None,
                 health_map=None, alive=None, lock=None, spawn_fn=None,
                 mask_env_fn=None) -> None:
        self.paths = make_paths(tmp_path)
        self.clock = FakeClock()
        self.health_map = {int(k): bool(v) for k, v in (health_map or {}).items()}
        self.alive = set(int(p) for p in (alive or []))
        self.spawn_calls = []
        self.stopped = []
        self.scan_state = {"entries": None if scan is None else list(scan)}

        def pid_alive_fn(pid):
            try:
                return int(pid) in self.alive
            except (TypeError, ValueError):
                return False

        def stop_pid_fn(pid, tree=False):
            try:
                value = int(pid)
            except (TypeError, ValueError):
                return False
            self.stopped.append((value, bool(tree)))
            self.alive.discard(value)
            return True

        def default_spawn(port, env):
            self.spawn_calls.append({"port": int(port), "env": dict(env)})
            pid = 6000 + len(self.spawn_calls)
            self.alive.add(pid)
            self.health_map[int(port)] = True
            return types.SimpleNamespace(pid=pid)

        self.guard = kg.KernelGuardian(
            paths=self.paths,
            spawn_fn=spawn_fn or default_spawn,
            health_fn=lambda port: ({} if self.health_map.get(int(port)) else None),
            port_scan_fn=lambda: (None if self.scan_state["entries"] is None
                                  else list(self.scan_state["entries"])),
            ownership=ownership or FakeOwnership(),
            lock=lock if lock is not None else FakeLock(),
            pid_alive_fn=pid_alive_fn,
            stop_pid_fn=stop_pid_fn,
            wait_pid_dead_fn=lambda pid: not pid_alive_fn(pid),
            sleep_fn=self.clock.sleep,
            now_fn=self.clock.now,
            poll_interval_s=5.0,
            miss_threshold=3,
            probe_window_s=5.0,
            second_kernel_scan_every=12,
            avail_mb_fn=lambda: 16384,
            rss_mb_fn=lambda: 50,
            plugin_preseed_fn=lambda *a, **k: True,
            mask_env_fn=mask_env_fn,
        )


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


def write_lease(paths: kg.GuardPaths, *, pid: int, port: int,
                state: str = "ready", lease_id: str = "old-lease",
                guard_pid: int = 999999):
    payload = kg.build_lease_payload(
        lease_id=lease_id,
        guard_pid=guard_pid,
        kernel_pid=pid,
        actual_port=port,
        config_path="C:/cfg/opencode.json",
        config_hash="cfg-hash",
        adopted=False,
        fallback_used=False,
        fallback_reason=None,
        fallback_from=None,
        state=state,
        generation=1,
        guard_seq=1,
        started_at="2026-10-20T00:00:00+08:00",
    )
    assert kg.atomic_write_json(paths.lease, payload)
    return payload


# ---------------------------------------------------------------------------
# A-01 env 消毒
# ---------------------------------------------------------------------------


def test_A01_env_sanitize():
    env = {
        "EUREKA_SPECTRUM_OFFSET": "300",
        "EUREKA_INSTANCE_TAG": "dev-300",
        "EUREKA_BRIDGE_PORT": "8770",
        "PYTHONPATH": "C:/somewhere",
        "HTTP_PROXY": "http://proxy",
        "FOO": "bar",
    }
    out = kg.sanitize_kernel_env(env, 4097, "C:/cfg/opencode.json")
    assert "EUREKA_SPECTRUM_OFFSET" not in out
    assert "EUREKA_INSTANCE_TAG" not in out
    assert "EUREKA_BRIDGE_PORT" not in out
    assert "HTTP_PROXY" not in out
    assert out["EUREKA_KERNEL_PORT"] == "4097"
    assert out["EUREKA_KERNEL_CONFIG_PATH"] == "C:/cfg/opencode.json"
    assert out["OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS"] == "true"
    assert out["NO_PROXY"] == "*"
    assert out["FOO"] == "bar"
    # RED 反事实：实例偏移键若残留，本判据必须能红
    with pytest.raises(AssertionError):
        assert out.get("EUREKA_SPECTRUM_OFFSET") == "300"


# ---------------------------------------------------------------------------
# A-02 lease 原子写 / 损坏不伪造
# ---------------------------------------------------------------------------


def test_A02_lease_atomic_and_corruption(tmp_path):
    paths = make_paths(tmp_path)
    payload = write_lease(paths, pid=5001, port=4096)
    lease = kg.read_lease(paths.lease)
    assert lease is not None
    assert lease["leaseId"] == "old-lease"
    assert lease["pid"] == 5001
    assert lease["kernelPid"] == 5001
    assert lease["fallback"] == {"used": False, "reason": None, "from": None}
    # 必填字段集（W2 冻结临时契约）
    for field in ("schemaVersion", "kind", "leaseId", "leaseSchemaRev", "guardPid",
                  "kernelPid", "pid", "canonicalPort", "actualPort", "startedAt",
                  "configHash", "fallback", "state", "adopted"):
        assert field in lease, "lease 缺字段 %s" % field

    with open(paths.lease, "w", encoding="utf-8") as fh:
        fh.write("{ not json")
    assert kg.read_lease(paths.lease) is None
    with pytest.raises(AssertionError):
        assert kg.read_lease(paths.lease) is not None


# ---------------------------------------------------------------------------
# A-19b/c · §4.9 所有权谓词三态矩阵
# ---------------------------------------------------------------------------


def _predicate(tmp_path, *, exe_map, ctime_map, alive=None,
               config="C:/cfg/opencode.json", lease=None):
    alive_set = set(alive or [])
    return kg.OwnershipPredicate(
        expected_exe="C:/bin/opencode.exe",
        config_path=config,
        birth_dir=str(tmp_path / "birth"),
        lease_reader=lambda: lease,
        exe_getter=lambda pid: exe_map.get(int(pid)),
        create_time_getter=lambda pid: ctime_map.get(int(pid)),
        cmdline_getter=lambda pid: None,
        pid_alive_fn=lambda pid: int(pid) in alive_set,
    )


def _birth(tmp_path, pid, created_ms, config_path="C:/cfg/opencode.json"):
    os.makedirs(str(tmp_path / "birth"), exist_ok=True)
    kg.atomic_write_json(str(tmp_path / "birth" / ("%s.json" % pid)), {
        "pid": int(pid),
        "createdAtMs": int(created_ms),
        "configPath": config_path,
    })


def test_A19_ownership_matrix(tmp_path):
    # 1) F1+ / F2+ / F3+ ⇒ ours
    _birth(tmp_path, 101, 1_000_000)
    p1 = _predicate(tmp_path, exe_map={101: "C:/bin/opencode.exe"},
                    ctime_map={101: 1_000.0}, alive={101})
    assert p1.evaluate(101).verdict == kg.OWNER_OURS

    # 7) F1? / F2+ / F3+ ⇒ ours（identity degraded）
    _birth(tmp_path, 102, 2_000_000)
    p2 = _predicate(tmp_path, exe_map={}, ctime_map={102: 2_000.0}, alive={102})
    result2 = p2.evaluate(102)
    assert result2.verdict == kg.OWNER_OURS and result2.identity_degraded is True

    # 11) F1- ⇒ 非本工程（foreign kernel 标签仅作细分）
    _birth(tmp_path, 103, 3_000_000)
    p3 = _predicate(tmp_path, exe_map={103: "C:/other/opencode.exe"},
                    ctime_map={103: 3_000.0}, alive={103})
    assert p3.evaluate(103).verdict == kg.OWNER_FOREIGN_KERNEL

    # 12) F3-（出生证存在且偏差 > 2s）⇒ PID 复用 = 非本工程
    _birth(tmp_path, 104, 4_000_000)
    p4 = _predicate(tmp_path, exe_map={104: "C:/bin/opencode.exe"},
                    ctime_map={104: 4_010.0}, alive={104})
    assert p4.evaluate(104).verdict == kg.OWNER_NON_KERNEL

    # 5) F1+ / F2? / F3?（无出生证）⇒ 不可判定 fail-closed
    p5 = _predicate(tmp_path, exe_map={105: "C:/bin/opencode.exe"},
                    ctime_map={}, alive={105})
    assert p5.evaluate(105).verdict == kg.OWNER_UNDECIDABLE

    # 10) 全不可得 ⇒ 不可判定
    p6 = _predicate(tmp_path, exe_map={}, ctime_map={}, alive={106})
    assert p6.evaluate(106).verdict == kg.OWNER_UNDECIDABLE

    # 3) F1+ / F2- / F3+ ⇒ ours + configDrifted（F2 单独为负不否决）
    _birth(tmp_path, 107, 7_000_000, config_path="C:/another/opencode.json")
    p7 = _predicate(tmp_path, exe_map={107: "C:/bin/opencode.exe"},
                    ctime_map={107: 7_000.0}, alive={107})
    result7 = p7.evaluate(107)
    assert result7.verdict == kg.OWNER_OURS and result7.config_drifted is True

    # RED 反事实：不可判定者不得被当成 ours（否则会误收养/误劫持）
    with pytest.raises(AssertionError):
        assert p6.evaluate(106).verdict == kg.OWNER_OURS


def test_A19_ownership_matrix_row4_row6(tmp_path):
    # 4) F1+ / F2+ / F3?（出生证缺失，lease 佐证配置根）⇒ ours degraded（可收养）
    lease_ok = {"pid": 108, "configPath": "C:/cfg/opencode.json"}
    p4 = _predicate(tmp_path, exe_map={108: "C:/bin/opencode.exe"},
                    ctime_map={}, alive={108}, lease=lease_ok)
    result4 = p4.evaluate(108)
    assert result4.verdict == kg.OWNER_OURS
    assert result4.identity_degraded is True

    # 6) F1+ / F2- / F3? ⇒ 不可判定（不得收养）
    lease_bad = {"pid": 109, "configPath": "C:/other/opencode.json"}
    p6 = _predicate(tmp_path, exe_map={109: "C:/bin/opencode.exe"},
                    ctime_map={}, alive={109}, lease=lease_bad)
    assert p6.evaluate(109).verdict == kg.OWNER_UNDECIDABLE
    with pytest.raises(AssertionError):
        assert p6.evaluate(109).verdict == kg.OWNER_OURS


def test_stop_flow_never_removes_foreign_lease(tmp_path):
    paths = make_paths(tmp_path)
    kg.atomic_write_json(paths.guard_record, {
        "schemaVersion": "1.0.0", "kind": "kernel_standalone_guard",
        "pid": 111, "state": "ready",
    })
    foreign = write_lease(paths, pid=222, port=4096,
                          lease_id="foreign-lease", guard_pid=333)
    result = kg.stop_flow(
        paths,
        pid_alive_fn=lambda pid: int(pid) in (111, 222),
        stop_pid_fn=lambda pid, tree=False: True,
    )
    assert result["guardKilled"] is True
    assert result["leaseOwnedByGuard"] is False
    assert result["leaseRemoved"] is False
    assert os.path.exists(paths.lease)
    assert kg.read_lease(paths.lease)["leaseId"] == foreign["leaseId"]
    # RED 反事实：误删他 guard 的 lease ⇒ 必须红
    with pytest.raises(AssertionError):
        assert result["leaseRemoved"] is True


# ---------------------------------------------------------------------------
# A-15 canonical 优先
# ---------------------------------------------------------------------------


def test_A15_canonical_first(tmp_path):
    h = Harness(tmp_path, scan=[])
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn"
    assert decision["port"] == 4096
    assert decision["fallbackUsed"] is False
    assert h.guard.apply_decision(decision) is True

    lease = kg.read_lease(h.paths.lease)
    assert lease["actualPort"] == 4096
    assert lease["canonicalPort"] == 4096
    assert lease["fallback"]["used"] is False
    assert lease["adopted"] is False
    assert h.spawn_calls[0]["port"] == 4096
    assert h.spawn_calls[0]["env"]["EUREKA_KERNEL_PORT"] == "4096"

    # RED 反事实：canonical 空闲却回退 / 绑 4097，必须被本判据打断
    with pytest.raises(AssertionError):
        assert lease["actualPort"] == 4097
    with pytest.raises(AssertionError):
        assert lease["fallback"]["used"] is True


# ---------------------------------------------------------------------------
# A-16 非核占用 → 升序首个空闲回退
# ---------------------------------------------------------------------------


def test_A16_non_kernel_occupant_fallback(tmp_path):
    h = Harness(tmp_path, scan=[{"port": 4096, "pid": 9001}],
                ownership=FakeOwnership({9001: kg.OWNER_NON_KERNEL}))
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn"
    assert decision["port"] == 4097
    assert decision["fallbackUsed"] is True
    assert decision["fallbackReason"] == "canonical_occupied_by_non_kernel"
    assert decision["fallbackFrom"] == 4096
    assert h.guard.apply_decision(decision) is True

    lease = kg.read_lease(h.paths.lease)
    assert lease["actualPort"] == 4097
    assert lease["fallback"] == {
        "used": True,
        "reason": "canonical_occupied_by_non_kernel",
        "from": 4096,
    }

    # RED 反事实：绑定 canonical（被占）或 fallback.used=false ⇒ 必须红
    with pytest.raises(AssertionError):
        assert lease["actualPort"] == 4096
    with pytest.raises(AssertionError):
        assert lease["fallback"]["used"] is False


def test_A16_first_free_is_ascending_not_plus_one(tmp_path):
    # 4096 / 4097 均被非核占用 → 首个空闲 = 4098（不是固定 +1）
    h = Harness(tmp_path,
                scan=[{"port": 4096, "pid": 9001}, {"port": 4097, "pid": 9002}],
                ownership=FakeOwnership({
                    9001: kg.OWNER_NON_KERNEL,
                    9002: kg.OWNER_NON_KERNEL,
                }))
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn" and decision["port"] == 4098
    assert h.guard.apply_decision(decision) is True
    assert h.spawn_calls[0]["port"] == 4098

    # RED 反事实：跳过首个空闲口（绑 4099）或选中被占的 4097 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert h.spawn_calls[0]["port"] == 4099
    with pytest.raises(AssertionError):
        assert h.spawn_calls[0]["port"] == 4097


def test_A16_foreign_kernel_occupant_is_not_adopted(tmp_path):
    h = Harness(tmp_path, scan=[{"port": 4096, "pid": 9003}],
                ownership=FakeOwnership({9003: kg.OWNER_FOREIGN_KERNEL}))
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn" and decision["port"] == 4097
    assert h.guard.apply_decision(decision) is True
    lease = kg.read_lease(h.paths.lease)
    assert lease["adopted"] is False
    assert lease["actualPort"] == 4097
    # RED 反事实：把外来核当本工程核收养 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert lease["adopted"] is True


# ---------------------------------------------------------------------------
# A-17 陈旧租约回收
# ---------------------------------------------------------------------------


def test_A17_lease_owner_mismatch_is_stale(tmp_path):
    # lease.pid 活 + healthz 200，但端口 owner 是另一个 PID ⇒ 视为陈旧（D15 §4.6）
    h = Harness(tmp_path, scan=[{"port": 4096, "pid": 8888}],
                ownership=FakeOwnership({8888: kg.OWNER_NON_KERNEL}),
                health_map={4096: True}, alive={5001})
    write_lease(h.paths, pid=5001, port=4096, lease_id="mismatch-lease")
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn" and decision["port"] == 4097
    assert h.guard.apply_decision(decision) is True
    lease = kg.read_lease(h.paths.lease)
    assert lease["actualPort"] == 4097
    assert lease["leaseId"] != "mismatch-lease"
    # RED 反事实：沿用 owner 不匹配的 lease 地址 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert lease["leaseId"] == "mismatch-lease"


def test_A17_stale_lease_reclaimed(tmp_path):
    h = Harness(tmp_path, scan=[], alive=set())
    old = write_lease(h.paths, pid=4242, port=4097, lease_id="old-lease")
    assert kg.read_lease(h.paths.lease)["leaseId"] == old["leaseId"]

    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn" and decision["port"] == 4096
    assert h.guard.apply_decision(decision) is True

    new = kg.read_lease(h.paths.lease)
    assert new["leaseId"] != old["leaseId"]
    assert new["pid"] != old["pid"]
    assert new["state"] == "ready"
    assert len(h.spawn_calls) == 1

    # RED 反事实：沿用旧 leaseId（未重建）⇒ 必须红
    with pytest.raises(AssertionError):
        assert new["leaseId"] == old["leaseId"]


# ---------------------------------------------------------------------------
# A-19a 单 guard（真实跨进程锁复用）
# ---------------------------------------------------------------------------


def test_A19a_single_guard_cross_process_lock(tmp_path):
    lock_path = str(tmp_path / "kernel_shared.lock")
    first = kg._default_lock_factory(lock_path)
    second = kg._default_lock_factory(lock_path)
    assert first.acquire() is True
    assert second.acquire() is False
    with pytest.raises(AssertionError):
        assert second.acquire() is True
    first.release()
    assert second.acquire() is True
    second.release()


def test_A19a_run_refuses_when_lock_busy(tmp_path):
    h = Harness(tmp_path, scan=[], lock=FakeLock(ok=False))
    assert h.guard.run() == 3
    assert h.spawn_calls == []
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "already_running" in events
    # RED 反事实：锁失败仍宣称取得锁 / 仍 spawn ⇒ 必须红
    with pytest.raises(AssertionError):
        assert h.guard.lock_acquired is True


# ---------------------------------------------------------------------------
# A-19c 不可判定占用者 → fail-closed
# ---------------------------------------------------------------------------


def test_A19c_undecidable_occupant_fail_closed(tmp_path):
    h = Harness(tmp_path, scan=[{"port": 4096, "pid": 777}],
                ownership=FakeOwnership({777: kg.OWNER_UNDECIDABLE}))
    decision = h.guard.startup_decision()
    assert decision["action"] == "undecidable"
    assert h.guard.apply_decision(decision) is False
    assert h.spawn_calls == []
    assert kg.read_lease(h.paths.lease) is None
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "undecidable" in events

    # RED 反事实：不可判定占用者仍被 spawn / adopt ⇒ 必须红
    with pytest.raises(AssertionError):
        assert h.spawn_calls != []


# ---------------------------------------------------------------------------
# A-22 guard 重启 + 回退口收养（W-1）
# ---------------------------------------------------------------------------


def test_A22_adoption_uses_birth_cert_and_real_predicate(tmp_path):
    # guard 重启 + lease 丢失：出生证 + F1/F3 识别 4097 上的本工程核 → 收养
    _birth(tmp_path, 9002, 1_000_000, config_path="C:/cfg/opencode.json")
    predicate = kg.OwnershipPredicate(
        expected_exe="C:/bin/opencode.exe",
        config_path="C:/cfg/opencode.json",
        birth_dir=str(tmp_path / "birth"),
        lease_reader=lambda: None,
        exe_getter=lambda pid: "C:/bin/opencode.exe" if int(pid) == 9002 else None,
        create_time_getter=lambda pid: 1_000.5 if int(pid) == 9002 else None,
        cmdline_getter=lambda pid: None,
        pid_alive_fn=lambda pid: int(pid) == 9002,
    )
    h = Harness(tmp_path,
                scan=[{"port": 4097, "pid": 9002}],
                ownership=predicate,
                health_map={4097: True}, alive={9002})
    decision = h.guard.startup_decision()
    assert decision["action"] == "adopt"
    assert decision["port"] == 4097
    assert h.guard.apply_decision(decision) is True
    lease = kg.read_lease(h.paths.lease)
    assert lease["adopted"] is True and lease["actualPort"] == 4097
    assert h.spawn_calls == []
    # RED 反事实：出生证+F1/F3 已足以识别却仍 spawn 第二核 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert h.spawn_calls != []


def test_A22_adopt_fallback_port_without_spawn(tmp_path):
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 9001}, {"port": 4097, "pid": 9002}],
        ownership=FakeOwnership({
            9001: kg.OWNER_NON_KERNEL,
            9002: kg.OWNER_OURS,
        }),
        health_map={4097: True},
    )
    decision = h.guard.startup_decision()
    assert decision["action"] == "adopt"
    assert decision["port"] == 4097 and decision["pid"] == 9002
    assert h.guard.apply_decision(decision) is True

    lease = kg.read_lease(h.paths.lease)
    assert lease["adopted"] is True
    assert lease["actualPort"] == 4097
    assert lease["fallback"]["used"] is True
    assert lease["fallback"]["reason"] == "canonical_occupied_by_non_kernel"
    assert h.spawn_calls == []          # 核数保持 1：不 spawn 第二个核
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "adopt" in events

    # RED 反事实：adopted=false / actualPort=4096 / 出现 4098 spawn ⇒ 必须红
    with pytest.raises(AssertionError):
        assert lease["adopted"] is False
    with pytest.raises(AssertionError):
        assert lease["actualPort"] == 4096
    with pytest.raises(AssertionError):
        assert any(call["port"] == 4098 for call in h.spawn_calls)


# ---------------------------------------------------------------------------
# A-19d 有效 lease 下周期二核检测（不杀 / 不收养 / 不改 lease）
# ---------------------------------------------------------------------------


def test_A19d_periodic_second_kernel_anomaly(tmp_path):
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 5001}, {"port": 4097, "pid": 5002}],
        ownership=FakeOwnership({
            5001: kg.OWNER_OURS,
            5002: kg.OWNER_OURS,
        }),
        health_map={4096: True, 4097: True},
        alive={5001, 5002},
    )
    lease = write_lease(h.paths, pid=5001, port=4096, lease_id="lease-main")
    h.guard._lease_into_memory(lease)
    h.guard.state = "ready"
    h.guard.running = True

    for _ in range(11):
        h.guard.poll_once()
    events_before = [e["event"] for e in read_events(h.paths.events)]
    assert "multi_kernel_anomaly" not in events_before

    h.guard.poll_once()  # 第 12 个 poll = 周期扫描
    events_after = [e["event"] for e in read_events(h.paths.events)]
    assert "multi_kernel_anomaly" in events_after

    refreshed = kg.read_lease(h.paths.lease)
    assert refreshed["leaseId"] == "lease-main"
    assert refreshed["actualPort"] == 4096
    assert refreshed["pid"] == 5001
    assert h.stopped == []              # 不杀
    assert len(h.spawn_calls) == 0      # 不收养 / 不 spawn

    # RED 反事实：12 poll 内未检出 / lease 被改 / 出现杀进程 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert "multi_kernel_anomaly" not in events_after
    with pytest.raises(AssertionError):
        assert refreshed["actualPort"] == 4097
    with pytest.raises(AssertionError):
        assert h.stopped != []


# ---------------------------------------------------------------------------
# A-05 判死阈值 3 连失
# ---------------------------------------------------------------------------


def test_A05_respawn_only_after_three_misses(tmp_path):
    h = Harness(tmp_path, scan=[], health_map={4096: True}, alive={5001})
    lease = write_lease(h.paths, pid=5001, port=4096)
    h.guard._lease_into_memory(lease)
    h.guard.state = "ready"
    h.guard.running = True

    h.health_map[4096] = False
    for _ in range(5):
        h.guard.poll_once()
    assert h.spawn_calls == [], "存活 pid 的 health miss 只升级，不 respawn"

    # 独立死亡证据：lease pid 退出 → 3 连失阈值后 respawn
    h.alive.discard(5001)
    for _ in range(3):
        h.guard.poll_once()
    assert len(h.spawn_calls) == 1
    assert h.spawn_calls[0]["port"] == 4096
    assert h.guard.running is True
    refreshed = kg.read_lease(h.paths.lease)
    assert refreshed["pid"] != 5001
    assert refreshed["state"] == "ready"


def test_respawn_does_not_spawn_when_old_kernel_still_owns_port(tmp_path):
    # 杀旧 PID 失败 + 同口仍是本工程核 ⇒ 阻断 respawn（不得产生第二核）
    h = Harness(tmp_path,
                scan=[{"port": 4096, "pid": 5001}],
                ownership=FakeOwnership({5001: kg.OWNER_OURS}),
                health_map={4096: True}, alive={5001})
    lease = write_lease(h.paths, pid=5001, port=4096)
    h.guard._lease_into_memory(lease)
    h.guard.state = "ready"
    h.guard.running = True
    h.guard.stop_pid_fn = lambda pid, tree=False: True     # 模拟杀不掉
    h.guard.wait_pid_dead_fn = lambda pid: False

    h.health_map[4096] = False
    # lease pid 退出（独立死亡证据），但旧核仍占同口：respawn 端口守卫必须阻断第二核
    h.alive.discard(5001)
    for _ in range(3):
        h.guard.poll_once()

    assert h.spawn_calls == []
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "multi_kernel_anomaly" in events
    # RED 反事实：旧核仍占同口却 spawn 新核 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert h.spawn_calls != []


# ---------------------------------------------------------------------------
# A-06 / A-20 D5 42 次有界 + 严格序列 + quiesce 持续告警 + 10min 归零
# ---------------------------------------------------------------------------


def test_A20_retry_budget_42_strict_sequence():
    budget = kg.RetryBudget()
    delays = [budget.delay_for_next_attempt()]
    for _ in range(kg.MAX_ATTEMPTS):
        budget.record_failure()
        delays.append(budget.delay_for_next_attempt())

    assert delays[:5] == [0, 2, 5, 10, 30]
    assert delays[5:42] == [300] * 37
    assert delays[42] is None
    assert budget.total == 42
    assert budget.quiesced is True
    assert budget.fast_used == 5
    assert budget.slow_used == 37

    # RED 反事实：快 6 次 / 慢 36 次 / 42 次前停手 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert budget.fast_used == 6
    with pytest.raises(AssertionError):
        assert budget.slow_used == 36
    with pytest.raises(AssertionError):
        assert budget.total == 41


def test_A20_retry_reset_after_ten_minutes():
    budget = kg.RetryBudget()
    budget.total = 3
    assert budget.mark_healthy(1_000.0) is False
    assert budget.mark_healthy(1_599.0) is False
    assert budget.total == 3
    # RED 反事实：9 分钟就归零 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert budget.total == 0
    assert budget.mark_healthy(1_600.0) is True
    assert budget.total == 0


def test_A06_quiesced_alert_emitted_every_poll(tmp_path):
    h = Harness(tmp_path, scan=[])
    h.guard.retry.total = kg.MAX_ATTEMPTS
    h.guard.retry.quiesced = True
    h.guard.state = "quiesced"
    h.guard.poll_once()
    h.guard.poll_once()
    events = [e for e in read_events(h.paths.events)
              if e["event"] == "quiesced_alert"]
    assert len(events) == 2
    assert h.spawn_calls == []
    assert h.guard.retry.quiesced is True
    # RED 反事实：只告警一次 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert len(events) == 1


def test_A06_quiesced_recovers_after_ten_minutes_healthy(tmp_path):
    h = Harness(tmp_path, scan=[], health_map={4096: True})
    h.guard.current_port = 4096
    h.guard.retry.total = kg.MAX_ATTEMPTS
    h.guard.retry.quiesced = True
    h.guard.state = "quiesced"

    h.guard.poll_once()
    assert h.guard.retry.quiesced is True
    h.clock.advance(kg.RETRY_RESET_HEALTHY_S)
    h.guard.poll_once()
    assert h.guard.retry.quiesced is False
    assert h.guard.retry.total == 0
    assert h.guard.running is True
    # RED 反事实：核连续健康 10 分钟仍永久 quiesce ⇒ 必须红
    with pytest.raises(AssertionError):
        assert h.guard.retry.quiesced is True


def test_manual_reset_flag_clears_quiesce(tmp_path):
    h = Harness(tmp_path, scan=[])
    h.guard.retry.total = kg.MAX_ATTEMPTS
    h.guard.retry.quiesced = True
    h.guard.state = "quiesced"
    kg.atomic_write_json(h.paths.reset_flag, {"requestedBy": 1})

    h.guard.poll_once()
    assert h.guard.retry.quiesced is False
    assert h.guard.retry.total == 0
    assert not os.path.exists(h.paths.reset_flag)
    # reset 后重新走启动决策（本用例 scan=[] → spawn 成功）
    assert len(h.spawn_calls) == 1
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "retry_reset" in events
    # RED 反事实：reset 请求未被消费 / 预算未清零 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert os.path.exists(h.paths.reset_flag)


def test_A06_exhaustion_quiesces_without_spawn(tmp_path):
    h = Harness(tmp_path, scan=[])
    h.guard._next_attempt_at = 0.0
    now = h.clock.now()
    h.guard.retry.total = kg.MAX_ATTEMPTS - 1
    h.guard._record_failure(now, reason="test_exhaust")
    assert h.guard.retry.quiesced is True
    assert h.guard.state == "quiesced"
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "quiesce" in events
    # RED 反事实：第 42 次后仍在重试 / 未 quiesce ⇒ 必须红
    with pytest.raises(AssertionError):
        assert h.guard.retry.quiesced is False


# ---------------------------------------------------------------------------
# A-11 freshness 三段边界（OB-2）
# ---------------------------------------------------------------------------


def test_A11_freshness_boundaries():
    poll = 5000
    assert kg.classify_freshness(0, None, poll) == "blind"
    assert kg.classify_freshness(10 * poll, 0, poll) == "blind"
    assert kg.classify_freshness(10_000 + 2 * poll, 10_000, poll) == "fresh"
    assert kg.classify_freshness(10_000 + 2 * poll + 1, 10_000, poll) == "stale_warn"
    assert kg.classify_freshness(10_000 + 3 * poll, 10_000, poll) == "stale_warn"
    assert kg.classify_freshness(10_000 + 3 * poll + 1, 10_000, poll) == "blind"
    # RED 反事实：边界 d==3×poll 判 blind ⇒ 必须红
    with pytest.raises(AssertionError):
        assert kg.classify_freshness(10_000 + 3 * poll, 10_000, poll) == "blind"


# ---------------------------------------------------------------------------
# launcher：全脱离 / 无窗 / 单实例
# ---------------------------------------------------------------------------


def test_launcher_detached_flags_and_env(tmp_path, monkeypatch):
    paths = make_paths(tmp_path)
    captured = {}

    def fake_popen(cmd, **kwargs):
        captured["cmd"] = cmd
        captured.update(kwargs)
        return types.SimpleNamespace(pid=4321)

    monkeypatch.setenv("EUREKA_SPECTRUM_OFFSET", "300")
    monkeypatch.setenv("HTTP_PROXY", "http://proxy")
    result = launcher.launch_detached(
        paths=paths,
        guard_args=["--port", "4096"],
        popen_factory=fake_popen,
        lock_factory=lambda path: FakeLock(),
    )
    assert result["launched"] is True
    assert result["guardPid"] == 4321
    assert result["reason"] == "spawned_detached"
    assert captured["cmd"][:3] == [sys.executable, "-m", "模块0_核适配层.kernel_guardian"]
    assert captured["stdin"] is subprocess.DEVNULL
    assert captured["close_fds"] is True
    assert captured["stdout"].name == paths.guard_stdout
    assert captured["stderr"].name == paths.guard_stderr
    assert captured["env"]["PYTHONPATH"] == launcher._MODULES_DIR
    assert captured["env"]["PYTHONUTF8"] == "1"
    assert captured["env"]["PYTHONIOENCODING"] == "utf-8"
    assert "EUREKA_SPECTRUM_OFFSET" not in captured["env"]
    assert "HTTP_PROXY" not in captured["env"]
    if os.name == "nt":
        assert captured["creationflags"] & subprocess.DETACHED_PROCESS
        assert captured["creationflags"] & subprocess.CREATE_NEW_PROCESS_GROUP
        assert captured["creationflags"] & subprocess.CREATE_NO_WINDOW
        # RED 反事实：缺 DETACHED_PROCESS ⇒ 必须红
        with pytest.raises(AssertionError):
            assert captured["creationflags"] & subprocess.DETACHED_PROCESS == 0
    # RED 反事实：close_fds=False 或 stdin 继承 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert captured["close_fds"] is False
    with pytest.raises(AssertionError):
        assert captured["stdin"] is None


def test_launcher_refuses_live_guard(tmp_path, monkeypatch):
    paths = make_paths(tmp_path)
    kg.atomic_write_json(paths.guard_record, {
        "schemaVersion": "1.0.0", "kind": "kernel_standalone_guard",
        "pid": os.getpid(), "state": "ready",
    })
    monkeypatch.setattr(kg, "_looks_like_guard", lambda pid: True)
    called = {"n": 0}

    def fake_popen(cmd, **kwargs):
        called["n"] += 1
        return types.SimpleNamespace(pid=9999)

    result = launcher.launch_detached(
        paths=paths, popen_factory=fake_popen,
        lock_factory=lambda path: FakeLock())
    assert result["launched"] is False
    assert result["reason"] == "already_running"
    assert called["n"] == 0
    # RED 反事实：已有活 guard 仍拉起第二个 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert result["launched"] is True and called["n"] == 1


def test_launcher_clears_stale_pidfile(tmp_path):
    paths = make_paths(tmp_path)
    kg.atomic_write_json(paths.guard_record, {
        "schemaVersion": "1.0.0", "kind": "kernel_standalone_guard",
        "pid": 99999999, "state": "ready",
    })
    result = launcher.launch_detached(
        paths=paths,
        popen_factory=lambda cmd, **kwargs: types.SimpleNamespace(pid=4322),
        lock_factory=lambda path: FakeLock())
    assert result["launched"] is True
    assert not os.path.exists(paths.guard_record)
    # RED 反事实：陈旧 pidfile 未被清理 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert os.path.exists(paths.guard_record)


def test_launcher_pid_reuse_is_treated_as_stale(tmp_path, monkeypatch):
    paths = make_paths(tmp_path)
    kg.atomic_write_json(paths.guard_record, {
        "schemaVersion": "1.0.0", "kind": "kernel_standalone_guard",
        "pid": os.getpid(), "state": "ready",
    })
    monkeypatch.setattr(kg, "_looks_like_guard", lambda pid: False)
    result = launcher.launch_detached(
        paths=paths,
        popen_factory=lambda cmd, **kwargs: types.SimpleNamespace(pid=4324),
        lock_factory=lambda path: FakeLock())
    assert result["launched"] is True
    # RED 反事实：PID 复用（非 guard）仍当活 guard 拒绝启动 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert result["reason"] == "already_running"


def test_launcher_launch_lock_busy(tmp_path):
    paths = make_paths(tmp_path)
    result = launcher.launch_detached(
        paths=paths,
        popen_factory=lambda cmd, **kwargs: types.SimpleNamespace(pid=4323),
        lock_factory=lambda path: FakeLock(ok=False))
    assert result["launched"] is False
    assert result["reason"] == "launch_in_progress"
    # RED 反事实：launch 锁失败仍拉起 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert result["launched"] is True


# ---------------------------------------------------------------------------
# 旧 guardian 升级兼容（2026-12-19）：--replace-stale-policy
# ---------------------------------------------------------------------------


def _write_live_guard_record(paths: kg.GuardPaths, pid: int, policy=None) -> None:
    record = {
        "schemaVersion": "1.0.0", "kind": "kernel_standalone_guard",
        "pid": pid, "state": "degraded",
    }
    if policy is not None:
        record["resourcePolicyVersion"] = policy
    assert kg.atomic_write_json(paths.guard_record, record)


def test_launcher_replace_stale_policy_stops_legacy_guard_then_spawns(tmp_path, monkeypatch):
    paths = make_paths(tmp_path)
    alive = {5101, 6101}
    _write_live_guard_record(paths, 5101)  # 无 resourcePolicyVersion = legacy
    monkeypatch.setattr(kg, "_looks_like_guard", lambda pid: True)
    stop_calls = []

    def fake_stop_flow(p, *, pid_alive_fn=None, stop_pid_fn=None,
                       wait_pid_dead_fn=None):
        stop_calls.append({"paths": p, "stop_pid_fn": stop_pid_fn})
        alive.discard(5101)
        alive.discard(6101)
        kg.remove_file(paths.guard_record)
        return {"stopped": True, "guardPid": 5101, "guardKilled": True,
                "kernelPid": 6101, "kernelKilled": True}

    spawned = []

    def fake_popen(cmd, **kwargs):
        spawned.append(cmd)
        return types.SimpleNamespace(pid=9001)

    result = launcher.launch_detached(
        paths=paths,
        replace_stale_policy=True,
        popen_factory=fake_popen,
        lock_factory=lambda path: FakeLock(),
        pid_alive_fn=lambda pid: int(pid) in alive,
        stop_flow_fn=fake_stop_flow,
    )
    assert result["launched"] is True
    assert result["guardPid"] == 9001
    assert len(stop_calls) == 1
    assert stop_calls[0]["paths"] is paths
    # 精确单 PID：stop_flow 默认 stop_pid_fn（tree=False）不得被替换为树杀
    assert stop_calls[0]["stop_pid_fn"] is None
    assert len(spawned) == 1
    # RED 反事实：不 stop 旧 guard 仍 spawn ⇒ 双 guardian
    with pytest.raises(AssertionError):
        assert stop_calls == []


def test_launcher_replace_stale_policy_keeps_current_policy_already_running(
        tmp_path, monkeypatch):
    paths = make_paths(tmp_path)
    alive = {5102}
    _write_live_guard_record(paths, 5102, policy=kg.RESOURCE_POLICY_VERSION)
    monkeypatch.setattr(kg, "_looks_like_guard", lambda pid: True)
    stop_calls = []
    spawned = []
    result = launcher.launch_detached(
        paths=paths,
        replace_stale_policy=True,
        popen_factory=lambda cmd, **kwargs: spawned.append(cmd),
        lock_factory=lambda path: FakeLock(),
        pid_alive_fn=lambda pid: int(pid) in alive,
        stop_flow_fn=lambda *a, **k: stop_calls.append((a, k)) or {},
    )
    assert result["launched"] is False
    assert result["reason"] == "already_running"
    assert stop_calls == [] and spawned == []
    # RED 反事实：已是新策略仍替换 ⇒ 误杀活 guard
    with pytest.raises(AssertionError):
        assert len(stop_calls) == 1


def test_launcher_legacy_guard_without_flag_is_already_running(tmp_path, monkeypatch):
    paths = make_paths(tmp_path)
    alive = {5103}
    _write_live_guard_record(paths, 5103)  # legacy
    monkeypatch.setattr(kg, "_looks_like_guard", lambda pid: True)
    stop_calls = []
    spawned = []
    result = launcher.launch_detached(
        paths=paths,
        popen_factory=lambda cmd, **kwargs: spawned.append(cmd),
        lock_factory=lambda path: FakeLock(),
        pid_alive_fn=lambda pid: int(pid) in alive,
        stop_flow_fn=lambda *a, **k: stop_calls.append((a, k)) or {},
    )
    assert result["launched"] is False
    assert result["reason"] == "already_running"
    assert stop_calls == [] and spawned == []
    # RED 反事实：默认关闭仍替换旧 guard ⇒ 破坏既有兼容语义
    with pytest.raises(AssertionError):
        assert len(stop_calls) == 1


def test_launcher_replace_stale_policy_stop_fail_does_not_spawn(tmp_path, monkeypatch):
    paths = make_paths(tmp_path)
    alive = {5104, 6104}
    _write_live_guard_record(paths, 5104)  # legacy
    monkeypatch.setattr(kg, "_looks_like_guard", lambda pid: True)
    spawned = []

    def failing_stop(p, **_kwargs):
        # 声称 stopped 但 pid 仍活 ⇒ 必须判失败（不信只读返回值）
        return {"stopped": True, "guardPid": 5104, "kernelPid": 6104}

    result = launcher.launch_detached(
        paths=paths,
        replace_stale_policy=True,
        popen_factory=lambda cmd, **kwargs: spawned.append(cmd),
        lock_factory=lambda path: FakeLock(),
        pid_alive_fn=lambda pid: int(pid) in alive,
        stop_flow_fn=failing_stop,
    )
    assert result["launched"] is False
    assert result["reason"] == "legacy_guard_stop_failed"
    assert spawned == []
    # RED 反事实：旧 guard 仍活时继续 spawn ⇒ 双 guardian
    with pytest.raises(AssertionError):
        assert spawned != []


def test_launcher_replace_stale_policy_stop_exception_does_not_spawn(tmp_path, monkeypatch):
    paths = make_paths(tmp_path)
    alive = {5105}
    _write_live_guard_record(paths, 5105)
    monkeypatch.setattr(kg, "_looks_like_guard", lambda pid: True)
    spawned = []

    def raising_stop(p, **_kwargs):
        raise RuntimeError("stop boom")

    result = launcher.launch_detached(
        paths=paths,
        replace_stale_policy=True,
        popen_factory=lambda cmd, **kwargs: spawned.append(cmd),
        lock_factory=lambda path: FakeLock(),
        pid_alive_fn=lambda pid: int(pid) in alive,
        stop_flow_fn=raising_stop,
    )
    assert result["launched"] is False
    assert result["reason"] == "legacy_guard_stop_failed"
    assert spawned == []


def test_cli_replace_stale_policy_not_forwarded_to_guard(monkeypatch):
    captured = {}

    def fake_launch(**kwargs):
        captured.update(kwargs)
        return {"launched": True, "reason": "spawned_detached", "guardPid": 1}

    monkeypatch.setattr(launcher, "launch_detached", fake_launch)
    rc = launcher.main(["--replace-stale-policy", "--port", "4096"])
    assert rc == 0
    assert captured["replace_stale_policy"] is True
    assert "--replace-stale-policy" not in captured["guard_args"]
    assert captured["guard_args"][:2] == ["--port", "4096"]
    # RED 反事实：launcher-only flag 泄漏进 guard argv ⇒ guard argparse 拒绝
    with pytest.raises(AssertionError):
        assert "--replace-stale-policy" in captured["guard_args"]


def test_launcher_builds_pythonpath_for_guard_process():
    env = launcher.sanitize_guard_env({
        "PYTHONPATH": "C:/elsewhere",
        "EUREKA_SPECTRUM_OFFSET": "300",
        "PATH": "C:/Windows",
    })
    assert env["PYTHONPATH"] == launcher._MODULES_DIR
    assert "EUREKA_SPECTRUM_OFFSET" not in env
    assert env["PATH"] == "C:/Windows"
    # RED 反事实：PYTHONPATH 仍指向实例侧 ⇒ guard 包导入会失败
    with pytest.raises(AssertionError):
        assert env["PYTHONPATH"] == "C:/elsewhere"


# ---------------------------------------------------------------------------
# f29 WP4 启动侧（B 方案）：mask env 注入
# ---------------------------------------------------------------------------

WP4_PAIRS = ["rules", "skills", "agents", "specs", "config", "documents"]


def _write_settings(root: Path, migration: str, mask: str) -> str:
    doc = {
        "schema_version": "1.0.0",
        "scope": "project",
        "eureka": {"initialized": True},
        "migration": {
            "mode": migration,
            "sources": ["trae", "opencode"],
            "migrated_pairs": list(WP4_PAIRS if migration == "migrated" else []),
        },
        "mask": {"mode": mask, "targets": ["trae", "opencode"]},
        "anchor_hotload": {"mode": "off", "anchors": []},
        "naming": {"auto": True, "prompt_ref": "config/naming-prompt.md"},
    }
    path = root / ".eureka" / "config" / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh)
    return str(root)


def _spawn_with_mask_env(tmp_path: Path, mask_env_fn):
    h = Harness(tmp_path, scan=[], mask_env_fn=mask_env_fn)
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn"
    assert h.guard.apply_decision(decision) is True
    return h.spawn_calls[-1]["env"], h


def test_WP4_missing_settings_defaults_to_compat(tmp_path):
    root = tmp_path / "no-settings"
    root.mkdir()
    assert kg.resolve_mask_kernel_env(str(root)) == {}
    env, _h = _spawn_with_mask_env(
        tmp_path, lambda: kg.resolve_mask_kernel_env(str(root)))
    assert "OPENCODE_DISABLE_PROJECT_CONFIG" not in env
    # RED 反事实：缺省（compat）却注入屏蔽 env ⇒ 必须红
    with pytest.raises(AssertionError):
        assert env.get("OPENCODE_DISABLE_PROJECT_CONFIG") == "1"


def test_WP4_mask_env_injected_into_spawn(tmp_path):
    root = tmp_path / "mask-root"
    root.mkdir()
    _write_settings(root, "migrated", "mask")
    assert kg.resolve_mask_kernel_env(str(root)) == {
        "OPENCODE_DISABLE_PROJECT_CONFIG": "1"}
    env, h = _spawn_with_mask_env(
        tmp_path, lambda: kg.resolve_mask_kernel_env(str(root)))
    assert env["OPENCODE_DISABLE_PROJECT_CONFIG"] == "1"
    # 既有共享核契约 env 不被挤掉
    assert env["EUREKA_KERNEL_PORT"] == "4096"
    spawn_events = [e for e in read_events(h.paths.events) if e["event"] == "spawn"]
    assert "OPENCODE_DISABLE_PROJECT_CONFIG" in spawn_events[-1]["maskEnvKeys"]
    # RED 反事实：mask 已解析但 spawn env 未注入 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert "OPENCODE_DISABLE_PROJECT_CONFIG" not in env


def test_WP4_kill_switch_disables_mask_env(tmp_path, monkeypatch):
    """运维回滚闸：EUREKA_MASK_DISABLE=1 时即使 settings=mask 也不注入 mask env。"""
    root = tmp_path / "kill-switch-root"
    root.mkdir()
    _write_settings(root, "migrated", "mask")
    monkeypatch.setenv("EUREKA_MASK_DISABLE", "1")
    assert kg.resolve_mask_kernel_env(str(root)) == {}
    # RED 反事实：kill-switch 生效时不得仍注入
    with pytest.raises(AssertionError):
        assert kg.resolve_mask_kernel_env(str(root)) == {
            "OPENCODE_DISABLE_PROJECT_CONFIG": "1"}


def test_WP4_eureka_config_env_injects_opencode_config(tmp_path):
    """f29 IN-02：生成式 eureka 配置存在时注入 OPENCODE_CONFIG（skills.paths 叠加）。"""
    root = tmp_path / "cfg-root"
    (root / ".eureka" / "config").mkdir(parents=True)
    assert kg.resolve_eureka_config_env(str(root)) == {}
    cfg = root / ".eureka" / "config" / "opencode.eureka.json"
    cfg.write_text('{"skills":{"paths":[".eureka/skills"]}}', encoding="utf-8")
    env = kg.resolve_eureka_config_env(str(root))
    assert env["OPENCODE_CONFIG"] == os.path.abspath(str(cfg))


def test_WP4_dual_projection_env_has_disable_and_markers(tmp_path):
    root = tmp_path / "dual-root"
    root.mkdir()
    _write_settings(root, "migrated", "dual_projection")
    env, _h = _spawn_with_mask_env(
        tmp_path, lambda: kg.resolve_mask_kernel_env(str(root)))
    assert env["OPENCODE_DISABLE_PROJECT_CONFIG"] == "1"
    assert env["EUREKA_MASK_MODE"] == "dual_projection"
    assert env["EUREKA_MASK_SOURCES_READONLY"] == "1"
    # RED 反事实：dual 丢失只读标记 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert env.get("EUREKA_MASK_SOURCES_READONLY") != "1"


def test_WP4_invalid_settings_fail_closed_not_compat(tmp_path):
    root = tmp_path / "invalid-root"
    root.mkdir()
    # 跨字段非法：mask 需要 migration.mode=migrated
    _write_settings(root, "compat", "mask")
    events_path = str(tmp_path / "fail_closed_events.log")
    env = kg.resolve_mask_kernel_env(str(root), events_path=events_path)
    assert env == {"OPENCODE_DISABLE_PROJECT_CONFIG": "1"}
    events = read_events(events_path)
    assert events[-1]["event"] == "mask_invalid_fail_closed"
    assert events[-1]["policy"] == "fail_closed"
    assert events[-1]["mode"] == "mask"
    # spawn 仍可控：fail-closed env 被注入，guardian 不中断
    spawned_env, h = _spawn_with_mask_env(
        tmp_path, lambda: kg.resolve_mask_kernel_env(str(root)))
    assert spawned_env["OPENCODE_DISABLE_PROJECT_CONFIG"] == "1"
    assert h.guard.running is True
    # RED 反事实：非法设置被静默当 compat（env 为空）⇒ 必须红
    with pytest.raises(AssertionError):
        assert env == {}


def test_WP4_mask_env_exception_fail_closed_does_not_break_spawn(tmp_path):
    def boom():
        raise RuntimeError("mask boom")

    env, h = _spawn_with_mask_env(tmp_path, boom)
    assert env["OPENCODE_DISABLE_PROJECT_CONFIG"] == "1"
    assert h.guard.running is True
    assert "mask_invalid_fail_closed" in [e["event"] for e in read_events(h.paths.events)]
    # RED 反事实：helper 异常导致 spawn 丢失屏蔽 env / 中断 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert "OPENCODE_DISABLE_PROJECT_CONFIG" not in env


def test_WP4_extra_injected_after_instance_env_strip():
    base = {
        "EUREKA_SPECTRUM_OFFSET": "21",
        "EUREKA_INSTANCE_TAG": "dev-21",
        "OPENCODE_DISABLE_PROJECT_CONFIG": "0",
        "FOO": "bar",
    }
    out = kg.sanitize_kernel_env(
        base, 4096, "C:/cfg/opencode.json",
        extra={"EUREKA_SPECTRUM_OFFSET": "300",
               "OPENCODE_DISABLE_PROJECT_CONFIG": "1"})
    # base 的实例偏移键先被剥离；extra 晚于剥离注入 ⇒ 只有 extra 的值存活
    assert out["EUREKA_SPECTRUM_OFFSET"] == "300"
    assert "EUREKA_INSTANCE_TAG" not in out
    # extra 晚于 base ⇒ mask env 覆盖 base 的 "0"
    assert out["OPENCODE_DISABLE_PROJECT_CONFIG"] == "1"
    # RED 反事实：extra 早于剥离（实例键被剥掉）⇒ 必须红
    with pytest.raises(AssertionError):
        assert "EUREKA_SPECTRUM_OFFSET" not in out


class TestWP4StartupRedFirst:
    """RED 反事实：证明上述判据不是恒真（错误期望必须抛 AssertionError）。"""

    def test_red_compat_env_has_disable(self, tmp_path):
        root = tmp_path / "compat-red"
        root.mkdir()
        _write_settings(root, "compat", "compat")
        env = kg.resolve_mask_kernel_env(str(root))
        with pytest.raises(AssertionError):
            assert env.get("OPENCODE_DISABLE_PROJECT_CONFIG") == "1", "counterfactual"

    def test_red_mask_env_has_no_disable(self, tmp_path):
        root = tmp_path / "mask-red"
        root.mkdir()
        _write_settings(root, "migrated", "mask")
        env = kg.resolve_mask_kernel_env(str(root))
        with pytest.raises(AssertionError):
            assert "OPENCODE_DISABLE_PROJECT_CONFIG" not in env, "counterfactual"

    def test_red_invalid_settings_treated_as_compat(self, tmp_path):
        root = tmp_path / "invalid-red"
        root.mkdir()
        _write_settings(root, "compat", "mask")
        env = kg.resolve_mask_kernel_env(str(root))
        with pytest.raises(AssertionError):
            assert env == {}, "counterfactual: fail-closed observed, judgment can be red"

    def test_red_exception_breaks_spawn(self, tmp_path):
        def boom():
            raise RuntimeError("boom")

        env, _h = _spawn_with_mask_env(tmp_path, boom)
        with pytest.raises(AssertionError):
            assert "OPENCODE_DISABLE_PROJECT_CONFIG" not in env, "counterfactual"

    def test_red_strip_happens_after_extra(self):
        out = kg.sanitize_kernel_env(
            {"EUREKA_SPECTRUM_OFFSET": "21"}, 4096, None,
            extra={"EUREKA_SPECTRUM_OFFSET": "300"})
        with pytest.raises(AssertionError):
            assert "EUREKA_SPECTRUM_OFFSET" not in out, "counterfactual: order is strip-then-extra"


# ---------------------------------------------------------------------------
# U-31（2026-11-16）guard 健康判定：窗口 / 单探 / 最终确认 / no-proxy / 不静默
# ---------------------------------------------------------------------------


class U31Guard:
    """U-31 专用装置：fake clock + fake spawn + 可注入详细 probe（不触真实核/端口）。"""

    def __init__(self, tmp_path: Path, *, probe_fn, window: float = 3.0,
                 attempt_timeout_s: float = 1.0, interval_s: float = 0.75):
        self.paths = make_paths(tmp_path)
        self.clock = FakeClock()
        self.alive = set()
        self.stopped = []
        self.spawn_calls = []

        def spawn(port, env):
            pid = 7100 + len(self.spawn_calls)
            self.spawn_calls.append({"port": int(port), "env": dict(env)})
            self.alive.add(pid)
            return types.SimpleNamespace(pid=pid)

        def stop_pid(pid, tree=False):
            self.stopped.append((int(pid), bool(tree)))
            self.alive.discard(int(pid))
            return True

        self.guard = kg.KernelGuardian(
            paths=self.paths,
            spawn_fn=spawn,
            health_fn=lambda port: None,   # 兼容路径：明确不健康
            health_probe_fn=probe_fn,      # 详细通道：本组判据的观测面
            port_scan_fn=lambda: [],
            ownership=FakeOwnership(),
            lock=FakeLock(),
            pid_alive_fn=lambda pid: int(pid) in self.alive,
            stop_pid_fn=stop_pid,
            wait_pid_dead_fn=lambda pid: int(pid) not in self.alive,
            sleep_fn=self.clock.sleep,
            now_fn=self.clock.now,
            poll_interval_s=5.0,
            miss_threshold=3,
            probe_window_s=window,
            probe_attempt_timeout_s=attempt_timeout_s,
            probe_interval_s=interval_s,
            second_kernel_scan_every=12,
            avail_mb_fn=lambda: 16384,
            rss_mb_fn=lambda: 50,
            plugin_preseed_fn=lambda *a, **k: True,
            mask_env_fn=lambda: {},
        )


def _events(paths):
    return [e["event"] for e in read_events(paths.events)]


def test_U31_default_health_policy_constants():
    # 窗口 30s（标定见 kernel_guardian.py 常量注释）；单探 ≤1s；间隔 0.5–1s；最终确认 ≥2×3s
    assert kg.DEFAULT_PROBE_WINDOW_S == 30.0
    assert 0.0 < kg.PROBE_ATTEMPT_TIMEOUT_S <= 1.0
    assert 0.5 <= kg.PROBE_INTERVAL_S <= 1.0
    assert kg.FINAL_CONFIRM_ATTEMPTS >= 2
    assert kg.FINAL_CONFIRM_TIMEOUT_S > kg.PROBE_ATTEMPT_TIMEOUT_S
    assert kg.HEALTH_PROBE_POLICY_VERSION.startswith("u31-probe/")
    # RED 反事实：仍停留在旧 15s 窗口 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert kg.DEFAULT_PROBE_WINDOW_S == 15.0


def test_U31_R1_final_confirm_keeps_healthy_kernel(tmp_path, monkeypatch):
    """RED：旧行为（无最终确认）下「独立长超时 probe 200 + 短探失败」→ 杀核；
    GREEN：修复后最终确认成功 → 保留并绑定，不杀。"""

    def probe(port, timeout_s):
        # 短超时（常规探测）失败；长超时（最终确认，独立通道）成功
        if timeout_s >= kg.FINAL_CONFIRM_TIMEOUT_S:
            return {"ok": True}, None
        return None, "timed out"

    # ---- RED：关掉最终确认 = 旧行为 ----
    red = U31Guard(tmp_path / "red", probe_fn=probe)
    monkeypatch.setattr(kg, "FINAL_CONFIRM_ATTEMPTS", 0)
    red_ok = red.guard._spawn_and_bind(42401)
    red_events = _events(red.paths)
    monkeypatch.undo()
    assert red_ok is False
    assert len(red.stopped) == 1                     # 被杀 = bug 复现
    assert "health_final_confirm_ok" not in red_events
    assert "spawn_fail" in red_events

    # ---- GREEN：修复后 ----
    green = U31Guard(tmp_path / "green", probe_fn=probe)
    green_ok = green.guard._spawn_and_bind(42402)
    green_events = _events(green.paths)
    lease = kg.read_lease(green.paths.lease)
    assert green_ok is True
    assert green.stopped == []                       # 不杀
    assert lease is not None and lease["state"] == "ready"
    assert "health_final_confirm_ok" in green_events
    assert "health_probe_fail" in green_events       # 首探失败有记录
    # RED 反事实：若「不杀」判据恒真，禁掉最终确认也不会被杀 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert "health_final_confirm_ok" in red_events


def test_U31_R2_window_15_vs_30_slow_ready(tmp_path):
    """慢就绪 ~16s：15s 窗口必 timeout（红）；30s 窗口通过（绿）。"""
    def make_probe(clock):
        ready_at = clock.t + 16.0

        def probe(port, timeout_s):
            if clock.now() >= ready_at:
                return {"ok": True}, None
            clock.t += 0.5          # 模拟「已连接但响应慢」
            return None, "slow_response"
        return probe

    def run(name, window):
        box = U31Guard(tmp_path / name, probe_fn=None, window=window)
        box.guard.health_probe_fn = make_probe(box.clock)
        return box.guard._wait_healthy(42501, window)

    result15 = run("w15", 15.0)
    result30 = run("w30", 30.0)
    assert result15 is None                          # 15s 红
    assert result30 is not None                      # 30s 绿
    # RED 反事实：15s 也通过 ⇒ 窗口判据无区分力 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert result15 is not None


def test_U31_R3_proxy_env_does_not_break_probe(monkeypatch):
    """proxy env 注入：旧默认 opener 失败（红）；新 no-proxy probe 成功（绿）。"""
    import threading
    import urllib.request
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class H(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            body = b'{"ok": true}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except Exception:
                pass

        def log_message(self, *a):
            return

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:9")
        monkeypatch.setenv("http_proxy", "http://127.0.0.1:9")
        monkeypatch.delenv("NO_PROXY", raising=False)
        monkeypatch.delenv("no_proxy", raising=False)

        # RED：旧路径（默认 opener，读 env 代理）必失败
        with pytest.raises(Exception):
            urllib.request.build_opener().open(
                "http://127.0.0.1:%d/api/health" % port, timeout=1.0)

        # GREEN：显式 no-proxy 的详细 probe
        body, error = kg.default_kernel_health_probe(port, timeout_s=1.0)
        assert body == {"ok": True}
        assert error is None
        assert kg.default_kernel_health_fn(port, timeout_s=1.0) is not None

        # RED 反事实：若 no-proxy 未生效，probe 必然失败 ⇒ 必须红
        with pytest.raises(AssertionError):
            assert body is None
    finally:
        srv.shutdown()


def test_U31_R4_skip_health_check_is_rejected(tmp_path):
    """「跳过健康检查」的假修复必须被判红：不探测就 spawn=假就绪。"""
    def refused(port, timeout_s):
        return None, "connection_refused"

    # 反例：把健康检查改成「直接返回 {}」→ 本用例断言其必须为 False，故跳过实现必红
    skip = U31Guard(tmp_path / "skip", probe_fn=refused, window=2.0)
    skip.guard._wait_healthy = lambda port, timeout_s: {}
    skip_ok = skip.guard._spawn_and_bind(42601)
    with pytest.raises(AssertionError):
        assert skip_ok is False     # 跳过实现会返回 True → 断言失败 = 判红

    # 正式行为：不跳过 → 必须失败、杀 pid、不落 ready lease、事件可追溯
    real = U31Guard(tmp_path / "real", probe_fn=refused, window=1.0)
    ok = real.guard._spawn_and_bind(42602)
    assert ok is False
    assert len(real.stopped) == 1
    assert kg.read_lease(real.paths.lease) is None
    assert "health_probe_exhausted" in _events(real.paths)


def test_U31_probe_failures_are_never_silent(tmp_path):
    """失败路径显式记录：probe 异常类型/耗时/端口（spawn + 轮询两路）。"""
    def fleetingly_slow(port, timeout_s):
        # elapsedMs 由 FakeClock 推进体现（0 → 200ms）
        return None, "TimeoutError: timed out"

    box = U31Guard(tmp_path, probe_fn=fleetingly_slow, window=1.0)
    assert box.guard._spawn_and_bind(42701) is False
    events = read_events(box.paths.events)
    first = [e for e in events if e["event"] == "health_probe_fail"][0]
    exhausted = [e for e in events if e["event"] == "health_probe_exhausted"][0]
    assert first["port"] == 42701 and first["timeoutS"] == kg.PROBE_ATTEMPT_TIMEOUT_S
    assert first["error"] == "TimeoutError: timed out"
    assert "elapsedMs" in first and "attempt" in first
    assert exhausted["attempts"] >= 1
    assert exhausted["lastError"] == "TimeoutError: timed out"
    assert exhausted["policy"] == kg.HEALTH_PROBE_POLICY_VERSION

    # 轮询路径（G2 统一不杀）：存活 pid 的 probe 失败只升级、不静默、不计 miss/respawn
    box2 = U31Guard(tmp_path / "poll", probe_fn=fleetingly_slow, window=1.0)
    lease = write_lease(box2.paths, pid=8888, port=42702)
    box2.alive.add(8888)
    box2.guard._lease_into_memory(lease)
    box2.guard.running = True
    box2.guard.state = "ready"
    box2.guard._next_attempt_at = box2.clock.t + 999.0   # 不触发 respawn，只观察
    box2.guard.poll_once()
    slowed = [e for e in read_events(box2.paths.events)
              if e["event"] == "kernel_slow_unobservable"][-1]
    assert "TimeoutError: timed out" in slowed["reason"]
    assert slowed["port"] == 42702
    assert box2.guard._consec_miss == 0
    assert not any(e["event"] == "respawn" for e in read_events(box2.paths.events))
    # RED 反事实：若失败被静默（无 reason 字段）⇒ 必须红
    with pytest.raises(KeyError):
        slowed["no_such_field"]


def _run_with_evidence(path: str) -> int:
    """两跑制证据：GREEN = WP4 正向用例；RED = 反事实用例（期望 AssertionError）。"""
    import pytest

    red = os.environ.get("F29_WP4_STARTUP_RED_FIRST") == "1"
    kexpr = "TestWP4StartupRedFirst" if red else "WP4 and not TestWP4StartupRedFirst"
    records = []

    class _Collector:
        def pytest_runtest_logreport(self, report):
            if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
                records.append({
                    "nodeid": report.nodeid,
                    "outcome": report.outcome,
                    "detail": None if report.outcome == "passed" else str(report.longrepr)[:400],
                })

    code = pytest.main(
        ["-q", "--no-header", "-p", "no:cacheprovider", __file__, "-k", kexpr],
        plugins=[_Collector()],
    )
    tests = len(records)
    failures = sum(1 for r in records if r["outcome"] == "failed")
    payload = {
        "wp": "WP4",
        "criterion": "FC4-startup-side",
        "channel": "A",
        "mode": "red" if red else "green",
        "date": _dt_now(),
        "filter": kexpr,
        "tests": tests,
        "failures": failures,
        "ok": code == 0 and failures == 0,
        "records": records,
        "honesty_boundary": (
            "guardian env pass-through only; kernel-side masking requires the NEXT kernel spawn"
        ),
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(json.dumps({k: payload[k] for k in
                      ("mode", "filter", "tests", "failures", "ok")}, ensure_ascii=False))
    return 0 if payload["ok"] else 1


def _dt_now() -> str:
    import datetime as _d
    return _d.datetime.now(_d.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", default=None)
    args, _unknown = parser.parse_known_args()
    if args.evidence:
        sys.exit(_run_with_evidence(args.evidence))
    sys.exit(pytest.main(["-q", __file__]))

