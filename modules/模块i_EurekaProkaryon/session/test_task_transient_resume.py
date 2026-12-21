"""B（瞬态续推）+ A（6h 硬顶 / 兜底可续接）红先证 → 绿。

背景（2026-12-11 人类活测事故）：
- A 组中层被 `max_total=3600s` 总时长硬顶在活跃 `reasoning.delta` 中砍死；
- B 组中层被 `model_stream_incomplete`（已输出 reasoning 后流截断）判死且不重试。

裁决：
- A：硬顶 3600s→6h(21600s)；兜底触发时给父 agent 明确提示「可同一 task_id 续接」。
- B：父 task 对 child 瞬态终态（model_stream_incomplete/timeout/network…）自动 re-prompt
  同一 child 续推（历史保留，有限次），而非直接 task_failed。

红先证说明：`test_transient_failure_resumes_child` 在**改前**（无 B 逻辑时）child 终态即
`_child_terminal_failure` → `ok=False`，断言 `ok is True` 会失败（红）；加 B 逻辑后转绿。
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402
from builtin_tools import await_child_terminal  # noqa: E402


class _SeqService:
    """按序返回终态帧；``prompt`` 推进到下一帧。合成分支/续推/有界三态。"""

    def __init__(self, terminals: list[dict]) -> None:
        self._terminals = list(terminals)
        self._idx = 0
        self.prompted = 0

    def _cur(self) -> dict:
        return self._terminals[min(self._idx, len(self._terminals) - 1)]

    def state(self, child_sid: str) -> dict:
        return dict(self._cur())

    def prompt(self, child_sid: str, payload: dict) -> None:
        self.prompted += 1
        if self._idx < len(self._terminals) - 1:
            self._idx += 1

    def messages(self, **kw) -> dict:
        if self._cur().get("terminal_reason") == "completed":
            return {"messages": [{"role": "assistant",
                                  "parts": [{"type": "text", "data": {"text": "DONE"}}]}]}
        return {"messages": []}

    def fetch_events(self, *, session_id=None, after_seq=-1, **kw) -> list[dict]:
        f = self._cur()
        return [{"seq": f.get("seq", 1), "type": "session.terminal",
                 "data": {"error_code": f.get("terminal_error_code")}}]


def _failed(seq: int, code: str) -> dict:
    return {"session_id": "ses_c", "state": "terminal", "seq": seq,
            "terminal_reason": "failed", "terminal_error_code": code}


def _completed(seq: int) -> dict:
    return {"session_id": "ses_c", "state": "terminal", "seq": seq,
            "terminal_reason": "completed", "terminal_error_code": None}


def test_transient_failure_resumes_child():
    """B：child 瞬态终态(model_stream_incomplete) → 父自动 re-prompt 同 child → 续推至 completed。"""
    svc = _SeqService([_failed(10, "model_stream_incomplete"), _completed(12)])
    result = await_child_terminal(svc, "ses_c", halt=None, name="task",
                                  subagent_type="general", timeout_s=5.0)
    assert result["ok"] is True, result
    assert result["content"]["text"] == "DONE"
    assert svc.prompted == 1, svc.prompted


def test_non_transient_failure_not_resumed():
    """B：非瞬态终态(model_content_filtered) → 不续推，直接 task_failed。"""
    svc = _SeqService([_failed(10, "model_content_filtered")])
    result = await_child_terminal(svc, "ses_c", halt=None, name="task",
                                  subagent_type="general", timeout_s=5.0)
    assert result["ok"] is False, result
    assert result["error_code"] == "task_failed", result
    assert result["content"]["error_code"] == "model_content_filtered", result
    assert svc.prompted == 0, svc.prompted


def test_transient_resume_bounded():
    """B：持续瞬态失败 → 续推有界（_TASK_TRANSIENT_RESUME_MAX 次）后 task_failed，不无限。"""
    svc = _SeqService([_failed(10, "model_stream_incomplete")] * 8)
    result = await_child_terminal(svc, "ses_c", halt=None, name="task",
                                  subagent_type="general", timeout_s=5.0)
    assert result["ok"] is False, result
    assert result["error_code"] == "task_failed", result
    assert svc.prompted == builtin_tools._TASK_TRANSIENT_RESUME_MAX, svc.prompted


def test_max_total_default_is_6h():
    """A：总时长硬顶默认拉到 6h。"""
    assert builtin_tools.DEFAULT_TASK_TIMEOUT_MAX_S == 21600.0


class _ProgressingBusy:
    """永远 busy 且 seq 持续前进 → 无进展窗口不断重置，只有 max_total 总时长会触发。"""

    def __init__(self) -> None:
        self._seq = 0

    def state(self, child_sid: str) -> dict:
        self._seq += 1
        return {"session_id": child_sid, "state": "busy", "seq": self._seq}

    def fetch_events(self, *, session_id=None, after_seq=-1, **kw) -> list[dict]:
        return []


def test_max_total_backstop_message_offers_resume():
    """A：总时长硬顶触发时，结果明确提示父 agent 可用同一 task_id 续接（非终态死亡）。"""
    old = os.environ.get("EUREKA_TASK_TIMEOUT_MAX_S")
    os.environ["EUREKA_TASK_TIMEOUT_MAX_S"] = "0.15"
    try:
        svc = _ProgressingBusy()
        result = await_child_terminal(svc, "ses_c", halt=None, name="task",
                                      subagent_type="general", timeout_s=0.1)
    finally:
        if old is None:
            os.environ.pop("EUREKA_TASK_TIMEOUT_MAX_S", None)
        else:
            os.environ["EUREKA_TASK_TIMEOUT_MAX_S"] = old
    assert result["ok"] is False, result
    assert result["error_code"] == "task_timeout", result
    detail = result["content"]["detail"]
    assert "续接" in detail and "task_id=ses_c" in detail, detail
    assert result["content"]["child_session_id"] == "ses_c", result


# ======================================================================
# C（2026-12-12）：瞬态自动续推覆盖**内核可用性码**（TX_UNAVAILABLE /
# EUREKA_NOT_READY）。背景：child 被瞬态 EUREKA_NOT_READY 砍断，写
# session.terminal{failed, TX_UNAVAILABLE, source_code=EUREKA_NOT_READY}，
# 旧码表不含 → 直接 task_failed（父误判零产出、重开新 child）。
# 红先证：改前 TX_UNAVAILABLE 不在码表 → 不续推 → ok=False（红）；
# 加码后自动续推 → completed（绿）。
# ======================================================================


class _DetailsSeqService(_SeqService):
    """同 _SeqService，但 terminal 事件带 error_details.source_code。"""

    def __init__(self, terminals: list[dict], source_code: str | None) -> None:
        super().__init__(terminals)
        self._source = source_code

    def fetch_events(self, *, session_id=None, after_seq=-1, **kw) -> list[dict]:
        f = self._cur()
        return [{"seq": f.get("seq", 1), "type": "session.terminal",
                 "data": {"error_code": f.get("terminal_error_code"),
                          "error_details": ({"source_code": self._source}
                                            if self._source is not None else None)}}]


def test_kernel_unavailable_tx_code_resumes():
    """(a) child 终态 TX_UNAVAILABLE → 父自动 re-prompt 同 child → 续推至 completed。"""
    svc = _SeqService([_failed(10, "TX_UNAVAILABLE"), _completed(12)])
    result = await_child_terminal(svc, "ses_c", halt=None, name="task",
                                  subagent_type="general", timeout_s=5.0)
    assert result["ok"] is True, result
    assert result["content"]["text"] == "DONE"
    assert svc.prompted == 1, svc.prompted


def test_kernel_not_ready_source_code_resumes():
    """(b) frame error_code=TX_UNAVAILABLE 且事件 error_details.source_code=EUREKA_NOT_READY → 续推。"""
    svc = _DetailsSeqService([_failed(10, "TX_UNAVAILABLE"), _completed(12)],
                             source_code="EUREKA_NOT_READY")
    result = await_child_terminal(svc, "ses_c", halt=None, name="task",
                                  subagent_type="general", timeout_s=5.0)
    assert result["ok"] is True, result
    assert result["content"]["text"] == "DONE"
    assert svc.prompted == 1, svc.prompted


def test_stop_timeout_code_still_not_resumed():
    """(c) 对照：TX_STOP_TIMEOUT 不在码表 → 不续推，直接 task_failed。"""
    svc = _SeqService([_failed(10, "TX_STOP_TIMEOUT")])
    result = await_child_terminal(svc, "ses_c", halt=None, name="task",
                                  subagent_type="general", timeout_s=5.0)
    assert result["ok"] is False, result
    assert result["error_code"] == "task_failed", result
    assert result["content"]["error_code"] == "TX_STOP_TIMEOUT", result
    assert svc.prompted == 0, svc.prompted


def test_is_transient_terminal_helper_covers_code_and_source():
    """helper 单元：err_code ∈ 码表 或 error_details.source_code ∈ 内核可用性码 → True。"""
    fn = builtin_tools._is_transient_terminal
    # err_code 命中
    assert fn("TX_UNAVAILABLE", None) is True
    assert fn("EUREKA_NOT_READY", None) is True
    assert fn("model_timeout", None) is True
    # 仅 error_details.source_code 命中（证明该分支非死代码）
    assert fn("some_other_code", {"source_code": "EUREKA_NOT_READY"}) is True
    assert fn("some_other_code", {"source_code": "EUREKA_SHARD_DOWN"}) is True
    # 均不命中
    assert fn("some_other_code", {"source_code": "OTHER"}) is False
    assert fn("some_other_code", None) is False
    assert fn(None, None) is False
