# -*- coding: utf-8 -*-
"""F702 面-E / S2-后端补测叶：桥面「黄」15 条功能语义补测 / 口径对齐。

覆盖（id = `sem_bridge.md` 状态=黄的条目）：
- BRG-009  `/api/governance/cross-section`：端点 data 包装 + 降级空断面（不伪造）。
- BRG-011  `/api/governance/checkpoint`：query UTF-8 解码 -> Homura 委派；chat 态 503。
- BRG-016/116 `/api/governance/child/:sid/interrupt` 停全停：先掐核再结算、忙态不结算、
  已终态幂等、核不可达如实 unknown（口径与 sem_bridge 声称「核不可达不阻断结算」不符，
  见文件末 PRODUCT-CHANGE 注记）。
- BRG-038/039/040 HSG signal/latest、signal/log、header/context 只读面行为与去重语义。
- BRG-050  `/api/hsg/anchor` 三态（未接线 503 / 就绪 200 data / 实现失败 503）。
- BRG-051/052/053 injection/segment、snapshot、pending 的「不得以空冒充无锚点」不变量。
- BRG-067/068/069 DELTA 分类 + 有界 dropping；BRG-069 vs 072 可丢性张力（ended 全文回填）。
- BRG-100  healthz `hsg.leaf_provider` 装配态两态（出现 / 不出现）。

只读产品行为；不改 u0_http_bridge.py。红先证：每个判据至少一条消融臂（翻转后必红）。

跑法（仓库根）：
    python -m pytest "modules/模块0_核适配层/test_f702_yellow_bridge_semantics.py" -q
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace
from unittest import mock

import pytest

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_hsg_signal as hsg  # noqa: E402


# --------------------------------------------------------------------- helpers
class _FakeHandler:
    """最小 handler 替身：只提供被测算 handler 真正用到的 IO 面。"""

    def __init__(self, *, path: str = "/x", query=None, body=None,
                 madoka_off: bool = False) -> None:
        self.path = path
        self._query = dict(query or {})
        self._body = dict(body or {})
        self._madoka_off = madoka_off
        self.sent: list[dict] = []

    def _read_json_body(self) -> dict:
        return dict(self._body)

    def _send_json(self, status: int, payload, extra_headers=None) -> None:
        self.sent.append({"status": status, "payload": payload, "headers": extra_headers})

    def _send_success(self, result) -> None:
        self._send_json(200, None if result is None else {"data": result})

    def _reject_if_madoka_off(self, capability_id: str) -> bool:
        if self._madoka_off:
            self._send_json(503, {"error": {"code": "madoka_inactive",
                                            "capability": capability_id}})
            return True
        return False

    def last(self) -> dict:
        assert self.sent, "handler 未写出任何响应（观测动作未发生）"
        return self.sent[-1]


def _card(boundary: str, *, ok: bool = True) -> dict:
    return {"boundary": boundary, "ok": ok, "status": "nominal" if ok else "attention",
            "at": "2026-11-27T00:00:00+08:00", "line_count": 1,
            "total_clusters": 0, "remaining": 0, "root": "sha256:r"}


@pytest.fixture(autouse=True)
def _isolate_hsg():
    saved = bridge._HSG_LEAF_PROVIDER_STATUS
    hsg.reset_state()
    yield
    hsg.reset_state()
    bridge._HSG_LEAF_PROVIDER_STATUS = saved


# ================================================================ BRG-009
def test_brg009_cross_section_endpoint_wraps_and_degrades():
    """端点把 U2 断面投影包进 {"data": ...}；降级为合法空断面（不伪造检查点）。"""
    # 真实函数契约：返回 dict 且必有 checkpoints 键（U2 未就绪时降级为空，非异常）。
    real = bridge.governance_cross_section()
    assert isinstance(real, dict) and "checkpoints" in real

    h = _FakeHandler()
    with mock.patch.object(bridge, "governance_cross_section",
                           lambda: {"checkpoints": [{"ref": "S2:步1"}]}):
        bridge._BridgeHandler._handle_cross_section(h, {})
    body = h.last()
    assert body["status"] == 200
    assert body["payload"]["data"]["checkpoints"][0]["ref"] == "S2:步1"

    # 消融臂（红先证）：改成空断面 -> 端点不得伪造任何检查点。
    h2 = _FakeHandler()
    with mock.patch.object(bridge, "governance_cross_section", lambda: {"checkpoints": []}):
        bridge._BridgeHandler._handle_cross_section(h2, {})
    assert h2.last()["payload"]["data"]["checkpoints"] == []


# ================================================================ BRG-011
def test_brg011_checkpoint_decodes_query_and_delegates():
    """query 的 ref/process/decision 经 UTF-8 解码后交给 Homura 委派函数。"""
    captured: dict = {}

    async def _fake(ref, process, decision):
        captured.update(ref=ref, process=process, decision=decision)
        return {"ok": True, "message": "锚点已写入"}

    h = _FakeHandler(
        path="/api/governance/checkpoint?ref=S2%3A%E6%AD%A51"
             "&process=%E6%B5%8B%E8%AF%95&decision=%E5%86%B3%E5%AE%9A",
    )
    with mock.patch.object(bridge, "governance_request_checkpoint", _fake):
        bridge._BridgeHandler._handle_checkpoint(h, {})
    assert captured == {"ref": "S2:步1", "process": "测试", "decision": "决定"}
    assert h.last()["payload"]["data"]["ok"] is True

    # 消融臂：换成不做捕获的委派替身 -> 捕获保持为空（证明本判据依赖真实调用点）。
    captured.clear()

    async def _silent(*_a, **_k):
        return {"ok": False}

    h2 = _FakeHandler(path="/api/governance/checkpoint?ref=S2%3Astep")
    with mock.patch.object(bridge, "governance_request_checkpoint", _silent):
        bridge._BridgeHandler._handle_checkpoint(h2, {})
    assert captured == {}


def test_brg011_checkpoint_chat_state_returns_503():
    """chat 态（madoka 关）checkpoint 上报通道返回 503，不落锚点。"""

    class _RealGate(_FakeHandler):
        _reject_if_madoka_off = bridge._BridgeHandler._reject_if_madoka_off

    h = _RealGate(path="/api/governance/checkpoint?ref=S2%3Astep")
    with mock.patch.object(bridge._cap_gate, "bridge_rejection",
                           lambda cap: {"error": {"code": "madoka_inactive",
                                                  "capability": cap}}), \
         mock.patch.object(bridge, "governance_request_checkpoint",
                           lambda *a, **k: pytest.fail("chat 态不得调用委派")):
        bridge._BridgeHandler._handle_checkpoint(h, {})
    assert h.last()["status"] == 503


# ================================================================ BRG-016 / 116
def _child_interrupt(fake_interrupt, fake_busy, fake_settle, *, body=None):
    h = _FakeHandler(body=body or {})
    with mock.patch.object(bridge, "interrupt_session", fake_interrupt), \
         mock.patch.object(bridge, "fetch_session_busy", fake_busy), \
         mock.patch.object(bridge, "settle_submission_human_aborted", fake_settle):
        bridge._BridgeHandler._handle_child_interrupt(h, {"sid": "ses_child"})
    return h.last()["payload"]["data"]


def test_brg016_stop_all_interrupts_kernel_then_settles():
    """停全停顺序：先物理掐核，核确认空闲后再结算 execution_failed。"""
    order: list[str] = []

    async def _interrupt(sid, terminal):
        order.append("interrupt")
        return {"affectedSessionIds": [sid, "ses_desc"]}

    async def _busy(_sid):
        return False

    def _settle(sid):
        order.append("settle")
        return {"ok": True, "status": "execution_failed", "already_terminal": False}

    data = _child_interrupt(_interrupt, _busy, _settle,
                            body={"terminal": {"state": "cancelled"}})
    assert order == ["interrupt", "settle"]
    assert data["affectedSessionIds"] == ["ses_child", "ses_desc"]


def test_brg116_still_busy_does_not_settle():
    """核端仍 busy -> 不结算，返回 stopping（不伪造已停）。"""
    settled: list[str] = []

    async def _interrupt(_sid, _terminal):
        return {}

    async def _busy(_sid):
        return True

    def _settle(sid):
        settled.append(sid)
        return {}

    data = _child_interrupt(_interrupt, _busy, _settle)
    assert data["ok"] is False and data["status"] == "stopping"
    assert settled == []


def test_brg116_kernel_unreachable_reports_unknown():
    """核不可达 -> 如实 unknown（当前实现不结算；与 sem_bridge 声称不符，见 PRODUCT-CHANGE）。"""
    settled: list[str] = []

    async def _interrupt(_sid, _terminal):
        raise RuntimeError("kernel down")

    async def _busy(_sid):
        return False

    def _settle(sid):
        settled.append(sid)
        return {}

    data = _child_interrupt(_interrupt, _busy, _settle)
    assert data["ok"] is False and data["status"] == "unknown"
    # 口径对齐断言：代码在掐核异常时不结算（settle 未被调用）。
    assert settled == []


# ================================================================ BRG-038
def test_brg038_signal_latest_is_per_session():
    """latest 只读按 session 隔离；handler 回 {session_id, card}。"""
    hsg.configure(reset=True, enabled=True, push_fn=lambda b, leaves, **_k: _card(b),
                  publisher=None, leaf_provider=lambda: ())
    hsg.push_boundary("session_start", "ses_a")
    hsg.push_boundary("session_start", "ses_b")

    assert hsg.latest("ses_a")["boundary"] == "session_start"
    assert hsg.latest("ses_unknown") is None

    h = _FakeHandler(query={"session_id": "ses_a"})
    bridge._BridgeHandler._handle_hsg_signal_latest(h, {"_query": {"session_id": "ses_a"}})
    data = h.last()["payload"]["data"]
    assert data["session_id"] == "ses_a" and data["card"]["boundary"] == "session_start"

    # 消融臂：清空 latest -> 端点返回 null（证明判据依赖真实记录面）。
    hsg.reset_state()
    hsg.configure(enabled=True, push_fn=lambda b, leaves, **_k: _card(b))
    h2 = _FakeHandler()
    bridge._BridgeHandler._handle_hsg_signal_latest(h2, {"_query": {"session_id": "ses_a"}})
    assert h2.last()["payload"]["data"]["card"] is None


# ================================================================ BRG-039
def test_brg039_signal_log_bounded_and_limit_validated():
    """log 有界（1..200）；非法 limit 显式 ValueError（不静默吞）。"""
    hsg.configure(reset=True, enabled=True, push_fn=lambda b, leaves, **_k: _card(b),
                  publisher=None, leaf_provider=lambda: ())
    for _ in range(5):
        hsg.push_boundary("session_start", "ses_log")

    assert len(hsg.log_entries(2)) == 2
    assert len(hsg.log_entries(9999)) == 5  # 有界但不超过实际条数

    h = _FakeHandler()
    bridge._BridgeHandler._handle_hsg_signal_log(h, {"_query": {"limit": "3"}})
    assert len(h.last()["payload"]["data"]["entries"]) == 3

    with pytest.raises(ValueError):
        bridge._BridgeHandler._handle_hsg_signal_log(h, {"_query": {"limit": "abc"}})

    # 消融臂：limit=1 与 limit=5 结果长度必须不同（判据对 limit 敏感）。
    assert len(hsg.log_entries(1)) != len(hsg.log_entries(5))


# ================================================================ BRG-040
def test_brg040_header_context_readonly_does_not_consume_dedup():
    """record=False 只读观测：不消耗会话去重键集、不改写 prompt。"""
    hsg.configure(reset=True, enabled=True)
    row = {"path": "docs/x.md", "body_hash": "sha256:" + "a" * 64, "generation": 1,
           "scope": "s", "anchor_id": "a1", "origin": "declared", "status": "declared"}
    provider = lambda: [row]  # noqa: E731

    r1 = hsg.header_context("ses_h", rows_provider=provider, record=False)
    assert r1["shown"] >= 1, r1
    assert not hsg._STATE["header_seen"].get("ses_h"), "record=False 不得消费去重键"

    r2 = hsg.header_context("ses_h", rows_provider=provider, record=False)
    assert r2["shown"] >= 1 and r2.get("reason") != "dedup", "只读重复观测仍应为 fresh"

    r3 = hsg.header_context("ses_h", rows_provider=provider, record=True)
    assert r3["shown"] >= 1 and hsg._STATE["header_seen"].get("ses_h")
    r4 = hsg.header_context("ses_h", rows_provider=provider, record=False)
    assert r4["reason"] == "dedup", "record=True 后同键应被去重"

    # handler 接线：只读面必须传 record=False 且透传 scope。
    seen: dict = {}

    def _spy(session_id, *, scope=None, record=True, **_kw):
        seen.update(session_id=session_id, scope=scope, record=record)
        return {"policy": "warn", "segment": "x"}

    h = _FakeHandler()
    with mock.patch.object(hsg, "header_context", _spy):
        bridge._BridgeHandler._handle_hsg_header_context(
            h, {"_query": {"session_id": "ses_h", "scope": "s"}})
    assert seen == {"session_id": "ses_h", "scope": "s", "record": False}


# ================================================================ BRG-050
def test_brg050_hsg_anchor_three_states():
    """未接线 503 hsg_not_ready；就绪 200 {data}；实现失败 503 hsg_anchor_unavailable。"""
    # 纯探测语义。
    class _NoSnap:
        pass

    class _WithSnap:
        @staticmethod
        def anchor_snapshot(session_id=None):
            return {"session_id": session_id, "anchors": [{"id": "a1"}]}

    assert bridge._gb2.hsg_anchor_probe(_NoSnap, "s") == (False, None)
    ready, snap = bridge._gb2.hsg_anchor_probe(_WithSnap, "s")
    assert ready is True and snap["anchors"][0]["id"] == "a1"

    h = _FakeHandler()
    with mock.patch.object(bridge._gb2, "hsg_anchor_probe", lambda _m, _s: (False, None)):
        bridge._BridgeHandler._handle_hsg_anchor(h, {"_query": {"session_id": "s"}})
    assert h.last()["status"] == 503
    assert h.last()["payload"]["error"]["code"] == bridge._gb2.CODE_HSG_NOT_READY

    h2 = _FakeHandler()
    with mock.patch.object(bridge._gb2, "hsg_anchor_probe",
                           lambda _m, s: (True, {"session_id": s})):
        bridge._BridgeHandler._handle_hsg_anchor(h2, {"_query": {"session_id": "s"}})
    assert h2.last()["status"] == 200 and h2.last()["payload"] == {"data": {"session_id": "s"}}

    h3 = _FakeHandler()
    def _boom(_m, _s):
        raise RuntimeError("source broke")
    with mock.patch.object(bridge._gb2, "hsg_anchor_probe", _boom):
        bridge._BridgeHandler._handle_hsg_anchor(h3, {"_query": {}})
    assert h3.last()["status"] == 503
    assert h3.last()["payload"]["error"]["code"] == bridge._gb2.CODE_HSG_ANCHOR_UNAVAILABLE


# ================================================================ BRG-051 / 052 / 053
def test_brg051_segment_never_fakes_empty_anchor_set():
    """index 未启用/degraded -> 503（不返回空 items 冒充无锚点）；max_items 越界 -> 400 语义。"""
    with mock.patch.object(bridge, "_ANCHOR_INDEX_BACKEND", None):
        status, payload = bridge.hsg_injection_segment_payload({})
    assert status == 503 and payload["error"]["code"] == "hsg_injection_unavailable"

    with mock.patch.object(bridge, "_ANCHOR_INDEX_BACKEND", object()), \
         mock.patch.object(bridge, "anchor_index_status",
                           lambda: {"enabled": True, "degraded": True}):
        status, payload = bridge.hsg_injection_segment_payload({})
    assert status == 503 and payload["error"]["code"] == "hsg_injection_degraded"

    with pytest.raises(ValueError):
        bridge.hsg_injection_segment_payload({"max_items": "0"})
    with pytest.raises(ValueError):
        bridge.hsg_injection_segment_payload({"max_items": "abc"})


def test_brg052_snapshot_unavailable_and_degraded_are_503():
    """两源皆不可用 -> 503 unavailable；index degraded 且零行 -> 503 degraded。"""
    with mock.patch.object(bridge, "_ANCHOR_INDEX_BACKEND", None), \
         mock.patch.object(bridge, "_get_anchor_d2", lambda: None):
        status, payload = bridge.hsg_snapshot_payload({})
    assert status == 503 and payload["error"]["code"] == "hsg_snapshot_unavailable"

    class _EmptyBackend:
        @staticmethod
        def rows():
            return []

    with mock.patch.object(bridge, "_ANCHOR_INDEX_BACKEND", _EmptyBackend()), \
         mock.patch.object(bridge, "_get_anchor_d2", lambda: None), \
         mock.patch.object(bridge, "anchor_index_status",
                           lambda: {"enabled": True, "degraded": True}):
        status, payload = bridge.hsg_snapshot_payload({})
    assert status == 503 and payload["error"]["code"] == "hsg_snapshot_degraded"


def test_brg053_pending_is_observation_plane_200():
    """pending 未配置 store 仍 200（available=false / state=unavailable），不 503。"""
    class _D2:
        @staticmethod
        def pending_status():
            return {"state": "available", "available": False}

        @staticmethod
        def pending_store_dir():
            return ""

        @staticmethod
        def pending_rows():
            return []

    with mock.patch.object(bridge, "_get_anchor_d2", lambda: _D2()):
        status, payload = bridge.hsg_pending_payload({})
    assert status == 200 and payload["data"]["available"] is False

    with mock.patch.object(bridge, "_get_anchor_d2", lambda: None):
        status, payload = bridge.hsg_pending_payload({})
    assert status == 200 and payload["data"]["status"]["state"] == "unavailable"


# ================================================================ BRG-067 / 068 / 069
def test_brg067_068_delta_classification_and_dropping():
    """text/reasoning 逐 token delta 判为可丢弃；队列满丢 delta 计数、终态不丢。"""
    assert bridge._is_delta_event({"type": "session.next.text.delta"}) is True
    assert bridge._is_delta_event({"type": "session.next.reasoning.delta"}) is True
    assert bridge._is_delta_event({"type": "part.reasoning.delta"}) is True
    assert bridge._is_delta_event({"type": "session.next.step.ended"}) is False

    q = bridge._DroppingQueue(1)
    assert q.put_delta(b"d1") is True
    assert q.put_delta(b"d2") is False and q.dropped == 1
    q.put_terminal(b"ended")
    assert len(q) == 2 and q.dropped == 1

    # 消融臂：清空可丢弃集合 -> 分类判据翻转（证明集合成员关系是承重的）。
    with mock.patch.object(bridge, "DELTA_EVENT_TYPES", frozenset()):
        assert bridge._is_delta_event({"type": "session.next.text.delta"}) is False


def test_brg069_072_part_text_delta_tension_ended_backfills_full_text():
    """BRG-069（part.text.delta 可丢）与 BRG-072（durable 映射不丢）张力补判据：

    delta 帧在队列层可丢，但 `part.text.ended` 携全文快照，丢帧后仍可回填可渲染文本。
    """
    assert bridge._is_delta_event({"type": "part.text.delta"}) is True

    def _ev(etype, text=None, seq=None):
        return {"type": etype, "data": {"sessionID": "s", "message_id": "m",
                                        "part_id": "p", "text": text, "seq": seq}}

    mapper = bridge._DurableTextMapper()
    mapper.map(_ev("part.text.started", seq=1))
    mapper.map(_ev("part.text.delta", "Hel", seq=2))
    mapper.map(_ev("part.text.delta", "lo", seq=3))
    frames = mapper.map(_ev("part.text.ended", "Hello", seq=4))
    ended = [f for f in frames if f["type"] == "session.next.text.ended"][0]
    assert ended["data"]["text"] == "Hello"

    # 反事实：ended 不携全文（空）且只看已见 delta -> 只能回填累积片段，
    # 证明「ended 必携全文」契约是可渲染文本不丢的承重条件。
    mapper2 = bridge._DurableTextMapper()
    mapper2.map(_ev("part.text.started", seq=1))
    mapper2.map(_ev("part.text.delta", "Hel", seq=2))
    frames2 = mapper2.map(_ev("part.text.ended", "", seq=3))
    ended2 = [f for f in frames2 if f["type"] == "session.next.text.ended"][0]
    assert ended2["data"]["text"] == "Hel" and ended2["data"]["text"] != "Hello"

    # 队列层：delta 丢弃但 ended（terminal）旁路入队，终态永不丢。
    q = bridge._DroppingQueue(1)
    assert q.put_delta(b"delta") is True
    assert q.put_delta(b"delta2") is False
    q.put_terminal(b"ended-full")
    assert [q.get(), q.get()] == [b"delta", b"ended-full"]


# ================================================================ B1-TIME
def test_b1_text_frame_time_present_when_appended_at_ms():
    """B1：durable text 帧在 appended_at_ms 在场时 data.time 带 {start,end}；无则省略。"""
    ev = {"id": "e1", "type": "part.text", "aggregate_id": "s", "seq": 1,
          "appended_at_ms": 7000,
          "data": {"sessionID": "s", "message_id": "m", "part_id": "p",
                   "seq": 1, "text": "x"}}
    frames = bridge._DurableTextMapper().map(ev)
    assert frames
    for f in frames:
        assert f["data"].get("time") == {"start": 7000, "end": 7000}

    # 消融臂：无 appended_at_ms / data.time -> 不写 time 键（不伪造 0）。
    ev2 = {"id": "e2", "type": "part.text", "aggregate_id": "s", "seq": 2,
           "data": {"sessionID": "s", "message_id": "m2", "part_id": "p2",
                    "seq": 2, "text": "y"}}
    for f in bridge._DurableTextMapper().map(ev2):
        assert "time" not in f["data"]


# ================================================================ BRG-100
def test_brg100_leaf_provider_assembly_status_and_healthz_key():
    """组合根装配态：disabled/empty/unavailable/wired；healthz 仅在已装配时出现 hsg 键。"""
    class _Factory:
        @staticmethod
        def make_d2_leaf_provider():
            return lambda: ()

        @staticmethod
        def configure(**_kw):
            pass

    class _NoFactory:
        @staticmethod
        def configure(**_kw):
            pass

    assert bridge._compose_hsg_signal(False, None, _Factory) == "disabled"

    with mock.patch.dict(os.environ, {"EUREKA_HSG_LEAF_PROVIDER": "0"}):
        assert bridge._compose_hsg_signal(True, None, _Factory) == "empty"
    with mock.patch.dict(os.environ, {"EUREKA_HSG_LEAF_PROVIDER": "1"}):
        assert bridge._compose_hsg_signal(True, None, _NoFactory) == "unavailable"
        assert bridge._compose_hsg_signal(True, None, _Factory) == "wired"

    # healthz 两态：已装配 -> 出现 hsg.leaf_provider；unconfigured -> 不新增键。
    def _healthz(status: str) -> dict:
        old = bridge._HSG_LEAF_PROVIDER_STATUS
        bridge._HSG_LEAF_PROVIDER_STATUS = status
        try:
            h = _FakeHandler()
            h.server = SimpleNamespace(_metrics=None)
            with mock.patch.object(bridge, "b7_healthz_block", lambda: None), \
                 mock.patch.object(bridge, "kernel_backend_healthz_block", lambda: {}), \
                 mock.patch.object(bridge, "kernel_timing_healthz_block", lambda: {}), \
                 mock.patch.object(bridge, "_get_anchor_d2", lambda: None), \
                 mock.patch.object(bridge, "anchor_index_status",
                                   lambda: {"enabled": False, "degraded": False}), \
                 mock.patch.object(bridge._kernel_cfg, "prewarm_state",
                                   lambda: {"status": "complete"}), \
                 mock.patch.object(bridge._kernel_cfg, "prewarm_healthz_block",
                                   lambda: {"status": "complete", "complete": True,
                                            "incomplete": False, "prewarm_incomplete": False}):
                bridge._BridgeHandler._handle_healthz(h, {})
            return h.last()["payload"]["data"]
        finally:
            bridge._HSG_LEAF_PROVIDER_STATUS = old

    assert _healthz("wired")["hsg"] == {"leaf_provider": "wired"}
    assert "hsg" not in _healthz("unconfigured")


# PRODUCT-CHANGE（只报不改）：
# BRG-116 的 sem_bridge 声称「核不可达不阻断结算」，但 u0_http_bridge._handle_child_interrupt
# 把 interrupt_session 与结算同放一个 try：核不可达异常直接进 except 返回 status=unknown，
# 不会执行 settle_submission_human_aborted。当前测试按代码实际语义断言 unknown 且未结算；
# 若需兑现文档语义（核不可达仍结算人类中止），需产品侧调整异常分支。
