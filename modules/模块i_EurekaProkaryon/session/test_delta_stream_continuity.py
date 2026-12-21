"""模块i · 流式增量连续性（行预算「停流 → 降频」红先证）。

对端 = 确定性机制（`execution.py::_model_chat` 的 `_feed` / `_feed_reasoning`
落账节奏）。缺陷现象：行预算（`max_delta_rows`）达到后**永久停止流中 flush**，
剩余缓冲在 finalize 一次性落账 ⇒ UI 先出一小段 → 冻结 → 整段吐出。

本用例以假 streaming runner（~10ms 片间隔、可取消）驱动真实 `ExecutionService`
（delta_sink=True），记录每条 delta **实际落账墙钟**，断言：

- reasoning 与 text 的相邻 delta 最大间隔 ≤ `max_flush_ms + 100ms`；
- `ended.text == Σ delta.text`（不丢字、不重复）。

改码前：行预算（默认 8）达到后停止 flush → 第 N 条与末端 finalize 间出现
接近整段生成时长的秒级空档 → 本用例必须红（RED）。改码后（阈值=放宽节奏、
永不停流）转绿（GREEN）。

时间墙：`session/conftest.py`（单例 ≤30s / 整轮 ≤120s，代码级 Timer）。
"""

from __future__ import annotations

import os
import sys
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_ARMS_DIR = os.path.join(_MODULE_DIR, "arms")
for _path in (_HERE, _MODULE_DIR, _AEP_DIR, _ARMS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelCancelled, ModelResponse  # noqa: E402
from test_a1_model import (  # noqa: E402
    _create, _make_runtime, _prompt, _stop_runtime, _wait_terminal,
)


class _TimestampingPort(FakeEventPort):
    """在 append 落账同步点记录 ``time.monotonic()``，供测量相邻 delta 落账间隔。"""

    def __init__(self) -> None:
        super().__init__()
        self.mono_by_event_id: dict[str, float] = {}

    def append(self, env):
        result = super().append(env)
        if not result.deduped:
            self.mono_by_event_id[result.event_id] = time.monotonic()
        return result


class _TimedDualDeltaRunner:
    """先按固定间隔逐片吐 reasoning，再逐片吐 text（零网络、可取消）。"""

    stream = True

    def __init__(self, reasoning_pieces, text_pieces, interval_s: float = 0.01):
        self._reasoning = list(reasoning_pieces)
        self._text = list(text_pieces)
        self._interval = float(interval_s)

    def status(self):
        return {"mode": "active", "blocked_reason": None, "stream": True}

    def chat(self, messages, *, tools=None, tool_choice=None, cancel=None,
             on_delta=None, on_reasoning=None):
        started = time.monotonic()
        for piece in self._reasoning:
            time.sleep(self._interval)
            if cancel is not None and cancel.is_set():
                raise ModelCancelled(0, None)
            if on_reasoning is not None:
                on_reasoning(piece)
        for piece in self._text:
            time.sleep(self._interval)
            if cancel is not None and cancel.is_set():
                raise ModelCancelled(0, None)
            if on_delta is not None:
                on_delta(piece)
        text = "".join(self._text)
        return ModelResponse(
            text=text, tool_calls=[],
            usage={"prompt_tokens": 1, "completion_tokens": len(text),
                   "total_tokens": 1 + len(text)},
            latency_ms=int((time.monotonic() - started) * 1000), http_status=200,
            model="deepseek-flash", ttft_ms=0, stream=True,
            chunks=len(self._reasoning) + len(self._text))


def _run_timed_turn(runner, delta_cfg):
    port = _TimestampingPort()
    rt = _make_runtime(runner=runner, event_port=port, delta_sink=True,
                       delta_cfg=delta_cfg)
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "stream this")[0] == 202
        assert _wait_terminal(rt, sid)
        return port.events_for(sid), dict(port.mono_by_event_id)
    finally:
        _stop_runtime(rt)


def _max_gap_ms(rows, event_type, mono, label):
    deltas = [r for r in rows if r["type"] == event_type]
    assert len(deltas) >= 2, f"{label}: 期望 >=2 条 {event_type}，实际 {len(deltas)}"
    times = [mono[r["event_id"]] for r in deltas]
    gaps = [(b - a) * 1000.0 for a, b in zip(times, times[1:])]
    idx = max(range(len(gaps)), key=lambda i: gaps[i])
    return gaps[idx], idx, len(deltas)


@pytest.mark.parametrize("max_flush_ms", [60, 250], ids=["cap60", "cap250"])
def test_delta_stream_never_stalls_after_row_budget(max_flush_ms):
    """行预算达到后不得停流：相邻落账间隔 ≤ max_flush_ms + 100ms，且全文完整。"""
    reasoning_pieces = ["R"] * 80
    text_pieces = ["T"] * 80
    runner = _TimedDualDeltaRunner(reasoning_pieces, text_pieces, interval_s=0.01)
    rows, mono = _run_timed_turn(runner, delta_cfg={
        "start_ms": 0, "start_chars": 1,
        "flush_ms": 10, "flush_chars": 0, "flush_bytes": 0,
        "max_delta_rows": 8, "max_flush_ms": max_flush_ms,
    })

    budget_ms = max_flush_ms + 100.0
    for event_type, full in (("part.reasoning.delta", "".join(reasoning_pieces)),
                             ("part.text.delta", "".join(text_pieces))):
        gap, idx, n = _max_gap_ms(rows, event_type, mono, event_type)
        assert gap <= budget_ms, (
            f"{event_type}: 相邻落账最大间隔 {gap:.1f}ms > {budget_ms:.0f}ms"
            f"（第 {idx}->{idx + 1} 条 / 共 {n} 条；停流后整段 finalize 的表现）")

    r_ended = [r for r in rows if r["type"] == "part.reasoning.ended"][0]
    t_ended = [r for r in rows if r["type"] == "part.text.ended"][0]
    r_sum = "".join(r["data"]["text"] for r in rows
                    if r["type"] == "part.reasoning.delta")
    t_sum = "".join(r["data"]["text"] for r in rows
                    if r["type"] == "part.text.delta")
    assert r_ended["data"]["text"] == r_sum == "".join(reasoning_pieces)
    assert t_ended["data"]["text"] == t_sum == "".join(text_pieces)
    assert r_ended["data"]["chunks"] == len(
        [r for r in rows if r["type"] == "part.reasoning.delta"])
    assert t_ended["data"]["chunks"] == len(
        [r for r in rows if r["type"] == "part.text.delta"])
