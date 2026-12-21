# -*- coding: utf-8 -*-
"""模块17 接线改造 · 叶4：契约 schema 独立校验（合法双通过 / 非法双拒绝）。

独立复核者（叶4）自建用例，**不采信**叶1/叶2 自述，直接对 Geass 冻结契约
``public/schema/session/session_lifecycle.schema.json``（**2.0.0**）与
``rm_session_columns.schema.json``（1.1.0）求值。

2.0.0（2026-12-13 裁决 V3/V4）：``session.terminal`` 载荷新增必填 ``run_id``；终态按
``(session_id, run_id)`` 恰一次；rm_terminal 唯一键升 ``(session_id, run_id)``。
本文件据此把 ``schema_version`` 断言升 2.0.0，并给 terminal 载荷补 ``run_id``（合法双通过 /
非法双拒绝，含「缺 run_id 的 terminal 载荷被拒」）。

覆盖三类 REST/工具四轴样例（映射成基线 §四-3）：
1. ``/session/:id`` 状态帧 → 四轴投影（interrupted true / false / null）；
2. ``/session/status`` 单条 entry 四轴（running + suspended(task)）；
3. ``task_status`` content 四轴（running+suspended+task / completed终态）。

判据：
- 合法载荷双通过（session_lifecycle + 事件载荷定义 + rm_session_columns）；
- 非法载荷双拒绝（liveness 非 running 非空 / terminal_resumable 非 interrupted 非空 /
  suspend_kind 非 suspended 非空 / failed 缺 error_code / interrupted 缺 resumable 等）。
"""

from __future__ import annotations

import json
import os

import pytest

_jsonschema = pytest.importorskip("jsonschema")
from jsonschema import Draft7Validator  # noqa: E402

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
_SCHEMA_DIR = os.path.join(_REPO_ROOT, "public", "schema", "session")


def _load(name: str) -> dict:
    with open(os.path.join(_SCHEMA_DIR, name), "r", encoding="utf-8") as fh:
        return json.load(fh)


LIFECYCLE_SCHEMA = _load("session_lifecycle.schema.json")
RM_COLUMNS_SCHEMA = _load("rm_session_columns.schema.json")

_LIFECYCLE_VALIDATOR = Draft7Validator(LIFECYCLE_SCHEMA)

_TERMINALS = ("completed", "failed", "interrupted")


def _project(*, lifecycle, liveness=None, suspend_kind=None,
             terminal_resumable=None, session_id="ses_x", run_id=0,
             transport="normal") -> dict:
    """把某 REST 面的四轴载荷组装为 canonical SessionLifecycle 投影。

    ``terminal_locked`` 由 lifecycle 派生（承契约 ⇔ 不变量）；``liveness`` /
    ``suspend_kind`` / ``terminal_resumable`` **原样取用**（不自动归零，故越域输入可被拒）。
    """
    return {
        "schema_version": "2.0.0",
        "session_id": session_id,
        "run_id": run_id,
        "lifecycle": lifecycle,
        "liveness": liveness,
        "suspend_kind": suspend_kind,
        "transport": transport,
        "terminal_locked": lifecycle in _TERMINALS,
        "terminal_resumable": terminal_resumable,
    }


def _payload_validator(definition: str) -> Draft7Validator:
    """从根 schema 抽出事件语义载荷定义并补 definitions，去外部 $ref 依赖。"""
    sub = dict(LIFECYCLE_SCHEMA["definitions"][definition])
    sub["definitions"] = LIFECYCLE_SCHEMA["definitions"]
    return Draft7Validator(sub)


# ---------------------------------------------------------------------------
# 1) session_lifecycle：三类 REST 面四轴投影 · 合法双通过
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("obj,label", [
    # /session/:id：interrupted(resumable=true)
    (_project(lifecycle="interrupted", terminal_resumable=True,
              transport="abnormal"), "session_get_interrupted_true"),
    # /session/:id：interrupted(resumable=false)（用户 stop）
    (_project(lifecycle="interrupted", terminal_resumable=False), "session_get_interrupted_false"),
    # /session/status：running + suspended(task)
    (_project(lifecycle="running", liveness="suspended", suspend_kind="task"),
     "session_status_running_suspended_task"),
    # task_status：running + suspended(task) + task
    (_project(lifecycle="running", liveness="suspended", suspend_kind="task",
              session_id="ses_child"), "task_status_running_suspended_task"),
    # task_status：completed 终态
    (_project(lifecycle="completed", session_id="ses_child"), "task_status_completed"),
])
def test_lifecycle_projection_legal_passes(obj, label):
    errors = sorted(_LIFECYCLE_VALIDATOR.iter_errors(obj), key=lambda e: list(e.path))
    assert not errors, (label, [e.message for e in errors], obj)


# ---------------------------------------------------------------------------
# 2) session_lifecycle：非法载荷双拒绝（越域 / 破坏四轴不变量）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("obj,label", [
    # liveness 非 running 非空 → 拒
    (_project(lifecycle="interrupted", liveness="active", terminal_resumable=True),
     "liveness_non_running_non_null"),
    (_project(lifecycle="completed", liveness="stalled"), "liveness_completed_non_null"),
    # terminal_resumable 非 interrupted 非空 → 拒
    (_project(lifecycle="running", liveness="active", terminal_resumable=True),
     "terminal_resumable_non_interrupted_non_null"),
    (_project(lifecycle="starting", terminal_resumable=False),
     "terminal_resumable_starting_non_null"),
    # suspend_kind 非 suspended 非空 → 拒
    (_project(lifecycle="running", liveness="active", suspend_kind="task"),
     "suspend_kind_non_suspended_non_null"),
    # interrupted 缺 terminal_resumable（必带 bool）→ 拒
    (_project(lifecycle="interrupted", terminal_resumable=None),
     "interrupted_missing_resumable"),
])
def test_lifecycle_projection_illegal_rejected(obj, label):
    assert not _LIFECYCLE_VALIDATOR.is_valid(obj), (label, "非法载荷竟通过", obj)


