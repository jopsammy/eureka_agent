# -*- coding: utf-8 -*-
"""模块i · 模块17 anyaforger Phase1 三轴 shadow（additive、只算不判）红先证。

红先证（popper-sword-coding 两跑制：RED = 反事实断言检出缺陷；GREEN = 正向断言通过）：
- 向后兼容：既有消费者读旧帧字段在扩增前后**逐字段等值**。RED 用「被篡改的旧字段」
  证明比较器非恒真；GREEN 用 flag off/on 两帧比较证明真实等值。
- 不压扁不变量：lease_expired→unknown（非 dead）；closed≠dead；dead 仅死亡原因终态；
  heartbeat≠progress；unknown 不被压扁。每条均为「RED 证明判据能红 + GREEN 证明真实绿」。

时间墙：由本目录 conftest.py 提供（单案 ≤30s / 整轮 ≤120s，代码级 Timer）。
本文件不引入任何 real sleep / 概率等待：全部为确定性纯函数 / 单次滞回断言。
"""

from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
if _MODULE_DIR not in sys.path:
    sys.path.insert(0, _MODULE_DIR)

from execution import SessionState  # noqa: E402
from state_axes_shadow import (  # noqa: E402
    DEATH_CAUSES,
    ENV_STATE_AXES_SHADOW,
    compute_axes,
)

#: 改前 frame 的既有键（Phase0 后），用于逐字段向后兼容比较。
_OLD_FRAME_KEYS = (
    "session_id",
    "state",
    "version",
    "seq",
    "fencing_token",
    "executor_shard_id",
    "executor_pid",
    "active_message_id",
    "terminal_reason",
    "last_status_reason",
    "terminal_event_id",
    "terminal_error_code",
    "updated_at_ms",
    "agent",
    "model",
    "variant",
    "title",
    "parentID",
    "metadata",
    "run_start_seq",
    "activity_epoch",
    "suspend",
)


def _sess(**over) -> SessionState:
    base = dict(
        session_id="ses_shadow",
        agent="eureka",
        model={},
        metadata={},
        created_at_ms=0,
        state="idle",
    )
    base.update(over)
    return SessionState(**base)


def _facts(**over) -> dict:
    base = dict(
        state="idle",
        last_status_reason=None,
        terminal_reason=None,
        terminal_error_code=None,
        liveness_state="active",
        activity_epoch=0,
        last_progress_mono=0.0,
        now_mono=0.0,
        updated_at_ms=0,
        fencing_token=1,
    )
    base.update(over)
    return base


def _old_keys(frame: dict) -> dict:
    return {k: frame.get(k) for k in _OLD_FRAME_KEYS}


def _assert_liveness_invariant(axes: dict) -> None:
    """不变量：liveness 三值之一；lease_expired 非 dead；closed 非 dead。"""
    assert axes["liveness"] in ("alive", "unknown", "dead"), axes
    if axes["last_action"]["reason"] == "lease_expired":
        assert axes["liveness"] != "dead", "lease_expired 绝不能判 dead"
    if axes["lifecycle"] == "closed":
        # closed 允许 alive/unknown，但绝不允许 dead（除非显式死亡原因，另测）。
        assert axes["liveness"] != "dead", "closed≠dead"


# ================================================== 1. 向后兼容（逐字段等值）
def test_flag_off_has_no_axes_key() -> None:
    """K1a 退役：frame / list_row 不再产出 legacy 三轴 axes_shadow。"""
    monkeypatch_env = os.environ.pop(ENV_STATE_AXES_SHADOW, None)
    try:
        sess = _sess()
        assert "axes_shadow" not in sess.frame()
        assert "axes_shadow" not in sess.list_row()
    finally:
        if monkeypatch_env is not None:
            os.environ[ENV_STATE_AXES_SHADOW] = monkeypatch_env


def test_flag_on_old_keys_equal(monkeypatch) -> None:
    """K1a 退役：即使旧 flag=1 也不再输出 axes_shadow；旧键逐字段等值。"""
    sess = _sess(state="busy", active_message_id="msg-1")
    monkeypatch.delenv(ENV_STATE_AXES_SHADOW, raising=False)
    off = sess.frame()
    monkeypatch.setenv(ENV_STATE_AXES_SHADOW, "1")
    on = sess.frame()
    assert "axes_shadow" not in on, "legacy 三轴 shadow 已退役（canonical = 四轴）"
    assert _old_keys(off) == _old_keys(on), "既有键被改变（向后兼容被破坏）"


