"""内核自动强制压缩（CONTRACT A1-A3）red-first 单测。

覆盖：
- ProviderRunnerPool.context_limit：合法正整数解析 / 归一化 / 缺失与非法→None；
- 90% 触发（`prompt_tokens*10 >= limit*9`）与 <90% / 无 limit 不触发；
- 自动压缩成功：auto:true、事件、sess.compaction、截断、保留当前 user、后续模型调用收到摘要；
- 自动压缩失败 / 空摘要 / 超时：写 failed、不 committed、不截断、不挂死；
- 同 turn 自动压缩上限 2；已有 compacting 跳过；
- 手动路径 auto:false 回归（见 test_compaction.py）；
- adopt_session 从 durable usage 重建 last_prompt_tokens；缺省/非法不覆盖旧值。

运行：
    python -m pytest modules/模块i_EurekaProkaryon/session/test_context_auto_compaction.py -q
"""

from __future__ import annotations

import json
import os
import sys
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

import execution  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import (  # noqa: E402
    EVENT_COMPACTION_COMMITTED,
    EVENT_COMPACTION_FAILED,
    EVENT_COMPACTION_PREPARED,
    EVENT_COMPACTION_STARTED,
    ExecutionService,
    _COMPACTION_SUMMARY_PROMPT,
    _latest_prompt_tokens_from_events,
    _project_compaction,
)
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import (  # noqa: E402
    ModelCallError,
    ModelCancelled,
    ModelResponse,
)
from pool import Pool, PoolConfig  # noqa: E402
from provider_runner_pool import ProviderRunnerPool, _parse_provider_specs  # noqa: E402

_MODEL = {"provider": "p", "model_id": "m"}


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv("EUREKA_PROVIDER_CONTRACT", raising=False)
    monkeypatch.delenv("EUREKA_COMPACTION_DEADLINE_S", raising=False)
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "off")


# --------------------------------------------------------------- provider pool
def _write_contract(path, models):
    contract = {
        "providers": {
            "prov": {
                "base_url": "http://127.0.0.1:9",
                "api_key_env": "TEST_KEY",
                "models": models,
            }
        }
    }
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(contract, handle, ensure_ascii=False)
    return str(path)


def test_provider_pool_parses_and_exposes_context_limit(tmp_path):
    path = _write_contract(tmp_path / "contract.json", {
        "with-limit": {"model": "m", "limit": {"context": 128000}},
        "no-limit": "m2",
        "bad-str": {"model": "m3", "limit": {"context": "1000"}},
        "bad-zero": {"model": "m4", "limit": {"context": 0}},
        "bad-neg": {"model": "m5", "limit": {"context": -5}},
        "bad-bool": {"model": "m6", "limit": {"context": True}},
        "bad-float": {"model": "m7", "limit": {"context": 1000.5}},
        "bad-null": {"model": "m8", "limit": {"context": None}},
    })
    specs = _parse_provider_specs(json.load(open(path, encoding="utf-8")))
    assert specs["prov"].model_context_limit.get("with-limit") == 128000
    for ref in ("no-limit", "bad-str", "bad-zero", "bad-neg",
                "bad-bool", "bad-float", "bad-null"):
        assert ref not in specs["prov"].model_context_limit, ref

    pool = ProviderRunnerPool(path, env={"TEST_KEY": "k"})
    assert pool.context_limit("prov", "with-limit") == 128000
    assert pool.context_limit("prov", "prov/with-limit") == 128000
    assert pool.context_limit("prov", "prov:with-limit") == 128000
    # 缺失 / 非法 / provider 不匹配 → None（不默认兜底）
    assert pool.context_limit("prov", "no-limit") is None
    assert pool.context_limit("prov", "bad-str") is None
    assert pool.context_limit("prov", "prov/elsewhere") is None
    assert pool.context_limit("nope", "with-limit") is None
    assert pool.context_limit("prov", "") is None
    assert pool.context_limit("prov", "other/with-limit") is None


