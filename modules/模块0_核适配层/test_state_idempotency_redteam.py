# -*- coding: utf-8 -*-
"""桥 / 核 / 契约层「状态读取与四轴投影」幂等红队测试（R-D + 发散对抗）。

纪律：
- 只读生产代码；本文件是新增红队测试文件，不改任何实现 / 既有测试 / public/**。
- 每条判据带正向 + 反事实（红先证）；GAP 用例保留失败（不 xfail、不删除）。
- 不启停 eureka 实例 / 核 / 桥；不碰真实 DB；全部为纯函数 / 进程内 mock。
- 运行：python -m pytest modules/模块0_核适配层/test_state_idempotency_redteam.py -q

剧本映射：
  R-D01 纯函数幂等 / 入参不变 / 并发 / 无全局脏状态
  R-D02 compat 状态映射、6 轴透传、非法类型 fail-closed
  R-D03 compat body 未知额外键不泄漏（view 校验仍严格）
  R-D04 lifecycle/liveness/suspend_kind/terminal_resumable/resumable 同步四轴
  R-D05 schema 1.4.0 严格校验 / 旧 1.2.0 向后兼容 / $ref 可解析
  R-D06 bridge/activation/schema 三方版本 pin 与 handshake 块
  R-D07 run_start_seq / run_id 关系与跨字段不一致边界
  R-D08 GET /state 重复读幂等 / 不写 / 错误路径稳定
  R-D09 核 execution/router 读面与桥 compat 投影一致
  R-D10 既有失败边界（见报告；本文件不重复跑既有失败套件）
  R-F01 oracle 可分辨（状态 / run 变化必须被检测）
  新增：畸形数值、类型注入、空串、大小写、Unicode、尾随换行、超深未知键
"""
from __future__ import annotations

import asyncio
import copy
import json
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

import pytest

# S7 纪律：导入 public 下的 validate_contract 前禁用字节码写入。
sys.dont_write_bytecode = True

_MODULE_ROOT = Path(__file__).resolve().parent
_MODULES_ROOT = _MODULE_ROOT.parent
_REPO = _MODULES_ROOT.parent
_TERMINAL_SCHEMA_DIR = _REPO / "public" / "schema" / "terminal"
_PRODUCT_SESSION_DIR = _MODULES_ROOT / "模块i_EurekaProkaryon" / "session"
_PRODUCT_AEP_DIR = _MODULES_ROOT / "模块i_EurekaProkaryon" / "aep"

for _path in (
    _MODULES_ROOT,
    _TERMINAL_SCHEMA_DIR,
    _PRODUCT_SESSION_DIR,
    _PRODUCT_AEP_DIR,
):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
import activation as kernel_activation  # noqa: E402
import execution as kernel_execution  # noqa: E402
import router as kernel_router  # noqa: E402
import validate_contract  # noqa: E402

SID = "ses_redteam_state_0000000001"
OTHER_SID = "ses_redteam_state_0000000002"
EVT_ID = "evt_redteam_state_00000001"
TERM_ID = "term_redteam_state_0000001"
TXN_ID = "txn_redteam_state_0000001"
T0 = "2026-12-15T10:00:00.000Z"
T1 = "2026-12-15T10:00:00.010Z"
T2 = "2026-12-15T10:00:00.020Z"
T3 = "2026-12-15T10:00:00.030Z"
DIGEST = "sha256:" + "a" * 16
AXES = ("lifecycle", "liveness", "suspend_kind", "terminal_resumable", "run_id", "resumable")
STABLE_VIEW_KEYS = (
    "schema_version",
    "session_id",
    "state_seq",
    "state",
    "active",
    "active_executor",
    "last_event_seq",
    "last_event_id",
    "terminal",
    "terminal_confirmed",
    "accepted_at",
    "confirmed_at",
    "fencing_token",
    "lease_valid",
    "unavailable_reason",
    "source",
    "stale",
    "run_start_seq",
    "lifecycle",
    "liveness",
    "suspend_kind",
    "terminal_resumable",
    "run_id",
    "resumable",
)


def _schema_doc(name: str) -> dict:
    return json.loads((_TERMINAL_SCHEMA_DIR / name).read_text(encoding="utf-8"))


def _compat_body(state: str = "idle", **over) -> dict:
    body = {
        "session_id": SID,
        "state": state,
        "version": 3,
        "seq": 2,
        "fencing_token": 7,
        "executor_shard_id": "shard_1",
        "executor_pid": 4242,
        "active_message_id": None,
        "terminal_reason": "interrupted" if state == "terminal" else None,
        "terminal_event_id": EVT_ID if state == "terminal" else None,
        "updated_at_ms": 1760000000000,
        "title": None,
        "parentID": None,
    }
    body.update(over)
    return body


def _raw_terminal_event(seq: int = 2, aggregate_id: str = SID) -> dict:
    data = {
        "session_id": aggregate_id,
        "reason": "interrupted",
        "terminal_seq": seq,
        "terminal_id": TERM_ID,
        "fencing_token": 7,
        "interrupt_id": "int_redteam_state_0001",
        "final_message_id": None,
        "failed_shard_id": None,
        "error_code": None,
        "error_details": None,
        "transaction_id": TXN_ID,
        "idempotency_key": "req_redteam_state_0001",
        "cause": "user_cancel",
        "forced": False,
        "scope_kind": "node",
        "scope_digest": DIGEST,
        "cascade_policy": "none",
        "cascade_ordering": "independent",
        "accepted_at": T0,
        "terminal_at": T1,
        "committed_at": T2,
        "confirmed_at": T3,
        "lease_id": "lease_redteam_state_01",
        "executor_shard_id": "shard_1",
    }
    return {
        "event_id": EVT_ID,
        "aggregate_id": aggregate_id,
        "seq": seq,
        "type": "session.terminal",
        "data": data,
        "durable": True,
        "causation_id": "int_redteam_state_0001",
        "correlation_id": "req_redteam_state_0001",
        "fencing_token": 7,
        "schema_version": 1,
        "appended_at_ms": 1760000000000 + seq,
    }


