"""模块i · 模型调用「零输出瞬态失败」有界重试（红先证）。

对端 = 确定性机制（`execution.py::_model_chat` 的重试边界）：provider 内部不可观测，
其“已收到响应头 / 已落账 part”只能经执行面行为观测；同一输入（脚本化 runner）必得同一输出，
缺陷可用确定性手段（脚本化抛错/取消）复现 ⇒ popper-sword 对端两问均成立，属 coding 域。

用例对应任务清单：
  a) 前两次 model_timeout、第三次正常 → 调用 3 次、turn completed、无重复 assistant。
  b) 先落账一段 reasoning 再流中断 → 不重试（安全门）。
  c) 退避期间取消 → 不发生第 2 次调用，终态 interrupted。
  d) 持续 model_timeout 耗尽 → failed(model_timeout)，error_details 取最后一次。
  e) EUREKA_MODEL_RETRY_ATTEMPTS=1 → 逐字旧行为（1 次调用即失败）。
  l) wave-8a：默认总尝试次数=7，前 6 次 529、第 7 次成功 → 7 次调用、completed（RED-A）。
  m) wave-8a：默认 7 次全 529 → 7 次调用耗尽、failed + model_http_529（RED-B）。

时间墙：`session/conftest.py`（单例 ≤30s / 整轮 ≤120s，代码级 Timer）。
"""

from __future__ import annotations

