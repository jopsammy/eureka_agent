# -*- coding: utf-8 -*-
"""批③ 活动链（activity_epoch）上下级联动 —— 红先证。

对端 = 确定性机制（`execution.py::_model_chat` 的 on_activity 接线、`builtin_tools.py::
await_child_terminal` 的父活动续命 + `_apply_parent_activity`）。无真实 provider / 无网络 /
单案 ≤30s（conftest 代码级墙）。只写测试，不改产品代码。

冻结接口（批③产品侧按此实现）：
  B(接线) / E：
    - `_model_chat` 的 on_activity 除刷 last_progress_mono 外，还 `activity_epoch += 1`。
    - `builtin_tools.await_child_terminal(..., parent=None)`：每轮读 child
      `frame["activity_epoch"]`；严格大于「本轮已见值」且 child resident 时刷新父
      `last_progress_mono` 且 `activity_epoch += 1`；相等完全 no-op；进入/退出记 SU-01
      task 等待并累计到 `parent.task_wait_accum_s`。
    - 模块级 `builtin_tools._apply_parent_activity(parent)`：对已判定前进的父 O(1) 刷新。

红先证（当前产品：on_activity 不加 epoch、await_child_terminal 无 parent 形参、
无 _apply_parent_activity）：AttributeError / TypeError / epoch 停 0 —— 功能缺口。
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
for _path in (_HERE, _MODULE_DIR, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import builtin_tools  # noqa: E402
from builtin_tools import await_child_terminal  # noqa: E402
from model_runner import ModelResponse  # noqa: E402


# ============================================================ test-1 fakes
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


def _model_chat_service(runner):
    from config import ExecConfig
    from controller import AepController
    from execution import ExecutionService
    from fake_event_port import FakeEventPort
    from pool import Pool, PoolConfig

    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "inst-epoch",
    })
    return ExecutionService(port=port, pool=pool, controller=controller,
                            config=config, runner=runner, delta_sink=True)


def _msg():
    return [{"role": "user", "content": "go"}]


# ============================================================ test-2~5 fakes
def _suspend_begin(sess, kind: str) -> None:
    """冻结 D 语义（fake service 版）：depth 0→1 置 kind/起点/liveness，depth+1。"""
    if getattr(sess, "suspend_depth", 0) == 0:
        sess.suspend_kind = kind
        sess.suspend_started_mono = time.monotonic()
        sess.liveness_state = "suspended"
    sess.suspend_depth = getattr(sess, "suspend_depth", 0) + 1


def _suspend_end(sess, kind: str) -> None:
    """冻结 D 语义（fake service 版）：depth-1；到 0 累计到 task_wait/suspend_accum 并清空。"""
    sess.suspend_depth = max(0, getattr(sess, "suspend_depth", 1) - 1)
    if sess.suspend_depth == 0:
        dur = max(0.0, time.monotonic() - getattr(sess, "suspend_started_mono", 0.0))
        if kind == "SU-01":
            sess.task_wait_accum_s = getattr(sess, "task_wait_accum_s", 0.0) + dur
        else:
            sess.suspend_accum_s = getattr(sess, "suspend_accum_s", 0.0) + dur
        sess.suspend_kind = None
        sess.suspend_started_mono = 0.0
        sess.liveness_state = "active"


class _FakeChildService:
    """最小 child service：按序列吐 state 帧；可配 resident；提供 messages / suspend。"""

    def __init__(self, frames, *, resident: bool = True, text: str = "final") -> None:
        self._frames = list(frames)
        self._i = 0
        self._resident = resident
        self._text = text

    def state(self, child_sid: str) -> dict:
        if self._i < len(self._frames):
            frame = self._frames[self._i]
            self._i += 1
        else:
            frame = self._frames[-1]  # 耗尽后保持最后一帧（防 StopIteration）
        return dict(frame)

    def is_resident(self, child_sid: str) -> bool:
        return self._resident

    def messages(self, *, session_id, after_seq: int = -1, limit: int = 200) -> dict:
        return {"messages": [{"role": "assistant",
                              "parts": [{"type": "text", "data": {"text": self._text}}]}],
                "next_cursor": None}

    def _suspend_begin(self, sess, kind: str) -> None:
        _suspend_begin(sess, kind)

    def _suspend_end(self, sess, kind: str) -> None:
        _suspend_end(sess, kind)


def _parent():
    """父会话替身：含 lock / 活动时间戳 / activity_epoch / suspend 字段。"""
    return SimpleNamespace(
        lock=threading.RLock(),
        last_progress_mono=0.0,
        activity_epoch=0,
        suspend_kind=None,
        suspend_started_mono=0.0,
        suspend_depth=0,
        suspend_accum_s=0.0,
        task_wait_accum_s=0.0,
        liveness_state="active",
    )


def _nonterminal(epoch: int) -> dict:
    return {"session_id": "c", "state": "busy", "activity_epoch": epoch}


def _terminal(epoch: int = 5) -> dict:
    return {"session_id": "c", "state": "terminal", "terminal_reason": "completed",
            "activity_epoch": epoch, "seq": 99}


# ============================================================ tests
def test_on_activity_increments_epoch() -> None:
    """on_activity 接线：_model_chat 刷 last_progress 且 activity_epoch≥1。"""
    from ids import new_message_id, new_session_id

    runner = _ToolCallsOnlyRunner()
    service = _model_chat_service(runner)
    sid = new_session_id()
    status, _frame = service.create_session(
        {"session_id": sid, "agent": "eureka",
         "model": {"provider": "deepseek", "model_id": "deepseek-flash"}})
    assert status in (200, 201), status
    sess = service._get(sid)
    sess.last_progress_mono = 0.0
    sess.activity_epoch = 0

    service._model_chat(sess, new_message_id(), _msg(), None)
    assert runner.saw_on_activity, "tool_calls-only 流未触发 on_activity 接线"
    assert sess.last_progress_mono > 0.0, "on_activity 未刷新 last_progress_mono"
    assert sess.activity_epoch >= 1, "on_activity 未递增 activity_epoch（RED）"


def test_child_epoch_linkage_idempotent() -> None:
    """child 连续 3 次同 epoch=5 → 父只 +1（不是 3）：基线取父初始 epoch，local seen 去重。"""
    service = _FakeChildService([_nonterminal(5), _nonterminal(5),
                                 _nonterminal(5), _terminal(5)])
    parent = _parent()
    result = await_child_terminal(service, "c", halt=None, parent=parent, timeout_s=1.0)
    assert result.get("ok") is True, result
    assert parent.activity_epoch == 1, f"父子链应只 +1，实际 {parent.activity_epoch}"


def test_idle_child_does_not_renew_parent() -> None:
    """恒 idle 且 epoch=0 → 不为父续命（epoch 相等即 no-op）。"""
    service = _FakeChildService([{"session_id": "c", "state": "idle", "activity_epoch": 0}])
    parent = _parent()
    result = await_child_terminal(service, "c", halt=None, parent=parent, timeout_s=0.15)
    assert result.get("ok") is False, result
    assert parent.activity_epoch == 0
    assert parent.last_progress_mono == 0.0


def test_rebuilt_child_epoch_not_baseline() -> None:
    """重建态 child（is_resident=False）不得作基线续命父，即便 epoch=5。"""
    service = _FakeChildService([_nonterminal(5), _terminal(5)], resident=False)
    parent = _parent()
    result = await_child_terminal(service, "c", halt=None, parent=parent, timeout_s=1.0)
    assert result.get("ok") is True, result
    assert parent.activity_epoch == 0, "重建态不得续命父（RED）"


def test_task_wait_accum_recorded() -> None:
    """await_child_terminal 等待期记 SU-01 → 退出结算到 parent.task_wait_accum_s。"""
    service = _FakeChildService([{"session_id": "c", "state": "idle", "activity_epoch": 0}])
    parent = _parent()
    await_child_terminal(service, "c", halt=None, parent=parent, timeout_s=0.15)
    assert parent.task_wait_accum_s >= 0.1, parent.task_wait_accum_s


def test_depth_linear_single_hop() -> None:
    """_apply_parent_activity 每父每活动至多 +1；D=3 层各调一次 → 各为 1（O(D)，非指数）。"""
    assert hasattr(builtin_tools, "_apply_parent_activity"), \
        "builtin_tools 缺少 _apply_parent_activity（RED）"
    layers = [_parent() for _ in range(3)]
    for p in layers:
        builtin_tools._apply_parent_activity(p)
    for p in layers:
        assert p.activity_epoch == 1, p.activity_epoch
        assert p.last_progress_mono > 0.0

    fresh = _parent()
    assert fresh.activity_epoch == 0
    builtin_tools._apply_parent_activity(fresh)
    assert fresh.activity_epoch == 1


# ============================================== C4：600s 总时长 → 无进展窗口 + 硬顶
class _ProgressingSeqService:
    """seq 依真实时间递增；持续 ``duration_s`` 后停止递增（保持终值）。

    仅提供 ``state``（无 is_resident / messages）：父联动不参与，只验 C4 窗口语义。
    """

    def __init__(self, *, duration_s: float = 0.3, step_s: float = 0.05) -> None:
        self._t0 = time.monotonic()
        self._duration = duration_s
        self._step = step_s

    def state(self, child_sid: str) -> dict:
        elapsed = time.monotonic() - self._t0
        frozen = min(elapsed, self._duration)
        return {"session_id": child_sid, "state": "busy",
                "seq": int(frozen / self._step) + 1}


class _ConstantSeqService:
    """seq 恒定的 busy 帧：永远无进展 → 无进展窗口耗尽即超时。"""

    def __init__(self, seq: int = 7) -> None:
        self._seq = seq

    def state(self, child_sid: str) -> dict:
        return {"session_id": child_sid, "state": "busy", "seq": self._seq}


def test_progress_resets_idle_window_then_times_out() -> None:
    """C4 红先证：seq 持续前进 0.3s，timeout_s=0.15 不应在 0.15s 即超时。

    旧行为（无条件总时长墙）会在 ~0.15s 返回 task_timeout（elapsed<0.3 → 红）；
    新行为在 0.3s 内每轮进展都重置窗口，停止前进后再 0.15s 才超时（elapsed>0.3 → 绿）。
    """
    t0 = time.monotonic()
    service = _ProgressingSeqService(duration_s=0.3, step_s=0.05)
    result = await_child_terminal(service, "c", halt=None, timeout_s=0.15)
    elapsed = time.monotonic() - t0

    assert result.get("ok") is False, result
    assert result.get("error_code") == "task_timeout", result
    assert elapsed > 0.3, f"进展期间不应超时（无进展窗口应被续），实际 {elapsed:.3f}s"
    assert elapsed < 5.0, f"超时边界失控，实际 {elapsed:.3f}s"


def test_constant_seq_idle_still_times_out() -> None:
    """反向 guard：seq 恒定（无进展）→ timeout_s=0.15 必超时，且耗时≈窗口。"""
    t0 = time.monotonic()
    service = _ConstantSeqService(seq=7)
    result = await_child_terminal(service, "c", halt=None, timeout_s=0.15)
    elapsed = time.monotonic() - t0

    assert result.get("ok") is False, result
    assert result.get("error_code") == "task_timeout", result
    assert elapsed >= 0.13, f"无进展窗口未耗尽就超时，实际 {elapsed:.3f}s"
    assert elapsed < 5.0, f"超时边界失控，实际 {elapsed:.3f}s"