async def _fake_find_terminal_event(session_id: str, seq):
    return _raw_terminal_event(seq=int(seq) if isinstance(seq, int) and seq >= 0 else 2,
                               aggregate_id=session_id)


def _project(body: dict, *, terminal: bool = False) -> dict:
    if terminal:
        with mock.patch.object(kernel, "_tx_find_terminal_event", _fake_find_terminal_event):
            return asyncio.run(kernel._tx_state_from_compat(SID, body))
    return asyncio.run(kernel._tx_state_from_compat(SID, body))


def _idle_view(**over) -> dict:
    return _project(_compat_body("idle", seq=-1, **over))


def _terminal_view(**axes) -> dict:
    return _project(_compat_body("terminal", **axes), terminal=True)


def _strip_observed_at(value):
    """递归去掉读时刻元数据 observed_at（顶层与内嵌 terminal 都是观察时刻）。"""
    if isinstance(value, dict):
        return {key: _strip_observed_at(item) for key, item in value.items() if key != "observed_at"}
    if isinstance(value, list):
        return [_strip_observed_at(item) for item in value]
    return value


def _stable_projection(view: dict) -> dict:
    """去掉读时刻元数据 observed_at；其余稳定状态 / 四轴必须逐字段等价。"""
    return {key: _strip_observed_at(view[key]) for key in STABLE_VIEW_KEYS if key in view}


def _valid_status_terms() -> dict:
    return {
        "terminal": kernel._tx_empty_terminal_view(SID),
    }


def _state_view_for_schema(**over) -> dict:
    base = {
        "schema_version": "1.0.0",
        "session_id": SID,
        "state_seq": 3,
        "state": "idle",
        "active": False,
        "active_executor": None,
        "last_event_seq": 2,
        "last_event_id": None,
        "terminal": kernel._tx_empty_terminal_view(SID),
        "terminal_confirmed": False,
        "accepted_at": None,
        "confirmed_at": None,
        "fencing_token": 7,
        "lease_valid": False,
        "unavailable_reason": None,
        "source": "kernel",
        "stale": False,
        "observed_at": T3,
    }
    base.update(over)
    return base


# ---------------------------------------------------------------------------
# R-D01 纯函数幂等 / 入参不变 / 并发 / 无全局脏状态
# ---------------------------------------------------------------------------


def test_rd01_compat_projection_repeat_idempotent_and_input_immutable() -> None:
    bodies = [
        _compat_body("idle", seq=-1, lifecycle="starting", run_start_seq=3, run_id="rs3"),
        _compat_body("busy", lifecycle="running", liveness="active", run_start_seq=3, run_id="rs3"),
    ]
    for body in bodies:
        original = copy.deepcopy(body)
        views = [_project(body) for _ in range(3)]
        assert _stable_projection(views[0]) == _stable_projection(views[1]) == _stable_projection(views[2])
        assert body == original, "纯投影不得修改入参 body"
        for view in views:
            assert kernel._tx_validate_state_view(view) == []
            assert view["stale"] is False, "不得伪造新鲜度"
            assert kernel._tx_is_ts(view["observed_at"]), "observed_at 必须是合法观察时刻"

    # 红先证：状态 / seq 发生变化时，稳定投影必须能分辨（判据非恒真）。
    left = _idle_view()
    right = _idle_view(version=4)
    assert _stable_projection(left) != _stable_projection(right)


def test_rd01_compat_concurrent_calls_same_body_stable() -> None:
    body = _compat_body("busy", lifecycle="running", liveness="suspended", suspend_kind="question")
    original = copy.deepcopy(body)

    def _call(_index: int) -> dict:
        return _project(body)

    with ThreadPoolExecutor(max_workers=8) as pool:
        views = list(pool.map(_call, range(16)))

    first = _stable_projection(views[0])
    assert all(_stable_projection(view) == first for view in views), "并发同输入输出必须等价"
    assert body == original, "并发调用不得修改共享入参"
    assert all(kernel._tx_validate_state_view(view) == [] for view in views)

    # 反事实：不同输入必须产生可分辨输出。
    assert _stable_projection(_project(_compat_body("idle", seq=-1))) != first


def test_rd01_compat_deep_unknown_body_key_ignored() -> None:
    deep: dict = {"leaf": True}
    for _ in range(200):
        deep = {"nested": deep}
    body = _compat_body("idle", seq=-1, deeply_unknown=deep)
    body_before = copy.deepcopy(body)
    view = _project(body)
    assert "deeply_unknown" not in view
    assert _project(body) == view or _stable_projection(_project(body)) == _stable_projection(view)
    assert body == body_before
    assert kernel._tx_validate_state_view(view) == []


# ---------------------------------------------------------------------------
# R-D02 / R-D03 compat 状态映射、6 轴、未知额外键
# ---------------------------------------------------------------------------


def test_rd02_compat_state_mapping_and_fail_closed() -> None:
    idle = _project(_compat_body("idle", seq=-1))
    busy = _project(_compat_body("busy"))
    assert (idle["state"], idle["active"], idle["lease_valid"]) == ("idle", False, False)
    assert (busy["state"], busy["active"], busy["lease_valid"]) == ("running", True, True)

    for bad_state in (None, "", "IDLE", "Busy", "stopped", 0, True, {"state": "idle"}):
        body = _compat_body("idle", seq=-1)
        body["state"] = bad_state
        with pytest.raises(kernel.TerminationError) as first:
            _project(body)
        with pytest.raises(kernel.TerminationError) as second:
            _project(body)
        assert "TX_UNAVAILABLE" == first.value.code == second.value.code
        assert str(first.value) == str(second.value), "错误路径必须稳定、不间歇变化"

    # 反事实：若 bad_state 被当 idle 接受，上面的 raises 会失败（判据可红）。
    assert idle["state"] == "idle"


def test_rd02_compat_axes_passthrough_missing_null_no_fabrication() -> None:
    axes = {
        "lifecycle": "running",
        "liveness": "suspended",
        "suspend_kind": "question",
        "terminal_resumable": None,
        "run_id": "rs5",
        "resumable": False,
    }
    view = _project(_compat_body("busy", **axes))
    for key, value in axes.items():
        assert key in view and view[key] == value
    assert kernel._tx_validate_state_view(view) == []

    missing = _project(_compat_body("idle", seq=-1))
    for key in AXES + ("run_start_seq",):
        assert key not in missing, f"输入缺失时不得臆造 {key}"

    explicit_null = _project(_compat_body("idle", seq=-1, **{key: None for key in AXES}))
    for key in AXES:
        assert key in explicit_null and explicit_null[key] is None
    assert kernel._tx_validate_state_view(explicit_null) == []


