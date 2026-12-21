# -*- coding: utf-8 -*-
"""question 特殊化（A/B/C）——绝对等待 / 安全阀扣除等待 / 仅根会话暴露 question。

覆盖：
- A：`_resolve_timeout(None)` 在 env 未设时返回 None（无 deadline）；显式正 timeout
  仍夹到 (0,3600]；env 正采用；显式短 timeout 仍 question_timeout；无 deadline 下较长
  轮询后 reply 仍正常 emit `question.v2.replied`；`_wait_begin/_wait_end` 在有 lock 的
  session 上累计等待、无 lock 的 fake session no-op。
- B：看护线程在 question 等待期间冻结 V1/V2 预算（不误杀）；等待结束后按剩余预算继续
  （不立即误杀）；真正超预算仍触发；V3 资源阀不因等待豁免。
- C：仅根会话暴露 question；子会话（parent_id / metadata.task_depth）剔除 question；
  `_strip_question_for_child` 纯逻辑；builtin_tools 深防拒绝子会话 question 调用。

铁律：不依赖真实核 / 桥；fake service / fake session；单例 ≤30s（conftest 代码级墙）。
"""

from __future__ import annotations

import os
import sys
import threading
import time
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import builtin_tools  # noqa: E402
import question_runtime as qr  # noqa: E402


# ============================================================ shared fakes (A)
class _FakeService:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict]] = []
        self._lock = threading.Lock()

    def emit_question_event(self, session, event_type, data):
        with self._lock:
            self.events.append((event_type, dict(data)))
        return {"ok": True}

    def types(self) -> list[str]:
        with self._lock:
            return [etype for etype, _ in self.events]

    def of_type(self, event_type: str) -> list[dict]:
        with self._lock:
            return [data for etype, data in self.events if etype == event_type]


class _FakeSession:
    """无 lock 的 fake session（必须被 _wait_begin/_wait_end 安全 no-op）。"""

    def __init__(self, session_id: str = "ses_qspec0123456789abc") -> None:
        self.session_id = session_id
        self.state = "busy"
        self.halt = threading.Event()
        self.cancel_event = threading.Event()


def _wait_for(cond, timeout: float = 2.0, label: str = "condition") -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if cond():
            return
        time.sleep(0.01)
    raise AssertionError(f"timed out waiting for {label}")


def _start_ask(service, session, questions, timeout_s=None):
    context = {"service": service, "session": session}
    out: dict = {}

    def _run() -> None:
        try:
            out["result"] = qr.ask(context, questions, timeout_s=timeout_s)
        except qr.QuestionError as exc:  # noqa: BLE001 - 测试断言用
            out["error"] = exc

    thread = threading.Thread(target=_run, name="question-ask", daemon=True)
    thread.start()
    _wait_for(lambda: bool(service.of_type("question.v2.asked")), label="asked event")
    request_id = service.of_type("question.v2.asked")[0]["id"]
    return thread, out, request_id


@pytest.fixture(autouse=True)
def _clean_registry():
    qr.clear()
    yield
    qr.clear()


# --------------------------------------------------------------------------- A
def test_a_resolve_timeout_none_when_env_unset(monkeypatch):
    """RED：旧代码 _resolve_timeout(None) == 300.0；新语义须为 None（无 deadline）。"""
    monkeypatch.delenv("EUREKA_QUESTION_TIMEOUT_S", raising=False)
    assert qr._resolve_timeout(None) is None


def test_a_resolve_timeout_explicit_positive_clamped(monkeypatch):
    monkeypatch.delenv("EUREKA_QUESTION_TIMEOUT_S", raising=False)
    assert qr._resolve_timeout(0.35) == pytest.approx(0.35)
    assert qr._resolve_timeout(7200) == pytest.approx(3600.0)


def test_a_resolve_timeout_env_is_ignored(monkeypatch):
    """A-1：env 正数不得重新引入 deadline（绝对等待不可被 env 静默旁路）。"""
    monkeypatch.setenv("EUREKA_QUESTION_TIMEOUT_S", "12")
    assert qr._resolve_timeout(None) is None
    # 显式参数仍生效（测试能力保留）。
    assert qr._resolve_timeout(0.35) == pytest.approx(0.35)


def test_a_production_ignores_env_and_never_times_out(monkeypatch):
    """生产路径（不传 timeout）+ 设短 env：仍永续等待，绝不返回 question_timeout。"""
    monkeypatch.setenv("EUREKA_QUESTION_TIMEOUT_S", "0.05")
    service, session = _FakeService(), _FakeSession()
    thread, out, rid = _start_ask(service, session, [{"question": "?"}], timeout_s=None)
    time.sleep(0.5)  # 远超 0.05s env
    assert thread.is_alive(), "env 不得旁路绝对等待（生产路径应仍阻塞）"
    assert out.get("error") is None, "生产路径不得因 env 超时返回 question_timeout"
    qr.reply(rid, [["A"]])
    thread.join(timeout=3)
    assert out.get("result") == {"answers": [["A"]]}
    assert "question.v2.rejected" not in service.types()
    assert service.types()[-1] == "question.v2.replied"