# --------------------------------------------------------------- test doubles
class _FakeProviderPool:
    def __init__(self, runner, limit=None, limits=None):
        self._runner = runner
        self._limit = limit
        self._limits = dict(limits or {})
        self.resolve_calls: list[tuple] = []
        self.context_limit_calls: list[tuple] = []

    def resolve(self, provider, model_ref, variant=None):
        self.resolve_calls.append((provider, model_ref, variant))
        return SimpleNamespace(runner=self._runner, options={}, model_ref=model_ref)

    def context_limit(self, provider, model_ref):
        self.context_limit_calls.append((provider, model_ref))
        if (provider, model_ref) in self._limits:
            return self._limits[(provider, model_ref)]
        return self._limit


class _ScriptedRunner:
    """按「是否压缩摘要请求」分流；记录每次 chat 的 messages。"""

    def __init__(self, main_responses, summary_responses=None):
        self._main = list(main_responses)
        self._summary = list(summary_responses or [])
        self.calls: list[dict] = []
        self.summary_calls = 0
        self.main_calls = 0

    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None, **kwargs):
        copied = [dict(m) for m in messages]
        is_summary = bool(
            copied and isinstance(copied[-1], dict)
            and copied[-1].get("content") == _COMPACTION_SUMMARY_PROMPT)
        self.calls.append({"messages": copied, "tools": tools,
                           "is_summary": is_summary})
        bucket = self._summary if is_summary else self._main
        if is_summary:
            self.summary_calls += 1
        else:
            self.main_calls += 1
        if not bucket:
            return ModelResponse(text="DONE", usage={"prompt_tokens": 1},
                                 latency_ms=1, http_status=200, model="m")
        item = bucket.pop(0)
        if callable(item):
            return item(cancel)
        if isinstance(item, BaseException):
            raise item
        return item


def _resp(text, prompt_tokens=None, *, tool_calls=None, reasoning="",
          total_tokens=None, http_status=200):
    usage = {}
    if prompt_tokens is not None:
        usage["prompt_tokens"] = prompt_tokens
    if total_tokens is not None:
        usage["total_tokens"] = total_tokens
    return ModelResponse(text=text, tool_calls=list(tool_calls or []),
                         usage=usage, latency_ms=1, http_status=http_status,
                         model="m", reasoning=reasoning)


def _tool_call(call_id="c1", name="read"):
    return {"tool_call_id": call_id, "name": name, "arguments": "{}"}


def _make_service(monkeypatch, runner, *, limit=None):
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "inst-auto-compaction",
        "EUREKA_AEP_CONTROL": "1",
    })
    provider_pool = _FakeProviderPool(runner, limit=limit)
    service = ExecutionService(
        port=event_port, pool=pool, controller=controller, config=config,
        runner=runner, provider_pool=provider_pool, auto_resume=False)
    monkeypatch.setattr(
        execution, "dispatch_tool",
        lambda name, arguments, context=None: {
            "ok": True, "content": {"ok": True, "name": name}, "error_code": None})
    return service, event_port


def _create(service, sid):
    status, frame = service.create_session({
        "agent": "eureka", "model": dict(_MODEL), "session_id": sid})
    assert status in (200, 201), frame
    return service._sessions[sid]


def _prompt_turn(service, sid, text):
    status, body = service.prompt(sid, {"text": text})
    assert status == 202, body
    sess = service._sessions[sid]
    if sess.worker is not None:
        sess.worker.join(timeout=10.0)
    assert sess.state == "terminal", f"turn 未收口: {sess.state} last_error={sess.last_error}"
    return sess


def _events(port, sid):
    return port.events_for(sid)


def _of_type(port, sid, etype):
    return [e for e in _events(port, sid) if e["type"] == etype]


def _message_texts(messages):
    out = []
    for m in messages:
        content = m.get("content")
        if isinstance(content, str):
            out.append(content)
        elif isinstance(content, list):
            out.extend(str(p.get("text") or "") for p in content if isinstance(p, dict))
    return out