def test_rd02_compat_axes_invalid_rejected_stable() -> None:
    cases = [
        ("lifecycle", "bogus"),
        ("lifecycle", ""),
        ("lifecycle", "RUNNING"),
        ("lifecycle", 123),
        ("liveness", "paused"),
        ("liveness", "ACTIVE"),
        ("liveness", 1),
        ("suspend_kind", "SU-01"),
        ("suspend_kind", ""),
        ("suspend_kind", 0),
        ("terminal_resumable", "true"),
        ("terminal_resumable", 1),
        ("terminal_resumable", 0),
        ("run_id", "r3"),
        ("run_id", "rs"),
        ("run_id", ""),
        ("run_id", "rs١"),
        ("run_id", 3),
        ("resumable", 0),
        ("resumable", 1),
        ("resumable", "yes"),
    ]
    for key, value in cases:
        body = _compat_body("idle", seq=-1, **{key: value})
        with pytest.raises(kernel.TerminationError) as first:
            _project(body)
        with pytest.raises(kernel.TerminationError) as second:
            _project(body)
        assert first.value.code == "TX_UNAVAILABLE"
        assert str(first.value) == str(second.value), f"{key}={value!r} 拒绝理由必须稳定"

    # 合法边界：run_id rs0 / rs01 合法；bool 轴 True/False/None 合法。
    for run_id in ("rs0", "rs01", "rs123", None):
        assert kernel._tx_validate_state_view(_idle_view(run_id=run_id)) == []
    for key in ("terminal_resumable", "resumable"):
        for value in (True, False, None):
            assert kernel._tx_validate_state_view(_idle_view(**{key: value})) == []


def test_rd03_compat_unknown_extra_body_key_not_leaked_view_stays_strict() -> None:
    view = _project(_compat_body("idle", seq=-1, unexpected_extra=1))
    assert "unexpected_extra" not in view
    corrupted = dict(view)
    corrupted["unexpected_extra"] = 1
    assert kernel._tx_validate_state_view(corrupted), "view 未知键必须拒绝"
    # 反事实：未被污染的原 view 必须通过（证明未知键判据非恒真）。
    assert kernel._tx_validate_state_view(view) == []


# ---------------------------------------------------------------------------
# R-D04 同步四轴
# ---------------------------------------------------------------------------


def test_rd04_terminal_interrupted_resumable_matrix() -> None:
    for resumable in (True, False, None):
        axes = {
            "lifecycle": "interrupted",
            "terminal_resumable": resumable,
            "resumable": resumable,
            "run_start_seq": 3,
            "run_id": "rs3",
        }
        view = _terminal_view(**axes)
        assert view["terminal"]["reason"] == "interrupted"
        assert view["terminal_confirmed"] is True
        assert view["terminal_resumable"] == resumable
        assert view["resumable"] == resumable
        assert kernel._tx_validate_state_view(view) == []
        assert validate_contract.validate_payload("state", view) == []

    # 缺失时不得伪造 resumable。
    view = _terminal_view(run_start_seq=3)
    assert "terminal_resumable" not in view
    assert "resumable" not in view
    assert kernel._tx_validate_state_view(view) == []


def test_rd04_running_liveness_suspend_kind_matrix() -> None:
    for liveness in ("active", "suspended", "stalled", None):
        for suspend_kind in ("task", "question", "io", "phase", None):
            view = _project(
                _compat_body(
                    "busy",
                    lifecycle="running",
                    liveness=liveness,
                    suspend_kind=suspend_kind,
                )
            )
            assert kernel._tx_validate_state_view(view) == [], (liveness, suspend_kind)
            assert validate_contract.validate_payload("state", view) == []
    # 反事实：非法 liveness 必须被拒。
    with pytest.raises(kernel.TerminationError):
        _project(_compat_body("busy", lifecycle="running", liveness="paused"))


# ---------------------------------------------------------------------------
# R-D05 _tx_validate_state_view / schema 1.4.0
# ---------------------------------------------------------------------------


def test_rd05_validate_state_view_axes_valid_and_invalid() -> None:
    base = _idle_view()
    valid_values = {
        "lifecycle": ("starting", "running", "completed", "failed", "interrupted", None),
        "liveness": ("active", "suspended", "stalled", None),
        "suspend_kind": ("task", "question", "io", "phase", None),
        "terminal_resumable": (True, False, None),
        "run_id": ("rs0", "rs01", "rs123", None),
        "resumable": (True, False, None),
    }
    for key, values in valid_values.items():
        for value in values:
            view = dict(base)
            view[key] = value
            assert kernel._tx_validate_state_view(view) == [], f"合法 {key}={value!r}"

    invalid_values = {
        "lifecycle": ("", "RUNNING", "bogus", 1),
        "liveness": ("", "ACTIVE", "paused", 1),
        "suspend_kind": ("", "SU-01", "TASK", 0),
        "terminal_resumable": ("true", 1, 0),
        "run_id": ("rs", "r3", "", 3, "rs١"),
        "resumable": (0, 1, "yes"),
    }
    for key, values in invalid_values.items():
        for value in values:
            view = dict(base)
            view[key] = value
            assert kernel._tx_validate_state_view(view), f"非法 {key}={value!r} 必须被拒"


def test_rd05_validate_state_view_unknown_and_missing_required() -> None:
    base = _idle_view()
    assert kernel._tx_validate_state_view(base) == []
    unknown = dict(base)
    unknown["unexpected"] = 1
    assert any("未知键" in item for item in kernel._tx_validate_state_view(unknown))
    missing = dict(base)
    missing.pop("state")
    assert any("缺键" in item for item in kernel._tx_validate_state_view(missing))
    # 反事实：缺 optional 键仍合法（optional 不得被当成 required）。
    optional_missing = dict(base)
    for key in AXES + ("run_start_seq",):
        optional_missing.pop(key, None)
    assert kernel._tx_validate_state_view(optional_missing) == []


