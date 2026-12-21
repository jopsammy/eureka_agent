"""C1 · 工具调用生成进度信号（on_tool_call → session.status(phase=tool_call)）。

事故：模型流式生成 ``tool_calls`` 参数期间内核不产出可投影事件，GUI/TUI 281s 无可见
进展并误报（2026-12-09，``ses_etnv4wmvnarga5hxx5os3lcf``）。本用例钉两层：

1. ``ModelRunner._chat_stream``：收到 ``delta.tool_calls`` 即回调 ``on_tool_call(deltas)``
   （透传本轮 delta 列表）；tool_calls 增量算进展（120s 流间隔墙不误触）。
2. ``ExecutionService._model_chat``：把 ``on_tool_call`` 接到 ``_tool_call``——每个模型
   响应**至多一条** ``session.status(phase=tool_call)``；首个可识别工具名时发射；``tools``
   去重且 ≤3；``message_id`` / ``phase_started_at_ms`` 字段存在且类型正确。

红先证：
  - RED：改前 ``chat`` 无 ``on_tool_call`` 形参（传即 TypeError）/ 执行面未接线
    （fake runner 的 on_tool_call 从未被调用 → 无 phase 事件）。
  - GREEN：改后恰好 1 条 phase 事件，字段正确。

时间墙：session/conftest.py（单例 ≤30s / 整轮 ≤120s，代码级）。零真实网络。
"""

from __future__ import annotations

import json
import os
import sys
import types
import urllib.request

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _MODULE_DIR, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import model_runner  # noqa: E402
from model_runner import ModelResponse, ModelRunner  # noqa: E402


# --------------------------------------------------------------------- helpers
class _Clock:
    def __init__(self, start: float = 0.0) -> None:
        self._t = float(start)

    def now(self) -> float:
        return self._t

    def advance(self, dt: float) -> None:
        self._t += float(dt)


class _FakeSSEResponse:
    def __init__(self, lines, clock: _Clock) -> None:
        self._lines = list(lines)
        self._i = 0
        self._clock = clock
        self.status = 200

    def readline(self) -> bytes:
        if self._i >= len(self._lines):
            return b""
        line = self._lines[self._i]
        self._i += 1
        return line

    def close(self) -> None:
        return None


def _tool_calls_line(index: int, name: str, args: str = "{}") -> bytes:
    event = {"choices": [{"delta": {"tool_calls": [{
        "index": index, "id": f"call_{index}", "type": "function",
        "function": {"name": name, "arguments": args},
    }]}}]}
    return b"data: " + json.dumps(event).encode("utf-8") + b"\n"


def _install_fake_transport(monkeypatch, clock: _Clock, lines):
    response = _FakeSSEResponse(lines, clock)

    def _fake_urlopen(request, timeout=None):
        return response

    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen)
    monkeypatch.setattr(model_runner, "time", types.SimpleNamespace(monotonic=clock.now))
    monkeypatch.delenv("F701_MODEL_TTFT_S", raising=False)
    monkeypatch.delenv("F701_MODEL_STREAM_IDLE_S", raising=False)


def _msg():
    return [{"role": "user", "content": "make tool calls"}]


# =====================================================================
# 1. ModelRunner：tool_calls 增量触发 on_tool_call（透传 delta 列表）
# =====================================================================
def test_chat_stream_invokes_on_tool_call_with_deltas(monkeypatch):
    clock = _Clock()
    lines = [
        _tool_calls_line(0, "write", '{"a":'),
        _tool_calls_line(0, "", '1}'),
        _tool_calls_line(1, "bash", "{}"),
        b"data: [DONE]\n",
    ]
    _install_fake_transport(monkeypatch, clock, lines)

    saw: list = []

    def _on_tool_call(deltas):
        saw.append(deltas)

    runner = ModelRunner(api_key="k", base_url="http://fake", stream=True, timeout_s=60.0)
    response = runner.chat(_msg(), on_tool_call=_on_tool_call)

    assert isinstance(response, ModelResponse)
    # 3 个 tool_calls chunk → 3 次回调；每条透传的是 delta.tool_calls 列表。
    assert len(saw) == 3, saw
    assert all(isinstance(item, list) and item for item in saw), saw
    assert saw[0][0]["function"]["name"] == "write"
    # 归并结果仍是两个工具（write 分两片合并、bash 独立）。
    assert len(response.tool_calls) == 2, response.tool_calls


# =====================================================================
# 2. tool_calls 增量算进展：跨 120s 总时长仍完成（流间隔墙不误触）
# =====================================================================
def test_tool_call_chunks_count_as_progress_beyond_idle_wall(monkeypatch):
    clock = _Clock()
    lines = [_tool_calls_line(i, "write") for i in range(5)] + [b"data: [DONE]\n"]
    _install_fake_transport(monkeypatch, clock, lines)

    calls = {"n": 0, "tool": 0}

    def _on_tool_call(_deltas):
        calls["tool"] += 1
        # 每块模拟「60s 后才有下一个 tool_calls 增量」——单次间隔 <120s，总时长 >120s。
        clock.advance(60.0)

    runner = ModelRunner(api_key="k", base_url="http://fake", stream=True, timeout_s=60.0)
    response = runner.chat(_msg(), on_tool_call=_on_tool_call)

    assert calls["tool"] == 5, calls
    assert response.chunks == 5, response.chunks


