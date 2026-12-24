# -*- coding: utf-8 -*-
"""B7 跨实例锁争用 / 日志风暴修复 —— 叶级验收测试（B7 叶，2026-12-05）。

覆盖 AGENTS §4.10 通道 A（受控自动化）与 §4.13 双通道语义中的可机判部分：
- 死 PID 陈旧锁可接管；
- Windows PID 复用（同 pid、活进程、start_time 不符）正确判 stale，正常活锁不误抢；
- 同分片活锁仍 ShardLockHeld、异分片活锁仍 ShardLockConflict；
- 异分片共目录第二个 worker **有界等待**（非立即 exit 4 热循环）；
- 每实例 B7 目录派生（tag/offset）与默认共享逐字兼容。

纪律：临时目录 + 伪造 pid/进程；Python 子进程 CREATE_NO_WINDOW；脚本内有界；只按自身 PID 精确清理；
RSS <1GB、avail >6GB。

运行：D:\\miniconda3\\python.exe -m pytest modules/模块0_核适配层/test_b7_lock_contention.py -q
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.b7_protocol as proto  # noqa: E402
import 模块0_核适配层.b7_worker as worker  # noqa: E402
from 模块0_核适配层 import b7_shared_guard as _shared_guard  # noqa: E402
from 模块0_核适配层 import u0_bridge_standalone as standalone  # noqa: E402

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None

WORKER = os.path.join(_MODULE_ROOT, "b7_worker.py")
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

RED_FIRST: dict = {}
SELF_CHECKS: dict = {}
_CURRENT = {"case": None}
_SPAWNED: list = []
_GUARD_BEFORE: dict = {}


def setup_module(module):  # noqa: ARG001 - pytest xunit 钩子
    """防回归守卫：清空本模块测试 PID 登记 + 快照真实 data/b7/shard.lock（归因感知）。"""
    _shared_guard.module_guard_hooks()[0](_GUARD_BEFORE)


def teardown_module(module):  # noqa: ARG001 - pytest xunit 钩子
    # 归因感知：外部/产品写入（pid 非本测试登记）记 external 不失败；仅本测试 PID 写入失败。
    _shared_guard.module_guard_hooks()[1](_GUARD_BEFORE)


# ---------------------------------------------------------------------------
# 基础设施
# ---------------------------------------------------------------------------


def _resource_guard(tag: str) -> None:
    if psutil is None:
        return
    rss = psutil.Process(os.getpid()).memory_info().rss
    avail = psutil.virtual_memory().available
    SELF_CHECKS.setdefault(tag, []).append(
        {"item": "resource", "rssMB": round(rss / 1e6, 1), "availGB": round(avail / 1e9, 2)}
    )
    assert rss < 1e9, "测试进程 RSS %.0fMB ≥ 1GB，停手上报" % (rss / 1e6)
    assert avail > 6e9, "系统 avail %.2fGB < 6GB，停手上报" % (avail / 1e9)


def red_first(label: str, counterfactual) -> None:
    try:
        counterfactual()
    except AssertionError as exc:
        RED_FIRST[_CURRENT["case"]].append(
            {"label": label, "red": True, "detail": str(exc)[:160], "at": proto.utc_now_iso()}
        )
        return
    raise AssertionError("[red_first] %s：反事实断言未失败（判据恒真，或产品已坏）" % label)


def self_check(label: str, condition: bool, **detail) -> None:
    entry = {"item": label, "ok": bool(condition), "at": proto.utc_now_iso()}
    entry.update(detail)
    SELF_CHECKS[_CURRENT["case"]].append(entry)
    assert condition, "[self-check] 观测动作不成立：%s %s" % (label, detail)


@pytest.fixture(autouse=True)
def _case_scope(request):
    _CURRENT["case"] = request.node.name
    RED_FIRST.setdefault(request.node.name, [])
    SELF_CHECKS.setdefault(request.node.name, [])
    _resource_guard(request.node.name)
    yield
    while _SPAWNED:
        proc = _SPAWNED.pop()
        try:
            if proc.poll() is None:
                _kill_quietly(proc.pid)
                proc.wait(timeout=10)
        except Exception:  # noqa: BLE001 - 清理尽力而为
            pass


def _assert_true(condition: bool, message: str) -> None:
    assert condition, message


def _kill_quietly(pid: int) -> None:
    if not pid or not proto.pid_alive(pid):
        return
    subprocess.run(
        ["taskkill", "/PID", str(pid), "/F"],
        capture_output=True,
        creationflags=CREATE_NO_WINDOW,
        timeout=15,
    )


def _spawn(args, cwd, env_extra=None):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env.pop("EUREKA_B7_DIR", None)  # 测试一律显式 --b7-dir，避免继承外部目录
    env.pop("EUREKA_ISOLATION", None)
    env.pop("EUREKA_SELF_ITERATION", None)
    env.update(env_extra or {})
    # 路径确定性守卫（主判据，硬失败）：子进程 b7 目录必须在本次 tmp_path 下、绝不落真实 data/b7
    _shared_guard.assert_spawn_isolated(
        list(args), env, [str(cwd)], label="lock_contention.spawn"
    )
    proc = subprocess.Popen(
        [sys.executable, "-u", WORKER] + list(args),
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
    )
    _SPAWNED.append(proc)
    _shared_guard.record_test_pid(proc.pid)
    return proc


def _wait_until(predicate, timeout_s=10.0, interval_s=0.03):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval_s)
    return None


def _write_lock(b7: str, ledger: str, anchors: str, *, pid: int, start_time: str) -> None:
    proto.ensure_b7_dir(b7)
    proto.atomic_write_json(
        proto.protocol_path(b7, proto.SHARD_LOCK_FILENAME),
        {
            "ledger_realpath": ledger,
            "anchors_realpath": anchors,
            "pid": int(pid),
            "start_time": start_time,
        },
    )


# ---------------------------------------------------------------------------
# a) 死 PID 陈旧锁可接管
# ---------------------------------------------------------------------------


def test_dead_pid_stale_lock_takeover(tmp_path):
    b7 = str(tmp_path / "b7")
    ledger = str(tmp_path / "events.jsonl")
    anchors = str(tmp_path / "anchors")
    open(ledger, "w", encoding="utf-8").close()
    dead_pid = 999_999
    _write_lock(b7, ledger, anchors, pid=dead_pid, start_time=proto.utc_now_iso())

    lock = proto.read_shard_lock(b7)
    self_check("陈旧锁已落盘（观测发生）", lock is not None and lock.pid == dead_pid)
    self_check("死 pid 被判定 stale", proto.is_shard_lock_stale(lock) is True, pid=dead_pid)

    taken = proto.acquire_shard_lock(b7, ledger, anchors, pid=os.getpid())
    self_check("死 pid 陈旧锁被接管（pid 换成本进程）", taken.pid == os.getpid())
    self_check("接管后锁文件 pid 已更新", proto.read_shard_lock(b7).pid == os.getpid())
    print("[EVIDENCE] b7_dead_pid " + json.dumps(
        {"dead_pid": dead_pid, "stale": True, "taken_pid": taken.pid}, ensure_ascii=False))
    proto.release_shard_lock(b7)

    red_first(
        "死 pid 锁不得拒绝接管（反事实：应抛 ShardLockHeld）",
        lambda: _dead_pid_refused(b7, ledger, anchors, dead_pid),
    )


def _dead_pid_refused(b7, ledger, anchors, dead_pid) -> None:
    _write_lock(b7, ledger, anchors, pid=dead_pid, start_time=proto.utc_now_iso())
    try:
        proto.acquire_shard_lock(b7, ledger, anchors, pid=os.getpid())
    except (proto.ShardLockHeld, proto.ShardLockConflict):
        return  # 产品拒绝接管（反事实「拒绝」成立 → red_first 会判反事实未失败）
    # 成功接管：反事实「拒绝」被证伪 → 抛 AssertionError 记红（期望路径）
    raise AssertionError("死 pid 锁已被接管（反事实『拒绝』被证伪）")


# ---------------------------------------------------------------------------
# b) PID 复用判定（同 pid、活进程、start_time 不符）
# ---------------------------------------------------------------------------


def test_pid_reuse_start_time_detection(tmp_path):
    b7 = str(tmp_path / "b7")
    ledger = str(tmp_path / "events.jsonl")
    anchors = str(tmp_path / "anchors")
    open(ledger, "w", encoding="utf-8").close()
    alive_pid = os.getpid()
    now = time.time()
    from datetime import datetime, timezone

    old_epoch = now - 3600.0
    old_iso = datetime.fromtimestamp(old_epoch, timezone.utc).isoformat().replace("+00:00", "Z")

    # 反例（PID 复用）：活 pid + 锁 start_time 在 1 小时前；当前活进程创建于近期 ⇒ stale
    reuse_lock = proto.ShardLock(
        ledger_realpath=ledger, anchors_realpath=anchors, pid=alive_pid, start_time=old_iso
    )
    self_check(
        "PID 复用判定：活进程创建时刻晚于锁 start_time ⇒ stale",
        proto.is_shard_lock_stale(reuse_lock, creation_time_fn=lambda _pid: now) is True,
    )
    # 正向对照：活进程创建时刻早于锁 start_time ⇒ 正常活锁（不 stale）
    self_check(
        "正常活锁：活进程创建早于/等于锁 start_time ⇒ 非 stale（不误抢）",
        proto.is_shard_lock_stale(reuse_lock, creation_time_fn=lambda _pid: old_epoch) is False,
    )
    # 真实解析器自检（Windows GetProcessTimes）：本进程创建时刻应可取得且早于 now
    real_creation = proto.process_start_time_epoch(alive_pid)
    if real_creation is not None:
        self_check(
            "真实进程创建时刻可解析（start_time 校验输入端成立）",
            real_creation <= now and real_creation > old_epoch,
            creation=round(real_creation, 3),
        )
        self_check(
            "真实解析器下 PID 复用锁判 stale",
            proto.is_shard_lock_stale(reuse_lock) is True,
        )

    # 采集面：acquire 也走同一 stale 判定 ⇒ 复用锁可被接管
    _write_lock(b7, ledger, anchors, pid=alive_pid, start_time=old_iso)
    taken = proto.acquire_shard_lock(
        b7, ledger, anchors, pid=alive_pid, creation_time_fn=lambda _pid: now
    )
    self_check("acquire 对 PID 复用锁执行接管（不误判为活锁）", taken.pid == alive_pid)
    proto.release_shard_lock(b7, pid=alive_pid)

    # 反向控制：同锁但注入「创建早于锁」⇒ 必须被拒（正常活锁）
    _write_lock(b7, ledger, anchors, pid=alive_pid, start_time=old_iso)
    with pytest.raises(proto.ShardLockHeld):
        proto.acquire_shard_lock(
            b7, ledger, anchors, pid=alive_pid, creation_time_fn=lambda _pid: old_epoch
        )
    self_check("正常活锁（创建早于锁）仍被拦（未误抢）", True, guard="ShardLockHeld")
    proto.release_shard_lock(b7, pid=alive_pid)

    print("[EVIDENCE] b7_pid_reuse " + json.dumps(
        {
            "alive_pid": alive_pid,
            "old_epoch": round(old_epoch, 3),
            "real_creation": round(real_creation, 3) if real_creation is not None else None,
            "stale_on_reuse": proto.is_shard_lock_stale(
                reuse_lock, creation_time_fn=lambda _pid: now),
            "not_stale_normal": not proto.is_shard_lock_stale(
                reuse_lock, creation_time_fn=lambda _pid: old_epoch),
        },
        ensure_ascii=False,
    ))

    red_first(
        "PID 复用不得被当作正常活锁（反事实：应判非 stale）",
        lambda: _assert_true(
            proto.is_shard_lock_stale(reuse_lock, creation_time_fn=lambda _pid: now) is False,
            "实际已判 stale（正确）",
        ),
    )


# ---------------------------------------------------------------------------
# c) 同分片 Held / 异分片 Conflict（活锁）
# ---------------------------------------------------------------------------


def test_same_shard_held_cross_shard_conflict(tmp_path):
    b7 = str(tmp_path / "b7")
    ledger = str(tmp_path / "events.jsonl")
    other_ledger = str(tmp_path / "other_events.jsonl")
    anchors = str(tmp_path / "anchors")
    open(ledger, "w", encoding="utf-8").close()
    open(other_ledger, "w", encoding="utf-8").close()
    now = time.time()

    lock = proto.acquire_shard_lock(b7, ledger, anchors, pid=os.getpid())
    self_check("活锁已由本进程持有（观测发生）", proto.read_shard_lock(b7).pid == os.getpid())
    # 注入 creation <= lock start 保证「活」语义确定
    alive_fn = lambda _pid: now - 3600.0
    with pytest.raises(proto.ShardLockHeld):
        proto.acquire_shard_lock(b7, ledger, anchors, pid=os.getpid(), creation_time_fn=alive_fn)
    self_check("同分片第二个 worker 被 ShardLockHeld 拒绝", True, guard="ShardLockHeld")
    with pytest.raises(proto.ShardLockConflict):
        proto.acquire_shard_lock(
            b7, other_ledger, anchors, pid=os.getpid(), creation_time_fn=alive_fn
        )
    self_check("异分片活锁被 ShardLockConflict 拒绝", True, guard="ShardLockConflict")
    proto.release_shard_lock(b7, pid=os.getpid())

    red_first(
        "同分片活锁不得被接管（反事实：应成功）",
        lambda: _same_shard_ok(b7, ledger, anchors, alive_fn),
    )


def _same_shard_ok(b7, ledger, anchors, alive_fn) -> None:
    lock = proto.acquire_shard_lock(b7, ledger, anchors, pid=os.getpid())
    try:
        try:
            proto.acquire_shard_lock(
                b7, ledger, anchors, pid=os.getpid(), creation_time_fn=alive_fn
            )
        except proto.ShardLockHeld:
            raise AssertionError("同分片第二个 worker 被拒（反事实『允许』被证伪）")
        # 走到这里 = 被允许（错误行为）→ 不抛，red_first 会判反事实未失败
    finally:
        proto.release_shard_lock(b7, pid=os.getpid())


# ---------------------------------------------------------------------------
# d) 有界等待：窗口内可接管 / 超窗有界抛出
# ---------------------------------------------------------------------------


class _FakeClock:
    def __init__(self) -> None:
        self.t = 0.0

    def monotonic(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += float(seconds)


def test_bounded_wait_takeover_then_deadline(tmp_path):
    cfg = worker.WorkerConfig(
        b7_path=str(tmp_path / "b7"),
        ledger=str(tmp_path / "events.jsonl"),
        anchors=str(tmp_path / "anchors"),
        lock_wait_s=1.0,
    )
    calls = {"n": 0}

    def acquire_ok_on_5th(_b7, _ledger, _anchors):
        calls["n"] += 1
        if calls["n"] < 5:
            raise proto.ShardLockConflict("simulated")
        return "TAKEN"

    clock = _FakeClock()
    result = worker._acquire_lock_with_wait(
        cfg, acquire_fn=acquire_ok_on_5th, sleep_fn=clock.sleep, monotonic_fn=clock.monotonic
    )
    self_check("窗口内冲突解除 → 接管成功", result == "TAKEN", attempts=calls["n"])
    self_check("有界重试次数/耗时受窗口约束", calls["n"] == 5 and clock.t <= 1.0 + 1e-6,
               attempts=calls["n"], elapsed=round(clock.t, 3))

    def always_conflict(_b7, _ledger, _anchors):
        calls["n"] += 1
        raise proto.ShardLockConflict("simulated")

    calls["n"] = 0
    clock2 = _FakeClock()
    with pytest.raises(proto.ShardLockConflict):
        worker._acquire_lock_with_wait(
            cfg, acquire_fn=always_conflict, sleep_fn=clock2.sleep, monotonic_fn=clock2.monotonic
        )
    self_check("超窗仍冲突 → 有界抛出（非无界循环）",
               clock2.t <= 1.0 + 0.5 and calls["n"] >= 2,
               attempts=calls["n"], elapsed=round(clock2.t, 3))

    red_first(
        "冲突吞吐不得无界（反事实：应无界超过窗口）",
        lambda: _assert_true(clock2.t > 1.0, "实际有界于 %.2fs" % clock2.t),
    )


# ---------------------------------------------------------------------------
# e) 双 shard key 共目录：第二个 worker 有界等待、不立即热循环
# ---------------------------------------------------------------------------


def test_two_shards_shared_dir_second_worker_bounded_no_hot_loop(tmp_path):
    b7 = str(tmp_path / "b7")
    anchors = str(tmp_path / "anchors")
    os.makedirs(anchors, exist_ok=True)
    ledger_a = str(tmp_path / "instA" / "events.jsonl")
    ledger_b = str(tmp_path / "instB" / "events.jsonl")
    for ledger in (ledger_a, ledger_b):
        os.makedirs(os.path.dirname(ledger), exist_ok=True)
        open(ledger, "w", encoding="utf-8").close()

    first = _spawn(
        ["--run", "--b7-dir", b7, "--ledger", ledger_a, "--anchors", anchors,
         "--interval-ms", "50", "--heartbeat-ms", "100", "--max-runtime-s", "15"],
        tmp_path,
    )
    lock = _wait_until(lambda: proto.read_shard_lock(b7), timeout_s=10)
    status_a = _wait_until(
        lambda: (proto.read_status(b7) if proto.read_status(b7) and proto.read_status(b7).pid == first.pid else None),
        timeout_s=10,
    )
    self_check("第一个 worker 持有分片锁并写心跳",
               lock is not None and lock.pid == first.pid and status_a is not None,
               pid=first.pid)
    status_mtime_before = os.path.getmtime(proto.protocol_path(b7, proto.STATUS_FILENAME))

    started = time.monotonic()
    second = _spawn(
        ["--once", "--b7-dir", b7, "--ledger", ledger_b, "--anchors", anchors,
         "--lock-wait-s", "1.5", "--json"],
        tmp_path,
    )
    try:
        out, _ = second.communicate(timeout=20)
    except subprocess.TimeoutExpired:
        _kill_quietly(second.pid)
        out, _ = second.communicate(timeout=10)
        raise AssertionError("第二个 worker 超时（有界等待未收敛）")
    elapsed = time.monotonic() - started
    payload = json.loads(out.strip().splitlines()[-1]) if out.strip() else {}

    lock_after = proto.read_shard_lock(b7)
    status_after = proto.read_status(b7)
    self_check("第二个 worker 以分片冲突退出（rc=4）",
               second.returncode == 4 and payload.get("error") == "shard_lock_conflict",
               rc=second.returncode, error=payload.get("error"))
    self_check("第二个 worker 执行了有界等待（非立即退出热循环）",
               elapsed >= 1.2, elapsed=round(elapsed, 3))
    self_check("有界等待未无限挂起（≤ 等待窗 + 启动余量）",
               elapsed <= 8.0, elapsed=round(elapsed, 3))
    self_check("第二个 worker 未抢占/篡改第一个 worker 的锁",
               lock_after is not None and lock_after.pid == first.pid,
               lock_pid=lock_after.pid if lock_after else None)
    self_check("第一个 worker 心跳未被第二个 worker 覆盖",
               status_after is not None and status_after.pid == first.pid,
               status_pid=status_after.pid if status_after else None)
    self_check("第一个 worker 仍存活（共目录冲突未拖垮持有者）", proto.pid_alive(first.pid))
    self_check("等待期间持有者心跳持续推进（status mtime 前进或维持）",
               os.path.getmtime(proto.protocol_path(b7, proto.STATUS_FILENAME)) >= status_mtime_before)
    holder_alive_during = proto.pid_alive(first.pid)

    proto.atomic_write_text(proto.protocol_path(b7, proto.STOP_FLAG_FILENAME), "")
    try:
        first.wait(timeout=15)
    except subprocess.TimeoutExpired:
        _kill_quietly(first.pid)
        first.wait(timeout=10)

    print("[EVIDENCE] b7_two_shards " + json.dumps(
        {
            "b7_dir": b7,
            "first_pid": first.pid,
            "first_ledger": ledger_a,
            "second_ledger": ledger_b,
            "second_rc": second.returncode,
            "second_error": payload.get("error"),
            "second_elapsed_s": round(elapsed, 3),
            "lock_pid_after": lock_after.pid if lock_after else None,
            "status_pid_after": status_after.pid if status_after else None,
            "holder_alive_during_wait": holder_alive_during,
        },
        ensure_ascii=False,
    ))

    red_first(
        "第二个 worker 不得立即退出（反事实：耗时应 <1s）",
        lambda: _assert_true(elapsed < 1.2, "实际 %.2fs（已执行有界等待）" % elapsed),
    )


# ---------------------------------------------------------------------------
# f) 每实例 B7 目录派生 + 默认共享兼容
# ---------------------------------------------------------------------------


def test_instance_b7_dir_derivation_default_compatible(tmp_path):
    base = str(tmp_path / "data" / "b7")
    tag_dir = proto.instance_b7_dirname(base, {"EUREKA_INSTANCE_TAG": "dev-236"})
    offset_dir = proto.instance_b7_dirname(base, {"EUREKA_SPECTRUM_OFFSET": "236"})
    empty_dir = proto.instance_b7_dirname(base, {})

    self_check("tag 派生目录 = b7-dev-236", tag_dir.endswith("b7-dev-236"), path=tag_dir)
    self_check("offset 派生目录 = b7-offset-236", offset_dir.endswith("b7-offset-236"), path=offset_dir)
    self_check("无标识不派生（保持默认兼容）", empty_dir == "", value=empty_dir)
    self_check("派生目录与缺省目录父级一致",
               os.path.dirname(tag_dir) == os.path.dirname(os.path.abspath(base)))

    self_check("standalone 默认解析不变（共享兼容）",
               standalone.resolve_b7_dir(None, env={}) == standalone.DEFAULT_B7_DIR)
    # 关键默认兼容：仅 tag/offset、缺 isolation ⇒ 不派生（默认共享 data/b7 逐字不变）
    self_check("仅有 tag 无 isolation 不派生（默认共享）",
               standalone.resolve_b7_dir(None, env={"EUREKA_INSTANCE_TAG": "dev-shared"})
               == standalone.DEFAULT_B7_DIR)
    derived = standalone.resolve_b7_dir(
        None, env={"EUREKA_ISOLATION": "full", "EUREKA_INSTANCE_TAG": "dev-236"}
    )
    self_check("standalone 隔离实例解析为派生目录", derived.endswith("b7-dev-236"), path=derived)
    self_check("standalone 共享实例不回注 EUREKA_B7_DIR",
               standalone.resolve_b7_env({"EUREKA_INSTANCE_TAG": "dev-236"}) == {})
    reinject = standalone.resolve_b7_env(
        {"EUREKA_ISOLATION": "full", "EUREKA_INSTANCE_TAG": "dev-236"}
    )
    self_check("standalone 隔离实例回注 EUREKA_B7_DIR",
               reinject.get("EUREKA_B7_DIR", "").endswith("b7-dev-236"), value=reinject)

    # worker._resolve_b7：隔离 env 下派生；显式 EUREKA_B7_DIR 优先
    parser = worker._build_parser()
    args = parser.parse_args([])
    saved = dict(os.environ)
    try:
        os.environ.pop("EUREKA_B7_DIR", None)
        os.environ["EUREKA_ISOLATION"] = "full"
        os.environ["EUREKA_INSTANCE_TAG"] = "dev-236"
        resolved = worker._resolve_b7(args)
        self_check("worker 隔离派生目录", resolved.endswith("b7-dev-236"), path=resolved)
        os.environ["EUREKA_B7_DIR"] = str(tmp_path / "explicit-b7")
        self_check("worker 显式 EUREKA_B7_DIR 优先",
                   worker._resolve_b7(args) == os.path.abspath(str(tmp_path / "explicit-b7")))
    finally:
        os.environ.clear()
        os.environ.update(saved)

    red_first(
        "无标识不得派生每实例目录（反事实：应派生为非空）",
        lambda: _assert_true(empty_dir != "", "实际为空（保持默认）"),
    )


# ---------------------------------------------------------------------------
# 证据 / 覆盖闸门
# ---------------------------------------------------------------------------


def test_path_guard_rejects_real_b7(tmp_path):
    """路径确定性守卫（主判据）红先证：真实 data/b7 必被拒；tmp 放行。"""
    real = _shared_guard.shared_b7_dir()
    tmp_b7 = str(tmp_path / "b7")
    os.makedirs(tmp_b7, exist_ok=True)

    # 绿：tmp 路径 / tmp spawn / instrument resolver 均放行
    self_check("tmp b7 通过路径守卫",
               _shared_guard.assert_isolated(tmp_b7, [str(tmp_path)]) == tmp_b7)
    self_check("spawn tmp --b7-dir 放行",
               _shared_guard.assert_spawn_isolated(
                   ["--b7-dir", tmp_b7], {}, [str(tmp_path)]
               ) == tmp_b7)
    ok_resolver = _shared_guard.guarded_resolver(lambda *a, **k: tmp_b7, [str(tmp_path)])
    self_check("instrument resolver 返回 tmp 放行", ok_resolver() == tmp_b7)
    self_check("is_real_b7_path 判定正确",
               _shared_guard.is_real_b7_path(real)
               and not _shared_guard.is_real_b7_path(tmp_b7))

    # 红先证：真实 data/b7（直接 / spawn / instrument resolver）必须被拒
    def counterfactual_direct():
        _shared_guard.assert_isolated(real, [str(tmp_path)], label="probe")

    red_first("路径守卫拒绝真实 data/b7（红先证）", counterfactual_direct)

    def counterfactual_spawn():
        _shared_guard.assert_spawn_isolated(["--b7-dir", real], {}, [str(tmp_path)])

    red_first("spawn 指向真实 data/b7 必须被拒（红先证）", counterfactual_spawn)

    real_resolver = _shared_guard.guarded_resolver(
        lambda *a, **k: real, [str(tmp_path)], label="resolver"
    )

    def counterfactual_resolver():
        real_resolver()

    red_first("instrument resolver 返回真实必须被拒（红先证）", counterfactual_resolver)
    print("[EVIDENCE] b7_path_guard " + json.dumps(
        {"real_b7_dir": real, "tmp_b7": tmp_b7, "real_rejected": True,
         "tmp_accepted": True, "tmp_root": str(tmp_path)}, ensure_ascii=False))


def test_resolve_instrumentation_red_green(tmp_path):
    """instrument 三个解析点（worker._resolve_b7 / standalone.resolve_b7_dir / bridge.b7_dir_path）绿红。"""
    from 模块0_核适配层 import u0_http_bridge as bridge

    tmp_b7 = str(tmp_path / "b7")
    os.makedirs(tmp_b7, exist_ok=True)
    parser = worker._build_parser()
    saved = {k: os.environ.get(k) for k in (
        "EUREKA_B7_DIR", "EUREKA_ISOLATION", "EUREKA_SELF_ITERATION",
        "EUREKA_B7_LEDGER", "EUREKA_LEDGER_PATH",
    )}
    for key in saved:
        os.environ.pop(key, None)
    try:
        # 绿：显式 tmp 路径经 instrument 解析放行
        args_tmp = parser.parse_args(["--b7-dir", tmp_b7])
        g_worker = _shared_guard.guarded_resolver(
            worker._resolve_b7, [str(tmp_path)], label="worker._resolve_b7"
        )
        self_check("worker._resolve_b7(tmp) 放行", g_worker(args_tmp) == os.path.abspath(tmp_b7))
        g_standalone = _shared_guard.guarded_resolver(
            standalone.resolve_b7_dir, [str(tmp_path)], label="standalone.resolve_b7_dir"
        )
        self_check("standalone.resolve_b7_dir(tmp) 放行",
                   g_standalone(tmp_b7, {}) == os.path.abspath(tmp_b7))
        os.environ["EUREKA_B7_DIR"] = tmp_b7
        g_bridge = _shared_guard.guarded_resolver(
            bridge.b7_dir_path, [str(tmp_path)], label="bridge.b7_dir_path"
        )
        self_check("bridge.b7_dir_path(tmp env) 放行", g_bridge() == os.path.abspath(tmp_b7))
        os.environ.pop("EUREKA_B7_DIR", None)

        # 红先证 1：standalone 默认解析 → 真实 data/b7 → 必被拒
        def cf_standalone_default():
            g_standalone(None, {})

        red_first("instrument standalone 默认(真实 data/b7)必被拒（红先证）", cf_standalone_default)

        # 红先证 2：worker 无 --b7-dir/env → 默认 ledger 目录（非 tmp）→ 必被拒
        args_default = parser.parse_args([])

        def cf_worker_default():
            g_worker(args_default)

        red_first("instrument worker 默认(非 tmp)必被拒（红先证）", cf_worker_default)

        # 红先证 3：bridge 无 EUREKA_B7_DIR → 默认真实 data/b7 → 必被拒
        def cf_bridge_default():
            g_bridge()

        red_first("instrument bridge 默认(真实 data/b7)必被拒（红先证）", cf_bridge_default)
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    print("[EVIDENCE] b7_resolve_instrument " + json.dumps(
        {"tmp_b7": tmp_b7, "worker": "tmp_ok/default_reject",
         "standalone": "tmp_ok/default_reject", "bridge": "tmp_ok/default_reject"},
        ensure_ascii=False))


def _fp_with_pid(pid: int, mtime_ns: int) -> dict:
    content = json.dumps(
        {"ledger_realpath": "x/events.jsonl", "anchors_realpath": "x/.anchors",
         "pid": pid, "start_time": "2026-01-01T00:00:00Z"},
        sort_keys=True, separators=(",", ":"),
    )
    return {"path": "x/shard.lock", "exists": True, "mtime_ns": int(mtime_ns),
            "size": len(content), "sha256": "h%d" % mtime_ns, "content": content}


def test_attribution_guard_external_vs_test():
    """归因守卫红先证：外部 pid 写→external 不失败；测试 pid 写→失败；未变→unchanged。"""
    before = _fp_with_pid(100, 1)
    after_external = _fp_with_pid(37608, 2)
    after_test = _fp_with_pid(5555, 3)
    after_missing = {"path": "x/shard.lock", "exists": False, "mtime_ns": None,
                     "size": None, "sha256": None, "content": None}

    self_check("pid 解析正确", _shared_guard.parse_lock_pid(before["content"]) == 100)
    self_check("未变 → unchanged 不报错",
               _shared_guard.evaluate_attributed_change(before, before, {5555})["kind"]
               == "unchanged")
    ext = _shared_guard.evaluate_attributed_change(before, after_external, {5555})
    self_check("外部 pid 写 → external 不失败（不误报产品写）", ext["kind"] == "external")
    self_check("external 记录新 pid", ext.get("after_pid") == 37608)
    unk = _shared_guard.evaluate_attributed_change(before, after_missing, {5555})
    self_check("无可读 pid → unknown 不失败（路径判据兜底）", unk["kind"] == "unknown")

    # 红先证：测试自身 PID 写锁必须失败
    def counterfactual_test_write():
        _shared_guard.evaluate_attributed_change(before, after_test, {5555})

    red_first("测试自身 PID 写锁必须失败（红先证）", counterfactual_test_write)
    print("[EVIDENCE] b7_attribution_guard " + json.dumps(
        {"external_kind": ext["kind"], "external_pid": ext.get("after_pid"),
         "unknown_kind": unk["kind"], "test_fails": True}, ensure_ascii=False))


def test_evidence_and_self_check_coverage():
    declared = {
        name
        for name, value in globals().items()
        if name.startswith("test_") and callable(value)
    }
    declared.discard("test_evidence_and_self_check_coverage")
    recorded = set(RED_FIRST)

    def _covered(name: str, table: dict) -> bool:
        return any(bool(table.get(item)) for item in recorded if item == name)

    missing_red = sorted(name for name in declared if not _covered(name, RED_FIRST))
    missing_self = sorted(name for name in declared if not _covered(name, SELF_CHECKS))
    self_check(
        "每个用例都有红先证与自检记录",
        not missing_red and not missing_self,
        declared=len(declared),
        missing_red=missing_red,
        missing_self=missing_self,
    )
    print(
        "[EVIDENCE] b7_lock_contention "
        + json.dumps(
            {
                "red_first": {case: [item["label"] for item in entries]
                              for case, entries in RED_FIRST.items()},
                "self_checks": {case: len(entries) for case, entries in SELF_CHECKS.items()},
                "counts": {
                    "cases": len(RED_FIRST),
                    "red_first_entries": sum(len(v) for v in RED_FIRST.values()),
                    "self_check_entries": sum(len(v) for v in SELF_CHECKS.values()),
                },
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    red_first(
        "覆盖闸门能红（反事实：应有缺失用例）",
        lambda: _assert_true(bool(missing_red), "实际无缺失用例"),
    )