def test_rd05_validate_state_view_cross_axis_not_imposed_boundary() -> None:
    """顶层 1.3.0 旧 optional 轴键保持单轴兼容；跨轴不变量仅对 1.4.0 `axes` 对象施加。"""
    cross = _idle_view(lifecycle="completed", terminal_resumable=True, resumable=True)
    assert kernel._tx_validate_state_view(cross) == []
    assert validate_contract.validate_payload("state", cross) == []

    run_mismatch = _idle_view(run_start_seq=3, run_id="rs9")
    assert kernel._tx_validate_state_view(run_mismatch) == []
    assert validate_contract.validate_payload("state", run_mismatch) == []
    # 记录边界：投影不得改写输入（不做跨字段“纠正”或伪造）。
    assert (run_mismatch["run_start_seq"], run_mismatch["run_id"]) == (3, "rs9")


def test_rd05_validate_state_view_failed_code_normalization_idempotent() -> None:
    terminal = kernel._tx_empty_terminal_view(SID)
    terminal.update({"status": "failed", "reason": "failed", "cause": "run_failed", "error_code": None})
    view = _state_view_for_schema(state="running", active=True, terminal=terminal)
    assert kernel._tx_validate_state_view(view) == []
    assert view["terminal"]["error_code"] == "TX_UNAVAILABLE", "既有 failed 容错：就地归一"
    # 重复校验幂等（第一次归一后状态稳定，不再变化）。
    before = copy.deepcopy(view)
    assert kernel._tx_validate_state_view(view) == []
    assert view == before


def _valid_axes(**over) -> dict:
    axes = {
        "lifecycle": "running",
        "liveness": "active",
        "suspend_kind": None,
        "transport": "normal",
        "terminal_resumable": None,
        "observer": {"health": "healthy", "fault_domain": "session", "source": "test"},
        "coverage": {"status": "complete", "observed": ["turn"], "expected": None, "reason": None},
        "progress": {"epoch": 1, "age_ms": 10, "observed_at_ms": 100},
        "isolation": "attached",
        "generation": 3,
        "last_action": {"action": "run", "actor": "test", "reason": None, "generation": 3},
        "reason_code": None,
        "terminal": None,
    }
    axes.update(over)
    return axes


def test_rd05_schema_1_4_0_optional_keys_accept() -> None:
    schema = _schema_doc("session_state_view.schema.json")
    assert schema["$id"].endswith(":1.4.0")
    assert schema["additionalProperties"] is False
    for key in AXES:
        assert key in schema["properties"] and key not in schema["required"]
    assert "axes" in schema["properties"] and "axes" not in schema["required"]
    assert schema["properties"]["axes"]["additionalProperties"] is False

    base = _state_view_for_schema()
    assert validate_contract.validate_payload("state", base) == []

    axes = {
        "lifecycle": "interrupted",
        "liveness": "suspended",
        "suspend_kind": "task",
        "terminal_resumable": True,
        "run_id": "rs3",
        "resumable": True,
    }
    with_axes = _state_view_for_schema(**axes)
    assert validate_contract.validate_payload("state", with_axes) == []

    all_null = _state_view_for_schema(**{key: None for key in AXES})
    assert validate_contract.validate_payload("state", all_null) == []

    # 各枚举 / pattern / bool 的独立合法边界。
    for key, values in {
        "lifecycle": ("starting", "running", "completed", "failed", "interrupted", None),
        "liveness": ("active", "suspended", "stalled", None),
        "suspend_kind": ("task", "question", "io", "phase", None),
        "terminal_resumable": (True, False, None),
        "run_id": ("rs0", "rs01", "rs123", None),
        "resumable": (True, False, None),
    }.items():
        for value in values:
            assert validate_contract.validate_payload(
                "state", _state_view_for_schema(**{key: value})
            ) == [], f"schema 合法 {key}={value!r}"


def test_rd05_schema_1_3_0_invalid_rejected() -> None:
    invalid = {
        "lifecycle": ("", "RUNNING", "bogus", 1),
        "liveness": ("", "ACTIVE", "paused", 1),
        "suspend_kind": ("", "SU-01", "TASK", 0),
        "terminal_resumable": ("true", 1, 0),
        "run_id": ("rs", "r3", "", 3, "rs١"),
        "resumable": (0, 1, "yes"),
    }
    for key, values in invalid.items():
        for value in values:
            errors = validate_contract.validate_payload(
                "state", _state_view_for_schema(**{key: value})
            )
            assert errors, f"schema 必须拒绝 {key}={value!r}"

    unknown = _state_view_for_schema(unexpected_extra=1)
    assert validate_contract.validate_payload("state", unknown)
    missing = _state_view_for_schema()
    missing.pop("state")
    assert validate_contract.validate_payload("state", missing)


def test_rd05_schema_backward_compat_1_2_0_shape() -> None:
    # 旧 1.2.0 载荷：无 6 个 optional 轴键（run_start_seq 可缺/可在）。
    old_shape = _state_view_for_schema()
    for key in AXES + ("run_start_seq",):
        old_shape.pop(key, None)
    assert validate_contract.validate_payload("state", old_shape) == []
    with_rss = _state_view_for_schema(run_start_seq=3)
    assert validate_contract.validate_payload("state", with_rss) == []
    terminal = _terminal_view()
    for key in AXES:
        terminal.pop(key, None)
    assert validate_contract.validate_payload("state", terminal) == []