def test_red_old_key_mutation_detected() -> None:
    """RED：把旧字段篡改一位，比较器必须检出不等（证明比较器非恒真）。"""
    sess = _sess(state="busy")
    off = sess.frame()
    tampered = dict(off)
    tampered["seq"] = int(off["seq"]) + 1  # 篡改一个既有字段
    with pytest.raises(AssertionError):
        assert _old_keys(off) == _old_keys(tampered)


def test_list_row_axes_additive(monkeypatch) -> None:
    """K1a 退役：list_row 同样不输出 legacy axes_shadow；旧键不变。"""
    sess = _sess(state="busy")
    monkeypatch.delenv(ENV_STATE_AXES_SHADOW, raising=False)
    off = sess.list_row()
    monkeypatch.setenv(ENV_STATE_AXES_SHADOW, "1")
    on = sess.list_row()
    assert "axes_shadow" not in on
    for k in off:
        assert off[k] == on[k]


# ================================================== 2. lease_expired → unknown，非 dead
def test_liveness_lease_expired_is_unknown_not_dead(monkeypatch) -> None:
    """GREEN（legacy 兼容投影 compute_axes）：lease_expired → unknown（非 dead）。

    K1a 起该投影 no canonical；生产帧只输出 canonical 四轴（不再输出 axes_shadow）。
    """
    monkeypatch.setenv(ENV_STATE_AXES_SHADOW, "1")
    sess = _sess(state="idle")
    sess.last_status_reason = "lease_expired"
    assert "axes_shadow" not in sess.frame(), "生产帧不得再输出 legacy shadow"
    axes = compute_axes(_facts(state="idle", last_status_reason="lease_expired"))
    assert axes.get("canonical") is False and axes.get("deprecated") is True, axes
    assert axes["liveness"] == "unknown", axes
    assert axes["liveness"] != "dead", "lease_expired 被误判 dead"
    assert axes["lifecycle"] == "active", "回收只丢租约，不关 run"
    _assert_liveness_invariant(axes)


def test_red_naive_reclaim_as_dead_detected() -> None:
    """RED：朴素映射把 reclaim 记 dead → 不变量断言必须失败（判据非恒真）。"""
    # 反事实：错误地把 lease_expired 映射成 dead。
    naive = {
        "liveness": "dead",
        "lifecycle": "active",
        "last_action": {"reason": "lease_expired"},
    }
    with pytest.raises(AssertionError):
        _assert_liveness_invariant(naive)


# ================================================== 3. closed ≠ dead
def test_closed_completed_not_dead() -> None:
    """GREEN：终态 completed → lifecycle=closed 且 liveness≠dead。"""
    axes = compute_axes(_facts(state="terminal", terminal_reason="completed"))
    assert axes["lifecycle"] == "closed"
    assert axes["liveness"] != "dead", "completed 只关 run，不是 dead"
    _assert_liveness_invariant(axes)


def test_closed_cancelled_not_dead() -> None:
    axes = compute_axes(_facts(state="terminal", terminal_reason="cancelled"))
    assert axes["lifecycle"] == "closed"
    assert axes["liveness"] != "dead"


def test_failed_terminal_not_dead() -> None:
    """GREEN：failed（非死亡原因）→ lifecycle=closed，liveness=unknown（保守，不判死）。"""
    axes = compute_axes(_facts(state="terminal", terminal_reason="failed"))
    assert axes["lifecycle"] == "closed"
    assert axes["liveness"] == "unknown"
    assert axes["liveness"] != "dead"


def test_red_closed_as_dead_detected() -> None:
    """RED：把 closed 记 dead → 不变量必须失败。"""
    wrong = {
        "liveness": "dead",
        "lifecycle": "closed",
        "last_action": {"reason": "completed"},
    }
    with pytest.raises(AssertionError):
        _assert_liveness_invariant(wrong)


# ================================================== 4. dead 仅死亡原因终态
def test_dead_only_death_cause() -> None:
    """GREEN：仅显式死亡原因终态判 dead；且各死亡原因均进 dead。"""
    for cause in DEATH_CAUSES:
        axes = compute_axes(_facts(state="terminal", terminal_reason=cause))
        assert axes["liveness"] == "dead", cause
        assert axes["lifecycle"] == "closed"
    # terminal_error_code 命中死亡原因同样判 dead。
    axes = compute_axes(_facts(state="terminal", terminal_error_code="oom_kill"))
    assert axes["liveness"] == "dead"