# ------------------------------------------------------------------- A2/A3
def test_auto_compaction_triggers_at_90_percent_and_keeps_current_user(monkeypatch):
    runner = _ScriptedRunner(
        main_responses=[
            _resp("first-answer", 950),
            _resp("second-answer", 100),
        ],
        summary_responses=[_resp("AUTO-SUMMARY-1")],
    )
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "a" * 20
    _create(service, sid)

    _prompt_turn(service, sid, "first-goal")
    assert service._sessions[sid].last_prompt_tokens == 950
    _prompt_turn(service, sid, "second-goal")

    starts = _of_type(port, sid, EVENT_COMPACTION_STARTED)
    prepared = _of_type(port, sid, EVENT_COMPACTION_PREPARED)
    committed = _of_type(port, sid, EVENT_COMPACTION_COMMITTED)
    failed = _of_type(port, sid, EVENT_COMPACTION_FAILED)
    assert len(starts) == 1 and len(prepared) == 1 and len(committed) == 1, (
        len(starts), len(prepared), len(committed))
    assert failed == []
    assert starts[0]["data"].get("auto") is True
    assert prepared[0]["data"].get("auto") is True
    assert committed[0]["data"].get("auto") is True
    assert committed[0]["data"].get("initiator") == "agent"
    assert committed[0]["data"]["summary"] == "AUTO-SUMMARY-1"

    # 不打开 carrier run（无隐藏 compaction opener），不额外写 terminal。
    openers = [e for e in _of_type(port, sid, "message.user")
               if (e.get("data") or {}).get("compaction")]
    assert openers == []
    assert len(_of_type(port, sid, "session.terminal")) == 2

    sess = service._sessions[sid]
    assert isinstance(sess.compaction, dict)
    assert sess.compaction["summary"] == "AUTO-SUMMARY-1"
    assert sess.compaction_state == "succeeded"
    assert sess.compaction_phase is None
    assert sess.compaction_inflight is False

    # upto_seq = 当前回合 user seq - 1；当前 user 不被吞。
    user_rows = [e for e in _of_type(port, sid, "message.user")
                 if (e.get("data") or {}).get("text") in ("first-goal", "second-goal")]
    second_user = next(e for e in user_rows
                       if (e.get("data") or {}).get("text") == "second-goal")
    assert sess.compaction["upto_seq"] == int(second_user["seq"]) - 1

    model_msgs = service._model_messages(sess)
    texts = _message_texts(model_msgs)
    assert any("[此前对话压缩摘要]" in t and "AUTO-SUMMARY-1" in t for t in texts)
    assert any("second-goal" == t for t in texts)
    assert all("first-goal" not in t for t in texts)
    assert all("first-answer" not in t for t in texts)

    # 压缩后的后续主模型调用收到摘要 + 当前 user（且 system 重新前置）。
    second_main = [c for c in runner.calls if not c["is_summary"]][-1]
    second_texts = _message_texts(second_main["messages"])
    assert any("[此前对话压缩摘要]" in t and "AUTO-SUMMARY-1" in t for t in second_texts)
    assert any("second-goal" == t for t in second_texts)
    assert not any("first-goal" in t for t in second_texts)
    if any(m.get("role") == "system" for m in second_main["messages"]):
        assert second_main["messages"][0]["role"] == "system"
    assert _of_type(port, sid, "session.terminal")[-1]["data"]["reason"] == "completed"


def test_auto_compaction_not_triggered_below_90_percent(monkeypatch):
    runner = _ScriptedRunner(main_responses=[
        _resp("first-answer", 899),
        _resp("second-answer", 100),
    ])
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "b" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "first-goal")
    _prompt_turn(service, sid, "second-goal")

    assert _of_type(port, sid, EVENT_COMPACTION_STARTED) == []
    assert runner.summary_calls == 0
    second_main = [c for c in runner.calls if not c["is_summary"]][-1]
    texts = _message_texts(second_main["messages"])
    assert any("first-goal" == t for t in texts), "未触发压缩时旧历史应保留"