# ---------------------------------------------------------------------------
# 3) 事件语义载荷（session.status / session.terminal）· 合法双通过 + 非法双拒绝
# ---------------------------------------------------------------------------


def test_session_status_payload_legal():
    v = _payload_validator("session_status_payload")
    assert v.is_valid({"status": "busy", "liveness": "suspended", "suspend_kind": "task"})
    assert v.is_valid({"status": "idle"})
    assert v.is_valid({"status": "busy", "liveness": "active"})


def test_session_status_payload_illegal_rejected():
    v = _payload_validator("session_status_payload")
    # idle ⇒ 不得携带非空 liveness
    assert not v.is_valid({"status": "idle", "liveness": "active"})
    # suspend_kind 非空 ⇒ liveness 必须 suspended
    assert not v.is_valid({"status": "busy", "liveness": "active", "suspend_kind": "io"})
    # suspended ⇒ 必带 suspend_kind
    assert not v.is_valid({"status": "busy", "liveness": "suspended"})


def test_session_terminal_payload_legal():
    v = _payload_validator("session_terminal_payload")
    assert v.is_valid({"run_id": 0, "reason": "interrupted", "resumable": True, "final_message_id": None})
    assert v.is_valid({"run_id": 1, "reason": "interrupted", "resumable": False, "final_message_id": "msg_abcdefghij1234567890"})
    assert v.is_valid({"run_id": 1, "reason": "completed", "final_message_id": None})
    assert v.is_valid({"run_id": 2, "reason": "failed", "error_code": "resource", "final_message_id": None})


def test_session_terminal_payload_illegal_rejected():
    v = _payload_validator("session_terminal_payload")
    # 缺 run_id → 拒（2.0.0 必填；新事件必须显式带）。
    assert not v.is_valid({"reason": "completed", "final_message_id": None})
    # completed 携带 resumable=true → 拒
    assert not v.is_valid({"run_id": 1, "reason": "completed", "resumable": True, "final_message_id": None})
    # failed 缺 error_code → 拒
    assert not v.is_valid({"run_id": 1, "reason": "failed", "final_message_id": None})
    # interrupted 缺 resumable → 拒
    assert not v.is_valid({"run_id": 1, "reason": "interrupted", "final_message_id": None})
    # interrupted 携带非 bool resumable → 拒
    assert not v.is_valid({"run_id": 1, "reason": "interrupted", "resumable": None, "final_message_id": None})


# ---------------------------------------------------------------------------
# 4) rm_session_columns schema（外部 urn $ref → session_lifecycle）· 双通过 + 双拒绝
# ---------------------------------------------------------------------------


def _rm_validator() -> Draft7Validator:
    store = {LIFECYCLE_SCHEMA["$id"]: LIFECYCLE_SCHEMA}
    try:
        from jsonschema import RefResolver  # noqa: E402

        resolver = RefResolver(
            base_uri=RM_COLUMNS_SCHEMA["$id"],
            referrer=RM_COLUMNS_SCHEMA,
            store=store,
        )
        return Draft7Validator(RM_COLUMNS_SCHEMA, resolver=resolver)
    except TypeError:  # jsonschema >= 4.18 移除 resolver 形参时的回退
        from referencing import Registry, Resource  # type: ignore

        registry = Registry().with_resource(
            LIFECYCLE_SCHEMA["$id"], Resource.from_contents(LIFECYCLE_SCHEMA))
        return Draft7Validator(RM_COLUMNS_SCHEMA, registry=registry)


def _row(*, lifecycle, liveness=None, suspend_kind=None, terminal_resumable=None,
         state, terminal_reason=None, terminal_locked=None) -> dict:
    if terminal_locked is None:
        terminal_locked = 1 if lifecycle in _TERMINALS else 0
    return {
        "session_id": "ses_row",
        "run_id": 0,
        "lifecycle": lifecycle,
        "liveness": liveness,
        "suspend_kind": suspend_kind,
        "terminal_locked": terminal_locked,
        "terminal_resumable": terminal_resumable,
        "state": state,
        "terminal_reason": terminal_reason,
    }


def test_rm_columns_legal_passes():
    v = _rm_validator()
    assert v.is_valid(_row(lifecycle="running", liveness="active", suspend_kind=None,
                           state="busy"))
    assert v.is_valid(_row(lifecycle="interrupted", terminal_resumable=1,
                           state="terminal", terminal_reason="interrupted"))
    assert v.is_valid(_row(lifecycle="interrupted", terminal_resumable=None,
                           state="terminal", terminal_reason="interrupted"))


def test_rm_columns_illegal_rejected():
    v = _rm_validator()
    # running 但 liveness=NULL → 拒
    assert not v.is_valid(_row(lifecycle="running", liveness=None, state="busy"))
    # running 但 state=idle（派生不一致）→ 拒
    assert not v.is_valid(_row(lifecycle="running", liveness="active", state="idle"))
    # completed 但 terminal_locked=0（锁存不一致）→ 拒
    assert not v.is_valid(_row(lifecycle="completed", state="terminal",
                                terminal_reason="completed", terminal_locked=0))
    # 非 interrupted 但 terminal_resumable=1 → 拒
    assert not v.is_valid(_row(lifecycle="completed", terminal_resumable=1,
                                state="terminal", terminal_reason="completed"))
