"""R15 W1-E12 · lease 过期回收（幂等 / 可重放 / 并发安全 / 不误伤 / 有界）。

判据（委派契约 A-G；2026-12-13 组级包 v2：reclaim = interrupted(resumable=true)）：
- A：lease 过期后，系统在有界路径内把会话收口为 `terminal(interrupted, resumable=true)` 并唤醒 P3。
- B：重复回收 / 重放不产生重复终态（账本 run 级恰一次）；adopt 重放稳定为 terminal interrupted。
- C：两路并发回收同一会话只产生一次效果 / 一条终态。
- D：未过期 lease 的活跃会话 / 活跃 run 不被回收。
- E：回收有硬上限、按需触发，不引入 unbounded 定时器 / 线程。
- F：过期 lease 的 abort（写终态）仍 409 `EUREKA_FENCING_STALE`；回收是独立路径（真实 EventStore 验证）。
- G：账本 run 级「终态恰一次」是最后防线：消融 service 守卫后也不得产生第二条终态。

时间墙：`session/conftest.py`（单案 ≤30s / 整轮 ≤120s；代码级 Timer + os._exit）。
证据：`EUREKA_R15_E12_PHASE=red|green` 决定 `test_reports/r15/w1/e12/<phase>/`。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_REPO_ROOT = os.path.dirname(_MODULES_DIR)
for _path in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_EVIDENCE_ROOT = os.path.join(_REPO_ROOT, "evidence", "tasks", "r15", "w1", "e12")
_PHASE = os.environ.get("EUREKA_R15_E12_PHASE", "green")
_LEASE_TTL_MS = 30000
# K2（module17 policy）：lease_expired 单证 = fencing 非死亡；仅独立死亡证据才允许 reclaim。
_DEATH_EV = {"independent": True, "reason": "process_exit"}


def _evidence(name: str, payload: dict) -> None:
    """先落证据再断言：RED 期断言失败也保留可复核的原始观察。"""
    root = os.path.join(_EVIDENCE_ROOT, _PHASE)
    try:
        os.makedirs(root, exist_ok=True)
        with open(os.path.join(root, name), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
    except OSError:
        pass


class _ClockPort(FakeEventPort):
    """FakeEventPort + 可控时钟（lease 过期用 fake clock 推进，不 sleep）。"""

    def __init__(self, clock: dict) -> None:
        super().__init__()
        self._clock = clock

    def now_ms(self) -> int:
        return int(self._clock["t"])


def _make_service(port, *, instance_id: str = "e12"):
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool, lease_ttl_ms=_LEASE_TTL_MS)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1000",
        "EUREKA_TURN_STEP_MS": "20",
        "EUREKA_INSTANCE_ID": instance_id,
    })
    return ExecutionService(port=port, pool=pool, controller=controller, config=config,
                            auto_resume=False), pool, controller


def _create_and_freeze_busy(svc, *, worker_alive_ok: bool = False):
    """建会话 + prompt → busy；停 worker（模拟崩溃/阻塞）但**不写终态**，busy 恒定。"""
    sid = new_session_id()
    status, frame = svc.create_session(
        {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "session_id": sid}
    )
    assert status == 201, frame
    status, body = svc.prompt(sid, {"text": "stuck-turn"})
    assert status == 202, body
    sess = svc._sessions[sid]
    sess.cancel_event.set()
    sess.halt.set()
    if sess.worker is not None and sess.worker is not threading.current_thread():
        sess.worker.join(timeout=3.0)
    assert sess.state == "busy", sess.state
    return sid, sess


def _reclaim_terminal_events(port: FakeEventPort, sid: str) -> list[dict]:
    """reclaim 的 durable 事实：`session.terminal(interrupted, resumable=true)`。"""
    return [
        row for row in port.events_for(sid)
        if row.get("type") == "session.terminal"
        and (row.get("data") or {}).get("reason") == "interrupted"
        and (row.get("data") or {}).get("resumable") is True
    ]


# ---------------------------------------------------------------------------
# A：读路径 **只观察不回收**（Phase0 K2 新契约）+ 独立扫描负责回收
#    旧契约（读触发回收）是 2026-12 事故根因之一：读在核卡时抢 sess.lock 发网络。
# ---------------------------------------------------------------------------
def test_state_read_is_observational_and_scan_reclaims():
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    svc, _pool, controller = _make_service(port)
    try:
        sid, sess = _create_and_freeze_busy(svc)
        clock["t"] += _LEASE_TTL_MS + 1000  # 可控时钟推进：lease 过期
        lease = controller.lease(sid)
        _evidence("state_read.json", {
            "phase": _PHASE,
            "before": {"state": sess.state, "lease": lease.to_dict() if lease else None,
                       "now_ms": clock["t"]},
        })
        assert lease is not None and int(lease.expires_at_ms) <= clock["t"], "lease 未过期（器械自检失败）"

        # K2：读路径无生命周期副作用——过期 busy 会话读到仍 busy，且不落回收事实。
        frame = svc.state(sid)  # GET /session/{id}
        after_read_events = len(_reclaim_terminal_events(port, sid))
        _evidence("state_read.json", {
            "phase": _PHASE,
            "before": {"state": "busy", "lease": lease.to_dict()},
            "after_read": {"state": frame.get("state")},
            "idle_reclaim_events_after_read": after_read_events,
        })
        assert frame["state"] == "busy", (
            f"读路径必须只观察、不回收（Phase0 K2），实际={frame['state']}")
        assert after_read_events == 0, "读路径不得产生回收终态事实"

        # 独立扫描（恢复期唯一回收入口）负责收口为可续中断；仅独立死亡证据允许 reclaim。
        summary = svc.reclaim_expired_leases(session_ids=[sid], death_evidence=_DEATH_EV)
        frame2 = svc.state(sid)
        _evidence("state_read.json", {
            "phase": _PHASE,
            "scan_summary": summary,
            "after_scan": {"state": frame2.get("state"),
                           "terminal_reason": frame2.get("terminal_reason")},
            "idle_reclaim_events_after_scan": len(_reclaim_terminal_events(port, sid)),
        })
        assert summary["reclaimed"] == 1, summary
        assert frame2["state"] == "terminal", frame2
        assert frame2.get("terminal_reason") == "interrupted", frame2
        assert frame2.get("resumable") is True, frame2
    finally:
        svc.shutdown()


def test_status_list_first_page_reclaims_expired_lease():
    """K2：列表首屏读面默认只观察（不 reclaim/不终态/不入队）；显式开关才触发扫描，
    无独立死亡证据只 fence；显式维护入口 + 独立死亡证据才 reclaim 可续中断。"""
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    svc, _pool, controller = _make_service(port)
    try:
        sid, sess = _create_and_freeze_busy(svc)
        clock["t"] += _LEASE_TTL_MS + 1000
        lease = controller.lease(sid)
        assert lease is not None and int(lease.expires_at_ms) <= clock["t"]
        page = svc.list_sessions(None, 50, None)  # GET /session/status 首屏（默认只观察）
        row = next((r for r in page["sessions"] if r["session_id"] == sid), None)
        _evidence("status_list.json", {
            "phase": _PHASE, "row": row,
            "idle_reclaim_events": len(_reclaim_terminal_events(port, sid)),
        })
        assert row is not None and row["state"] == "busy", row
        assert sess.lease_fenced is False, "默认读面不得触发 fencing/reclaim 扫描"
        assert svc._resume_queued == set() and _reclaim_terminal_events(port, sid) == []
        # 显式 EUREKA_RECLAIM_ON_READ 回退开关：首屏触发扫描 → policy fence（无独立证据不终态）。
        svc._reclaim_on_read = True
        page2 = svc.list_sessions(None, 50, None)
        row2 = next((r for r in page2["sessions"] if r["session_id"] == sid), None)
        assert row2 is not None and row2["state"] == "busy", row2
        assert sess.lease_fenced is True, "显式开关应触发 reclaim 扫描（policy fence）"
        assert _reclaim_terminal_events(port, sid) == [], "无独立证据不得写终态"
        # 显式维护入口 + 独立死亡证据 → 回收可续中断。
        summary = svc.reclaim_expired_leases(session_ids=[sid], death_evidence=_DEATH_EV)
        assert summary["reclaimed"] == 1, summary
        assert len(_reclaim_terminal_events(port, sid)) == 1
        assert sess.state == "terminal" and sess.interrupted_resumable is True
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# B：幂等 / 可重放
# ---------------------------------------------------------------------------
def test_reclaim_is_idempotent_and_replayable():
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    svc, _pool, controller = _make_service(port)
    extra = []
    try:
        reclaim = getattr(svc, "reclaim_expired_leases", None)
        assert callable(reclaim), "RED：缺少 reclaim_expired_leases（过期 busy 无法回收）"
        sid, _sess = _create_and_freeze_busy(svc)
        clock["t"] += _LEASE_TTL_MS + 1000

        first = reclaim(session_ids=[sid], death_evidence=_DEATH_EV)
        after_first = len(_reclaim_terminal_events(port, sid))
        second = reclaim(session_ids=[sid], death_evidence=_DEATH_EV)
        after_second = len(_reclaim_terminal_events(port, sid))
        _evidence("idempotent.json", {
            "phase": _PHASE, "first": first, "second": second,
            "idle_events_after_first": after_first, "idle_events_after_second": after_second,
        })
        assert first["reclaimed"] == 1, first
        assert second["reclaimed"] == 0, second
        assert after_first == 1 and after_second == 1, (after_first, after_second)

        # 重放：同一账本上新建服务 adopt，必须稳定为 terminal(interrupted)（不得复活 busy）
        svc2, _pool2, _c2 = _make_service(port, instance_id="e12-replay")
        extra.append(svc2)
        status, frame = svc2.adopt_session(
            {"session_id": sid, "model": {"provider": "p", "model_id": "m"}})
        read = svc2.state(sid)
        _evidence("replay.json", {"phase": _PHASE, "adopt_status": status,
                                  "frame": frame, "read": read})
        assert status == 200 and frame["state"] == "terminal", frame
        # creation_frame 不含 terminal 字段；读面 frame() 还原可续中断。
        assert read.get("terminal_reason") == "interrupted", read
        assert read.get("resumable") is True, read
    finally:
        for service in extra:
            service.shutdown()
        svc.shutdown()


# ---------------------------------------------------------------------------
# C：并发回收只产生一次效果
# ---------------------------------------------------------------------------
def test_concurrent_reclaim_has_single_effect():
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    svc, _pool, controller = _make_service(port)
    try:
        reclaim = getattr(svc, "reclaim_expired_leases", None)
        assert callable(reclaim), "RED：缺少 reclaim_expired_leases（并发回收不可测）"
        sid, sess = _create_and_freeze_busy(svc)
        clock["t"] += _LEASE_TTL_MS + 1000

        results: list[dict] = []
        barrier = threading.Barrier(2, timeout=10)

        def _run() -> None:
            barrier.wait()
            results.append(reclaim(session_ids=[sid], death_evidence=_DEATH_EV))

        threads = [threading.Thread(target=_run), threading.Thread(target=_run)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        _evidence("concurrent.json", {
            "phase": _PHASE, "results": results,
            "idle_events": len(_reclaim_terminal_events(port, sid)),
            "state": sess.state,
        })
        assert len(results) == 2, results
        assert sum(int(r.get("reclaimed", 0)) for r in results) == 1, results
        assert len(_reclaim_terminal_events(port, sid)) == 1
        assert sess.state == "terminal"
        assert sess.terminal_reason == "interrupted"
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# D：未过期 lease 的活跃会话不误伤
# ---------------------------------------------------------------------------
def test_active_lease_not_reclaimed():
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    svc, _pool, controller = _make_service(port)
    try:
        reclaim = getattr(svc, "reclaim_expired_leases", None)
        assert callable(reclaim), "RED：缺少 reclaim_expired_leases"
        sid, sess = _create_and_freeze_busy(svc)  # 不推进时钟 → lease 未过期
        lease = controller.lease(sid)
        assert lease is not None and int(lease.expires_at_ms) > clock["t"]
        result = reclaim(session_ids=[sid])
        frame = svc.state(sid)
        _evidence("active_not_reclaimed.json", {
            "phase": _PHASE, "result": result, "state": sess.state,
            "read_state": frame.get("state"),
            "idle_events": len(_reclaim_terminal_events(port, sid)),
        })
        assert result["reclaimed"] == 0, result
        assert sess.state == "busy", sess.state
        assert frame["state"] == "busy", frame
        assert _reclaim_terminal_events(port, sid) == []
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# E：回收有界、无 unbounded 定时器 / 线程
# ---------------------------------------------------------------------------
def test_reclaim_is_bounded():
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    svc, _pool, _controller = _make_service(port)
    try:
        reclaim = getattr(svc, "reclaim_expired_leases", None)
        assert callable(reclaim), "RED：缺少 reclaim_expired_leases"
        _create_and_freeze_busy(svc)
        threads_before = threading.active_count()
        r_zero = reclaim(max_sessions=0)
        r_empty = reclaim(session_ids=[])
        threads_after = threading.active_count()
        _evidence("bounded.json", {
            "phase": _PHASE, "r_zero": r_zero, "r_empty": r_empty,
            "threads_before": threads_before, "threads_after": threads_after,
        })
        assert r_zero["scanned"] == 0 and r_zero["reclaimed"] == 0, r_zero
        assert r_empty["scanned"] == 0 and r_empty["reclaimed"] == 0, r_empty
        assert "scan_limit" in r_zero and int(r_zero["scan_limit"]) >= 0
        assert threads_after == threads_before, "回收不得引入后台线程/定时器"
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# F：过期 lease 的 abort（写终态）仍 409；回收是独立路径（真实 EventStore + LeaseStore）
# ---------------------------------------------------------------------------
def test_expired_lease_abort_still_409_and_reclaim_is_separate_path():
    from 模块i_EurekaProkaryon.event.lease import LeaseStore
    from 模块i_EurekaProkaryon.event.store import EventStore, new_event_id

    tmpdir = tempfile.mkdtemp(prefix="e12_lease_")
    db_path = os.path.join(tmpdir, "truth.db")
    store = EventStore(db_path)
    lease = LeaseStore(store, ttl_ms=_LEASE_TTL_MS)
    sid = new_session_id()
    try:
        acquired = lease.acquire(sid, "exec-shard_1", "shard_1")
        token = int(acquired["fencing_token"])
        store.append({
            "event_id": new_event_id(), "aggregate_id": sid, "type": "session.created",
            "data": {"session_id": sid}, "durable": True, "fencing_token": token,
            "schema_version": 1,
        })
        store.append({
            "event_id": new_event_id(), "aggregate_id": sid, "type": "message.user",
            "data": {"message_id": "msg_x", "role": "user", "text": "x"},
            "durable": True, "fencing_token": token, "schema_version": 1,
        })
        # 可控过期：把 expires_at_ms 推到真实时钟之前（等价 lease TTL 过后）
        past = int(time.time() * 1000) - 1000
        with store._lock:
            store._conn.execute(
                "UPDATE aep_lease SET expires_at_ms = ? WHERE session_id = ?", (past, sid))
            store._conn.commit()

        # abort 等价路径（写终态）必须仍被 fencing 拒绝
        abort_code = None
        abort_details = None
        try:
            store.terminal(sid, reason="interrupted", fencing_token=token)
        except Exception as exc:  # noqa: BLE001
            abort_code = getattr(exc, "code", type(exc).__name__)
            abort_details = getattr(exc, "details", None)

        # 回收独立路径：合法接管过期 lease（token +1）后再写可续中断终态
        takeover = lease.acquire(sid, "exec-shard_1", "shard_1")
        new_token = int(takeover["fencing_token"])
        reclaim_row = store.terminal(
            sid, reason="interrupted", fencing_token=new_token, resumable=True)
        # 旧 token 仍 stale：回收不放宽 fencing
        old_token_code = None
        try:
            store.terminal(sid, reason="interrupted", fencing_token=token)
        except Exception as exc:  # noqa: BLE001
            old_token_code = getattr(exc, "code", type(exc).__name__)

        _evidence("fencing_independent.json", {
            "phase": _PHASE, "abort_code": abort_code, "abort_details": abort_details,
            "takeover_token": new_token, "previous_token": token,
            "reclaim_event_type": reclaim_row.get("type"),
            "old_token_after_reclaim": old_token_code,
        })
        assert abort_code == "EUREKA_FENCING_STALE", abort_code
        assert isinstance(abort_details, dict) and abort_details.get("lease_state") == "expired", abort_details
        assert new_token > token, (token, new_token)
        assert old_token_code == "EUREKA_FENCING_STALE", old_token_code
    finally:
        try:
            store.close()
        except Exception:  # noqa: BLE001
            pass
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# G（第二 RED）：消融「状态守卫 + 确定性 event_id」→ 重复回收产生重复事件
# ---------------------------------------------------------------------------
class _AblatedService(ExecutionService):
    """消融：去掉 service 侧幂等守卫（资格 + 锁内 busy 复核），复现重复 apply 尝试。

    组级包 v2：reclaim 写 `session.terminal`，账本 run 级「终态恰一次」是最后防线——
    即使 service 守卫被摘除，也不得产生第二条终态（GREEN 断言由「重复事件」改为
    「恒一条终态」；正常用例仍断言第二次 reclaim 被 service 守卫跳过）。
    """

    def _reclaim_eligible(self, sess, now):  # type: ignore[override]
        return True

    def _reclaim_is_busy(self, sess):  # type: ignore[override]
        return True


def test_ablation_double_reclaim_duplicates_events():
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool, lease_ttl_ms=_LEASE_TTL_MS)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1000", "EUREKA_TURN_STEP_MS": "20", "EUREKA_INSTANCE_ID": "e12-ablate",
    })
    svc = _AblatedService(port=port, pool=pool, controller=controller, config=config)
    try:
        sid, _sess = _create_and_freeze_busy(svc)
        clock["t"] += _LEASE_TTL_MS + 1000
        svc.reclaim_expired_leases(session_ids=[sid], death_evidence=_DEATH_EV)
        svc.reclaim_expired_leases(session_ids=[sid], death_evidence=_DEATH_EV)
        events = _reclaim_terminal_events(port, sid)
        _evidence("ablation.json", {"phase": _PHASE, "idle_events": len(events)})
        # 账本 run 级「终态恰一次」：即使 service 守卫被摘除，也不得出现第二条终态。
        assert len(events) == 1, (
            f"消融守卫后账本仍须保证终态恰一次，实际={len(events)}")
    finally:
        svc.shutdown()


if __name__ == "__main__":
    # F40 唯一入口以「python <script>」运行本文件；内嵌 pytest 主入口使套件可直接执行。
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