def test_auto_compaction_not_triggered_without_limit(monkeypatch):
    runner = _ScriptedRunner(main_responses=[
        _resp("first-answer", 950),
        _resp("second-answer", 100),
    ])
    service, port = _make_service(monkeypatch, runner, limit=None)
    sid = "ses_" + "c" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "first-goal")
    _prompt_turn(service, sid, "second-goal")

    assert _of_type(port, sid, EVENT_COMPACTION_STARTED) == []
    assert runner.summary_calls == 0
    sess = service._sessions[sid]
    assert sess.compaction is None


def test_auto_compaction_failure_writes_failed_does_not_truncate_or_hang(monkeypatch):
    runner = _ScriptedRunner(
        main_responses=[_resp("first-answer", 950), _resp("second-answer", 100)],
        summary_responses=[ModelCallError("model_http_500", "upstream 500")],
    )
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "d" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "first-goal")
    _prompt_turn(service, sid, "second-goal")  # 不得挂死

    failed = _of_type(port, sid, EVENT_COMPACTION_FAILED)
    assert len(failed) == 1, failed
    assert failed[0]["data"]["error_code"] == "model_http_500"
    assert failed[0]["data"].get("auto") is True
    assert _of_type(port, sid, EVENT_COMPACTION_COMMITTED) == []
    sess = service._sessions[sid]
    assert sess.compaction is None
    assert sess.compaction_state == "failed"
    assert isinstance(sess.compaction_error, dict)
    assert _of_type(port, sid, "session.terminal")[-1]["data"]["reason"] == "completed"
    second_main = [c for c in runner.calls if not c["is_summary"]][-1]
    texts = _message_texts(second_main["messages"])
    assert any("first-goal" == t for t in texts), "失败不得截断上下文"


def test_auto_compaction_empty_summary_writes_failed(monkeypatch):
    runner = _ScriptedRunner(
        main_responses=[_resp("first-answer", 950), _resp("second-answer", 100)],
        summary_responses=[_resp("   ")],
    )
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "e" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "first-goal")
    _prompt_turn(service, sid, "second-goal")

    failed = _of_type(port, sid, EVENT_COMPACTION_FAILED)
    assert len(failed) == 1, failed
    assert failed[0]["data"]["error_code"] == "empty_summary"
    assert _of_type(port, sid, EVENT_COMPACTION_COMMITTED) == []
    sess = service._sessions[sid]
    assert sess.compaction is None
    assert sess.compaction_state == "failed"
    second_main = [c for c in runner.calls if not c["is_summary"]][-1]
    assert any("first-goal" == t for t in _message_texts(second_main["messages"]))


def test_auto_compaction_timeout_writes_failed_bounded(monkeypatch):
    monkeypatch.setattr(execution, "_compaction_deadline_s", lambda: 0.05)

    def _block_until_cancel(cancel):
        if cancel is not None:
            cancel.wait(timeout=2.0)
        raise ModelCancelled(0, None)

    runner = _ScriptedRunner(
        main_responses=[_resp("first-answer", 950), _resp("second-answer", 100)],
        summary_responses=[_block_until_cancel],
    )
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "f" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "first-goal")

    started = time.perf_counter()
    _prompt_turn(service, sid, "second-goal")
    elapsed = time.perf_counter() - started
    assert elapsed < 3.0, f"超时路径必须有界：{elapsed:.2f}s"

    failed = _of_type(port, sid, EVENT_COMPACTION_FAILED)
    assert len(failed) == 1, failed
    assert failed[0]["data"]["error_code"] == "deadline"
    assert _of_type(port, sid, EVENT_COMPACTION_COMMITTED) == []
    sess = service._sessions[sid]
    assert sess.compaction is None
    assert sess.compaction_state == "failed"
    assert _of_type(port, sid, "session.terminal")[-1]["data"]["reason"] == "completed"