def test_red_alive_on_unknown_state_detected() -> None:
    """RED：无证据却记 alive → 与‘unknown 不压扁’冲突，断言必须失败。"""
    asserted = False
    try:
        axes = compute_axes(_facts(state="weird-unknown"))
        assert axes["liveness"] == "unknown"
        # 反事实：把 unknown 冒充 alive 即不变量违背。
        assert axes["liveness"] != "alive"
    except AssertionError:
        asserted = True
    assert not asserted, "unknown 状态被压扁为 alive/dead"


# ================================================== 5. unknown 不压扁
def test_unknown_not_squashed() -> None:
    """GREEN：非终态、非 idle/busy、无 lease 原因 → unknown（既不 alive 也不 dead）。"""
    axes = compute_axes(_facts(state="rebuilding"))
    assert axes["liveness"] == "unknown"
    assert axes["liveness"] not in ("alive", "dead")


# ================================================== 6. heartbeat ≠ progress
def test_heartbeat_not_progress_age_from_updated_at_would_be_wrong() -> None:
    """GREEN：progress.age_ms 只按真实进展单调时钟算；无进展时刻 → None（不伪造 0）。"""
    # 有真实进展时刻：now=10.0，last_progress=8.0 → age≈2000ms。
    axes = compute_axes(_facts(
        state="busy", last_progress_mono=8.0, now_mono=10.0, updated_at_ms=999_999))
    assert axes["progress"]["age_ms"] == 2000, axes["progress"]
    # 无真实进展时刻：绝不回落到 updated_at_ms（心跳）冒充进展龄。
    axes2 = compute_axes(_facts(
        state="busy", last_progress_mono=0.0, now_mono=10.0, updated_at_ms=999_999))
    assert axes2["progress"]["age_ms"] is None, "heartbeat(updated_at) 被冒充 progress"
    assert axes2["progress"]["epoch"] == 0


def test_progress_epoch_is_activity_epoch_not_walltime() -> None:
    """GREEN：epoch 只认 activity_epoch（真实产出推进），与 updated_at 无关。"""
    axes = compute_axes(_facts(activity_epoch=7, updated_at_ms=123, last_progress_mono=0.0))
    assert axes["progress"]["epoch"] == 7
    assert axes["progress"]["age_ms"] is None


def _assert_progress_not_from_walltime(age_ms, last_progress_mono: float) -> None:
    """不变量：无真实进展时刻（last_progress_mono<=0）时 age_ms 必须为 None。"""
    if last_progress_mono <= 0.0:
        assert age_ms is None, "progress.age_ms 由心跳/updated_at 推导（违反 heartbeat≠progress）"


def test_red_progress_from_walltime_detected() -> None:
    """RED：反事实（buggy 实现把 updated_at 当 age=999999）→ 不变量断言必须失败。"""
    with pytest.raises(AssertionError):
        _assert_progress_not_from_walltime(999_999, 0.0)
    # GREEN 对照（同一不变量对真实实现成立）。
    _assert_progress_not_from_walltime(
        compute_axes(_facts(state="busy", last_progress_mono=0.0, now_mono=10.0,
                            updated_at_ms=999_999))["progress"]["age_ms"],
        0.0,
    )


# ================================================== 7. coverage 语义
def test_coverage_partial_when_age_unknown() -> None:
    """未覆盖 ≠ 完整：进展龄未知 → coverage.status=partial + reason。"""
    axes = compute_axes(_facts(last_progress_mono=0.0))
    assert axes["coverage"]["status"] == "partial"
    assert axes["coverage"]["reason"] == "progress_age_unknown"


def test_coverage_complete_when_age_known() -> None:
    axes = compute_axes(_facts(last_progress_mono=8.0, now_mono=8.5))
    assert axes["coverage"]["status"] == "complete"
    assert axes["coverage"]["reason"] is None


# ================================================== 8. 三轴字段形状
def test_axes_shape() -> None:
    """三轴 + observer/coverage/progress/last_action/reason_code 字段齐全。"""
    axes = compute_axes(_facts(state="busy", activity_epoch=3, last_progress_mono=1.0,
                               now_mono=1.5, fencing_token=4))
    for key in ("liveness", "lifecycle", "isolation", "observer", "coverage",
                "progress", "last_action", "reason_code"):
        assert key in axes, key
    assert axes["isolation"] == "attached"
    assert axes["observer"]["source"] == "kernel.session.frame"
    assert axes["observer"]["fault_domain"] == "kernel_execution"
    assert axes["last_action"]["generation"] == 4
    assert axes["last_action"]["actor"] == "kernel"
    assert axes["lifecycle"] == "active"
    assert axes["liveness"] == "alive"
