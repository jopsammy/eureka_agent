"""会话压缩 operation 生命周期测试（异步 / 可观测 / 可取消 / 事务性提交）。

覆盖（对应用户批准语义 2026-12-10）：
1. POST 立即 202 + operation；模型慢调用期间 GET 显示 compacting；完成后 succeeded + summary；
   账本只有一条 committed ``session.compaction``。
2. 第二次 POST → join 同一 operation_id；模型只被调用一次；只有一条 committed。
3. cancel mid-model → cancelled；无 committed；旧 ``sess.compaction`` 保持；可重试。
4. 模型错误 → failed；无新的 committed；旧摘要保持。
5. deadline → failed(code=deadline)；无 committed。
6. prepared 后 commit 落账失败 → 不设置 ``sess.compaction``、旧摘要保持、state=failed；重试成功。
7. commit 后收尾（terminal 写入）失败 → state=succeeded、摘要完整；不 failed、不回滚。
8. only_summary → 200 noop；无事件；can_compact=false。
9. 新增内容后 → can_compact=true；可再压。
10. 恢复：prepared 无 committed 不截断（operation=failed）；committed 投影完整。
另：``_compaction_deadline_s`` 默认 180 / 下限 30 / 非法回退。

确定性触发（popper-sword 手法库）：并发/取消/deadline 用 Event / 可注入 deadline 制造，
不用 sleep 撞概率；commit 失败用「按 type 注入 append 异常」结构性复现；收尾失败用受控
``_terminate_locked`` 桩。

红先证说明：旧实现无 ``start_compaction`` / 202 operation / ``compaction_state`` / cancel；
本文件的核心断言（202 + operation / join / cancel）在旧实现上必红（见变更档 §红绿）。

运行：
    python -m pytest modules/模块i_EurekaProkaryon/session/test_compaction_lifecycle.py -q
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
for _path in (_HERE, _MODULE_DIR, os.path.join(_MODULE_DIR, "aep"),
              os.path.join(_MODULE_DIR, "arms")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import execution  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelCallError, ModelCancelled, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_MODEL = {"provider": "deepseek", "model_id": "deepseek-v4-pro"}


class _StepRunner:
    """按调用次序执行脚本步骤。

    步骤：
    - ``("text", "content")``            → ModelResponse(text)
    - ``("error", exc)``                 → raise exc
    - ``("block", started, release, "content")`` → 置 started，等 release 或 cancel，
                                            cancel 置位则抛 ModelCancelled，否则返回 content
    - ``("cancelwait",)``                → 等 cancel 置位后抛 ModelCancelled
    """

    def __init__(self, steps):
        self._steps = list(steps)
        self.calls: list[list[dict]] = []

    def chat(self, messages, tools=None, cancel=None, options=None):
        idx = len(self.calls)
        self.calls.append(list(messages))
        step = self._steps[idx] if idx < len(self._steps) else ("text", "DEFAULT")
        kind = step[0]
        if kind == "text":
            return ModelResponse(text=step[1])
        if kind == "error":
            raise step[1]
        if kind == "block":
            started, release = step[1], step[2]
            content = step[3] if len(step) > 3 else "BLOCK-SUM"
            started.set()
            end = time.monotonic() + 10.0
            while time.monotonic() < end:
                if cancel is not None and cancel.is_set():
                    raise ModelCancelled(0, None)
                if release is not None and release.wait(timeout=0.02):
                    break
            return ModelResponse(text=content)
        if kind == "cancelwait":
            if cancel is not None:
                cancel.wait(timeout=10.0)
            raise ModelCancelled(0, None)
        raise AssertionError(f"unknown step {kind!r}")


def _make_service(monkeypatch, runner) -> tuple[ExecutionService, FakeEventPort]:
    monkeypatch.delenv("EUREKA_PROVIDER_CONTRACT", raising=False)
    monkeypatch.delenv("EUREKA_COMPACTION_DEADLINE_S", raising=False)
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "inst-compaction-lifecycle",
        "EUREKA_AEP_CONTROL": "1",
    })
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


def _make_with_history(service, sid: str) -> str:
    _create(service, sid)
    service.prompt(sid, {"text": "hello-original-goal"})
    assert _wait_terminal(service, sid), "prompt 未在时限内到终态"
    return sid


def _events(service, sid):
    return service.port.events_for(sid)


def _committed(service, sid):
    return [e for e in _events(service, sid) if e["type"] == "session.compaction"]


def _ops(service, sid):
    return [e for e in _events(service, sid)
            if str(e["type"]).startswith("session.compaction")]


def _wait_op_state(service, sid, states, timeout: float = 10.0) -> dict:
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        last = service.compaction_state(sid)
        op = last.get("operation")
        if op is not None and op.get("state") in states:
            return last
        time.sleep(0.01)
    return service.compaction_state(sid)


def _sid(ch: str) -> str:
    return "ses_" + ch * 20


# ============================================================ 1
def test_start_returns_202_then_succeeds(monkeypatch):
    started, release = threading.Event(), threading.Event()
    runner = _StepRunner([("text", "assistant-answer"),
                          ("block", started, release, "SUMMARY-1")])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _sid("a"))

    status, payload = service.start_compaction(sid, {"initiator": "human"})
    assert status == 202, payload
    assert payload["ok"] is True and payload["inflight"] is True
    op = payload["operation"]
    assert op["state"] == "compacting" and op["initiator"] == "human"
    assert op["operation_id"].startswith("cmp_")
    assert started.wait(timeout=10.0), "探针自检：模型调用未开始"

    mid = service.compaction_state(sid)
    assert mid["operation"]["state"] == "compacting"
    assert mid["operation"]["phase"] == "model_call"

    release.set()
    done = _wait_op_state(service, sid, {"succeeded"})
    assert done["operation"]["state"] == "succeeded", done
    assert done["operation"]["summary"] == "SUMMARY-1"
    assert done["has_applied_compaction"] is True
    comps = _committed(service, sid)
    assert len(comps) == 1, f"应恰一条 committed，实际 {len(comps)}"
    assert comps[0]["data"]["status"] == "committed"
    assert comps[0]["data"]["summary"] == "SUMMARY-1"
    # 账本顺序：started 早于 prepared 早于 committed。
    types = [e["type"] for e in _events(service, sid)]
    assert types.index("session.compaction.started") < \
        types.index("session.compaction.prepared") < \
        types.index("session.compaction")


# ============================================================ 2
def test_second_post_joins_same_operation(monkeypatch):
    started, release = threading.Event(), threading.Event()
    runner = _StepRunner([("text", "assistant-answer"),
                          ("block", started, release, "SUMMARY-JOIN")])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _sid("b"))

    s1, p1 = service.start_compaction(sid, {})
    assert s1 == 202 and started.wait(timeout=10.0)
    calls_after_first = len(runner.calls)

    s2, p2 = service.start_compaction(sid, {})
    assert s2 == 202
    assert p2["operation"]["operation_id"] == p1["operation"]["operation_id"], \
        "第二次 POST 必须 join 同一 operation"
    assert len(runner.calls) == calls_after_first, "join 不得再次调用模型"

    release.set()
    _wait_op_state(service, sid, {"succeeded"})
    comps = _committed(service, sid)
    assert len(comps) == 1, f"join 后应只有一条 committed，实际 {len(comps)}"
    starts = [e for e in _events(service, sid)
              if e["type"] == "session.compaction.started"]
    assert len(starts) == 1, "不得启动第二次压缩"


# ============================================================ 3
def test_cancel_mid_model_keeps_old_summary_and_retryable(monkeypatch):
    started, release = threading.Event(), threading.Event()
    runner = _StepRunner([
        ("text", "assistant-answer"),   # prompt 1
        ("text", "OLD-SUM"),            # compaction 1
        ("text", "assistant-2"),        # prompt 2
        ("block", started, release, "NEW-SUM"),  # compaction 2（被取消）
        ("text", "RETRY-SUM"),          # compaction 2 重试
    ])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _sid("c"))
    assert service.summarize(sid, {}) == (200, True)
    assert service._get_for_write(sid).compaction["summary"] == "OLD-SUM"
    service.prompt(sid, {"text": "second-turn"})
    assert _wait_terminal(service, sid)

    status, payload = service.start_compaction(sid, {})
    assert status == 202 and started.wait(timeout=10.0)
    op_id = payload["operation"]["operation_id"]
    cstatus, cpayload = service.cancel_compaction(sid, {"operation_id": op_id})
    assert cstatus == 202 and cpayload["state"] == "cancelling"
    release.set()
    done = _wait_op_state(service, sid, {"cancelled"})
    assert done["operation"]["state"] == "cancelled", done
    # 无新 committed；旧摘要保持；不截断。
    comps = _committed(service, sid)
    assert [c["data"]["summary"] for c in comps] == ["OLD-SUM"]
    assert service._get_for_write(sid).compaction["summary"] == "OLD-SUM"
    # 可重试：再压成功。
    assert service.summarize(sid, {}) == (200, True)
    comps = _committed(service, sid)
    assert comps[-1]["data"]["summary"] == "RETRY-SUM"


# ============================================================ 4
def test_model_error_failed_keeps_old_summary(monkeypatch):
    runner = _StepRunner([
        ("text", "assistant-answer"),
        ("text", "OLD-SUM"),
        ("text", "assistant-2"),
        ("error", ModelCallError("model_http_500", "upstream 500")),
    ])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _sid("d"))
    assert service.summarize(sid, {}) == (200, True)

    service.prompt(sid, {"text": "second-turn"})
    assert _wait_terminal(service, sid)
    with pytest.raises(ExecutionError) as failed:
        service.summarize(sid, {})
    assert failed.value.status == 503
    assert (failed.value.details or {}).get("reason") == "model_http_500"

    done = service.compaction_state(sid)
    assert done["operation"]["state"] == "failed"
    assert done["operation"]["error"]["code"] == "model_http_500"
    assert [c["data"]["summary"] for c in _committed(service, sid)] == ["OLD-SUM"]
    assert service._get_for_write(sid).compaction["summary"] == "OLD-SUM"
    fails = [e for e in _events(service, sid) if e["type"] == "session.compaction.failed"]
    assert fails, "失败必须落 session.compaction.failed 事件"


# ============================================================ 5
def test_deadline_marks_failed(monkeypatch):
    monkeypatch.setattr(execution, "_compaction_deadline_s", lambda: 0.2)
    runner = _StepRunner([("text", "assistant-answer"), ("cancelwait",)])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _sid("e"))

    service.start_compaction(sid, {})
    done = _wait_op_state(service, sid, {"failed", "cancelled"}, timeout=10.0)
    assert done["operation"]["state"] == "failed", done
    assert done["operation"]["error"]["code"] == "deadline", done
    assert _committed(service, sid) == []
    assert service._get_for_write(sid).compaction is None


# ============================================================ 6
def test_commit_append_failure_keeps_old_summary_then_retry(monkeypatch):
    runner = _StepRunner([
        ("text", "assistant-answer"),
        ("text", "OLD-SUM"),
        ("text", "assistant-2"),
        ("text", "NEW-ATTEMPT"),
        ("text", "RETRY-SUM"),
    ])
    service, event_port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _sid("f"))
    assert service.summarize(sid, {}) == (200, True)
    service.prompt(sid, {"text": "second-turn"})
    assert _wait_terminal(service, sid)

    real_append = event_port.append

    def failing_append(env):
        if getattr(env, "type", None) == "session.compaction":
            raise OSError("injected committed append failure")
        return real_append(env)

    event_port.append = failing_append  # 只拦 committed，prepared/failed/terminal 正常
    with pytest.raises(ExecutionError) as failed:
        service.summarize(sid, {})
    assert (failed.value.details or {}).get("reason") == "commit_failed"
    assert [c["data"]["summary"] for c in _committed(service, sid)] == ["OLD-SUM"]
    assert service._get_for_write(sid).compaction["summary"] == "OLD-SUM", \
        "commit 失败不得设置/覆盖 applied 摘要"
    assert service.compaction_state(sid)["operation"]["state"] == "failed"

    event_port.append = real_append
    assert service.summarize(sid, {}) == (200, True)
    assert _committed(service, sid)[-1]["data"]["summary"] == "RETRY-SUM"


# ============================================================ 7
def test_closeout_failure_after_commit_stays_succeeded(monkeypatch):
    runner = _StepRunner([("text", "assistant-answer"), ("text", "SUMMARY-7")])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _sid("g"))

    def boom(*_a, **_k):
        raise RuntimeError("injected terminal closeout failure")

    monkeypatch.setattr(service, "_terminate_locked", boom)
    service.start_compaction(sid, {})
    done = _wait_op_state(service, sid, {"succeeded", "failed"})
    assert done["operation"]["state"] == "succeeded", done
    assert done["operation"]["error"] is None
    assert service._get_for_write(sid).compaction["summary"] == "SUMMARY-7"
    comps = _committed(service, sid)
    assert len(comps) == 1 and comps[0]["data"]["summary"] == "SUMMARY-7"


# ============================================================ 8
def test_only_summary_returns_noop(monkeypatch):
    runner = _StepRunner([("text", "assistant-answer"), ("text", "SUM-8")])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _sid("h"))
    assert service.summarize(sid, {}) == (200, True)
    n_events = len(_events(service, sid))

    status, payload = service.start_compaction(sid, {})
    assert status == 200 and payload["noop"] is True
    assert payload["reason"] == "only_summary"
    assert payload["operation"] is None
    assert len(_events(service, sid)) == n_events, "only_summary 不得写事件"
    get = service.compaction_state(sid)
    assert get["can_compact"] is False
    assert get["block_reason"] == "only_summary"
    assert get["has_applied_compaction"] is True
    assert get["has_new_content"] is False


# ============================================================ 9
def test_new_content_enables_compaction_again(monkeypatch):
    runner = _StepRunner([("text", "assistant-answer"), ("text", "SUM-8"),
                          ("text", "assistant-2"), ("text", "SUM-9")])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _sid("i"))
    assert service.summarize(sid, {}) == (200, True)
    assert service.compaction_state(sid)["can_compact"] is False

    service.prompt(sid, {"text": "new-content"})
    assert _wait_terminal(service, sid)
    get = service.compaction_state(sid)
    assert get["can_compact"] is True
    assert get["has_new_content"] is True

    assert service.summarize(sid, {}) == (200, True)
    assert [c["data"]["summary"] for c in _committed(service, sid)] == ["SUM-8", "SUM-9"]


# ============================================================ 10
def test_recovery_prepared_without_commit_does_not_truncate(monkeypatch):
    runner = _StepRunner([("text", "assistant-answer")])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _sid("j"))

    # 模拟「prepared 后崩溃」：carrier opener + started + prepared，无 committed。
    sess = service._get_for_write(sid)
    boundary = int(sess.seq)
    with sess.lock:
        service._begin_compaction_carrier_locked(
            sess, "cmp_crash", "agent", boundary, "deepseek", "deepseek-v4-pro")
        service._ensure_lease_locked(sess)
        service._durable_append_locked(sess, "session.compaction.prepared", {
            "operation_id": "cmp_crash", "summary": "HALF-SUMMARY",
            "upto_seq": boundary, "provider": "deepseek",
            "model_id": "deepseek-v4-pro", "initiator": "agent", "auto": False})
        service._release_current_lease_locked(sess)

    with service._lock:
        service._sessions.pop(sid, None)
    rebuilt = service._get_for_write(sid)
    assert rebuilt.compaction is None, "prepared 无 committed 不得应用（不截断）"
    model_msgs = service._model_messages(rebuilt)
    assert all("HALF-SUMMARY" not in str(m.get("content")) for m in model_msgs)
    get = service.compaction_state(sid)
    assert get["operation"]["state"] == "failed", "未完成 operation 恢复后标 failed"
    assert get["has_applied_compaction"] is False


def test_recovery_committed_projects_summary(monkeypatch):
    runner = _StepRunner([("text", "assistant-answer"), ("text", "DURABLE-SUM")])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _sid("k"))
    assert service.summarize(sid, {}) == (200, True)

    with service._lock:
        service._sessions.pop(sid, None)
    rebuilt = service._get_for_write(sid)
    assert isinstance(rebuilt.compaction, dict)
    assert rebuilt.compaction["summary"] == "DURABLE-SUM"
    model_msgs = service._model_messages(rebuilt)
    assert model_msgs and model_msgs[0]["content"].startswith("[此前对话压缩摘要]")
    get = service.compaction_state(sid)
    assert get["operation"]["state"] == "succeeded"
    assert get["has_applied_compaction"] is True


# ============================================================ deadline 解析
def test_deadline_env_default_floor_and_invalid(monkeypatch):
    monkeypatch.delenv("EUREKA_COMPACTION_DEADLINE_S", raising=False)
    assert execution._compaction_deadline_s() == 180.0
    monkeypatch.setenv("EUREKA_COMPACTION_DEADLINE_S", "5")
    assert execution._compaction_deadline_s() == 30.0
    monkeypatch.setenv("EUREKA_COMPACTION_DEADLINE_S", "abc")
    assert execution._compaction_deadline_s() == 180.0
    monkeypatch.setenv("EUREKA_COMPACTION_DEADLINE_S", "240")
    assert execution._compaction_deadline_s() == 240.0
    monkeypatch.delenv("EUREKA_COMPACTION_DEADLINE_S", raising=False)