def test_auto_compaction_max_two_attempts_per_turn(monkeypatch):
    # 每轮 tool 之后 last_prompt_tokens 仍保持 950 → 若无上限会无限触发。
    tool_resps = [
        _resp("", 950, tool_calls=[_tool_call(f"c{i}", "read")])
        for i in range(1, 4)
    ]
    runner = _ScriptedRunner(
        main_responses=tool_resps + [_resp("final-answer", 100)],
        summary_responses=[_resp("SUM-1"), _resp("SUM-2"), _resp("SHOULD-NOT-CALL")],
    )
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "g" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "go")

    starts = _of_type(port, sid, EVENT_COMPACTION_STARTED)
    committed = _of_type(port, sid, EVENT_COMPACTION_COMMITTED)
    assert len(starts) == 2, f"同一 turn 自动压缩上限应为 2，实际 {len(starts)}"
    assert len(committed) == 2
    assert runner.summary_calls == 2, runner.summary_calls
    assert runner.main_calls == 4, runner.main_calls
    assert _of_type(port, sid, "session.terminal")[-1]["data"]["reason"] == "completed"


def test_auto_compaction_skips_when_other_compaction_inflight(monkeypatch):
    runner = _ScriptedRunner(main_responses=[
        _resp("", 950, tool_calls=[_tool_call("c1", "read")]),
        _resp("done", 100),
    ])
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "h" * 20
    sess = _create(service, sid)

    def _dispatch(name, arguments, context=None):
        with sess.lock:
            sess.compaction_state = "compacting"  # 模拟他路压缩进行中
        return {"ok": True, "content": {"ok": True, "name": name},
                "error_code": None}

    monkeypatch.setattr(execution, "dispatch_tool", _dispatch)
    _prompt_turn(service, sid, "go")

    assert _of_type(port, sid, EVENT_COMPACTION_STARTED) == []
    assert runner.summary_calls == 0
    assert _of_type(port, sid, "session.terminal")[-1]["data"]["reason"] == "completed"


def test_auto_compaction_clears_stale_usage_no_repeat_when_usage_omitted(monkeypatch):
    """CONTRACT A3 陈旧 usage 失效：成功提交后 last_prompt_tokens=None，provider 未上报时不得重复压缩。

    复现：3 个 prompt，首轮 usage.prompt_tokens=950，后续 response usage 缺失（{}）；
    期望：STARTS==1 / SUMMARY_CALLS==1 / committed==1，后续 turn 无压缩且正常完成。
    """
    runner = _ScriptedRunner(
        main_responses=[
            _resp("first-answer", 950),
            _resp("second-answer", None),
            _resp("third-answer", None),
        ],
        summary_responses=[_resp("AUTO-SUM-ONCE"), _resp("SHOULD-NOT-CALL")],
    )
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "k" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "first-goal")
    _prompt_turn(service, sid, "second-goal")
    sess = service._sessions[sid]
    assert sess.last_prompt_tokens is None, "成功提交后旧 usage 必须清零/失效"
    _prompt_turn(service, sid, "third-goal")
    assert service._sessions[sid].last_prompt_tokens is None

    starts = _of_type(port, sid, EVENT_COMPACTION_STARTED)
    committed = _of_type(port, sid, EVENT_COMPACTION_COMMITTED)
    assert len(starts) == 1, f"陈旧 usage 不得跨回合重复触发，实际 {len(starts)}"
    assert len(committed) == 1
    assert runner.summary_calls == 1, runner.summary_calls
    terms = _of_type(port, sid, "session.terminal")
    assert len(terms) == 3
    assert all(t["data"]["reason"] == "completed" for t in terms)
    third_main = [c for c in runner.calls if not c["is_summary"]][-1]
    assert any("third-goal" == t for t in _message_texts(third_main["messages"]))