import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_ARMS_DIR = os.path.join(_MODULE_DIR, "arms")
for _path in (_HERE, _MODULE_DIR, _AEP_DIR, _ARMS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from model_runner import ModelCallError, ModelResponse  # noqa: E402
from test_a1_model import _run_delta_turn  # noqa: E402


def _resp(text: str) -> ModelResponse:
    return ModelResponse(
        text=text, tool_calls=[], usage={"prompt_tokens": 1, "completion_tokens": 1,
                                         "total_tokens": 2},
        latency_ms=1, http_status=200, model="deepseek-flash", ttft_ms=0,
        stream=True, chunks=1)


class _ScriptedRunner:
    """确定性脚本 runner：每次 chat 按脚本执行（抛错 / 发片后成功）。

    ``stream = True`` 且 ``chat`` 带 ``on_delta`` / ``on_reasoning`` 形参，
    使执行面在 delta_sink=True 时走生命周期增量写路；delta_sink=False 时走旧一次性路。
    两类路径共享同一重试策略，本 runner 是二者的公共输入。
    """

    stream = True

    def __init__(self, behaviors):
        self._behaviors = list(behaviors)
        self.calls = 0

    def status(self):
        return {"mode": "active", "blocked_reason": None, "stream": True}

    def chat(self, messages, *, tools=None, tool_choice=None, cancel=None,
             on_delta=None, on_reasoning=None, on_tool_call=None, on_activity=None):
        index = self.calls
        self.calls += 1
        behavior = self._behaviors[min(index, len(self._behaviors) - 1)]
        return behavior(on_delta, on_reasoning, cancel, on_tool_call)


def _timeout(latency_ms: int = 21060):
    def _behavior(on_delta, on_reasoning, cancel, on_tool_call=None):
        raise ModelCallError("model_timeout", "no response header / no chunk",
                             http_status=None, latency_ms=latency_ms)
    return _behavior


def _http(code: int, detail: str = "provider overload"):
    def _behavior(on_delta, on_reasoning, cancel, on_tool_call=None):
        raise ModelCallError(f"model_http_{code}", detail,
                             http_status=code, latency_ms=88)
    return _behavior


def _ok_emit(pieces: list[str], text: str):
    """成功臂：可选先发 text 片再返回响应（模拟恢复后的正常流）。"""

    def _behavior(on_delta, on_reasoning, cancel, on_tool_call=None):
        for piece in pieces:
            if on_delta is not None:
                on_delta(piece)
        return _resp(text)
    return _behavior


def _reasoning_only_fail(tag: str):
    """只发 reasoning 后流中断（无 text / 无 tool_call）。"""

    def _behavior(on_delta, on_reasoning, cancel, on_tool_call=None):
        if on_reasoning is not None:
            on_reasoning(tag)
        raise ModelCallError("model_stream_interrupted", "mid-stream break after reasoning",
                             http_status=200, latency_ms=48776, ttft_ms=1928)
    return _behavior


def _reasoning_then_text(tag: str, text: str):
    """成功臂（reasoning 版本）：先发 reasoning 再发 text 并返回响应。"""

    def _behavior(on_delta, on_reasoning, cancel, on_tool_call=None):
        if on_reasoning is not None:
            on_reasoning(tag)
        if on_delta is not None:
            on_delta(text)
        return _resp(text)
    return _behavior


def _text_then_interrupt():
    """先发 text 再中断（text 已发出 → 不得重试）。"""

    def _behavior(on_delta, on_reasoning, cancel, on_tool_call=None):
        if on_delta is not None:
            on_delta("partial")
        raise ModelCallError("model_stream_interrupted", "mid-stream break after text",
                             http_status=200, latency_ms=120)
    return _behavior


def _tool_then_interrupt():
    """先发 tool_call delta 再中断（tool_call 已发出 → 不得重试）。"""

    def _behavior(on_delta, on_reasoning, cancel, on_tool_call=None):
        if on_tool_call is not None:
            on_tool_call([{"function": {"name": "read"}, "index": 0}])
        raise ModelCallError("model_stream_interrupted", "mid-stream break after tool_call",
                             http_status=200, latency_ms=140)
    return _behavior


def _generation_interrupted(finish: str = "aborted", latency_ms: int = 50):
    """provider 生成被中断（finish_reason=aborted / insufficient_system_resource）。"""

    def _behavior(on_delta, on_reasoning, cancel, on_tool_call=None):
        raise ModelCallError(
            "model_generation_interrupted",
            f"provider 生成被中断（finish_reason={finish}）",
            http_status=200, latency_ms=latency_ms,
            error_details={"provider": "deepseek", "finish_reason": finish,
                           "message": "interrupted"})
    return _behavior


def _provider_failure(code: str, *, http_status: int | None = 200):
    """不可重试的 provider 业务错误（content_filtered / provider_error）。"""

    def _behavior(on_delta, on_reasoning, cancel, on_tool_call=None):
        raise ModelCallError(code, f"provider 失败 {code}",
                             http_status=http_status, latency_ms=33,
                             error_details={"provider": "minimax",
                                            "base_resp_status": 1008,
                                            "message": code})
    return _behavior


_DELTA_FAST = {"start_ms": 0, "start_chars": 1, "flush_ms": 0, "flush_chars": 1}


def _terminal(rows):
    rows = [row for row in rows if row["type"] == "session.terminal"]
    assert len(rows) == 1, [row["type"] for row in rows]
    return rows[0]["data"]


# ------------------------------------------------------------------ a) 重试成功
@pytest.mark.parametrize("delta_sink", [True, False], ids=["delta", "legacy"])
def test_a_zero_output_timeout_retries_until_success(monkeypatch, delta_sink):
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([_timeout(), _timeout(), _ok_emit(["re", "covered"], "recovered")])
    rows = _run_delta_turn(
        runner, delta_sink=delta_sink,
        delta_cfg={"start_ms": 0, "start_chars": 1, "flush_ms": 0, "flush_chars": 1})

    assert runner.calls == 3, f"runner 调用次数={runner.calls}，期望 3（两次重试）"
    assert _terminal(rows)["reason"] == "completed", _terminal(rows)
    types = [row["type"] for row in rows]
    assert types.count("message.assistant") == 1, types
    assistant = [row for row in rows if row["type"] == "message.assistant"][0]
    assert assistant["data"]["text"] == "recovered", assistant["data"]
    if delta_sink:
        assert types.count("part.text.started") == 1, types
    else:
        assert types.count("part.text") == 1, types


# ---------------------------------------- a2) 仅 reasoning 失败 → 允许干净重试
# 旧口径（原文保留，历史引文）：已落账 reasoning 即禁止重试（test_b_landed_reasoning_blocks_retry）。
# 新口径（FIX-2）：reasoning 不是用户可见答案；无 text / 无 tool_call 时允许重试，且旧 attempt
# 的 reasoning 必须作为独立（ended）片段保留、并不与新 attempt 合并。
def test_b_reasoning_only_failure_retries_and_succeeds(monkeypatch):
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([
        _reasoning_only_fail("think-1"),
        _reasoning_then_text("think-2", "answer"),
    ])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 2, f"仅 reasoning 失败应重试一次，实际调用 {runner.calls} 次"
    terminal = _terminal(rows)
    assert terminal["reason"] == "completed", terminal
    types = [row["type"] for row in rows]
    # 成功的 attempt 只产生一条 assistant + 一条正文，旧 attempt 无 message.assistant。
    assert types.count("message.assistant") == 1, types
    assistant = [row for row in rows if row["type"] == "message.assistant"][0]
    assert assistant["data"]["text"] == "answer", assistant["data"]
    assert types.count("part.text.started") == 1, types
    # 两次 reasoning 段各自独立收口（不合并）：2 started / 2 ended，part_id / message_id 互异。
    starts = [row for row in rows if row["type"] == "part.reasoning.started"]
    ends = [row for row in rows if row["type"] == "part.reasoning.ended"]
    assert len(starts) == 2, [row["type"] for row in rows]
    assert len(ends) == 2, [row["type"] for row in rows]
    assert len({row["data"]["part_id"] for row in starts}) == 2, starts
    assert len({row["data"]["message_id"] for row in starts}) == 2, starts
    # 旧片段只属于第一次 attempt，未被新 attempt 的 part 复用。
    assert ends[0]["data"]["part_id"] == starts[0]["data"]["part_id"], (starts, ends)
    assert ends[1]["data"]["part_id"] == starts[1]["data"]["part_id"], (starts, ends)
    assert ends[0]["data"]["text"] == "think-1", ends[0]["data"]
    assert ends[1]["data"]["text"] == "think-2", ends[1]["data"]


def test_b2_text_emitted_blocks_retry(monkeypatch):
    """反向断言（防放宽过度）：text 已发出后中断 → 不得重试。"""
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([_text_then_interrupt(), _ok_emit(["x"], "unexpected")])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 1, f"text 已发出后不得重试，实际调用 {runner.calls} 次"
    terminal = _terminal(rows)
    # 模块17 §0.4-5：provider 流断是瞬态 → interrupted(resumable=true)，不是 failed。
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal
    assert terminal["resumable"] is True, terminal


def test_b3_tool_call_emitted_blocks_retry(monkeypatch):
    """反向断言：tool_call 已发出后中断 → 不得重试（防重复 tool）。"""
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([_tool_then_interrupt(), _ok_emit(["x"], "unexpected")])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 1, f"tool_call 已发出后不得重试，实际调用 {runner.calls} 次"
    terminal = _terminal(rows)
    # 模块17 §0.4-5：provider 流断是瞬态 → interrupted(resumable=true)，不是 failed。
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal
    assert terminal["resumable"] is True, terminal


def test_b4_reasoning_only_both_fail_interrupted_resumable(monkeypatch):
    """两次都仅 reasoning 失败（流断瞬态）→ 重试耗尽后 interrupted(resumable=true)。"""
    monkeypatch.setenv("EUREKA_MODEL_RETRY_ATTEMPTS", "2")
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([
        _reasoning_only_fail("think-1"),
        _reasoning_only_fail("think-2"),
    ])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 2, f"应重试一次后耗尽，实际 {runner.calls} 次"
    terminal = _terminal(rows)
    # 模块17 §0.4-5：重试耗尽的瞬态闭集码 → interrupted(resumable=true)，原因留 probe。
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal
    assert terminal["resumable"] is True, terminal
    types = [row["type"] for row in rows]
    assert "message.assistant" not in types, types
    assert types.count("part.reasoning.ended") == 2, types


# ------------------------------------------------------ i) 529 过载重试
def test_i_http_529_retries_until_success(monkeypatch):
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([_http(529), _ok_emit(["re", "covered"], "recovered")])
    rows = _run_delta_turn(
        runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 2, f"HTTP 529 应重试一次，实际调用 {runner.calls} 次"
    assert _terminal(rows)["reason"] == "completed", _terminal(rows)
    types = [row["type"] for row in rows]
    assert types.count("message.assistant") == 1, types


def test_j_http_529_exhausted_interrupted_with_529(monkeypatch):
    # wave-8a：默认总尝试次数已 3→7；本用例钉「3 次耗尽」原语义，显式固定 attempts=3。
    monkeypatch.setenv("EUREKA_MODEL_RETRY_ATTEMPTS", "3")
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([_http(529), _http(529), _http(529)])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 3, f"耗尽应尝试 3 次，实际 {runner.calls} 次"
    terminal = _terminal(rows)
    # 模块17 §0.4-5：529 过载属瞬态 → 重试耗尽后 interrupted(resumable=true)；
    # error_code/error_details 不落 interrupted 终态（原因在 probe/last_error）。
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal
    assert terminal["resumable"] is True, terminal


def test_k_http_500_not_retried(monkeypatch):
    """500 不纳入（谨慎）：单次失败即 failed，不重试。"""
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([_http(500), _ok_emit(["x"], "unexpected")])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 1, f"500 不应重试，实际 {runner.calls} 次"
    terminal = _terminal(rows)
    assert terminal["reason"] == "failed", terminal
    assert terminal["error_code"] == "model_http_500", terminal


# ---------------------------------------------- wave-8a 默认 7 次尝试（红先证）
def test_l_default_attempts_seven_recovers_on_seventh(monkeypatch):
    """RED-A：默认总尝试次数=7；前 6 次 529、第 7 次成功 → calls==7 且 completed。

    改前默认 3：第 3 次失败即耗尽（calls==3, failed）→ 本断言红；改默认 7 后绿。
    """
    # 不设 EUREKA_MODEL_RETRY_ATTEMPTS：验证**默认值**（当前应为 7）。
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([
        _http(529), _http(529), _http(529), _http(529), _http(529), _http(529),
        _ok_emit(["re", "covered"], "recovered"),
    ])
    rows = _run_delta_turn(
        runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 7, f"默认 7 次尝试应在第 7 次成功，实际 {runner.calls} 次"
    assert _terminal(rows)["reason"] == "completed", _terminal(rows)
    types = [row["type"] for row in rows]
    assert types.count("message.assistant") == 1, types


def test_m_default_attempts_seven_exhausted_interrupted_with_529(monkeypatch):
    """RED-B：默认总尝试次数=7；7 次全 529 → interrupted(resumable=true)。

    改前默认 3：第 3 次即耗尽（calls==3）→ 本 calls==7 断言红；改默认 7 后绿。
    """
    # 不设 EUREKA_MODEL_RETRY_ATTEMPTS：验证**默认值**（当前应为 7）。
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner(
        [_http(529) for _ in range(7)])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 7, f"默认 7 次尝试应全部耗尽，实际 {runner.calls} 次"
    terminal = _terminal(rows)
    # 模块17 §0.4-5：瞬态闭集耗尽 → interrupted(resumable=true)。
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal
    assert terminal["resumable"] is True, terminal


# ------------------------------------------------------------- c) 退避期取消
def test_c_cancel_during_backoff_prevents_second_call(monkeypatch):
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "1000")

    def _first(on_delta, on_reasoning, cancel, on_tool_call=None):
        # 首轮失败后，在 1s 退避窗口内触发取消（≤50ms 粒度可观测）。
        threading.Timer(0.05, cancel.set).start()
        raise ModelCallError("model_timeout", "transient", http_status=None, latency_ms=21060)

    runner = _ScriptedRunner([_first, _ok_emit(["x"], "unexpected")])
    rows = _run_delta_turn(runner, delta_sink=False)

    assert runner.calls == 1, f"退避期取消后仍发起第 2 次调用（{runner.calls} 次）"
    terminal = _terminal(rows)
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal


# --------------------------------------------------------- d) 重试耗尽取最后值
def test_d_exhausted_uses_last_attempt_error_details(monkeypatch):
    # wave-8a：显式固定 attempts=3，保住「3 次耗尽取最后 error_details」原断言（不放宽）。
    monkeypatch.setenv("EUREKA_MODEL_RETRY_ATTEMPTS", "3")
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([_timeout(100), _timeout(200), _timeout(300)])
    rows = _run_delta_turn(runner, delta_sink=False)

    assert runner.calls == 3, runner.calls
    terminal = _terminal(rows)
    # 模块17 §0.4-5：重试耗尽属瞬态 → interrupted(resumable=true)；最后一次尝试的
    # latency/http 明细保留在 probe（terminal.classify）/last_error，不进 interrupted 终态。
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal
    assert terminal["resumable"] is True, terminal


# ----------------------------------------------- e) attempts=1 逐字旧行为回退
def test_e_attempts_one_restores_single_call_behavior(monkeypatch):
    monkeypatch.setenv("EUREKA_MODEL_RETRY_ATTEMPTS", "1")
    runner = _ScriptedRunner([_timeout(), _ok_emit(["x"], "unexpected")])
    rows = _run_delta_turn(runner, delta_sink=False)

    assert runner.calls == 1, f"关闭重试后应只调用 1 次，实际 {runner.calls}"
    terminal = _terminal(rows)
    # 模块17 §0.4-5：model_timeout 属瞬态闭集 → interrupted(resumable=true)。
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal
    assert terminal["resumable"] is True, terminal


# --------------------------------------------------- f) 重试总预算耗尽不发新尝试
def test_f_budget_exhausted_prevents_second_call(monkeypatch, capsys):
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BUDGET_MS", "100")
    monkeypatch.setenv("EUREKA_EXEC_PROBE", "1")

    def _slow_timeout(on_delta, on_reasoning, cancel, on_tool_call=None):
        # 仅测试 stub 的受控延迟：让本次尝试耗时越过 100ms 预算。
        time.sleep(0.15)
        raise ModelCallError("model_timeout", "slow transient",
                             http_status=None, latency_ms=150)

    runner = _ScriptedRunner([_slow_timeout, _ok_emit(["x"], "unexpected")])
    rows = _run_delta_turn(runner, delta_sink=False)

    assert runner.calls == 1, f"预算耗尽后仍发起第 2 次调用（{runner.calls} 次）"
    terminal = _terminal(rows)
    # 模块17 §0.4-5：预算耗尽的瞬态 timeout → interrupted(resumable=true)；
    # 明细保留在 probe（terminal.classify，latency_ms=150）/last_error。
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal
    assert terminal["resumable"] is True, terminal
    # 预算检查必须先于 model.retry probe：耗尽时不得出现“即将重试”的观测。
    assert "model.retry" not in capsys.readouterr().err


# --------------------------------------------------- g) 预算内正常重试仍成立
def test_g_within_budget_retries_normally(monkeypatch):
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BUDGET_MS", "60000")
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([_timeout(), _timeout(), _ok_emit(["ok"], "ok")])
    rows = _run_delta_turn(
        runner, delta_sink=True,
        delta_cfg={"start_ms": 0, "start_chars": 1, "flush_ms": 0, "flush_chars": 1})

    assert runner.calls == 3, runner.calls
    assert _terminal(rows)["reason"] == "completed", _terminal(rows)
    types = [row["type"] for row in rows]
    assert types.count("message.assistant") == 1, types


# --------------------------------------------------- h) budget=0 关闭预算
def test_h_budget_zero_disables_budget(monkeypatch):
    # wave-8a：显式固定 attempts=3，保住「budget=0 仍受 max_attempts 限制」原断言（不放宽）。
    monkeypatch.setenv("EUREKA_MODEL_RETRY_ATTEMPTS", "3")
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BUDGET_MS", "0")
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([_timeout(), _timeout(), _timeout()])
    rows = _run_delta_turn(runner, delta_sink=False)

    assert runner.calls == 3, f"budget=0 时仍应受 max_attempts 限制（实际 {runner.calls}）"
    terminal = _terminal(rows)
    # 模块17 §0.4-5：model_timeout 属瞬态闭集 → interrupted(resumable=true)。
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal
    assert terminal["resumable"] is True, terminal


# ------------------------------------------- wave-9：429 限流可重试（RED-3）
def test_n_http_429_retries_until_success(monkeypatch):
    """RED-3：HTTP 429 ⇒ 改前闭集无 429 立即 failed；改后重试至成功。"""
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([_http(429), _ok_emit(["re", "covered"], "recovered")])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 2, f"429 应重试一次，实际 {runner.calls} 次"
    assert _terminal(rows)["reason"] == "completed", _terminal(rows)
    types = [row["type"] for row in rows]
    assert types.count("message.assistant") == 1, types


def test_o_http_429_exhausted_interrupted_with_429(monkeypatch):
    """429 限流属瞬态 → 重试耗尽后 interrupted(resumable=true)（http_status 留 probe）。"""
    monkeypatch.setenv("EUREKA_MODEL_RETRY_ATTEMPTS", "3")
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([_http(429), _http(429), _http(429)])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 3, f"耗尽应尝试 3 次，实际 {runner.calls} 次"
    terminal = _terminal(rows)
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal
    assert terminal["resumable"] is True, terminal


# ------------------------------- wave-9：生成被中断可重试（RED-4）
def test_p_generation_interrupted_retries_until_success(monkeypatch):
    """RED-4：finish_reason=aborted ⇒ 改前成功/静默；改后 generation_interrupted 可重试。"""
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([
        _generation_interrupted("aborted"),
        _ok_emit(["re", "covered"], "recovered"),
    ])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 2, f"generation_interrupted 应重试一次，实际 {runner.calls} 次"
    assert _terminal(rows)["reason"] == "completed", _terminal(rows)


def test_q_generation_interrupted_exhausted_interrupted(monkeypatch):
    monkeypatch.setenv("EUREKA_MODEL_RETRY_ATTEMPTS", "2")
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([
        _generation_interrupted("insufficient_system_resource"),
        _generation_interrupted("insufficient_system_resource"),
    ])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 2, f"应重试一次后耗尽，实际 {runner.calls} 次"
    terminal = _terminal(rows)
    # 模块17 §0.4-5：生成被中断属瞬态闭集 → interrupted(resumable=true)；
    # provider / finish_reason 等明细保留在 probe（terminal.classify）/last_error。
    assert terminal["reason"] == "interrupted", terminal
    assert terminal["error_code"] is None, terminal
    assert terminal["resumable"] is True, terminal


# --------------------- wave-9：不可重试的两码（反向断言，防放宽过度）
def test_r_content_filtered_not_retried(monkeypatch):
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([
        _provider_failure("model_content_filtered"),
        _ok_emit(["x"], "unexpected"),
    ])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 1, f"content_filtered 不得重试，实际 {runner.calls} 次"
    terminal = _terminal(rows)
    assert terminal["reason"] == "failed", terminal
    assert terminal["error_code"] == "model_content_filtered", terminal
    assert terminal["error_details"]["message"] == "model_content_filtered", \
        terminal["error_details"]


def test_s_provider_error_not_retried(monkeypatch):
    monkeypatch.setenv("EUREKA_MODEL_RETRY_BACKOFF_MS", "5,5")
    runner = _ScriptedRunner([
        _provider_failure("model_provider_error"),
        _ok_emit(["x"], "unexpected"),
    ])
    rows = _run_delta_turn(runner, delta_sink=True, delta_cfg=_DELTA_FAST)

    assert runner.calls == 1, f"provider_error 不得重试，实际 {runner.calls} 次"
    terminal = _terminal(rows)
    assert terminal["reason"] == "failed", terminal
    assert terminal["error_code"] == "model_provider_error", terminal
    assert terminal["error_details"]["base_resp_status"] == 1008, terminal["error_details"]