def test_rd05_schema_1_4_0_axes_accepts_and_validates() -> None:
    valid = _state_view_for_schema(axes=_valid_axes())
    assert validate_contract.validate_payload("state", valid) == []
    assert kernel._tx_validate_state_view(dict(valid)) == []

    invalid_axes = [
        _valid_axes(lifecycle="running", liveness=None),
        _valid_axes(lifecycle="completed", liveness="active"),
        _valid_axes(lifecycle="running", liveness="suspended", suspend_kind=None),
        _valid_axes(lifecycle="running", liveness="active", suspend_kind="task"),
        _valid_axes(lifecycle="completed", terminal_resumable=True),
        {**_valid_axes(), "unexpected": 1},
        {key: value for key, value in _valid_axes().items() if key != "observer"},
        _valid_axes(generation=0),
        _valid_axes(transport="down"),
    ]
    for axes in invalid_axes:
        view = _state_view_for_schema(axes=axes)
        assert validate_contract.validate_payload("state", view), f"schema 必须拒绝 axes={axes!r}"
        assert kernel._tx_validate_state_view(dict(view)), f"adapter 必须拒绝 axes={axes!r}"

    for value in (True, False, None):
        interrupted = _state_view_for_schema(
            axes=_valid_axes(lifecycle="interrupted", liveness=None, terminal_resumable=value)
        )
        assert validate_contract.validate_payload("state", interrupted) == []
        assert kernel._tx_validate_state_view(dict(interrupted)) == []


