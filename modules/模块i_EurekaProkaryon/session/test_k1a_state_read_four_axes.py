# -*- coding: utf-8 -*-
"""K1a 红先证：内核状态读面 canonical 四轴 / 三态 / run_id / module17 公开契约消费。

覆盖：
1. live（execution.frame / router SessionMeta._sync+frame）、durable（_durable_state_frame view）、
   fallback（_durable_state_frame 无 rm）三条 /state 路径字段集合与轴值一致；
2. terminal_resumable 三态：legacy interrupted 缺 resumable → null（不压 false）；新 interrupted bool；
3. run_id 跨层语义：frame `rs<run_start_seq>` vs readmodel 整数 run 计数（不混用）；
4. 核侧经 `anyaforger_public` 公开入口消费模块17（frame → build_envelope/canonical_axes 合法）；
5. axes_shadow 退役：frame/list_row 不再产出 legacy 三轴 shadow，compute_axes 标 non-canonical；
6. activation schema pin 1.4.0；
7. /session/status 活体路径（无 readmodel）经 list_row 透出四轴 + run_id。

时间墙：session/conftest.py（单例 ≤30s / 整轮 ≤120s，代码级）。
"""

from __future__ import annotations

import json
import os
import re
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_REPO_ROOT = os.path.dirname(_MODULES_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULES_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import activation  # noqa: E402
import http_api  # noqa: E402
from event_port import Envelope  # noqa: E402
from execution import SessionState, _derive_interrupted_resumable  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402
from state_axes_shadow import ENV_STATE_AXES_SHADOW, compute_axes  # noqa: E402

SID_LIVE = "ses_k1a_live_000000000001"
SID_DUR = "ses_k1a_dur_0000000000001"
SID_FALL = "ses_k1a_fallback_00000001"
_AXIS_KEYS = ("lifecycle", "liveness", "suspend_kind", "terminal_resumable",
              "run_id", "run_start_seq", "resumable")


def _cfg():
    return SimpleNamespace(instance_id="k1a-test", instance_offset=0, port=0)


def _seed(port, sid, spec):
    lease = port.acquire(session_id=sid, executor_id="k1a-seed", shard_id="shard-1",
                         ttl_ms=300000)
    token = int(lease.fencing_token)
    for etype, data in spec:
        port.append(Envelope(aggregate_id=sid, type=etype, data=data,
                             fencing_token=token))
    return token


def _load_public_module17():
    m17 = os.path.join(_REPO_ROOT, "modules", "模块17_anyaforger-system")
    if m17 not in sys.path:
        sys.path.insert(0, m17)
    import anyaforger_public  # noqa: E402
    return anyaforger_public


def _axes_validator():
    jsonschema = pytest.importorskip("jsonschema")
    from jsonschema import Draft7Validator  # noqa: E402

    state_path = os.path.join(_REPO_ROOT, "public", "schema", "terminal",
                              "session_state_view.schema.json")
    tv_path = os.path.join(_REPO_ROOT, "public", "schema", "terminal",
                           "terminal_view.schema.json")
    with open(state_path, "r", encoding="utf-8") as fh:
        state_schema = json.load(fh)
    with open(tv_path, "r", encoding="utf-8") as fh:
        tv_schema = json.load(fh)
    axes_schema = state_schema["properties"]["axes"]
    try:
        from jsonschema import RefResolver  # noqa: E402

        store = {tv_schema["$id"]: tv_schema}
        return Draft7Validator(axes_schema,
                               resolver=RefResolver.from_schema(state_schema, store=store))
    except TypeError:  # jsonschema >= 4.18
        from referencing import Registry, Resource  # type: ignore

        registry = Registry().with_resource(
            tv_schema["$id"], Resource.from_contents(tv_schema))
        return Draft7Validator(axes_schema, registry=registry)


# ===========================================================================
# 1) live / durable / fallback /state 同形 + 字段值一致
# ===========================================================================
def test_live_durable_fallback_state_field_set_and_axes_consistent():
    # --- live execution frame
    sess = SessionState(
        session_id=SID_LIVE, agent="eureka", model={"provider": "p", "model_id": "m"},
        metadata={}, created_at_ms=0, state="busy", liveness_state="suspended",
        suspend_kind="SU-01", run_start_seq=0, fencing_token=1,
    )
    exec_frame = sess.frame()
    assert (exec_frame["lifecycle"], exec_frame["liveness"],
            exec_frame["suspend_kind"]) == ("running", "suspended", "task")
    assert exec_frame["run_id"] == "rs0"
    assert "axes" in exec_frame, "execution.frame 必须经 module17 产出 canonical axes"

    # --- live router frame（_sync -> SessionMeta.frame）
    port_live = FakeEventPort()
    router_live = RouterService(pool=None, port=port_live, config=_cfg())
    router_live._readmodel_enabled = False
    try:
        meta = SessionMeta(
            session_id=SID_LIVE, agent="eureka", model={"provider": "p", "model_id": "m"},
            created_at_ms=0, shard_id="shard-1", state="idle",
        )
        router_live._sync(meta, exec_frame)
        live_frame = meta.frame()
    finally:
        router_live.shutdown()
        port_live.close()

    # --- durable view frame（rm_session 视图；run_id 为 readmodel 整数 run 计数）
    port_dur = FakeEventPort()
    _seed(port_dur, SID_DUR, [("session.created",
                              {"session_id": SID_DUR, "agent": "eureka"})])
    router_dur = RouterService(pool=None, port=port_dur, config=_cfg())
    router_dur._readmodel_enabled = True
    view = {
        "session_id": SID_DUR, "state": "busy", "version": 0, "seq": 0,
        "agent": "eureka", "created_at_ms": 0, "updated_at_ms": 0,
        "terminal_reason": None, "terminal_event_id": None,
        # readmodel 整数 run 计数（与 frame run_id 字符串不同命名空间）
        "run_id": 5, "run_start_seq": 0,
        "lifecycle": "running", "liveness": "suspended", "suspend_kind": "task",
        "terminal_locked": 0, "terminal_resumable": None,
    }
    router_dur.readmodel_state = lambda _sid: dict(view)
    try:
        durable_frame = router_dur._durable_state_frame(SID_DUR)
    finally:
        router_dur.shutdown()
        port_dur.close()

    # --- fallback frame（无 rm_*，按账本 head/类型索引重组）
    port_fall = FakeEventPort()
    _seed(port_fall, SID_FALL, [
        ("session.created", {"session_id": SID_FALL, "agent": "eureka"}),
        ("session.state_changed", {"state": "busy"}),
        ("session.status", {"sessionID": SID_FALL, "status": "busy",
                            "liveness": "suspended", "suspend_kind": "task"}),
    ])
    router_fall = RouterService(pool=None, port=port_fall, config=_cfg())
    router_fall._readmodel_enabled = True
    router_fall.readmodel_state = lambda _sid: None
    try:
        fallback_frame = router_fall._durable_state_frame(SID_FALL)
    finally:
        router_fall.shutdown()
        port_fall.close()

    # 字段集合一致（add-only 同形）
    assert set(live_frame) == set(durable_frame) == set(fallback_frame), (
        sorted(set(live_frame)), sorted(set(durable_frame)), sorted(set(fallback_frame)))

    # 轴字段值一致（run_id 由 run_start_seq 派生，不采信 readmodel 整数 run_id）
    for key in _AXIS_KEYS:
        assert live_frame[key] == durable_frame[key] == fallback_frame[key], (
            key, live_frame.get(key), durable_frame.get(key), fallback_frame.get(key))
    assert live_frame["run_id"] == durable_frame["run_id"] == fallback_frame["run_id"] == "rs0"
    assert durable_frame["run_id"] != "rs5", "readmodel 整数 run 计数不得当 frame run_id"

    # canonical axes 三路同源（且经 1.4.0 schema 合法）
    assert live_frame["axes"] == durable_frame["axes"] == fallback_frame["axes"]
    validator = _axes_validator()
    for frame in (live_frame, durable_frame, fallback_frame):
        errors = list(validator.iter_errors(frame["axes"]))
        assert not errors, [e.message for e in errors]
        assert frame["axes"]["lifecycle"] == "running"
        assert frame["axes"]["liveness"] == "suspended"
        assert frame["axes"]["suspend_kind"] == "task"


# ===========================================================================
# 2) terminal_resumable 三态：legacy null 保真；新 interrupted bool
# ===========================================================================
def test_terminal_resumable_tri_state_legacy_null_preserved():
    # legacy 账本 interrupted 缺 resumable → None（不臆测 false）
    assert _derive_interrupted_resumable(
        True, {"data": {"reason": "interrupted"}}, [], None) is None
    assert _derive_interrupted_resumable(
        True, {"data": {"reason": "interrupted", "resumable": True}}, [], None) is True
    assert _derive_interrupted_resumable(
        True, {"data": {"reason": "interrupted", "resumable": False}}, [], None) is False

    legacy = SessionState(
        session_id="ses_k1a_legacy", agent="eureka", model={}, metadata={},
        created_at_ms=0, state="terminal", terminal_reason="interrupted",
        interrupted_resumable=None,
    )
    lf = legacy.frame()
    assert lf["terminal_resumable"] is None, lf
    assert lf["resumable"] is False, "resumable 读面别名保持 bool"
    assert lf["lifecycle"] == "interrupted"

    new_true = SessionState(
        session_id="ses_k1a_new_t", agent="eureka", model={}, metadata={},
        created_at_ms=0, state="terminal", terminal_reason="interrupted",
        interrupted_resumable=True,
    )
    new_false = SessionState(
        session_id="ses_k1a_new_f", agent="eureka", model={}, metadata={},
        created_at_ms=0, state="terminal", terminal_reason="interrupted",
        interrupted_resumable=False,
    )
    assert new_true.frame()["terminal_resumable"] is True
    assert new_false.frame()["terminal_resumable"] is False

    # router 输出与同步：legacy null 不压 false
    meta = SessionMeta(
        session_id="ses_k1a_r", agent="eureka", model={}, created_at_ms=0,
        shard_id="shard-1", state="terminal", terminal_reason="interrupted",
        lifecycle="interrupted", terminal_resumable=None,
    )
    rframe = meta.frame()
    assert rframe["terminal_resumable"] is None, rframe
    RouterService._apply_view_to_meta(
        meta, {"lifecycle": "interrupted", "terminal_resumable": None})
    assert meta.frame()["terminal_resumable"] is None

    # _axis_fields：显式 terminal_resumable=None 时不得回落 resumable=false
    fields = http_api._axis_fields({
        "lifecycle": "interrupted", "terminal_resumable": None, "resumable": False,
    })
    assert fields["terminal_resumable"] is None, fields
    assert http_api._axis_fields({
        "lifecycle": "interrupted", "terminal_resumable": 1,
    })["terminal_resumable"] is True
    assert http_api._axis_fields({
        "lifecycle": "interrupted", "terminal_resumable": 0,
    })["terminal_resumable"] is False


# ===========================================================================
# 3) run_id 跨层语义：frame rs<seq> vs readmodel 整数 run 计数
# ===========================================================================
def test_run_id_cross_layer_mapping_single_source():
    sess = SessionState(
        session_id="ses_k1a_run", agent="eureka", model={}, metadata={},
        created_at_ms=0, state="busy", run_start_seq=3, fencing_token=1,
    )
    frame = sess.frame()
    assert frame["run_id"] == "rs3"
    assert re.fullmatch(r"rs[0-9]+", frame["run_id"])

    port = FakeEventPort()
    _seed(port, "ses_k1a_run2", [("session.created",
                                 {"session_id": "ses_k1a_run2", "agent": "eureka"})])
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    view = {
        "session_id": "ses_k1a_run2", "state": "busy", "version": 0, "seq": 0,
        "terminal_reason": None, "updated_at_ms": 0,
        "run_id": 7,            # readmodel 整数 run 计数
        "run_start_seq": 3,     # 账本 run 起点 seq
        "lifecycle": "running", "liveness": "active", "suspend_kind": None,
        "terminal_locked": 0, "terminal_resumable": None,
    }
    router.readmodel_state = lambda _sid: dict(view)
    try:
        dframe = router._durable_state_frame("ses_k1a_run2")
    finally:
        router.shutdown()
        port.close()
    assert dframe["run_start_seq"] == 3
    assert dframe["run_id"] == "rs3", "durable frame run_id 必须由 run_start_seq 派生"
    assert dframe["run_id"] == frame["run_id"]

    # /session/status _axis_fields：只认 rs<digits> 或 run_start_seq；整数 run 计数不当 frame run_id
    f1 = http_api._axis_fields({
        "lifecycle": "interrupted", "liveness": None, "suspend_kind": None,
        "terminal_resumable": 1, "run_id": 7, "run_start_seq": 3,
    })
    assert f1["run_id"] == "rs3", f1
    assert f1["terminal_resumable"] is True
    f2 = http_api._axis_fields({"lifecycle": "running", "run_id": "rs3"})
    assert f2["run_id"] == "rs3", f2
    f3 = http_api._axis_fields({"lifecycle": "running", "run_id": 7})
    assert f3["run_id"] is None, f3


# ===========================================================================
# 4) 核侧真实消费模块17 公开契约（生产调用点 + 契约校验）
# ===========================================================================
def test_module17_public_consumption_and_axes_contract():
    source = open(os.path.join(_HERE, "execution.py"), "r", encoding="utf-8").read()
    for token in ("anyaforger_public", "create_provider", "build_envelope",
                  "canonical_axes"):
        assert token in source, f"execution.py 缺模块17 公开契约调用点: {token}"
    assert "import state_envelope" not in source
    assert "from state_envelope" not in source

    pub = _load_public_module17()
    sess = SessionState(
        session_id="ses_k1a_m17", agent="eureka", model={}, metadata={},
        created_at_ms=0, state="busy", liveness_state="suspended",
        suspend_kind="SU-01", run_start_seq=0, fencing_token=1,
    )
    frame = sess.frame()
    assert "axes" in frame, "生产帧必须携带 module17 canonical axes"
    validator = _axes_validator()
    errors = list(validator.iter_errors(frame["axes"]))
    assert not errors, [e.message for e in errors]

    base = {k: v for k, v in frame.items() if k != "axes"}
    expected = pub.canonical_axes(pub.build_envelope(base))
    assert frame["axes"] == expected

    # 非法/不可派生帧不伪造 axes（不崩溃）
    broken = SessionState(
        session_id="ses_k1a_bad", agent="eureka", model={}, metadata={},
        created_at_ms=0, state="terminal", terminal_reason=None,
    ).frame()
    assert "axes" not in broken or broken.get("axes") is None


# ===========================================================================
# 5) axes_shadow 退役 / 兼容投影标注 non-canonical
# ===========================================================================
def test_axes_shadow_retired_and_marked_noncanonical(monkeypatch):
    monkeypatch.setenv(ENV_STATE_AXES_SHADOW, "1")
    sess = SessionState(
        session_id="ses_k1a_shadow", agent="eureka", model={}, metadata={},
        created_at_ms=0, state="busy", liveness_state="active",
    )
    frame = sess.frame()
    row = sess.list_row()
    assert "axes_shadow" not in frame, "legacy 三轴 shadow 不得再作为 frame additive 并列"
    assert "axes_shadow" not in row, "legacy 三轴 shadow 不得再作为 list_row additive 并列"
    assert frame["liveness"] in ("active", "suspended", "stalled")
    assert frame["lifecycle"] in ("starting", "running", "completed", "failed", "interrupted")

    axes = compute_axes({
        "state": "busy", "last_status_reason": None, "terminal_reason": None,
        "terminal_error_code": None, "liveness_state": "active", "activity_epoch": 0,
        "last_progress_mono": 0.0, "now_mono": 0.0, "updated_at_ms": 0, "fencing_token": 1,
    })
    assert axes.get("canonical") is False, axes
    assert axes.get("deprecated") is True, axes


# ===========================================================================
# 6) activation schema pin 1.4.0
# ===========================================================================
def test_activation_pin_session_state_view_1_4_0():
    assert activation.TERMINAL_CONTRACTS["session_state_view"] == "1.4.0"
    assert activation.activation_block()["contracts"]["session_state_view"] == "1.4.0"


# ===========================================================================
# 7) /session/status 活体路径（无 readmodel）经 list_row 透出轴 + run_id
# ===========================================================================
class _LiveStatusService:
    def __init__(self, row, frame):
        self._row = dict(row)
        self._frame = dict(frame)

    def list_sessions(self, cursor=None, limit=50, state_filter=None):
        return {"sessions": [dict(self._row)], "next_cursor": None}

    def active_session_ids(self):
        return {self._row["session_id"]}, True

    def state(self, session_id):
        return dict(self._frame)


def test_session_status_live_path_axes_without_readmodel():
    meta = SessionMeta(
        session_id="ses_k1a_status", agent="eureka", model={}, created_at_ms=0,
        shard_id="shard-1", state="busy", lifecycle="running",
        liveness="active", suspend_kind=None, terminal_resumable=None,
        run_start_seq=3, fencing_token=1,
    )
    row = meta.list_row()
    assert "lifecycle" in row and "liveness" in row and "suspend_kind" in row, row
    assert row["run_id"] == "rs3", row
    frame = meta.frame()
    svc = _LiveStatusService(row, frame)
    status = http_api._opencode_session_status(svc)
    entry = status["ses_k1a_status"]
    assert entry["type"] == "busy", entry
    assert entry.get("lifecycle") == "running", entry
    assert entry.get("liveness") == "active", entry
    assert entry.get("suspend_kind") is None and "suspend_kind" in entry, entry
    assert entry.get("terminal_resumable") is None, entry
    assert entry.get("run_id") == "rs3", entry

    # bare SessionMeta.frame 补 run_id 且不臆造 liveness/suspend_kind 值
    bare = SessionMeta(
        session_id="ses_k1a_bare", agent="eureka", model={}, created_at_ms=0,
        shard_id="shard-1", state="busy", seq=5, run_start_seq=3,
    ).frame()
    assert bare["run_id"] == "rs3", bare
    assert "liveness" in bare and bare["liveness"] is None, bare
    assert "suspend_kind" in bare and bare["suspend_kind"] is None, bare