def test_auto_compaction_retriggers_after_new_valid_usage_reported(monkeypatch):
    """陈旧 usage 清零后，provider 再次上报合法 prompt_tokens 可重新触发自动压缩。"""
    runner = _ScriptedRunner(
        main_responses=[
            _resp("first-answer", 950),
            _resp("second-answer", None),   # 触发第 1 次自动压缩（成功→清零）
            _resp("third-answer", 950),     # 新上报合法 usage=950
            _resp("fourth-answer", 100),
        ],
        summary_responses=[_resp("AUTO-SUM-1"), _resp("AUTO-SUM-2")],
    )
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "l" * 20
    _create(service, sid)
    for text in ("p1", "p2", "p3", "p4"):
        _prompt_turn(service, sid, text)

    starts = _of_type(port, sid, EVENT_COMPACTION_STARTED)
    committed = _of_type(port, sid, EVENT_COMPACTION_COMMITTED)
    assert len(starts) == 2, f"新合法 usage 应可重新触发，实际 {len(starts)}"
    assert len(committed) == 2
    assert runner.summary_calls == 2, runner.summary_calls
    terms = _of_type(port, sid, "session.terminal")
    assert len(terms) == 4
    assert all(t["data"]["reason"] == "completed" for t in terms)


# ------------------------------------------------ manual compaction stale usage
def test_manual_compaction_success_clears_last_prompt_tokens(monkeypatch):
    """CONTRACT A3：手动 compaction 成功提交后也清零 last_prompt_tokens，下一回合不再自动压缩。"""
    runner = _ScriptedRunner(
        main_responses=[
            _resp("first-answer", 950),
            _resp("second-answer", None),
        ],
        summary_responses=[_resp("MANUAL-SUM-1")],
    )
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "m" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "first-goal")
    sess = service._sessions[sid]
    assert sess.last_prompt_tokens == 950

    status, payload = service.summarize(sid, {})
    assert status == 200 and payload is True
    committed = _of_type(port, sid, EVENT_COMPACTION_COMMITTED)
    assert len(committed) == 1, committed
    assert committed[0]["data"].get("auto") is False
    assert committed[0]["data"]["summary"] == "MANUAL-SUM-1"
    sess = service._sessions[sid]
    assert sess.compaction_state == "succeeded"
    assert sess.last_prompt_tokens is None, "手动压缩成功后旧 usage 必须清零/失效"
    summary_calls_after_manual = runner.summary_calls
    assert summary_calls_after_manual == 1

    _prompt_turn(service, sid, "second-goal")
    starts_auto = [e for e in _of_type(port, sid, EVENT_COMPACTION_STARTED)
                   if (e.get("data") or {}).get("auto") is True]
    assert starts_auto == [], "手动压缩后下一回合不得再出现 auto:true 自动压缩"
    assert runner.summary_calls == summary_calls_after_manual
    committed_after = _of_type(port, sid, EVENT_COMPACTION_COMMITTED)
    assert len(committed_after) == 1
    assert _of_type(port, sid, "session.terminal")[-1]["data"]["reason"] == "completed"


# ------------------------------------------------------ durable rebuild boundary
def test_latest_prompt_tokens_ignores_usage_before_committed_compaction():
    events = [
        {"type": "message.assistant", "seq": 2,
         "data": {"usage": {"prompt_tokens": 950}}},
        {"type": EVENT_COMPACTION_COMMITTED, "seq": 4,
         "data": {"summary": "S", "upto_seq": 3}},
    ]
    assert _latest_prompt_tokens_from_events(events) is None, \
        "压缩边界（upto_seq=3）之前的旧 usage 不得复活"
    events.append({"type": "message.assistant", "seq": 5,
                   "data": {"usage": {"prompt_tokens": 400}}})
    assert _latest_prompt_tokens_from_events(events) == 400, \
        "边界之后的新 assistant usage 可恢复"


def test_latest_prompt_tokens_old_fixture_without_compaction_or_seq():
    events = [{"type": "message.assistant",
               "data": {"usage": {"prompt_tokens": 777}}}]
    assert _latest_prompt_tokens_from_events(events) == 777


