"""f43 robustness2: `prebuilt_build` phase display contract (bringup / startup_ui).

锁定两点：
1. 只有 chatbox+prebuilt 的 run 通过 `run.phase_order` 动态携带 `prebuilt_build`；
   全局相序/dev/full 默认 13 相不变。
2. UI 侧真实显示该相（label 非「未知」）；且这是**真校验**——若 run 相序不含它，
   stream 会冻结为 unknown_phase（反事实/红先证，防「假显示」）。
"""

from __future__ import annotations

import bringup_events
from startup_ui import engine, phases
from startup_ui.events import EventStream


def _run_started(seq: int, order: list[str]) -> dict:
    return {
        "schema": "eureka-bringup-event/v0.1",
        "run_id": "r1",
        "seq": seq,
        "phase_id": "run",
        "status": "started",
        "detail": "run start",
        "evidence_ref": ["producer_pid=1"],
        "terminal": False,
        "run": {
            "tag": "t",
            "offset": 0,
            "producer_kind": "start_dev",
            "producer_pid": 1,
            "phase_order": order,
        },
    }


def _phase(seq: int, phase_id: str, status: str, detail: str, **extra) -> dict:
    ev = {
        "schema": "eureka-bringup-event/v0.1",
        "run_id": "r1",
        "seq": seq,
        "phase_id": phase_id,
        "status": status,
        "detail": detail,
        "evidence_ref": ["test"],
        "terminal": status != "started",
    }
    ev.update(extra)
    return ev


def test_phase_order_default_is_unchanged():
    order = bringup_events.phase_order_for(prebuilt=False)
    assert order == list(bringup_events.PHASE_ORDER)
    assert len(order) == 13
    assert "prebuilt_build" not in order


def test_phase_order_prebuilt_inserts_before_dev_spawn():
    order = bringup_events.phase_order_for(prebuilt=True)
    assert "prebuilt_build" in order
    assert order.index("prebuilt_build") == order.index("dev_spawn") - 1
    assert len(order) == 14


def test_label_known():
    assert "未知" not in phases.phase_label("prebuilt_build")
    assert "预构建" in phases.phase_label("prebuilt_build")
    order = bringup_events.phase_order_for(prebuilt=True)
    assert phases.is_known_phase("prebuilt_build", order)
    assert phases.is_known_phase("prebuilt_build", None)


def test_stream_accepts_and_displays_prebuilt_build():
    order = bringup_events.phase_order_for(prebuilt=True)
    stream = EventStream()
    stream.feed_obj(_run_started(1, order))
    stream.feed_obj(_phase(2, "prebuilt_build", "started", "正在准备预构建 UI…"))
    stream.feed_obj(_phase(3, "prebuilt_build", "ok", "预构建就绪", duration_ms=4200))
    assert not stream.anomalies
    snap = engine.evaluate(stream.events, stream.anomalies, stream.phase_order)
    view = {p.phase_id: p for p in snap.phases}["prebuilt_build"]
    assert view.status == "ok"
    assert "预构建" in view.label
    assert snap.progress_total == 14


def test_stream_freezes_when_order_lacks_prebuilt_build():
    # 反事实：run 相序不含 prebuilt_build，却写该相 => 真校验应冻结（unknown_phase），
    # 证明 UI 不是无条件假显示。
    default_order = bringup_events.phase_order_for(prebuilt=False)
    stream = EventStream()
    stream.feed_obj(_run_started(1, default_order))
    stream.feed_obj(_phase(2, "prebuilt_build", "started", "不应被接受"))
    assert stream.anomalies
    assert stream.anomalies[0].code == "unknown_phase"