def test_rd05_changelog_1_3_0_documents_six_axes() -> None:
    changelog = (_TERMINAL_SCHEMA_DIR / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "1.3.0" in changelog and "MINOR" in changelog
    for key in AXES:
        assert key in changelog, f"CHANGELOG 1.3.0 未登记 {key}"
    assert "additionalProperties:false" in changelog
    assert "required" in changelog and "未变" in changelog


def test_rd05_schema_terminal_ref_resolvable() -> None:
    state_schema = _schema_doc("session_state_view.schema.json")
    terminal_schema = _schema_doc("terminal_view.schema.json")
    ref = state_schema["definitions"]["terminal_view"]["$ref"]
    assert ref == terminal_schema["$id"] == "urn:eureka:terminal:terminal-view:1.2.0"
    terminal = _terminal_view()
    assert validate_contract.validate_payload("state", terminal) == []
    assert validate_contract.validate_payload("view", terminal["terminal"]) == []
    # 反事实：破坏内嵌 terminal 必被 schema/语义校验捕获。
    corrupted = copy.deepcopy(terminal)
    corrupted["terminal"]["status"] = "confirmed"
    corrupted["terminal"]["confirmed"] = False
    assert validate_contract.validate_payload("state", corrupted), "内嵌 terminal 矛盾必须被拒"


# ---------------------------------------------------------------------------
# R-D06 版本 pin / handshake
# ---------------------------------------------------------------------------


def test_rd06_version_pins_and_handshake_blocks() -> None:
    expected_bridge = {
        "terminal_event": "1.1.0",
        "terminal_view": "1.2.0",
        "session_state_view": "1.4.0",
        "terminal_error_codes": "1.1.0",
    }
    assert bridge.BRIDGE_TERMINAL_CONTRACTS == expected_bridge
    # K1a 写面（kernel activation）仍由其叶同步；模块0 只断言桥 pin 与公共三键一致。
    kernel_contracts = kernel_activation.TERMINAL_CONTRACTS
    for name in ("terminal_event", "terminal_view", "terminal_error_codes"):
        assert kernel_contracts[name] == expected_bridge[name]
    assert kernel_contracts["session_state_view"] in ("1.3.0", "1.4.0"), (
        "kernel activation pin 应由 K1a 同步至 1.4.0"
    )
    assert bridge.BRIDGE_CONTRACT_VERSION == kernel_activation.KERNEL_CONTRACT_VERSION == "terminal_event@1.1.0"

    for name, version in expected_bridge.items():
        schema = _schema_doc(f"{name}.schema.json")
        assert schema["$id"].endswith(f":{version}"), f"{name} schema $id 与 pin 不一致"

    bridge_build = bridge.bridge_build_block()
    kernel_block = kernel_activation.activation_block()
    assert bridge_build["contract_version"] == "terminal_event@1.1.0"
    assert kernel_block["contract_version"] == "terminal_event@1.1.0"
    # kernel 侧握手块按其自身 pin 输出（待 K1a 更新后与 bridge 完全一致）。
    assert kernel_block["contracts"]["terminal_event"] == "1.1.0"
    assert kernel_block["contracts"]["terminal_view"] == "1.2.0"
    assert bridge_build["contract_version"] == kernel_block["contract_version"]
    assert isinstance(bridge_build["stale"], bool)
    assert isinstance(kernel_block["build"]["stale"], bool)


# ---------------------------------------------------------------------------
# R-D07 run_start_seq / run_id
# ---------------------------------------------------------------------------


def test_rd07_run_start_seq_run_id_passthrough_and_mismatch_boundary() -> None:
    for value in (0, 3, 123, None):
        view = _idle_view(run_start_seq=value)
        assert view["run_start_seq"] == value
        assert kernel._tx_validate_state_view(view) == []
    for bad in (True, -1, 1.5, "3", []):
        with pytest.raises(kernel.TerminationError):
            _idle_view(run_start_seq=bad)

    consistent = _idle_view(run_start_seq=3, run_id="rs3")
    assert (consistent["run_start_seq"], consistent["run_id"]) == (3, "rs3")
    mismatch = _idle_view(run_start_seq=3, run_id="rs9")
    assert (mismatch["run_start_seq"], mismatch["run_id"]) == (3, "rs9"), "不得改写跨字段输入"
    assert kernel._tx_validate_state_view(mismatch) == [], "跨字段不一致未强加为校验错误（边界）"


# ---------------------------------------------------------------------------
# R-D08 GET /state 重复读幂等 / 不写 / 错误路径
# ---------------------------------------------------------------------------


def _patch_http(status: int, body) -> mock._patch:
    calls: list[tuple] = []

    async def _fake(method: str, path: str, **kwargs):
        calls.append((method, path, kwargs))
        return status, body

    patcher = mock.patch.object(kernel, "_tx_http_json", _fake)
    return patcher, calls


def test_rd08_fetch_state_repeat_idempotent_read_only() -> None:
    compat_body = _compat_body("busy", lifecycle="running", run_start_seq=3, run_id="rs3")
    original = copy.deepcopy(compat_body)
    patcher, calls = _patch_http(200, compat_body)
    with patcher, mock.patch.object(
        kernel, "_tx_replay_raw_events", side_effect=AssertionError("idle/busy 读取不得重放事件")
    ):
        views = [asyncio.run(kernel.fetch_session_state(SID)) for _ in range(3)]
    assert _stable_projection(views[0]) == _stable_projection(views[1]) == _stable_projection(views[2])
    assert compat_body == original, "读取不得修改上游 body"
    assert all(call[0] == "GET" for call in calls), "读操作不得发写请求"
    assert len(calls) == 3, "每次读恰好一个 GET /state"

    native_body = _idle_view(run_start_seq=3, lifecycle="starting")
    native_before = copy.deepcopy(native_body)
    patcher, calls = _patch_http(200, native_body)
    with patcher:
        first = asyncio.run(kernel.fetch_session_state(SID))
        second = asyncio.run(kernel.fetch_session_state(SID))
    assert first == second, "native 固定 body 连续读必须 deepEqual（含 observed_at）"
    assert native_body == native_before
    assert all(call[0] == "GET" for call in calls)

    # 红先证：状态变化必须被读取面反映（判据非恒真）。
    other = _project(_compat_body("idle", seq=-1))
    assert _stable_projection(other) != _stable_projection(views[0])


def test_rd08_fetch_state_terminal_repeat_idempotent() -> None:
    compat_body = _compat_body(
        "terminal", lifecycle="interrupted", terminal_resumable=True, resumable=True,
        run_start_seq=3, run_id="rs3",
    )
    original = copy.deepcopy(compat_body)
    patcher, calls = _patch_http(200, compat_body)
    with patcher, mock.patch.object(kernel, "_tx_find_terminal_event", _fake_find_terminal_event):
        views = [asyncio.run(kernel.fetch_session_state(SID)) for _ in range(3)]
    assert views[0]["state"] == "terminal" and views[0]["terminal_confirmed"] is True
    assert _stable_projection(views[0]) == _stable_projection(views[1]) == _stable_projection(views[2])
    assert compat_body == original
    assert len(calls) == 3 and all(call[0] == "GET" for call in calls)
    assert kernel._tx_validate_state_view(views[0]) == []
    assert validate_contract.validate_payload("state", views[0]) == []

    # 反事实：终态与非终态投影必须可分辨。
    assert _stable_projection(views[0]) != _stable_projection(_idle_view())


def test_rd08_fetch_state_error_paths_stable() -> None:
    cases = [
        (404, {"error": "not found"}, "TX_NOT_FOUND"),
        (500, {"code": "TX_UNAVAILABLE"}, "TX_UNAVAILABLE"),
        (200, "not-an-object", "TX_UNAVAILABLE"),
        (200, _state_view_for_schema(state="running", active=False), "TX_UNAVAILABLE"),
        (200, _compat_body("stopped"), "TX_UNAVAILABLE"),
    ]
    for status, body, expected_code in cases:
        patcher, calls = _patch_http(status, copy.deepcopy(body))
        with patcher:
            for _ in range(3):
                with pytest.raises(kernel.TerminationError) as exc:
                    asyncio.run(kernel.fetch_session_state(SID))
                assert exc.value.code == expected_code
        assert all(call[0] == "GET" for call in calls)

    with pytest.raises(ValueError):
        asyncio.run(kernel.fetch_session_state(""))
    with pytest.raises(ValueError):
        asyncio.run(kernel.fetch_session_state(""))


def test_rd08_native_session_id_mismatch_fails_closed() -> None:
    body = _state_view_for_schema()
    body["session_id"] = OTHER_SID
    patcher, _calls = _patch_http(200, body)
    with patcher:
        with pytest.raises(kernel.TerminationError) as exc:
            asyncio.run(kernel.fetch_session_state(SID))
    assert exc.value.code == "TX_UNAVAILABLE"


# ---------------------------------------------------------------------------
# R-D01 terminal 事件读取 / 超时 / 截断
# ---------------------------------------------------------------------------


def test_rd01_terminal_event_read_timeout_truncation_and_missing() -> None:
    seq_calls: list[int] = []

    async def _timeout(session_id: str, after: int, *, stop_on_type=None):
        seq_calls.append(after)
        return [], False, False

    with mock.patch.object(kernel, "_tx_replay_raw_events", _timeout):
        for _ in range(3):
            with pytest.raises(kernel.TerminationError) as exc:
                asyncio.run(kernel._tx_find_terminal_event(SID, 2))
            assert exc.value.code == "TX_UNAVAILABLE"
            assert "超时" in str(exc.value)

    async def _truncated(session_id: str, after: int, *, stop_on_type=None):
        return [], False, True

    with mock.patch.object(kernel, "_tx_replay_raw_events", _truncated):
        with pytest.raises(kernel.TerminationError) as exc:
            asyncio.run(kernel._tx_find_terminal_event(SID, 2))
    assert exc.value.code == "TX_UNAVAILABLE" and "截断" in str(exc.value)

    async def _drained_without_terminal(session_id: str, after: int, *, stop_on_type=None):
        return [{"type": "session.idle", "seq": 2}], True, False

    with mock.patch.object(kernel, "_tx_replay_raw_events", _drained_without_terminal):
        with pytest.raises(kernel.TerminationError) as exc:
            asyncio.run(kernel._tx_find_terminal_event(SID, 2))
    assert exc.value.code == "TX_UNAVAILABLE" and "读不到" in str(exc.value)

    async def _found(session_id: str, after: int, *, stop_on_type=None):
        return [{"type": "session.idle", "seq": 1}, _raw_terminal_event(seq=2)], True, False

    with mock.patch.object(kernel, "_tx_replay_raw_events", _found):
        raw = asyncio.run(kernel._tx_find_terminal_event(SID, 2))
        raw_again = asyncio.run(kernel._tx_find_terminal_event(SID, 2))
    assert raw["type"] == "session.terminal" and raw == raw_again

    assert seq_calls == [1, 1, 1], "after_seq 必须为 seq-1（同一输入稳定）"

    # compat terminal 必须原样传播 typed 失败（超时 / 截断），不得降级成 idle/running。
    async def _raise_unavailable(session_id: str, seq):
        raise kernel.TerminationError("TX_UNAVAILABLE", "terminal event 读取超时（无法判定）")

    with mock.patch.object(kernel, "_tx_find_terminal_event", _raise_unavailable):
        for _ in range(2):
            with pytest.raises(kernel.TerminationError) as exc:
                _project(_compat_body("terminal"), terminal=False)
            assert exc.value.code == "TX_UNAVAILABLE" and "超时" in str(exc.value)

    # terminal 事件 aggregate_id 与请求 session 不一致 -> fail-closed（不跨会话投影）。
    async def _wrong_session(session_id: str, seq):
        return _raw_terminal_event(seq=2, aggregate_id=OTHER_SID)

    with mock.patch.object(kernel, "_tx_find_terminal_event", _wrong_session):
        with pytest.raises(kernel.TerminationError) as exc:
            _project(_compat_body("terminal"), terminal=False)
    assert exc.value.code == "TX_UNAVAILABLE" and "aggregate_id" in str(exc.value)


# ---------------------------------------------------------------------------
# R-D09 核 execution / router 读面与桥投影一致
# ---------------------------------------------------------------------------


def test_rd09_kernel_execution_frame_projection_consistent() -> None:
    idle = kernel_execution.SessionState(
        session_id=SID, agent="eureka", model={}, metadata={}, created_at_ms=0,
        state="idle", run_start_seq=3,
    ).frame()
    idle_view = _project(idle)
    assert (idle["state"], idle["lifecycle"], idle["run_id"], idle["run_start_seq"]) == (
        "idle", "starting", "rs3", 3
    )
    assert (idle_view["state"], idle_view["active"], idle_view["lifecycle"]) == ("idle", False, "starting")
    assert idle_view["run_id"] == "rs3" and idle_view["run_start_seq"] == 3
    assert kernel._tx_validate_state_view(idle_view) == []
    assert validate_contract.validate_payload("state", idle_view) == []

    busy = kernel_execution.SessionState(
        session_id=SID, agent="eureka", model={}, metadata={}, created_at_ms=0,
        state="busy", seq=5, run_start_seq=3, liveness_state="suspended",
        suspend_kind=kernel_execution.SUSPEND_KIND_TASK,
    ).frame()
    busy_view = _project(busy)
    assert (busy["state"], busy["lifecycle"], busy["liveness"], busy["suspend_kind"]) == (
        "busy", "running", "suspended", "task"
    )
    assert (busy_view["state"], busy_view["active"], busy_view["lifecycle"]) == ("running", True, "running")
    assert busy_view["liveness"] == "suspended" and busy_view["suspend_kind"] == "task"
    assert kernel._tx_validate_state_view(busy_view) == []
    assert validate_contract.validate_payload("state", busy_view) == []

    terminal = kernel_execution.SessionState(
        session_id=SID, agent="eureka", model={}, metadata={}, created_at_ms=0,
        state="terminal", terminal_reason="interrupted", interrupted_resumable=True,
        seq=9, run_start_seq=3,
    ).frame()
    terminal_view = _project(terminal, terminal=True)
    assert (terminal["lifecycle"], terminal["terminal_resumable"], terminal["resumable"]) == (
        "interrupted", True, True
    )
    assert terminal_view["state"] == "terminal" and terminal_view["terminal_confirmed"] is True
    assert terminal_view["terminal_resumable"] is True and terminal_view["resumable"] is True
    assert kernel._tx_validate_state_view(terminal_view) == []
    assert validate_contract.validate_payload("state", terminal_view) == []

    # 反事实：busy 与 idle 投影必须可分辨（映射判据非恒真）。
    assert _stable_projection(busy_view) != _stable_projection(idle_view)


def test_rd09_router_frame_missing_optional_axes_not_fabricated() -> None:
    router_frame = kernel_router.SessionMeta(
        session_id=SID, agent="eureka", model={}, created_at_ms=0, shard_id="shard_1",
        state="busy", seq=5, run_start_seq=3,
    ).frame()
    assert router_frame["state"] == "busy"
    assert router_frame["run_start_seq"] == 3
    assert router_frame["lifecycle"] is None, "router 可返 null（契约允许，不得当 starting）"
    # K1a：router 活体帧与 execution/durable 同形补齐 run_id/liveness/suspend_kind；
    # 未同步到事实值时保持 None（不臆造轴值），run_id 由 run_start_seq 单源派生。
    assert router_frame["run_id"] == "rs3"
    assert "liveness" in router_frame and router_frame["liveness"] is None
    assert "suspend_kind" in router_frame and router_frame["suspend_kind"] is None
    view = _project(router_frame)
    assert view["state"] == "running" and view["run_start_seq"] == 3
    assert view.get("run_id") == "rs3"
    assert "liveness" in view and view["liveness"] is None
    assert "suspend_kind" in view and view["suspend_kind"] is None
    assert view["lifecycle"] is None and view["terminal_resumable"] is None
    assert view["resumable"] is False, "router 显式给出的 resumable=false 必须原样透传"
    assert kernel._tx_validate_state_view(view) == []
    assert validate_contract.validate_payload("state", view) == []

    router_terminal = kernel_router.SessionMeta(
        session_id=SID, agent="eureka", model={}, created_at_ms=0, shard_id="shard_1",
        state="terminal", terminal_reason="interrupted", lifecycle="interrupted",
        terminal_resumable=True, seq=9, run_start_seq=3,
    ).frame()
    terminal_view = _project(router_terminal, terminal=True)
    assert (terminal_view["lifecycle"], terminal_view["terminal_resumable"], terminal_view["resumable"]) == (
        "interrupted", True, True
    )
    assert kernel._tx_validate_state_view(terminal_view) == []
    assert validate_contract.validate_payload("state", terminal_view) == []


# ---------------------------------------------------------------------------
# R-F01 oracle 可分辨
# ---------------------------------------------------------------------------


def test_rf01_oracle_discriminates_state_and_run_changes() -> None:
    base = _idle_view(run_start_seq=3, run_id="rs3")
    same = _idle_view(run_start_seq=3, run_id="rs3")
    assert _stable_projection(base) == _stable_projection(same)
    for mutated in (
        _idle_view(version=4, run_start_seq=3, run_id="rs3"),
        _idle_view(run_start_seq=4, run_id="rs4"),
        _idle_view(run_start_seq=3, run_id="rs9"),
    ):
        assert _stable_projection(base) != _stable_projection(mutated), "状态 / run 变化必须被 oracle 捕获"


# ---------------------------------------------------------------------------
# GAP（红灯用例保留；报告给 file:line / 最小复现 / 修法建议）
# ---------------------------------------------------------------------------


def test_gap_rd08_compat_session_id_mismatch_not_fail_closed() -> None:
    """原 GAP B01（加固后转绿）：compat 与 native 同语义校验会话身份。

    compat body 的 session_id 缺失 / 非空字符串不合法 / 与请求 sid 不一致时
    必须 fail-closed；匹配时正常投影。
    """
    native = _state_view_for_schema()
    native["session_id"] = OTHER_SID
    patcher, _calls = _patch_http(200, native)
    with patcher:
        with pytest.raises(kernel.TerminationError) as native_exc:
            asyncio.run(kernel.fetch_session_state(SID))
    assert native_exc.value.code == "TX_UNAVAILABLE", "native 分支对同形不一致必须 fail-closed"

    for bad_body in (
        _compat_body("idle", seq=-1, session_id=OTHER_SID),
        _compat_body("idle", seq=-1, session_id=""),
        _compat_body("idle", seq=-1, session_id=123),
    ):
        with pytest.raises(kernel.TerminationError) as compat_exc:
            _project(bad_body)
        assert compat_exc.value.code == "TX_UNAVAILABLE"

    missing = _compat_body("idle", seq=-1)
    missing.pop("session_id")
    with pytest.raises(kernel.TerminationError) as missing_exc:
        _project(missing)
    assert missing_exc.value.code == "TX_UNAVAILABLE"

    matching = _project(_compat_body("idle", seq=-1))
    assert matching["session_id"] == SID


def test_gap_rd02_compat_numeric_fields_not_fail_closed() -> None:
    """原 GAP B02（加固后转绿）：version / fencing_token 严格解析。

    非法类型 / 越界（含 bool / float / 负数 / 字符串 / list / None）必须抛稳定
    typed `TX_UNAVAILABLE`；合法 int 保持既有投影；不得泄漏 ValueError/TypeError。
    """
    invalid_inputs = (
        {"version": 1.9},
        {"version": True},
        {"version": "3"},
        {"version": "abc"},
        {"version": []},
        {"version": None},
        {"version": -1},
        {"fencing_token": 0},
        {"fencing_token": -5},
        {"fencing_token": "abc"},
        {"fencing_token": None},
        {"fencing_token": True},
    )
    failures: list[tuple] = []
    for over in invalid_inputs:
        try:
            _project(_compat_body("idle", seq=-1, **over))
        except kernel.TerminationError as exc:
            if exc.code != "TX_UNAVAILABLE":
                failures.append((over, f"wrong code {exc.code!r}"))
        except Exception as exc:  # noqa: BLE001
            failures.append((over, f"untyped {type(exc).__name__}: {exc}"))
        else:
            failures.append((over, "accepted"))
    assert not failures, f"非法数值未 fail-closed: {failures}"

    for over, key, value in (
        ({"version": 0}, "state_seq", 0),
        ({"version": 3}, "state_seq", 3),
        ({"fencing_token": 1}, "fencing_token", 1),
        ({"fencing_token": 7}, "fencing_token", 7),
    ):
        view = _project(_compat_body("idle", seq=-1, **over))
        assert view.get(key) == value, f"合法 {over} 投影错误: {view.get(key)!r}"


def test_gap_rd05_validate_state_view_misses_core_field_types() -> None:
    """GAP：adapter view 校验漏掉 schema 的 session_id / lease_valid 类型约束。

    schema：session_id string minLength 1；lease_valid boolean。
    adapter `_tx_validate_state_view` 对二者不做类型 / 非空校验，故 schema 拒绝的
    载荷会被 adapter 放行（bridge `_bp2_state_view_problem` 同样未覆盖）。
    """
    cases = {
        "session_id_empty": {"session_id": ""},
        "session_id_int": {"session_id": 123},
        "lease_valid_string": {"lease_valid": "yes"},
        "lease_valid_int": {"lease_valid": 1},
    }
    missed: list[tuple] = []
    for name, over in cases.items():
        view = _state_view_for_schema(**over)
        schema_errors = validate_contract.validate_payload("state", view)
        adapter_errors = kernel._tx_validate_state_view(dict(view))
        if not schema_errors:
            missed.append((name, "schema 未拒绝（夹具失效）"))
        elif not adapter_errors:
            missed.append((name, "adapter 放行", schema_errors[:2]))
    assert not missed, f"adapter/schema 严格性分叉: {missed}"


def test_gap_rd05_run_id_trailing_newline_pattern_bypass() -> None:
    """原 GAP B04（加固后 adapter 侧转绿）：拒绝 `run_id="rs3\\n"`。

    adapter 使用 fullmatch/`\\Z` 语义拒绝尾随换行；schema pattern 自身按
    fullmatch 语义同样不匹配。规范性 `validate_contract` 仍受 jsonschema Python
    `re.search` 影响（见下方 xfail 残余用例，待 Geass s0601）。
    """
    view = _state_view_for_schema(run_id="rs3\n")
    adapter_errors = kernel._tx_validate_state_view(dict(view))
    assert adapter_errors, "adapter 必须拒绝带尾随换行的 run_id"

    pattern = _schema_doc("session_state_view.schema.json")["properties"]["run_id"]["pattern"]
    assert re.fullmatch(pattern, "rs3\n") is None, "schema pattern 按 fullmatch 语义必须拒绝尾随换行"
    assert re.fullmatch(pattern, "rs3") is not None


def test_rd05_schema_validator_run_id_trailing_newline_rejected_1_4_0() -> None:
    """B04：schema pattern 收紧为 `^rs[0-9]+$(?!\\n)` 后 validate_contract 真拒绝尾随换行。"""
    view = _state_view_for_schema(run_id="rs3\n")
    assert validate_contract.validate_payload("state", view), "schema 校验器应拒绝尾随换行"
    assert validate_contract.validate_payload(
        "state", _state_view_for_schema(run_id="rs3")
    ) == []