def test_a_explicit_short_timeout_still_times_out(monkeypatch):
    monkeypatch.delenv("EUREKA_QUESTION_TIMEOUT_S", raising=False)
    service, session = _FakeService(), _FakeSession()
    start = time.monotonic()
    with pytest.raises(qr.QuestionError) as excinfo:
        qr.ask({"service": service, "session": session},
               [{"question": "?"}], timeout_s=0.3)
    elapsed = time.monotonic() - start
    assert excinfo.value.error_code == qr.QUESTION_TIMEOUT
    assert 0.25 <= elapsed < 2.0
    assert service.of_type("question.v2.rejected")[0]["reason"] == "timeout"


def test_a_absolute_wait_reply_after_longer_poll(monkeypatch):
    """无显式 timeout（env 未设）→ 无 deadline；较长轮询后 reply 仍 emit replied。"""
    # 见下方 test_a_production_ignores_env_and_never_times_out：即便设了 env 也仍永续。
    monkeypatch.delenv("EUREKA_QUESTION_TIMEOUT_S", raising=False)
    service, session = _FakeService(), _FakeSession()
    thread, out, rid = _start_ask(service, session, [{"question": "?"}], timeout_s=None)
    time.sleep(0.6)
    assert thread.is_alive(), "无 deadline 时必须仍处于等待（未被 300s 以外误杀）"
    qr.reply(rid, [["A"]])
    thread.join(timeout=3)
    assert not thread.is_alive()
    assert out.get("result") == {"answers": [["A"]]}
    assert service.types()[-1] == "question.v2.replied"


def test_a_wait_begin_end_accounts_with_lock():
    """RED：旧代码无 _wait_begin/_wait_end；有 lock 的 session 上须累计等待秒。"""
    assert hasattr(qr, "_wait_begin") and hasattr(qr, "_wait_end"), \
        "question_runtime 缺少 _wait_begin/_wait_end（RED）"

    class _LockedSess:
        def __init__(self) -> None:
            self.lock = threading.RLock()
            self.question_waiting_depth = 0
            self.question_wait_started_mono = 0.0
            self.question_wait_accum_s = 0.0

    sess = _LockedSess()
    qr._wait_begin(sess)
    assert sess.question_waiting_depth == 1
    assert sess.question_wait_started_mono > 0
    time.sleep(0.05)
    qr._wait_end(sess)
    assert sess.question_waiting_depth == 0
    assert sess.question_wait_started_mono == 0.0
    assert sess.question_wait_accum_s >= 0.04

    # 无 lock 的 fake session：no-op，不抛、不破坏既有 _FakeSession 兼容。
    qr._wait_begin(_FakeSession())
    qr._wait_end(_FakeSession())


# --------------------------------------------------------------------------- B
def _make_service(env: dict | None = None):
    import execution as ex  # noqa: F401
    from config import ExecConfig
    from controller import AepController
    from execution import ExecutionService
    from fake_event_port import FakeEventPort
    from pool import Pool, PoolConfig

    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2), manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    base = {"EUREKA_AEP_CONTROL": "1", "EUREKA_INSTANCE_ID": "inst-test"}
    if env:
        base.update(env)
    cfg = ExecConfig.from_env(env=base)
    service = ExecutionService(port=event_port, pool=pool, controller=controller, config=cfg)
    return service


def _busy_sess(*, sid: str = "ses_qvalve", msg: str = "msg-1",
               progress_age_s: float = 0.0,
               start_age_s: float | None = None) -> "object":
    from execution import SessionState

    now = time.monotonic()
    started = now - (progress_age_s if start_age_s is None else start_age_s)
    return SessionState(
        session_id=sid, agent="eureka", model={"provider": "p", "model_id": "m"},
        metadata={}, created_at_ms=0, state="busy",
        turn_started_mono=started, last_progress_mono=now - progress_age_s,
        active_message_id=msg,
    )


_BASE_OFF = {
    "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0",
    "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
    "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
    "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
    "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05",
}


def test_b_watchdog_frozen_during_question_wait():
    """RED：等待期间 V1 预算被冻结；旧代码会在 0.05s 无进展后误杀。"""
    service = _make_service({**_BASE_OFF, "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0.05"})
    sess = _busy_sess()
    with sess.lock:
        sess.question_waiting_depth = 1
        sess.question_wait_started_mono = time.monotonic()
    stop = service._start_safety_watchdog(sess, sess.active_message_id)
    try:
        time.sleep(0.25)
        assert sess.cancel_event.is_set() is False, "等待人类期间不得被 V1 误杀"
        assert sess.safety_valve is None
    finally:
        if stop is not None:
            stop.set()


