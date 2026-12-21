"""批② 单次模型调用墙改造（红先证：TTFT + 流间隔墙，删除总时长墙）。

对端 = 确定性机制（`model_runner.py::_chat_stream` 的单次调用墙 + `_StreamWatch`）：
provider 内部不可观测，但「是否因无进展/有进展而收口」只能经执行面行为观测；同一假 SSE
输入必得同一结论，缺陷可用确定性手段（可控时钟 + 假 SSE）复现 ⇒ popper-sword 对端两问成立。

设计冻结依据：`.trae/documents/20261209_模块i_呆反呆不呆语义与上下级联动_二次构想.md`
§1.5、§2 ST-01/ST-02、§8.2、§9.1。

红先证三件套：
  ① 可控时钟注入（`model_runner.time.monotonic` 替换为手动时钟）；
  ② 计数/时间观测（chunks / ttft / 触发时刻）；
  ③ 反事实（无进展必须仍失败关闭 —— GUARD 用例）。

用例：
  RED   持续产出 reasoning、总时长 > 旧 60s（假时钟推进，不真等）→ 旧代码必抛 model_timeout；
        修复后必须完成（总墙删除）。
  GUARD 首发 1 个 delta 后停发，超过 stream_idle → 必须失败关闭（不得变绿）。
  TTFT  连接后零 delta，超过 ttft → 必须失败（model_first_byte_timeout）。
  tool_calls-only → on_activity 必须被回调（AC-03：唯一非 content/reasoning 的进展信号）。
  execution 接线：`_model_chat` 把 on_activity 接到 `sess.last_progress_mono`（只刷，不加 epoch）。

时间墙：`session/conftest.py`（单例 ≤30s / 整轮 ≤120s，代码级 Timer）。
本文件确定性、零真实网络、不真等；整轮实际墙钟 < 3s。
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
from model_runner import ModelCallError, ModelResponse, ModelRunner  # noqa: E402


# --------------------------------------------------------------------- helpers
class _Clock:
    """手动单调时钟（不真等）。"""

    def __init__(self, start: float = 0.0) -> None:
        self._t = float(start)

    def now(self) -> float:
        return self._t

    def advance(self, dt: float) -> None:
        self._t += float(dt)


class _FakeSSEResponse:
    """假 SSE 响应：按动作脚本逐行返回；可在返回前推进假时钟 / 真实短睡眠 / 等待事件。

    动作四元组 ``(line_bytes | None, advance_s, sleep_s, wait_event_or_None)``：
      - ``line_bytes`` 为 ``None`` 或脚本耗尽 → 返回 ``b""``（EOF）；
      - ``advance_s`` 在（可选等待后）推进假时钟（用于模拟「真实经过的时间」）；
      - ``sleep_s`` 为真实短睡眠（用于让主循环某刻命中 ``queue.Empty`` 分支）；
      - ``wait_event`` 先阻塞等待（用于让主线程先消费上一块，消除竞态）。
    """

    def __init__(self, actions, clock: _Clock) -> None:
        self._actions = list(actions)
        self._i = 0
        self._clock = clock
        self.status = 200

    def readline(self) -> bytes:
        if self._i >= len(self._actions):
            return b""
        line, advance, sleep_s, wait_event = self._actions[self._i]
        self._i += 1
        if wait_event is not None:
            wait_event.wait(2.0)
        if advance:
            self._clock.advance(advance)
        if sleep_s:
            import time as _real_time
            _real_time.sleep(sleep_s)
        if line is None:
            return b""
        return line

    def close(self) -> None:
        return None


def _reasoning_line(piece: str = "x") -> bytes:
    event = {"choices": [{"delta": {"reasoning_content": piece}}]}
    return b"data: " + json.dumps(event).encode("utf-8") + b"\n"


def _tool_calls_line(index: int = 0) -> bytes:
    event = {"choices": [{"delta": {"tool_calls": [{
        "index": index, "id": f"call_{index}", "type": "function",
        "function": {"name": "noop", "arguments": "{}"},
    }]}}]}
    return b"data: " + json.dumps(event).encode("utf-8") + b"\n"


def _install_fake_transport(monkeypatch, clock: _Clock, actions):
    """替换 urlopen + model_runner.time.monotonic（可控时钟）。返回假响应。"""
    response = _FakeSSEResponse(actions, clock)

    def _fake_urlopen(request, timeout=None):
        return response

    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen)
    # model_runner 在流式路径用模块名 `time.monotonic()` 取时刻；替换为手动时钟。
    monkeypatch.setattr(model_runner, "time", types.SimpleNamespace(monotonic=clock.now))
    # 清掉可能影响默认墙值的 env（本组用例只依赖默认初值）。
    monkeypatch.delenv("F701_MODEL_TTFT_S", raising=False)
    monkeypatch.delenv("F701_MODEL_STREAM_IDLE_S", raising=False)
    return response


def _msg():
    return [{"role": "user", "content": "stream this"}]


# =====================================================================
# 0. _StreamWatch 纯逻辑（确定性、无线程/无 socket）
# =====================================================================
def test_stream_watch_ttft_fires_when_no_first_byte():
    from model_runner import _StreamWatch

    clock = _Clock()
    watch = _StreamWatch(ttft_timeout_s=30.0, stream_idle_timeout_s=120.0, now=clock.now)
    clock.advance(31.0)
    with pytest.raises(ModelCallError) as exc:
        watch.check()
    assert exc.value.code == "model_first_byte_timeout", exc.value


def test_stream_watch_idle_fires_after_activity_then_silence():
    from model_runner import _StreamWatch

    clock = _Clock()
    watch = _StreamWatch(ttft_timeout_s=30.0, stream_idle_timeout_s=120.0, now=clock.now)
    watch.on_activity()
    clock.advance(121.0)
    with pytest.raises(ModelCallError) as exc:
        watch.check()
    assert exc.value.code == "model_stream_stalled", exc.value


def test_stream_watch_productive_stream_never_trips():
    from model_runner import _StreamWatch

    clock = _Clock()
    watch = _StreamWatch(ttft_timeout_s=30.0, stream_idle_timeout_s=120.0, now=clock.now)
    # 每 100ms 一个 delta，持续 500s（假时钟），远大于旧 60s 总墙。
    for _ in range(5000):
        watch.on_activity()
        clock.advance(0.1)
        watch.check()  # 有进展：不得触发任一墙
    assert watch.ttft_ms() is not None


def test_stream_watch_keepalive_does_not_reset_idle():
    """非 delta 的 data 行（role/usage-only）只满足 TTFT，不得重置流间隔计时。"""
    from model_runner import _StreamWatch

    clock = _Clock()
    watch = _StreamWatch(ttft_timeout_s=30.0, stream_idle_timeout_s=120.0, now=clock.now)
    watch.on_data_line()          # 首发非 delta data 行：TTFT 满足
    clock.advance(100.0)
    watch.on_data_line()          # 再来一个非 delta 行（如 keepalive/role-only）
    clock.advance(30.0)           # 累计 130s 无 delta > idle(120)
    with pytest.raises(ModelCallError) as exc:
        watch.check()
    assert exc.value.code == "model_stream_stalled", exc.value


# =====================================================================
# 1. RED：持续产出 reasoning、总时长 > 旧 60s → 修复后必须完成
# =====================================================================
def test_productive_stream_beyond_old_total_wall_completes(monkeypatch):
    clock = _Clock()
    # 每块 100ms（假时钟由回调推进），700 块 = 70s > 旧 60s 总墙；最后留 120ms 真实间隙，
    # 让旧代码在 queue.Empty 分支用 ``elapsed>deadline`` 抢先收口（旧语义必红）。
    actions = [(_reasoning_line("x"), 0.0, 0.0, None) for _ in range(700)]
    actions.append((b"data: [DONE]\n", 0.0, 0.12, None))
    _install_fake_transport(monkeypatch, clock, actions)

    def _on_reasoning(_piece: str) -> None:
        clock.advance(0.1)  # 模拟「每 100ms 一个 reasoning delta」

    runner = ModelRunner(api_key="k", base_url="http://fake", stream=True, timeout_s=60.0)
    response = runner.chat(_msg(), on_reasoning=_on_reasoning)
    assert isinstance(response, ModelResponse), response
    assert response.chunks == 700, response.chunks


# =====================================================================
# 2. GUARD：首发 1 delta 后停发，超过 stream_idle → 必须失败关闭
# =====================================================================
def test_stream_idle_after_first_delta_fails_closed(monkeypatch):
    import threading

    clock = _Clock()
    consumed = threading.Event()

    def _on_reasoning(_piece: str) -> None:
        clock.advance(0.1)
        consumed.set()

    actions = [
        (_reasoning_line("a"), 0.0, 0.0, None),
        # 等主线程消费掉首个 delta（消除竞态）后再停发 150ms 真实时间（旧代码在此命中 Empty）。
        (b": keepalive\n", 0.0, 0.05, consumed),
        # 推过 idle 墙（假时钟 200s）后到达 [DONE]：新代码必须在 DONE 之前失败关闭。
        (b"data: [DONE]\n", 200.0, 0.12, None),
    ]
    _install_fake_transport(monkeypatch, clock, actions)

    runner = ModelRunner(api_key="k", base_url="http://fake", stream=True, timeout_s=60.0)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_msg(), on_reasoning=_on_reasoning)
    assert exc.value.code == "model_stream_stalled", exc.value


# =====================================================================
# 3. TTFT：连接后零 delta，超过 ttft → 必须失败
# =====================================================================
def test_ttft_zero_delta_fails(monkeypatch):
    clock = _Clock()
    actions = [
        (b": keepalive\n", 0.0, 0.15, None),
        # 无任何 delta，推过 ttft(30s) 后才到达 data 行。
        (b"data: [DONE]\n", 40.0, 0.12, None),
    ]
    _install_fake_transport(monkeypatch, clock, actions)

    runner = ModelRunner(api_key="k", base_url="http://fake", stream=True, timeout_s=60.0)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_msg())
    assert exc.value.code == "model_first_byte_timeout", exc.value


# =====================================================================
# 4. tool_calls-only delta → on_activity 必须被回调
# =====================================================================
def test_tool_calls_only_invokes_on_activity(monkeypatch):
    clock = _Clock()
    actions = [(_tool_calls_line(0), 0.0, 0.0, None) for _ in range(3)]
    actions.append((b"data: [DONE]\n", 0.0, 0.0, None))
    _install_fake_transport(monkeypatch, clock, actions)

    calls = {"n": 0}

    def _on_activity() -> None:
        calls["n"] += 1

    runner = ModelRunner(api_key="k", base_url="http://fake", stream=True, timeout_s=60.0)
    response = runner.chat(_msg(), on_activity=_on_activity)
    assert calls["n"] == 3, f"tool_calls-only 必须每块回调 on_activity，实际 {calls['n']}"
    assert len(response.tool_calls) == 1, response.tool_calls


# =====================================================================
# 5. execution 接线：_model_chat 把 on_activity 接到 last_progress_mono
# =====================================================================
class _ToolCallsOnlyRunner:
    """确定性 stub：只回调 on_activity（模拟 tool_calls-only 流），不落 text/reasoning。"""

    stream = True

    def __init__(self) -> None:
        self.saw_on_activity = False

    def status(self):
        return {"mode": "active", "blocked_reason": None, "stream": True}

    def chat(self, messages, *, tools=None, tool_choice=None, cancel=None,
             on_delta=None, on_reasoning=None, on_activity=None):
        if on_activity is not None:
            self.saw_on_activity = True
            on_activity()
        return ModelResponse(
            text="", tool_calls=[{"tool_call_id": "c0", "name": "noop", "arguments": "{}"}],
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
        "EUREKA_INSTANCE_ID": "inst-walls",
    })
    return ExecutionService(port=port, pool=pool, controller=controller,
                            config=config, runner=runner, delta_sink=delta_sink)


def test_model_chat_wires_on_activity_to_last_progress():
    from ids import new_message_id, new_session_id

    runner = _ToolCallsOnlyRunner()
    service = _make_service(runner, delta_sink=True)
    sid = new_session_id()
    status, _frame = service.create_session(
        {"session_id": sid, "agent": "eureka",
         "model": {"provider": "deepseek", "model_id": "deepseek-flash"}})
    assert status in (200, 201), status
    sess = service._get(sid)
    sess.last_progress_mono = 0.0

    service._model_chat(sess, new_message_id(), _msg(), None)
    assert runner.saw_on_activity, "tool_calls-only 流未触发 on_activity 接线"
    assert sess.last_progress_mono > 0.0, "on_activity 未刷新 last_progress_mono"


def test_model_chat_without_on_activity_param_still_works():
    """旧 stub（无 on_activity 形参）必须自动回退，不因新形参炸裂。"""
    from ids import new_message_id, new_session_id

    class _LegacyRunner:
        stream = True

        def status(self):
            return {"mode": "active", "blocked_reason": None, "stream": True}

        def chat(self, messages, *, tools=None, tool_choice=None, cancel=None,
                 on_delta=None, on_reasoning=None):
            if on_delta is not None:
                on_delta("hi")
            return ModelResponse(text="hi", tool_calls=[], usage={}, latency_ms=1,
                                 http_status=200, model="m", ttft_ms=0, stream=True, chunks=1)

    service = _make_service(_LegacyRunner(), delta_sink=True)
    sid = new_session_id()
    status, _frame = service.create_session(
        {"session_id": sid, "agent": "eureka",
         "model": {"provider": "deepseek", "model_id": "deepseek-flash"}})
    assert status in (200, 201), status
    sess = service._get(sid)
    response, _stream = service._model_chat(sess, new_message_id(), _msg(), None)
    assert response.text == "hi"
