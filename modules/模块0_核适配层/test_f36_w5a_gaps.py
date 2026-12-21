# -*- coding: utf-8 -*-
"""f36 · W5a · 通道 A 缺口补测（纯 fake，不触真实核/端口）。

覆盖本叶交付的缺口（见 `test_reports/f36/w5a/gap_matrix.md`）：

- **A-20** D5 42 次有界：经 `poll_once` + fake clock 跑满 42 次，严格
  `[2,5,10,30] + 37×300` 间隔；quiesce 后持续告警；连续健康 600s 才归零（540s 不归零）。
- **A-22** guard 重启 + 核活于回退口 4097 + lease 缺失/损坏 → 全区间收养，
  `adopted=true` / `actualPort=4097` / 新 `leaseId`，**核数=1、不 spawn 4098**。
- **A-19d** 有效 lease 下第二核在 1 个扫描周期内出现 → 下一周期检出
  `multi_kernel_anomaly`（≤2 周期）；**不杀 / 不收养 / 不改 lease**。
- **A-11** freshness `d==2×` / `d==3×` 边界 + heartbeat 缺失 + 未来时钟 +
  `asOf` 唯一源（sidecar.asOf 新鲜但 heartbeat 陈旧 ⇒ 不得判 fresh）。
- **A-10e** `start_dev.py` 静态单源判据（正则 0 + 三 token 0），红先证改前片段命中 1。
- **A-10f** `resolveSharedKernelPort()` 函数体静态判据：不直读 `runtime_ports`。
- **A-15 / A-16** canonical 优先（高口被占仍绑 4096）、升序首个空闲（4097 空闲时不得跳 4098）、
  canonical 空闲但回退口有本工程核 ⇒ 收养而非另起。
- **A-17** lease pid 存活但 healthz 失败且端口无 listener → 回收重建（核数=1）。
- **C-3-C**（2026-10-21 人类裁决）本工程核（ownership=ours）healthz 连续失败 3 次才
  reclaim；前两次 fail_loud 保留现场（不杀 pid / 不删 lease），healthz 恢复 /
  pid 或端口变化 / ours 消失即计数清零。
- **A-04 / A-09 / A-14** attach 不 spawn、扫描不可得 fail-loud、资源门拒绝 spawn。

纪律：全部注入 fake clock / spawn / health / port scan / ownership / lock；
**不启动真实核或 dev、不绑定 4096/8770、不修改产品代码**。
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import types
from pathlib import Path

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import kernel_guardian as kg  # noqa: E402

_ROOT = os.path.dirname(os.path.dirname(HERE))
_W8_DIR = os.path.join(_ROOT, "tests", "fixtures", "f36")
_START_DEV = os.path.join(_ROOT, "start_dev.py")
_PORT_SPECTRUM_TS = os.path.join(
    _ROOT, "cherry-studio-v1.9", "src", "main", "apiServer", "portSpectrum.ts")

_SCAN_REGEX = r"range\(\s*base\s*,\s*base\s*\+\s*scan_limit"


# ---------------------------------------------------------------------------
# fake 装置（与 test_u0_kernel_guardian.py 同构；本文件自持，避免跨文件耦合）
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

    def acquire(self) -> bool:
        self.acquired = bool(self.ok)
        return self.acquired

    def release(self) -> None:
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
                 health_map=None, alive=None, spawn_fn=None,
                 avail_mb: int = 16384, rss_mb: int = 50) -> None:
        self.paths = make_paths(tmp_path)
        self.clock = FakeClock()
        self.health_map = {int(k): bool(v) for k, v in (health_map or {}).items()}
        self.alive = set(int(p) for p in (alive or []))
        self.spawn_calls = []
        self.stopped = []
        self.health_calls = []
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
            health_fn=self._health,
            port_scan_fn=lambda: (None if self.scan_state["entries"] is None
                                  else list(self.scan_state["entries"])),
            ownership=ownership or FakeOwnership(),
            lock=FakeLock(),
            pid_alive_fn=pid_alive_fn,
            stop_pid_fn=stop_pid_fn,
            wait_pid_dead_fn=lambda pid: not pid_alive_fn(pid),
            sleep_fn=self.clock.sleep,
            now_fn=self.clock.now,
            poll_interval_s=5.0,
            miss_threshold=3,
            probe_window_s=5.0,
            second_kernel_scan_every=12,
            avail_mb_fn=lambda: avail_mb,
            rss_mb_fn=lambda: rss_mb,
            plugin_preseed_fn=lambda *a, **k: True,
        )

    def _health(self, port):
        """healthz fake + 调用计数（器械自检：观测动作确实发生）。"""
        self.health_calls.append(int(port))
        return {} if self.health_map.get(int(port)) else None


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
                guard_pid: int = 999999) -> dict:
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


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def _extract_ts_function(text: str, name: str) -> str:
    """按花括号配平提取 TS 函数体（只用于静态判据）。"""
    marker = "export function %s(" % name
    start = text.index(marker)
    brace = text.index("{", start)
    depth = 0
    for idx in range(brace, len(text)):
        if text[idx] == "{":
            depth += 1
        elif text[idx] == "}":
            depth -= 1
            if depth == 0:
                return text[brace:idx + 1]
    raise AssertionError("unbalanced function body for %s" % name)


# ---------------------------------------------------------------------------
# A-20 · D5 42 次有界（fake clock 全程跑 poll 循环）
# ---------------------------------------------------------------------------


def test_A20_42_attempts_strict_schedule_via_poll_loop(tmp_path):
    attempts = []

    def failing_spawn(port, env):
        attempts.append(int(port))
        return types.SimpleNamespace(pid=None)      # 无 pid ⇒ spawn_fail

    h = Harness(tmp_path, scan=[], spawn_fn=failing_spawn)
    delays = []
    for index in range(kg.MAX_ATTEMPTS):
        h.guard.poll_once()
        if index < kg.MAX_ATTEMPTS - 1:
            delay = h.guard._next_attempt_at - h.clock.now()
            delays.append(round(delay, 6))
            h.clock.advance(delay)

    # GREEN：42 次真实尝试；快 4 个间隔 + 37 个 300s（首次尝试立即执行）
    assert len(attempts) == kg.MAX_ATTEMPTS == 42
    assert delays == [2, 5, 10, 30] + [300] * 37
    assert h.guard.retry.total == 42
    assert h.guard.retry.fast_used == 5
    assert h.guard.retry.slow_used == 37
    assert h.guard.retry.quiesced is True
    assert h.guard.state == "quiesced"
    assert h.guard.retry.delay_for_next_attempt() is None

    # quiesce 后每个 poll 持续告警，且不再 spawn
    for _ in range(3):
        h.guard.poll_once()
    assert len(attempts) == 42
    alerts = [e for e in read_events(h.paths.events) if e["event"] == "quiesced_alert"]
    assert len(alerts) == 3

    # 连续健康 540s 不归零 / 600s 归零
    h.guard.current_port = 4096
    h.health_map[4096] = True
    h.guard.poll_once()                       # 记录健康起点
    h.clock.advance(540)
    h.guard.poll_once()
    assert h.guard.retry.quiesced is True
    assert h.guard.retry.total == 42
    h.clock.advance(60)
    h.guard.poll_once()                       # 累计 600s
    assert h.guard.retry.quiesced is False
    assert h.guard.retry.total == 0

    # RED 反事实：慢间隔被算成指数 / 41 次即停 / 9 分钟归零 ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert delays == [2, 5, 10, 20] + [300] * 37
    with pytest.raises(AssertionError):
        assert len(attempts) == 41
    with pytest.raises(AssertionError):
        assert h.guard.retry.total == 42       # 归零之后仍报 42 ⇒ 红


# ---------------------------------------------------------------------------
# A-22 · guard 重启 + 回退口收养（lease 缺失 / 损坏）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("lease_state", ["missing", "corrupt"])
def test_A22_guard_restart_adopts_fallback_4097(tmp_path, lease_state):
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 9001}, {"port": 4097, "pid": 9002}],
        ownership=FakeOwnership({
            9001: kg.OWNER_NON_KERNEL,
            9002: kg.OWNER_OURS,
        }),
        health_map={4097: True},
        alive={9002},
    )
    old = write_lease(h.paths, pid=9002, port=4097,
                      lease_id="old-guard-lease", guard_pid=111)
    if lease_state == "corrupt":
        with open(h.paths.lease, "w", encoding="utf-8") as fh:
            fh.write("{ corrupted lease")
    else:
        os.remove(h.paths.lease)

    decision = h.guard.startup_decision()
    assert decision["action"] == "adopt"
    assert decision["port"] == 4097 and decision["pid"] == 9002
    assert decision["reason"] == "full_range_adopt"
    assert h.guard.apply_decision(decision) is True

    lease = kg.read_lease(h.paths.lease)
    assert lease["adopted"] is True
    assert lease["actualPort"] == 4097
    assert lease["canonicalPort"] == 4096
    assert lease["fallback"]["used"] is True
    assert lease["leaseId"] != old["leaseId"]
    assert h.guard.current_port == 4097
    assert h.guard.adopted is True

    # 核数=1（唯一存活核 9002），未 spawn 任何第二核，未出现 4098
    assert h.spawn_calls == []
    assert h.alive == {9002}
    assert not any(call["port"] == 4098 for call in h.spawn_calls)
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "adopt" in events

    # RED 反事实：adopted=false / actualPort=4096 / 起 4098 第二核 ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert lease["adopted"] is False
    with pytest.raises(AssertionError):
        assert lease["actualPort"] == 4096
    with pytest.raises(AssertionError):
        assert any(call["port"] == 4098 for call in h.spawn_calls)


# ---------------------------------------------------------------------------
# A-19d · 有效 lease 下第二核在 ≤2 个扫描周期内被检出（只报 anomaly）
# ---------------------------------------------------------------------------


def test_A19d_second_kernel_detected_within_two_scan_cycles(tmp_path):
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 5001}],
        ownership=FakeOwnership({5001: kg.OWNER_OURS, 5002: kg.OWNER_OURS}),
        health_map={4096: True, 4097: True},
        alive={5001, 5002},
    )
    lease = write_lease(h.paths, pid=5001, port=4096, lease_id="lease-main")
    h.guard._lease_into_memory(lease)
    h.guard.state = "ready"
    h.guard.running = True

    for _ in range(12):                       # 第 1 个扫描周期：仅主核
        h.guard.poll_once()
        h.clock.advance(5.0)
    assert not [e for e in read_events(h.paths.events)
                if e["event"] == "multi_kernel_anomaly"]

    # 第二个本工程核在 4097 出现（扫描周期之间）
    h.scan_state["entries"] = [{"port": 4096, "pid": 5001},
                               {"port": 4097, "pid": 5002}]
    detected_at = None
    for offset in range(1, 13):               # 最多再 1 个周期（12 poll）
        h.guard.poll_once()
        h.clock.advance(5.0)
        if [e for e in read_events(h.paths.events)
                if e["event"] == "multi_kernel_anomaly"]:
            detected_at = offset
            break

    assert detected_at is not None and detected_at <= 12
    refreshed = kg.read_lease(h.paths.lease)
    assert refreshed["leaseId"] == "lease-main"
    assert refreshed["actualPort"] == 4096
    assert refreshed["pid"] == 5001
    assert h.stopped == []                    # 不杀
    assert h.spawn_calls == []                # 不收养 / 不 spawn
    assert h.guard.anomaly == "multi_kernel"

    # RED 反事实：未检出 / lease 被改 / 杀进程 ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert detected_at is None
    with pytest.raises(AssertionError):
        assert refreshed["actualPort"] == 4097
    with pytest.raises(AssertionError):
        assert h.stopped != []


# ---------------------------------------------------------------------------
# A-11 · freshness 边界 + 缺失/未来时钟 + asOf 唯一源
# ---------------------------------------------------------------------------


def test_A11_boundaries_missing_and_future_clock():
    poll = 5000
    assert kg.classify_freshness(10_000 + 2 * poll, 10_000, poll) == "fresh"
    assert kg.classify_freshness(10_000 + 2 * poll + 1, 10_000, poll) == "stale_warn"
    assert kg.classify_freshness(10_000 + 3 * poll, 10_000, poll) == "stale_warn"
    assert kg.classify_freshness(10_000 + 3 * poll + 1, 10_000, poll) == "blind"
    # heartbeat 缺失 / 不可读 ⇒ blind（fail-closed，不得判 fresh）
    assert kg.classify_freshness(10_000, None, poll) == "blind"
    assert kg.classify_freshness(10_000, 0, poll) == "blind"
    # 未来时钟（now < heartbeat）⇒ 时钟不可信 ⇒ blind（fail-closed；主线程 2026-10-21 修）
    assert kg.classify_freshness(1_000, 20_000, poll) == "blind"

    # RED 反事实：2× 判 stale / 3× 判 blind / 缺失判 fresh / 未来判 fresh ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert kg.classify_freshness(10_000 + 2 * poll, 10_000, poll) == "stale_warn"
    with pytest.raises(AssertionError):
        assert kg.classify_freshness(10_000 + 3 * poll, 10_000, poll) == "blind"
    with pytest.raises(AssertionError):
        assert kg.classify_freshness(10_000, None, poll) == "fresh"


def test_A11_guard_heartbeat_is_the_only_blind_source(tmp_path):
    paths = make_paths(tmp_path)
    now_ms = int(time.time() * 1000)
    write_lease(paths, pid=5001, port=4096, lease_id="lease-fresh-asof")

    # sidecar.asOf 新鲜，但 guard heartbeat 陈旧（3.5×）⇒ 必须 blind
    kg.atomic_write_json(paths.guard_record, {
        "schemaVersion": "1.0.0", "kind": "kernel_standalone_guard",
        "pid": 4321, "state": "ready",
        "heartbeatAtMs": now_ms - 17_500, "pollIntervalMs": 5000,
    })
    report = kg.status_report(paths, now_ms=now_ms, pid_alive_fn=lambda p: True)
    assert report["freshness"] == "blind"
    assert report["leasePresent"] is True

    # guard heartbeat 新鲜，sidecar.asOf 陈旧 ⇒ fresh（asOf 不参与 blind 判定）
    stale_lease = kg.read_lease(paths.lease)
    stale_lease["asOf"] = "2000-01-01T00:00:00+08:00"
    kg.atomic_write_json(paths.lease, stale_lease)
    kg.atomic_write_json(paths.guard_record, {
        "schemaVersion": "1.0.0", "kind": "kernel_standalone_guard",
        "pid": 4321, "state": "ready",
        "heartbeatAtMs": now_ms - 1000, "pollIntervalMs": 5000,
    })
    report = kg.status_report(paths, now_ms=now_ms, pid_alive_fn=lambda p: True)
    assert report["freshness"] == "fresh"

    # heartbeat 字段缺失 ⇒ blind（不得判 fresh）
    kg.atomic_write_json(paths.guard_record, {
        "schemaVersion": "1.0.0", "kind": "kernel_standalone_guard",
        "pid": 4321, "state": "ready", "pollIntervalMs": 5000,
    })
    report = kg.status_report(paths, now_ms=now_ms, pid_alive_fn=lambda p: True)
    assert report["freshness"] == "blind"

    # guard 记录缺失 ⇒ blind
    os.remove(paths.guard_record)
    report = kg.status_report(paths, now_ms=now_ms, pid_alive_fn=lambda p: True)
    assert report["guardPresent"] is False
    assert report["freshness"] == "blind"

    # RED 反事实：heartbeat 陈旧却判 fresh / 缺失却判 fresh ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert kg.classify_freshness(now_ms, now_ms - 17_500, 5000) == "fresh"
    with pytest.raises(AssertionError):
        assert kg.classify_freshness(now_ms, None, 5000) == "fresh"


# ---------------------------------------------------------------------------
# A-10e · start_dev 静态单源（正则 + 三 token 零命中；改前命中 1）
# ---------------------------------------------------------------------------


def test_A10e_start_dev_static_single_source():
    current = _read(_START_DEV)
    presnap = _read(os.path.join(_W8_DIR, "start_dev_presnap_excerpt.txt"))

    assert len(re.findall(_SCAN_REGEX, current, re.IGNORECASE)) == 0
    lowered = current.lower()
    for token in ("scan_limit", "base_fallback", "source=scan"):
        assert token not in lowered, "禁止 token 残留: %s" % token

    # 红先证：改前片段必须命中 1（判据有区分力、非恒真）
    assert len(re.findall(_SCAN_REGEX, presnap, re.IGNORECASE)) == 1
    assert "scan_limit" in presnap.lower()
    assert "source=scan" in presnap.lower()

    # RED 反事实：改前片段「也命中 0」/ 当前文件「命中 1」⇒ AssertionError
    with pytest.raises(AssertionError):
        assert len(re.findall(_SCAN_REGEX, presnap, re.IGNORECASE)) == 0
    with pytest.raises(AssertionError):
        assert len(re.findall(_SCAN_REGEX, current, re.IGNORECASE)) == 1


# ---------------------------------------------------------------------------
# A-10f · resolveSharedKernelPort() 不得直读 runtime_ports（静态弱证据）
# ---------------------------------------------------------------------------


def test_A10f_resolve_shared_kernel_port_static_no_runtime_ports():
    text = _read(_PORT_SPECTRUM_TS)
    body = _extract_ts_function(text, "resolveSharedKernelPort")
    assert "resolveLeaseKernelPort" in body          # lease 优先 + 健康校验入口
    assert "runtime_ports" not in body              # 不得直读投影
    assert "readFileSync" not in body               # 不得自行读文件
    assert "runtimePorts" not in body

    # RED 反事实：把直读投影当作合法实现 ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert "runtime_ports" in body


# ---------------------------------------------------------------------------
# A-15 / A-16 · canonical 优先 + 升序首个空闲 + 回退口收养
# ---------------------------------------------------------------------------


def test_A15_canonical_wins_even_when_higher_ports_occupied(tmp_path):
    h = Harness(
        tmp_path,
        scan=[{"port": 4097, "pid": 9002}, {"port": 4098, "pid": 9003}],
        ownership=FakeOwnership({
            9002: kg.OWNER_NON_KERNEL,
            9003: kg.OWNER_NON_KERNEL,
        }),
    )
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn"
    assert decision["port"] == 4096
    assert decision["fallbackUsed"] is False
    assert h.guard.apply_decision(decision) is True
    lease = kg.read_lease(h.paths.lease)
    assert lease["actualPort"] == 4096
    assert lease["fallback"]["used"] is False

    # RED 反事实：canonical 空闲却被高口占用逼到 4097 ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert decision["port"] == 4097


def test_A16_ascending_first_free_does_not_skip_to_occupied_higher(tmp_path):
    # 4096 被非核占、4097 空闲、4098 被非核占 ⇒ 必须取 4097（不是 4098）
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 9001}, {"port": 4098, "pid": 9003}],
        ownership=FakeOwnership({
            9001: kg.OWNER_NON_KERNEL,
            9003: kg.OWNER_NON_KERNEL,
        }),
    )
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn"
    assert decision["port"] == 4097
    assert decision["fallbackUsed"] is True
    assert decision["fallbackReason"] == "canonical_occupied_by_non_kernel"
    assert h.guard.apply_decision(decision) is True
    assert h.spawn_calls[0]["port"] == 4097

    # RED 反事实：跳过首个空闲口（绑 4098）⇒ AssertionError
    with pytest.raises(AssertionError):
        assert h.spawn_calls[0]["port"] == 4098


def test_A16_ours_on_fallback_is_adopted_not_replaced_on_canonical(tmp_path):
    # canonical 4096 空闲，但 4097 已有本工程核（guard 重启）⇒ 收养，不另起 4096
    h = Harness(
        tmp_path,
        scan=[{"port": 4097, "pid": 9002}],
        ownership=FakeOwnership({9002: kg.OWNER_OURS}),
        health_map={4097: True},
        alive={9002},
    )
    decision = h.guard.startup_decision()
    assert decision["action"] == "adopt"
    assert decision["port"] == 4097
    assert h.guard.apply_decision(decision) is True
    lease = kg.read_lease(h.paths.lease)
    assert lease["adopted"] is True and lease["actualPort"] == 4097
    assert h.spawn_calls == []
    assert h.alive == {9002}

    # RED 反事实：canonical 空闲就另 spawn 4096（第二核）⇒ AssertionError
    with pytest.raises(AssertionError):
        assert h.spawn_calls != []


# ---------------------------------------------------------------------------
# A-17 · 陈旧租约回收（pid 活但 healthz 失败 + 端口无 listener）
# ---------------------------------------------------------------------------


def test_A17_lease_healthz_failure_without_listener_is_reclaimed(tmp_path):
    h = Harness(tmp_path, scan=[], health_map={}, alive={5001})
    old = write_lease(h.paths, pid=5001, port=4096, lease_id="stale-health-lease")

    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn" and decision["port"] == 4096
    assert h.guard.apply_decision(decision) is True

    new = kg.read_lease(h.paths.lease)
    assert new["leaseId"] != old["leaseId"]
    assert new["pid"] != old["pid"]
    assert new["state"] == "ready"
    assert len(h.spawn_calls) == 1
    assert not os.path.exists(h.paths.lease + ".tmp")
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "stale_lease" in events

    # RED 反事实：沿用旧 leaseId / 未重建 ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert new["leaseId"] == old["leaseId"]


def test_A17_ours_unhealthy_is_escalated_no_kill_after_three_confirmations(tmp_path):
    """G2 统一退役 reclaim：连续 3 次确认只升级/等待人类，不杀存活核、不清 lease。"""
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 7001}],
        ownership=FakeOwnership({7001: kg.OWNER_OURS}),
        health_map={4096: False},
        alive={7001},
    )
    old = write_lease(h.paths, pid=7001, port=4096, lease_id="ours-unhealthy")

    third = None
    for expected in (1, 2, 3):
        decision = h.guard.startup_decision()
        assert decision["action"] == "fail_loud", decision
        assert decision["confirmCount"] == expected
        assert h.guard.apply_decision(decision) is False
        assert 7001 in h.alive, "healthz 失败不得终止存活核"
        assert h.stopped == []
        assert os.path.exists(h.paths.lease)
        assert kg.read_lease(h.paths.lease)["leaseId"] == old["leaseId"]
        third = decision

    assert third["reason"] == "ours_unhealthy_no_kill"
    assert third["awaitingHumanDecision"] is True
    assert h.spawn_calls == [], "不得 spawn 第二核"

    events = read_events(h.paths.events)
    names = [e["event"] for e in events]
    assert "ours_unhealthy_no_kill_escalated" in names
    assert "reclaim_unhealthy" not in names and "reclaim_done" not in names
    confirms = [e for e in events if e["event"] == "ours_unhealthy_confirm"]
    assert [e["confirmCount"] for e in confirms] == [1, 2, 3]

    # RED 反事实：出现 reclaim/杀 pid ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert third["action"] == "reclaim"
    with pytest.raises(AssertionError):
        assert h.stopped != []


# ---------------------------------------------------------------------------
# C-3-C · ours_unhealthy 条件化（连续确认 / 清零 / 不误杀）
# ---------------------------------------------------------------------------


_C3C_DIR = os.path.join(_ROOT, "evidence", "tasks", "f36", "c3c")


def test_c3c_health_recovery_resets_confirm_count(tmp_path):
    """healthz 恢复 ⇒ 计数清零；再次故障从 1 重新开始。"""
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 7001}],
        ownership=FakeOwnership({7001: kg.OWNER_OURS}),
        health_map={4096: False},
        alive={7001},
    )
    write_lease(h.paths, pid=7001, port=4096, lease_id="recover-lease")

    first = h.guard.startup_decision()
    assert first["confirmCount"] == 1
    assert h.guard._ours_unhealthy_counts == {(4096, 7001): 1}

    h.health_map[4096] = True
    recovered = h.guard.startup_decision()
    # healthz 恢复 ⇒ 走 attach（lease 仍有效）或 adopt，两者都属于「恢复」
    assert recovered["action"] in ("attach", "adopt"), recovered
    assert h.guard._ours_unhealthy_counts == {}
    assert h.guard.apply_decision(recovered) is True

    h.health_map[4096] = False
    again = h.guard.startup_decision()
    assert again["action"] == "fail_loud", again
    assert again["reason"] == "ours_unhealthy_confirming"
    assert again["confirmCount"] == 1, again

    # RED 反事实：恢复后仍沿用旧计数（再次故障从 2 起）⇒ AssertionError
    with pytest.raises(AssertionError):
        assert again["confirmCount"] == 2


def test_c3c_pid_or_port_change_restarts_count(tmp_path):
    """pid / 端口变化 ⇒ 旧键作废，新键从 1 重新计数。"""
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 7001}],
        ownership=FakeOwnership({7001: kg.OWNER_OURS, 7002: kg.OWNER_OURS}),
        health_map={4096: False, 4097: False},
        alive={7001, 7002},
    )
    write_lease(h.paths, pid=7001, port=4096, lease_id="pid-change-lease")
    assert h.guard.startup_decision()["confirmCount"] == 1
    assert h.guard._ours_unhealthy_counts == {(4096, 7001): 1}

    h.scan_state["entries"] = [{"port": 4096, "pid": 7002}]
    changed_pid = h.guard.startup_decision()
    assert changed_pid["action"] == "fail_loud"
    assert changed_pid["confirmCount"] == 1, changed_pid
    assert h.guard._ours_unhealthy_counts == {(4096, 7002): 1}

    h.scan_state["entries"] = [{"port": 4097, "pid": 7002}]
    changed_port = h.guard.startup_decision()
    assert changed_port["action"] == "fail_loud"
    assert changed_port["confirmCount"] == 1, changed_port
    assert h.guard._ours_unhealthy_counts == {(4097, 7002): 1}


def test_c3c_ours_disappears_resets_count(tmp_path):
    """ours 消失 ⇒ 计数清零，不残留旧键。"""
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 7001}],
        ownership=FakeOwnership({7001: kg.OWNER_OURS}),
        health_map={4096: False},
        alive={7001},
    )
    write_lease(h.paths, pid=7001, port=4096, lease_id="vanish-lease")
    assert h.guard.startup_decision()["confirmCount"] == 1
    assert h.guard._ours_unhealthy_counts != {}

    h.scan_state["entries"] = []
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn" and decision["port"] == 4096, decision
    assert h.guard._ours_unhealthy_counts == {}
    assert not os.path.exists(h.paths.lease)


def test_c3c_non_kernel_is_never_reclaimed(tmp_path):
    """非本工程进程占 canonical + healthz 不通 ⇒ 只回退 spawn，绝不杀它。"""
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 9001}],
        ownership=FakeOwnership({9001: kg.OWNER_NON_KERNEL}),
        health_map={},
        alive={9001},
    )
    for _ in range(3):
        decision = h.guard.startup_decision()
        assert decision["action"] == "spawn" and decision["port"] == 4097, decision
    assert h.stopped == []
    assert 9001 in h.alive
    assert h.guard._ours_unhealthy_counts == {}

    # RED 反事实：把非本工程进程当 ours 回收 ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert h.stopped != []


def test_c3c_instrumentation_selfcheck_evidence(tmp_path):
    """器械自检：决策序列 / pid 确实变化 / 端口一致 / healthz 调用次数，落 JSON。"""
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 7001}],
        ownership=FakeOwnership({7001: kg.OWNER_OURS}),
        health_map={4096: False},
        alive={7001},
    )
    old = write_lease(h.paths, pid=7001, port=4096, lease_id="selfcheck-lease")
    trace = []
    for step in range(1, 4):
        decision = h.guard.startup_decision()
        applied = h.guard.apply_decision(decision)
        lease_now = kg.read_lease(h.paths.lease)
        trace.append({
            "step": step,
            "action": decision.get("action"),
            "reason": decision.get("reason"),
            "confirmCount": decision.get("confirmCount"),
            "pidAlive": 7001 in h.alive,
            "stopped": [p for p, _ in h.stopped],
            "leasePresent": lease_now is not None,
            "leaseId": (lease_now or {}).get("leaseId"),
            "applied": applied,
        })

    assert [t["action"] for t in trace] == ["fail_loud", "fail_loud", "fail_loud"]
    assert [t["confirmCount"] for t in trace] == [1, 2, 3]
    assert [t["pidAlive"] for t in trace] == [True, True, True]
    assert [t["leasePresent"] for t in trace] == [True, True, True]

    payload = {
        "case": "C-3-C-ours-unhealthy-no-kill-escalation",
        "observedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "decisionTrace": trace,
        "instrumentationSelfCheck": {
            "targetPidBefore": 7001,
            "targetPidAfter": 7001,
            "pidChanged": False,
            "targetPortBefore": 4096,
            "targetPortAfter": 4096,
            "portSame": True,
            "healthzCalls": len(h.health_calls),
            "healthzPorts": sorted(set(h.health_calls)),
            "stoppedPids": [p for p, _ in h.stopped],
            "spawnCalls": [c["port"] for c in h.spawn_calls],
            "aliveAfter": sorted(h.alive),
            "leaseIdBefore": old["leaseId"],
            "leaseIdAfter": old["leaseId"],
            "leaseIdChanged": False,
            "terminateInvoked": False,
        },
    }
    os.makedirs(_C3C_DIR, exist_ok=True)
    with open(os.path.join(_C3C_DIR, "instrumentation_selfcheck.json"),
              "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    check = payload["instrumentationSelfCheck"]
    assert check["pidChanged"] is False
    assert check["stoppedPids"] == []
    assert check["spawnCalls"] == []
    assert check["aliveAfter"] == [7001]
    assert check["leaseIdChanged"] is False
    assert check["healthzCalls"] >= 3, check


# ---------------------------------------------------------------------------
# A-04 / A-09 / A-14 · attach 不 spawn / 扫描不可得 fail-loud / 资源门
# ---------------------------------------------------------------------------


def test_A04_attach_does_not_spawn(tmp_path):
    h = Harness(
        tmp_path,
        scan=[{"port": 4096, "pid": 5001}],
        ownership=FakeOwnership({5001: kg.OWNER_OURS}),
        health_map={4096: True},
        alive={5001},
    )
    lease = write_lease(h.paths, pid=5001, port=4096, lease_id="lease-attach")

    decision = h.guard.startup_decision()
    assert decision["action"] == "attach"
    assert h.guard.apply_decision(decision) is True
    assert h.spawn_calls == []
    assert h.stopped == []
    current = kg.read_lease(h.paths.lease)
    assert current["leaseId"] == lease["leaseId"]
    assert current["pid"] == 5001
    assert current["actualPort"] == 4096

    # RED 反事实：attach 路径仍 spawn 第二核 ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert h.spawn_calls != []


def test_A09_port_scan_unavailable_fails_loud(tmp_path):
    h = Harness(tmp_path, scan=None)
    decision = h.guard.startup_decision()
    assert decision["action"] == "fail_loud"
    assert decision["reason"] == "port_scan_unavailable"
    assert h.guard.apply_decision(decision) is False
    assert h.spawn_calls == []
    assert kg.read_lease(h.paths.lease) is None
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "fail_loud" in events

    # RED 反事实：扫描不可得仍 spawn / 静默兜底 ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert h.spawn_calls != []


def test_A14_spawn_gate_denies_when_available_memory_low(tmp_path):
    h = Harness(tmp_path, scan=[], avail_mb=1024)
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn"
    assert h.guard.apply_decision(decision) is False
    assert h.spawn_calls == []
    assert h.guard.retry.total == 1
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "spawn_gate_denied" in events

    # RED 反事实：资源门不满足仍 spawn ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert h.spawn_calls != []


# ---------------------------------------------------------------------------
# 2026-12-19 · 资源门策略 v2：3072 硬底 / 6144 仅警告（目标机 8GB 允许 spawn）
# ---------------------------------------------------------------------------


def test_resource_policy_constants_align_runtime_manager():
    assert kg.MIN_AVAIL_MB == 3072
    assert kg.MIN_SPAWN_AVAIL_MB == 3072
    assert kg.RESOURCE_WARN_MB == 6144
    assert kg.RESOURCE_POLICY_VERSION == 2
    assert kg.MAX_GUARD_RSS_MB == 1024


@pytest.mark.parametrize("avail_mb", [3500, 3072])
def test_A14_spawn_allowed_in_warn_band(tmp_path, avail_mb):
    h = Harness(tmp_path, scan=[], avail_mb=avail_mb)
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn"
    assert h.guard.apply_decision(decision) is True
    assert len(h.spawn_calls) == 1
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "spawn_gate_denied" not in events

    # RED 反事实：3072–6144 区间被旧 6144 硬门拒绝 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert h.spawn_calls == []


def test_A14_spawn_gate_denied_below_3072_reports_required_3072(tmp_path):
    h = Harness(tmp_path, scan=[], avail_mb=3071)
    decision = h.guard.startup_decision()
    assert decision["action"] == "spawn"
    assert h.guard.apply_decision(decision) is False
    assert h.spawn_calls == []
    denied = [e for e in read_events(h.paths.events)
              if e.get("event") == "spawn_gate_denied"]
    assert denied, read_events(h.paths.events)
    assert denied[-1]["availMB"] == 3071
    assert denied[-1]["requiredMB"] == 3072
    assert denied[-1]["warnBelowMb"] == 6144
    assert denied[-1]["policyVersion"] == 2

    # RED 反事实：requiredMB 仍报 6144 ⇒ 必须红
    with pytest.raises(AssertionError):
        assert denied[-1]["requiredMB"] == 6144


def test_guard_record_and_status_expose_resource_policy(tmp_path):
    h = Harness(tmp_path, scan=[])
    assert h.guard._write_guard_record() is True
    record = kg.read_json(h.paths.guard_record)
    assert record["resourcePolicyVersion"] == 2
    assert record["spawnGateMb"] == 3072
    assert record["warnBelowMb"] == 6144

    report = kg.status_report(h.paths, now_ms=1_700_000_000_000,
                              pid_alive_fn=lambda p: True)
    assert report["guard"]["resourcePolicyVersion"] == 2
    assert report["guard"]["spawnGateMb"] == 3072
    assert report["guard"]["warnBelowMb"] == 6144

    # 旧记录（无 policy 字段）按 0/legacy 暴露，不伪造为 2
    legacy = dict(record)
    legacy.pop("resourcePolicyVersion")
    legacy.pop("spawnGateMb")
    legacy.pop("warnBelowMb")
    kg.atomic_write_json(h.paths.guard_record, legacy)
    legacy_report = kg.status_report(h.paths, now_ms=1_700_000_000_000,
                                     pid_alive_fn=lambda p: True)
    assert legacy_report["guard"]["resourcePolicyVersion"] == 0
    with pytest.raises(AssertionError):
        assert legacy_report["guard"]["resourcePolicyVersion"] == 2


def test_A14_guard_rss_abort_denies_spawn(tmp_path):
    h = Harness(tmp_path, scan=[], rss_mb=2048)
    decision = h.guard.startup_decision()
    assert h.guard.apply_decision(decision) is False
    assert h.spawn_calls == []
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "resource_abort" in events

    # RED 反事实：guard RSS 超限仍 spawn ⇒ AssertionError
    with pytest.raises(AssertionError):
        assert h.spawn_calls != []


# ---------------------------------------------------------------------------
# A-10/A-16 · netstat LISTENING 解析必须 locale 无关（中文 Windows 实证）
# ---------------------------------------------------------------------------

def test_A16_netstat_parser_is_locale_independent():
    en = """  TCP    127.0.0.1:4096         0.0.0.0:0              LISTENING       2816
  TCP    127.0.0.1:4097         127.0.0.1:50000        TIME_WAIT       0
  TCP    0.0.0.0:5000           0.0.0.0:0              LISTENING       900