def test_adopt_and_rebuild_after_auto_compaction_do_not_resurrect_old_usage(monkeypatch):
    """自动压缩后内存 None → adopt / 只读重建不得把压缩前 950 恢复回来。"""
    runner = _ScriptedRunner(
        main_responses=[
            _resp("first-answer", 950),
            _resp("second-answer", None),
        ],
        summary_responses=[_resp("AUTO-SUM-1")],
    )
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "n" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "first-goal")
    _prompt_turn(service, sid, "second-goal")
    sess = service._sessions[sid]
    assert sess.last_prompt_tokens is None
    assert len([e for e in _of_type(port, sid, EVENT_COMPACTION_COMMITTED)]) == 1

    with service._lock:
        service._sessions.pop(sid, None)
    status, _ = service.adopt_session({"session_id": sid})
    assert status == 200
    adopted = service._sessions[sid]
    assert adopted.last_prompt_tokens is None, \
        "adopt 不得从压缩边界前恢复旧 usage"

    with service._lock:
        service._sessions.pop(sid, None)
    rebuilt = service._rebuild_readonly(sid)
    assert rebuilt is not None
    assert rebuilt.last_prompt_tokens is None, \
        "只读重建不得从压缩边界前恢复旧 usage"


def test_adopt_restores_new_usage_after_compaction_boundary(monkeypatch):
    """压缩边界后出现新 assistant usage（seq > upto_seq）→ 重建可恢复该新值。"""
    runner = _ScriptedRunner(
        main_responses=[
            _resp("first-answer", 950),
            _resp("second-answer", 100),
        ],
        summary_responses=[_resp("AUTO-SUM-1")],
    )
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "o" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "first-goal")
    _prompt_turn(service, sid, "second-goal")
    assert service._sessions[sid].last_prompt_tokens == 100

    with service._lock:
        service._sessions.pop(sid, None)
    status, _ = service.adopt_session({"session_id": sid})
    assert status == 200
    assert service._sessions[sid].last_prompt_tokens == 100


# --------------------------------------------------------------- last usage
def test_adopt_session_rebuilds_last_prompt_tokens_from_durable_usage(monkeypatch):
    runner = _ScriptedRunner(main_responses=[_resp("answer", 777)])
    service, port = _make_service(monkeypatch, runner, limit=None)
    sid = "ses_" + "i" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "hello")
    assert service._sessions[sid].last_prompt_tokens == 777

    with service._lock:
        service._sessions.pop(sid, None)
    status, _ = service.adopt_session({"session_id": sid})
    assert status == 200
    rebuilt = service._sessions[sid]
    assert rebuilt.last_prompt_tokens == 777


def test_invalid_or_missing_usage_does_not_overwrite_last_prompt_tokens(monkeypatch):
    runner = _ScriptedRunner(main_responses=[
        _resp("first-answer", 777),
        _resp("second-answer", 0),
        _resp("third-answer", None),
    ])
    service, port = _make_service(monkeypatch, runner, limit=None)
    sid = "ses_" + "j" * 20
    _create(service, sid)
    _prompt_turn(service, sid, "one")
    assert service._sessions[sid].last_prompt_tokens == 777
    _prompt_turn(service, sid, "two")
    assert service._sessions[sid].last_prompt_tokens == 777
    _prompt_turn(service, sid, "three")
    assert service._sessions[sid].last_prompt_tokens == 777


def test_project_compaction_still_parses_auto_committed(monkeypatch):
    # 自动 committed 事件与既有投影兼容（summary/upto_seq）。
    events = [
        {"type": EVENT_COMPACTION_COMMITTED,
         "data": {"summary": "S", "upto_seq": 3, "provider": "p", "model_id": "m",
                  "auto": True}},
    ]
    assert _project_compaction(events) == {
        "summary": "S", "upto_seq": 3, "provider": "p", "model_id": "m"}


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