def test_b_watchdog_subtracts_accum_after_wait():
    """RED：等待结束后按已累计等待秒扣除，剩余预算不立即误杀。"""
    service = _make_service({**_BASE_OFF, "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0.05"})
    sess = _busy_sess()
    with sess.lock:
        # 之前已等待 0.5s；无新进展预算仅 0.05s —— 扣除后仍有余量。
        sess.question_wait_accum_s = 0.5
        sess.question_waiting_depth = 0
    stop = service._start_safety_watchdog(sess, sess.active_message_id)
    try:
        time.sleep(0.25)
        assert sess.cancel_event.is_set() is False, "累计等待未被扣除 → 立即误杀（RED）"
        assert sess.safety_valve is None
    finally:
        if stop is not None:
            stop.set()


def test_b_watchdog_trips_when_really_over_budget_after_wait():
    """反向守卫：扣除等待后若确实超预算，仍须触发（不得永久冻结）。"""
    service = _make_service({**_BASE_OFF, "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0.05"})
    sess = _busy_sess(progress_age_s=0.5)
    with sess.lock:
        sess.question_wait_accum_s = 0.05
        sess.question_waiting_depth = 0
    stop = service._start_safety_watchdog(sess, sess.active_message_id)
    try:
        assert sess.cancel_event.wait(2.0), "超预算时 V1 必须触发"
    finally:
        if stop is not None:
            stop.set()
    import execution as ex
    assert sess.safety_valve == ex.SAFETY_VALVE_NO_PROGRESS


def test_b_resource_valve_not_exempt_during_question_wait(monkeypatch):
    """V3（资源）不因 question 等待豁免：等待中仍须触发。"""
    import execution as ex
    service = _make_service({**_BASE_OFF, "EUREKA_SAFETY_RSS_LIMIT_MB": "1"})
    monkeypatch.setattr(ex, "_read_resource_usage", lambda: (5000.0, 999999.0))
    sess = _busy_sess()
    with sess.lock:
        sess.question_waiting_depth = 1
        sess.question_wait_started_mono = time.monotonic()
    stop = service._start_safety_watchdog(sess, sess.active_message_id)
    try:
        assert sess.cancel_event.wait(2.0), "资源阀在 question 等待期间仍须触发"
    finally:
        if stop is not None:
            stop.set()
    assert sess.safety_valve == ex.SAFETY_VALVE_RESOURCE


# --------------------------------------------------------------------------- C
def _tool_names(tools) -> set:
    return {(spec.get("function") or {}).get("name") for spec in (tools or [])}


def test_c_root_session_keeps_question():
    import execution as ex
    sess = SimpleNamespace(agent="eureka", parent_id="", metadata={})
    _system, tools = ex._turn_system_and_tools(
        sess, object(), "please run bash", system_builder=lambda s, c: "SYS")
    assert tools is not None
    assert "question" in _tool_names(tools)


def test_c_child_by_parent_id_excludes_question():
    import execution as ex
    sess = SimpleNamespace(agent="eureka", parent_id="parent", metadata={})
    _system, tools = ex._turn_system_and_tools(
        sess, object(), "please run bash", system_builder=lambda s, c: "SYS")
    assert tools is not None
    names = _tool_names(tools)
    assert "question" not in names, "子会话不得暴露 question（RED）"
    assert "read" in names, "其它工具须保留"


def test_c_child_by_metadata_depth_excludes_question():
    import execution as ex
    sess = SimpleNamespace(agent="eureka", parent_id="", metadata={"task_depth": 1})
    _system, tools = ex._turn_system_and_tools(
        sess, object(), "please run bash", system_builder=lambda s, c: "SYS")
    assert tools is not None
    assert "question" not in _tool_names(tools)


def test_c_strip_question_helper_root_and_child():
    import execution as ex
    assert hasattr(ex, "_strip_question_for_child"), "缺少 _strip_question_for_child（RED）"
    root = SimpleNamespace(agent="eureka", parent_id="", metadata={})
    child = SimpleNamespace(agent="eureka", parent_id="p", metadata={})
    root_tools = ex._strip_question_for_child(root, builtin_tools.TOOL_SPECS)
    child_tools = ex._strip_question_for_child(child, builtin_tools.TOOL_SPECS)
    assert "question" in _tool_names(root_tools)
    assert "question" not in _tool_names(child_tools)


def test_c_builtin_question_child_rejected():
    """深防：子会话上下文直接调用 question → typed tool_not_allowed（不阻塞）。"""
    child = SimpleNamespace(session_id="ses_child", parent_id="parent", metadata={},
                            state="busy", halt=threading.Event(),
                            cancel_event=threading.Event())
    result = builtin_tools.dispatch_tool(
        "question",
        {"questions": [{"question": "?"}]},
        context={"service": object(), "session": child},
    )
    assert result["ok"] is False
    assert result["error_code"] == "tool_not_allowed"