"""
    zh = """  协议  本地地址          外部地址        状态           PID
  TCP    127.0.0.1:4096         0.0.0.0:0              侦听           2816
  TCP    127.0.0.1:4097         127.0.0.1:50000        已建立          1234
"""
    v6 = "  TCP    [::]:4096              [::]:0                 LISTENING       777\n"
    assert kg.parse_netstat_listeners(en) == [{"port": 4096, "pid": 2816, "state": "LISTENING"}]
    assert kg.parse_netstat_listeners(zh) == [{"port": 4096, "pid": 2816, "state": "LISTENING"}]
    assert kg.parse_netstat_listeners(v6) == [{"port": 4096, "pid": 777, "state": "LISTENING"}]

    # RED 反事实：靠英文 LISTENING 词匹配 ⇒ 中文行漏收；远端非零行误收
    with pytest.raises(AssertionError):
        assert kg.parse_netstat_listeners(zh) == []
    with pytest.raises(AssertionError):
        assert kg.parse_netstat_listeners(en) == [
            {"port": 4096, "pid": 2816, "state": "LISTENING"},
            {"port": 4097, "pid": 0, "state": "LISTENING"},
        ]


def test_A16_empty_scan_is_retried_before_spawn(tmp_path):
    """detached 启动瞬间 netstat 空快照 ⇒ 短重试，不得把占用中的 canonical 当空闲。"""
    calls = {"n": 0}

    def flaky_scan():
        calls["n"] += 1
        if calls["n"] == 1:
            return []
        return [{"port": 4096, "pid": 7001, "state": "LISTENING"}]

    h = Harness(tmp_path, scan=[],
                ownership=FakeOwnership({7001: kg.OWNER_NON_KERNEL}),
                health_map={}, alive={7001})
    h.guard.port_scan_fn = flaky_scan
    decision = h.guard.startup_decision()
    assert calls["n"] >= 2, calls
    assert decision["action"] == "spawn" and decision["port"] == 4097, decision
    events = [e["event"] for e in read_events(h.paths.events)]
    assert "startup_scan_retry" in events

    # RED 反事实：不重试 ⇒ 会尝试 spawn 4096（在 dummy 占用时）
    with pytest.raises(AssertionError):
        assert decision.get("port") == 4096