# =====================================================================
# 3. 执行面：至多 1 条 session.status(phase=tool_call)，字段/去重/上限正确
# =====================================================================
class _ToolCallsOnlyRunner:
    """确定性 stub：只回调 on_tool_call（模拟 tool_calls-only 流），不落 text/reasoning。"""

    stream = True

    def __init__(self) -> None:
        self.saw_on_tool_call = False

    def status(self):
        return {"mode": "active", "blocked_reason": None, "stream": True}

    def chat(self, messages, *, tools=None, tool_choice=None, cancel=None,
             on_delta=None, on_reasoning=None, on_activity=None, on_tool_call=None):
        if on_tool_call is not None:
            self.saw_on_tool_call = True
            # 首批含多条骨架（含重复）→ 应去重且截断到 ≤3；后续 chunk 不得再次发射。
            on_tool_call([
                {"index": 0, "id": "c0", "function": {"name": "write", "arguments": "{"}},
                {"index": 1, "id": "c1", "function": {"name": "write", "arguments": "{"}},
                {"index": 2, "id": "c2", "function": {"name": "bash", "arguments": "{"}},
                {"index": 3, "id": "c3", "function": {"name": "edit", "arguments": "{"}},
                {"index": 4, "id": "c4", "function": {"name": "read", "arguments": "{"}},
            ])
            on_tool_call([{"index": 0, "function": {"arguments": "}"}}])  # 无 name
            on_tool_call([{"index": 5, "id": "c5", "function": {"name": "glob"}}])
        return ModelResponse(
            text="", tool_calls=[{"tool_call_id": "c0", "name": "write", "arguments": "{}"}],
            usage={"prompt_tokens": 1, "completion_tokens": 0, "total_tokens": 1},
            latency_ms=1, http_status=200, model="m", ttft_ms=0, stream=True, chunks=1)


def _make_service(runner, *, delta_sink=True):
    from config import ExecConfig
    from controller import AepController
    from execution import ExecutionService
    from fake_event_port import FakeEventPort
    from pool import Pool, PoolConfig

    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "inst-toolphase",
    })
    service = ExecutionService(port=port, pool=pool, controller=controller,
                               config=config, runner=runner, delta_sink=delta_sink)
    return service, port


def _create_session(service):
    from ids import new_session_id

    sid = new_session_id()
    status, _frame = service.create_session(
        {"session_id": sid, "agent": "eureka",
         "model": {"provider": "deepseek", "model_id": "deepseek-flash"}})
    assert status in (200, 201), status
    return sid


def test_model_chat_emits_single_tool_call_phase():
    from ids import new_message_id

    runner = _ToolCallsOnlyRunner()
    service, port = _make_service(runner, delta_sink=True)
    sid = _create_session(service)
    sess = service._get(sid)
    mid = new_message_id()
    # 生产路径由 _run_turn 在流开始前设置 active_message_id；直调 _model_chat 须对齐。
    sess.active_message_id = mid

    response, _stream = service._model_chat(sess, mid, _msg(), None)
    assert runner.saw_on_tool_call, "执行面未把 on_tool_call 接到 fake runner"

    status_events = [e for e in port.events_for(sid)
                     if e.get("type") == "session.status"
                     and (e.get("data") or {}).get("phase") == "tool_call"]
    assert len(status_events) == 1, [e.get("data") for e in status_events]

    data = status_events[0]["data"]
    assert data["status"] == "busy", data
    assert data["phase"] == "tool_call", data
    # 首个可识别工具名时发射：首批去重后截断到 [write, bash, edit]。
    assert data["tools"] == ["write", "bash", "edit"], data
    assert isinstance(data["message_id"], str) and data["message_id"].startswith("msg_"), data
    assert isinstance(data["phase_started_at_ms"], int) \
        and not isinstance(data["phase_started_at_ms"], bool), data
    assert data["phase_started_at_ms"] > 0, data


def test_legacy_runner_without_on_tool_call_still_works():
    """旧 stub（无 on_tool_call 形参）必须自动回退，不因新形参炸裂。"""
    from ids import new_message_id

    class _LegacyRunner:
        stream = True

        def status(self):
            return {"mode": "active", "blocked_reason": None, "stream": True}

        def chat(self, messages, *, tools=None, tool_choice=None, cancel=None,
                 on_delta=None, on_reasoning=None, on_activity=None):
            if on_delta is not None:
                on_delta("hi")
            return ModelResponse(text="hi", tool_calls=[], usage={}, latency_ms=1,
                                 http_status=200, model="m", ttft_ms=0, stream=True, chunks=1)

    service, port = _make_service(_LegacyRunner(), delta_sink=True)
    sid = _create_session(service)
    sess = service._get(sid)
    mid = new_message_id()
    sess.active_message_id = mid
    response, _stream = service._model_chat(sess, mid, _msg(), None)
    assert response.text == "hi"
    # 旧 runner 无 on_tool_call → 不发射 phase（回退而非炸裂）。
    assert not [e for e in port.events_for(sid)
                if (e.get("data") or {}).get("phase") == "tool_call"]
