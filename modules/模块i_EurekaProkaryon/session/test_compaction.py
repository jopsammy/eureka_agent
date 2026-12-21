"""会话压缩（summarize）执行面单测（FakeEventPort + stub runner，零费用）。

覆盖：
- prompt → terminal → POST /session/:sid/summarize 200 true；
- 落账含隐藏 message.user(compaction=true) 与 session.compaction(summary/upto_seq)；
- service.messages 不含隐藏 opener；
- _model_messages 以摘要开头且不含被压缩旧文本；
- busy → 409 / EUREKA_SESSION_CONFLICT；
- 清空 _sessions 后经 _get_for_write 重建，压缩态仍在；
- 无历史 → 200 true 且不产生 session.compaction 事件；
- RouterService.summarize 转发路径。

运行：
    python -m pytest modules/模块i_EurekaProkaryon/session/test_compaction.py -q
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
_ARMS_DIR = os.path.join(_MODULE_DIR, "arms")
for _path in (_HERE, _MODULE_DIR, _AEP_DIR, _ARMS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService, _project_compaction  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelCancelled, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402

_MODEL = {"provider": "deepseek", "model_id": "deepseek-v4-pro"}


class _StubRunner:
    """按调用次序返回固定文本；记录每次 messages 以便断言。"""

    def __init__(self, texts):
        self._texts = list(texts)
        self.calls: list[list[dict]] = []

    def chat(self, messages, tools=None, cancel=None, options=None):
        self.calls.append(list(messages))
        idx = min(len(self.calls) - 1, len(self._texts) - 1)
        return ModelResponse(text=self._texts[idx])


class _CancelAwareRunner:
    """模拟真实 ModelRunner：``cancel`` 已置位时立即抛 ``ModelCancelled``（0 chunks）。

    真实 ``ModelRunner`` 在 cancel_event 置位时于发起请求前/读流时抛
    ``ModelCancelled``（见 model_runner.py 的 cancel 预检）；本 runner 精确复刻该行为，
    使「stale cancel_event」缺陷可确定性复现（结构触发，非概率）。
    """

    def __init__(self, texts):
        self._texts = list(texts)
        self.calls: list[list[dict]] = []

    def chat(self, messages, tools=None, cancel=None, options=None):
        self.calls.append(list(messages))
        if cancel is not None and cancel.is_set():
            raise ModelCancelled(0, None)
        idx = min(len(self.calls) - 1, len(self._texts) - 1)
        return ModelResponse(text=self._texts[idx])


class _DelayRunner(_StubRunner):
    """第 2 次及以后（= summarize，第 1 次是 prompt turn）阻塞 ``delay`` 秒。

    用于「慢模型成功」：证明分片侧同步模型调用即使明显耗时（0.3s 量级）仍正常返回
    200 且只写一条 compaction；不引入真实 13s（远超 30s 用例墙）。
    """

    def __init__(self, texts, delay: float):
        super().__init__(texts)
        self._delay = float(delay)

    def chat(self, messages, tools=None, cancel=None, options=None):
        is_summarize = len(self.calls) >= 1
        result = super().chat(messages, tools=tools, cancel=cancel, options=options)
        if is_summarize:
            time.sleep(self._delay)
        return result


class _BlockOnSummarizeRunner:
    """第 2 次调用（summarize）阻塞在 Event 上，供并发单飞测试确定性制造窗口。

    第 1 次调用是 prompt turn（返回固定文本）。进入 summarize 调用即 ``started.set()``
    并 ``release.wait()``——确定性触发「一次压缩正在进行（inflight）」的窗口，非 sleep。
    """

    def __init__(self, started: threading.Event, release: threading.Event,
                 text: str = "SUMMARY-SINGLE-FLIGHT"):
        self._started = started
        self._release = release
        self._text = text
        self.calls = 0

    def chat(self, messages, tools=None, cancel=None, options=None):
        self.calls += 1
        if self.calls == 2:  # summarize
            self._started.set()
            self._release.wait(timeout=10.0)
        return ModelResponse(text=self._text)


def _make_service(monkeypatch, runner) -> tuple[ExecutionService, FakeEventPort]:
    monkeypatch.delenv("EUREKA_PROVIDER_CONTRACT", raising=False)
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    env = {
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "inst-compaction",
        "EUREKA_AEP_CONTROL": "1",
    }
    config = ExecConfig.from_env(env=env)
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config, runner=runner)
    return service, event_port


def _create(service, sid):
    status, frame = service.create_session({"agent": "eureka", "model": dict(_MODEL),
                                            "session_id": sid})
    assert status in (200, 201), frame
    return frame


def _wait_terminal(service, sid, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if service.state(sid).get("state") == "terminal":
            return True
        time.sleep(0.01)
    return service.state(sid).get("state") == "terminal"


def _make_with_history(service) -> str:
    sid = "ses_" + "a" * 20
    _create(service, sid)
    service.prompt(sid, {"text": "hello-original-goal"})
    assert _wait_terminal(service, sid), "prompt 未在时限内到终态"
    return sid


def _events(service, sid):
    return service.port.events_for(sid)


def _compactions(service, sid):
    return [e for e in _events(service, sid) if e["type"] == "session.compaction"]


def test_summarize_success_persists_and_replays(monkeypatch):
    runner = _StubRunner(["assistant-answer", "SUMMARY-BODY-123"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service)

    status, payload = service.summarize(sid, {})
    assert status == 200 and payload is True

    events = _events(service, sid)
    openers = [e for e in events
               if e["type"] == "message.user" and (e["data"] or {}).get("compaction")]
    assert len(openers) == 1, "应恰有一条隐藏 compaction opener"
    opener_mid = openers[0]["data"]["message_id"]

    compactions = [e for e in events if e["type"] == "session.compaction"]
    assert len(compactions) == 1
    cdata = compactions[0]["data"]
    assert cdata["summary"] == "SUMMARY-BODY-123"
    assert isinstance(cdata["upto_seq"], int) and not isinstance(cdata["upto_seq"], bool)
    assert cdata["provider"] == "deepseek"
    assert cdata["model_id"] == "deepseek-v4-pro"
    assert cdata["auto"] is False

    # 事件顺序：opener 先于 compaction；terminal 最后。
    seqs = {e["type"]: e["seq"] for e in events}
    assert seqs["message.user"] <= openers[0]["seq"] < compactions[0]["seq"]
    assert events[-1]["type"] == "session.terminal"

    # service.messages 不含隐藏 opener。
    page = service.messages(sid, -1, 200)
    ids = {m["message_id"] for m in page["messages"]}
    assert opener_mid not in ids

    # _model_messages 以摘要开头，且不含被压缩旧文本。
    sess = service._get_for_write(sid)
    model_msgs = service._model_messages(sess)
    assert model_msgs, "压缩后模型消息不应为空"
    assert model_msgs[0]["role"] == "user"
    assert model_msgs[0]["content"].startswith("[此前对话压缩摘要]")
    assert "SUMMARY-BODY-123" in model_msgs[0]["content"]
    assert all("hello-original-goal" not in str(m.get("content"))
               for m in model_msgs)


def test_summarize_busy_is_conflict(monkeypatch):
    runner = _StubRunner(["assistant-answer", "SUMMARY-X"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service)

    sess = service._get_for_write(sid)
    with sess.lock:
        sess.state = "busy"
    with pytest.raises(ExecutionError) as failed:
        service.summarize(sid, {})
    assert failed.value.code == "EUREKA_SESSION_CONFLICT"
    assert failed.value.status == 409


def test_summarize_compaction_survives_rebuild(monkeypatch):
    runner = _StubRunner(["assistant-answer", "DURABLE-SUMMARY"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service)
    status, payload = service.summarize(sid, {})
    assert status == 200 and payload is True

    # 模拟淘汰 / 重启：清空内存，经 _get_for_write 从 durable 账本重建。
    with service._lock:
        service._sessions.pop(sid, None)
    sess = service._get_for_write(sid)
    assert isinstance(sess.compaction, dict)
    assert sess.compaction["summary"] == "DURABLE-SUMMARY"
    assert isinstance(sess.compaction["upto_seq"], int)

    model_msgs = service._model_messages(sess)
    assert model_msgs and model_msgs[0]["content"].startswith("[此前对话压缩摘要]")


def test_summarize_no_history_is_noop(monkeypatch):
    runner = _StubRunner(["unused"])
    service, _port = _make_service(monkeypatch, runner)
    sid = "ses_" + "b" * 20
    _create(service, sid)

    status, payload = service.summarize(sid, {})
    assert status == 200 and payload is True
    events = _events(service, sid)
    assert not [e for e in events if e["type"] == "session.compaction"]
    assert not [e for e in events
                if e["type"] == "message.user" and (e["data"] or {}).get("compaction")]


def test_summarize_after_interrupted_terminal_uses_fresh_cancel(monkeypatch):
    """被中断过的 terminal 会话上压缩必须成功（stale cancel_event 回归）。

    红归因锚（live 证据，2026-12-10）：
    - 缺陷栈：summarize 复用 ``sess.cancel_event``（execution.py:4731）；
    - 日志行：bridge.log:50776-50778 —— ``model_cancelled: cancelled after 0 chunks``
      且 ``POST .../summarize -> 409 Conflict`` → 桥 502；
    - 状态快照：``ses_adxru7a7m6gm7msha4i5zyx6`` 被 interrupt 后 ``state=terminal,
      terminal_reason=interrupted``；interrupt 路径 ``sess.cancel_event.set()``
      （execution.py:4929）在 terminal 后不重置。
    结构性触发：直接把已 terminal 会话的 cancel_event 置位，确定性复现该状态（非 sleep）。
    """
    runner = _CancelAwareRunner(["assistant-answer", "SUMMARY-AFTER-INTERRUPT"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service)

    sess = service._get_for_write(sid)
    with sess.lock:
        sess.cancel_event.set()

    status, payload = service.summarize(sid, {})
    assert status == 200 and payload is True

    events = _events(service, sid)
    compactions = [e for e in events if e["type"] == "session.compaction"]
    assert len(compactions) == 1
    assert compactions[0]["data"]["summary"] == "SUMMARY-AFTER-INTERRUPT"
    # 不得出现 model_cancelled 路径（缺陷征兆）。
    assert not [e for e in events
                if "model_cancelled" in str(e.get("data") or {})]


def test_compaction_does_not_forge_busy_status(monkeypatch):
    """新语义（2026-12-10）：压缩不再伪造 ``session.status(busy)``。

    背景：旧实现为承载压缩伪造一个 busy 回合（opener → status(busy) → compaction →
    terminal），属“阻塞 POST + 假 run/terminal”半截语义。新语义为异步 operation：
    carrier run 只承载生命周期事件（opener/started/prepared/committed/terminal），
    **不**写 ``session.status(busy)``。本用例钉住“不伪造 busy”这一语义。
    """
    runner = _StubRunner(["assistant-answer", "SUMMARY-NOBUSY"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service)

    busy_before = len([e for e in _events(service, sid) if e["type"] == "session.status"
                       and (e["data"] or {}).get("status") == "busy"])
    status, payload = service.summarize(sid, {})
    assert status == 200 and payload is True

    events = _events(service, sid)
    busy_after = len([e for e in events if e["type"] == "session.status"
                      and (e["data"] or {}).get("status") == "busy"])
    assert busy_after == busy_before, "压缩不得新增伪造的 session.status(busy)"
    assert events[-1]["type"] == "session.terminal", "carrier run 必须以 terminal 收口"
    assert len([e for e in events if e["type"] == "session.compaction"]) == 1
    assert len(_openers(service, sid)) == 1


def _openers(service, sid):
    return [e for e in _events(service, sid)
            if e["type"] == "message.user" and (e["data"] or {}).get("compaction")]


def test_project_compaction_ignores_invalid():
    assert _project_compaction([
        {"type": "session.compaction", "data": {"summary": "", "upto_seq": 3}},
        {"type": "session.compaction", "data": {"summary": "ok", "upto_seq": True}},
        {"type": "session.compaction", "data": {"summary": "ok", "upto_seq": "5"}},
    ]) is None
    assert _project_compaction([
        {"type": "session.compaction",
         "data": {"summary": "s1", "upto_seq": 3, "provider": "p", "model_id": "m"}},
        {"type": "session.compaction",
         "data": {"summary": "s2", "upto_seq": 7, "provider": "p2", "model_id": "m2"}},
    ]) == {"summary": "s2", "upto_seq": 7, "provider": "p2", "model_id": "m2"}


# ----------------------------------------------------------- router 转发路径
class _FakePool:
    def __init__(self) -> None:
        self._dead: set[str] = set()

    def refresh(self) -> None:
        return None

    def dead_shards(self) -> set[str]:
        return set(self._dead)

    def place(self, session_id: str) -> str:
        return "shard-1"

    def bind_session(self, *a, **k) -> None:
        return None

    def mark_state(self, *a, **k) -> None:
        return None

    def migrate_session(self, *a, **k) -> None:
        return None

    def shard_port(self, shard_id: str) -> int:
        return 12345

    def shard_serviceable(self, *a, **k) -> bool:
        return True

    def mark_dead(self, shard_id: str) -> None:
        self._dead.add(shard_id)


def test_router_summarize_forwards(monkeypatch):
    pool = _FakePool()
    router = RouterService(pool=pool, port=SimpleNamespace(), config=SimpleNamespace())
    sid = "ses_" + "c" * 20
    with router._lock:
        router._meta[sid] = SessionMeta(
            session_id=sid, agent="eureka",
            model={"provider": "p", "model_id": "m"},
            created_at_ms=0, shard_id="shard-1")
    calls: list[tuple[str, str, str]] = []

    def fake_http(shard_id, method, path, body=None, timeout=8.0):
        calls.append((shard_id, method, path))
        return 200, True

    monkeypatch.setattr(router, "_http", fake_http)
    status, body = router.summarize(sid, {})
    assert status == 200 and body is True
    assert ("shard-1", "POST", f"/session/{sid}/summarize") in calls


# ------------------------------------------------ 慢模型成功（不因短超时失败）
def test_summarize_slow_model_succeeds_single_compaction(monkeypatch):
    """慢模型（0.3s）→ 200 true 且仅一条 session.compaction。

    标定依据：真实 live 同步压缩为 13s 级；此处用 0.3s（0.2–0.5s 区间）代表「明显耗时但
    不必用真实 13s」，远低于 30s 用例墙。elapsed>=0.25s 为探针自检（确认阻塞确实发生）。
    """
    runner = _DelayRunner(["assistant-answer", "SLOW-SUMMARY"], delay=0.3)
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service)

    started = time.perf_counter()
    status, payload = service.summarize(sid, {})
    elapsed = time.perf_counter() - started

    assert status == 200 and payload is True
    assert elapsed >= 0.25, f"探针自检：模型调用应确实耗时，实际 {elapsed:.3f}s"
    comps = _compactions(service, sid)
    assert len(comps) == 1, f"应恰一条 session.compaction，实际 {len(comps)}"
    assert comps[0]["data"]["summary"] == "SLOW-SUMMARY"


# ------------------------------------------------------ 并发单飞（防重复压缩）
# ------------------------------------------------------ 并发 join（防重复压缩）
def test_summarize_concurrent_join_same_operation(monkeypatch):
    """并发两次启动压缩：第二次 join 同一 operation；模型只调用一次；仅一条 committed。

    确定性触发：runner 在 summarize 调用处阻塞在 Event（carrier 已开、worker 跑模型），
    此时发起第二次 ``start_compaction``，必然命中 join（非 sleep 撞概率）。
    语义变更（人类批准）：旧实现第二次返回 409；新实现 join 同一 operation。
    """
    started = threading.Event()
    release = threading.Event()
    runner = _BlockOnSummarizeRunner(started, release)
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service)

    s1, p1 = service.start_compaction(sid, {})
    assert s1 == 202
    assert started.wait(timeout=10.0), "探针自检：摘要模型调用未在时限内开始"

    s2, p2 = service.start_compaction(sid, {})
    assert s2 == 202
    assert p2["operation"]["operation_id"] == p1["operation"]["operation_id"], \
        "第二次压缩必须 join 同一 operation（不得 409 / 不得启动第二次）"
    assert runner.calls == 2, f"模型应只被调用两次（1 prompt + 1 压缩），实际 {runner.calls}"

    release.set()
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        op = service.compaction_state(sid).get("operation")
        if op is not None and op["state"] != "compacting":
            break
        time.sleep(0.01)
    assert service.compaction_state(sid)["operation"]["state"] == "succeeded"
    assert len(_compactions(service, sid)) == 1, "并发压缩只能写一条 session.compaction"
    assert getattr(service._get_for_write(sid), "compaction_inflight", True) is False


# ----------------------------------------------- 路由超时语义（真活 vs 真死）
def test_summarize_timeout_config_default_floor_and_invalid(monkeypatch):
    """``EUREKA_SUMMARIZE_TIMEOUT_S``：默认 180 / 下限 30 / 非法回退 180。"""
    from router import _summarize_timeout_s

    monkeypatch.delenv("EUREKA_SUMMARIZE_TIMEOUT_S", raising=False)
    assert _summarize_timeout_s() == 180.0
    monkeypatch.setenv("EUREKA_SUMMARIZE_TIMEOUT_S", "5")
    assert _summarize_timeout_s() == 30.0  # 下限 30s
    monkeypatch.setenv("EUREKA_SUMMARIZE_TIMEOUT_S", "abc")
    assert _summarize_timeout_s() == 180.0  # 非法回退
    monkeypatch.setenv("EUREKA_SUMMARIZE_TIMEOUT_S", "240")
    assert _summarize_timeout_s() == 240.0
    monkeypatch.delenv("EUREKA_SUMMARIZE_TIMEOUT_S", raising=False)


class _DeadPool(_FakePool):
    """分片真死：``shard_serviceable`` 返回 False（其余同 _FakePool）。"""

    def shard_serviceable(self, *a, **k) -> bool:  # noqa: ARG002
        return False


def _router_with_meta(pool, sid: str) -> RouterService:
    router = RouterService(pool=pool, port=SimpleNamespace(), config=SimpleNamespace())
    with router._lock:
        router._meta[sid] = SessionMeta(
            session_id=sid, agent="eureka",
            model={"provider": "p", "model_id": "m"},
            created_at_ms=0, shard_id="shard-1")
    return router


def test_router_summarize_timeout_shard_alive_is_not_ready(monkeypatch):
    """分片仍可服务时的路由超时 → 503 EUREKA_NOT_READY(summarize_timeout)，非 SHARD_DOWN。"""
    pool = _FakePool()  # shard_serviceable -> True
    router = _router_with_meta(pool, "ses_" + "e" * 20)
    sid = "ses_" + "e" * 20

    def fake_http(shard_id, method, path, body=None, timeout=8.0):
        assert timeout >= 30.0, f"summarize 应用可配置长超时（非 8s），实际 {timeout}"
        raise ExecutionError("EUREKA_SHARD_DOWN", "分片不可达（fail-closed）",
                             details={"shard_id": shard_id, "reason": "timed out"})

    monkeypatch.setattr(router, "_http", fake_http)
    with pytest.raises(ExecutionError) as failed:
        router.summarize(sid, {})
    exc = failed.value
    assert exc.code == "EUREKA_NOT_READY", f"分片仍活应为 503 语义，实际 {exc.code}"
    assert exc.status == 503
    assert (exc.details or {}).get("reason") == "summarize_timeout"
    assert (exc.details or {}).get("retryable") is True


def test_router_summarize_timeout_true_death_stays_shard_down(monkeypatch):
    """分片真死（不可服务）→ 保留 409 EUREKA_SHARD_DOWN（不得误升为 503）。"""
    pool = _DeadPool()
    router = _router_with_meta(pool, "ses_" + "f" * 20)
    sid = "ses_" + "f" * 20

    def fake_http(shard_id, method, path, body=None, timeout=8.0):
        raise ExecutionError("EUREKA_SHARD_DOWN", "分片不可达（fail-closed）",
                             details={"shard_id": shard_id, "reason": "timed out"})

    monkeypatch.setattr(router, "_http", fake_http)
    with pytest.raises(ExecutionError) as failed:
        router.summarize(sid, {})
    exc = failed.value
    assert exc.code == "EUREKA_SHARD_DOWN"
    assert exc.status == 409
