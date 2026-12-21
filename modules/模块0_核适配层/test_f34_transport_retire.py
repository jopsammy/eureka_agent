# -*- coding: utf-8 -*-
"""模块17 #5 验收：F34 观察者不杀（传输触发 terminate 退役，G-1 A）+ 根起搏 resume-not-redo。

定位
----
本用例是 `test_f34_eureka_guard.py`（既有终止机制单测集）之外的**新行为**专项：
- RED（反事实）：`transport_terminate_retired=False` 复现旧行为——hang/stale 传输证据
  仍触发 terminate（杀活），证明该断言能红。
- GREEN（正向）：生产默认 `transport_terminate_retired=True`——传输波动只标 abnormal /
  等待 / 升级观察，**terminate 调用 = 0、无会话终态**。
- 仅独立死亡证据（`comm_health.disconnected_confirmed` / 显式 provider）才清理/确死。
- 根起搏保留：续跑 prompt 明示「不要重复已完成的副作用」、投回同一 root（不新建会话、
  不重投已完成副作用）。

上位契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
  §三 P3 / §四判定阶梯 / §五控制权 / §六重启纪律 / §八 #5 / §十 G-1（A 方向）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# 复用既有 fake 核 / fake 桥 harness（fixtures 通过导入变为本模块可用）。
import test_f34_eureka_guard as h  # noqa: E402
from test_f34_eureka_guard import fake_bridge, fake_kernel  # noqa: F401,E402

import f34_eureka_guard as e_guard  # noqa: E402


def _events(guard) -> list:
    return h.read_events(Path(guard.config.events_path))


def _observe_events(guard) -> list:
    return h.events_of(_events(guard), e_guard.TRANSPORT_OBSERVE_KIND)


def _arbitration_terminated(guard) -> list:
    return [
        e
        for e in _events(guard)
        if e.get("kind") == "arbitration" and e.get("status") == "terminated"
    ]


def _child_tree(fake_kernel: h.FakeKernelState) -> None:
    fake_kernel.add_session("ses_root")
    fake_kernel.add_session("ses_child", "ses_root")
    fake_kernel.add_task_part("ses_root", "ses_child")


# ---------------------------------------------------------------------------
# RED：旧行为（传输触发 terminate）——反事实基线，证明断言能红
# ---------------------------------------------------------------------------


def test_transport_terminate_legacy_switch_retired_no_longer_kills(fake_kernel, fake_bridge):
    """G2 退役：旧开关 transport_terminate_retired=False 不再恢复 terminate（无证据永不杀）。"""
    _child_tree(fake_kernel)
    run_dir = h._run_dir("G2-legacy-switch-retired")
    guard = h.make_guard(
        fake_kernel, fake_bridge, run_dir,
        transport_terminate_retired=False,
        death_evidence_provider=None,
    )
    try:
        hit = h.run_until(
            guard, lambda: len(_observe_events(guard)) >= 1, timeout_s=8.0
        )
        assert hit is True, "应走观察/升级路径"
        assert isinstance(guard.config.transport_terminate_retired, bool), "旧开关保留可读"
        assert len(fake_kernel.terminate_calls) == 0, \
            "旧开关 False 不再恢复 terminate（G2 统一退役）"
        assert int(guard.stats["terminate_attempts"]) == 0
        assert len(_arbitration_terminated(guard)) == 0
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# GREEN：生产默认（传输触发 terminate 退役）——观察者不杀
# ---------------------------------------------------------------------------


def test_transport_fluctuation_observes_without_terminate_GREEN(fake_kernel, fake_bridge):
    """GREEN：传输波动（无独立死亡证据）→ 标 abnormal / 等待，terminate=0、无终态。"""
    _child_tree(fake_kernel)
    run_dir = h._run_dir("M17-5-GREEN-observe")
    guard = h.make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        transport_terminate_retired=True,
        death_evidence_provider=lambda: None,
    )
    try:
        hit = h.run_until(
            guard, lambda: len(_observe_events(guard)) >= 1, timeout_s=8.0
        )
        h.red_green("M17-5 GREEN observe emitted", hit, True, False)
        h.red_green(
            "M17-5 GREEN terminate calls",
            len(fake_kernel.terminate_calls),
            0,
            1,
        )
        h.red_green(
            "M17-5 GREEN terminate_attempts",
            int(guard.stats["terminate_attempts"]),
            0,
            1,
        )
        h.red_green(
            "M17-5 GREEN no terminated arbitration",
            len(_arbitration_terminated(guard)),
            0,
            1,
        )
        obs = _observe_events(guard)
        last = obs[-1] if obs else {}
        h.red_green("M17-5 GREEN observe state", last.get("state"), "abnormal", "terminated")
        h.red_green(
            "M17-5 GREEN zero terminalWritten",
            last.get("terminalWritten"),
            False,
            True,
        )
        h.red_green(
            "M17-5 GREEN zero terminateInvoked",
            last.get("terminateInvoked"),
            False,
            True,
        )
        heartbeat = (
            json.loads(Path(guard.config.heartbeat_path).read_text(encoding="utf-8"))
            if Path(guard.config.heartbeat_path).exists()
            else {}
        )
        h.red_green(
            "M17-5 GREEN heartbeat abnormal",
            heartbeat.get("state"),
            "abnormal",
            "terminate",
        )
        h.selfcheck(
            "M17-5 GREEN",
            observe_events=len(obs) >= 1,
            terminate_calls_zero=(len(fake_kernel.terminate_calls) == 0),
            heartbeat_abnormal=(heartbeat.get("state") == "abnormal"),
        )
    finally:
        guard._stop_stream()


# ---------------------------------------------------------------------------
# 仅独立死亡证据才清理
# ---------------------------------------------------------------------------


def test_confirmed_death_still_terminates(fake_kernel, fake_bridge):
    """GREEN：退役后，独立死亡证据（第 4 级）仍允许清理/确死 terminate。"""
    _child_tree(fake_kernel)
    run_dir = h._run_dir("M17-5-GREEN-death")
    guard = h.make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        transport_terminate_retired=True,
        death_evidence_provider=lambda: "process_exit_confirmed",
    )
    try:
        hit = h.run_until(guard, lambda: len(fake_kernel.terminate_calls) > 0)
        h.red_green("M17-5 death cleanup happened", hit, True, False)
        h.red_green(
            "M17-5 death cleanup target",
            h.terminate_ids(fake_kernel),
            ["ses_child"],
            [],
        )
        h.red_green(
            "M17-5 death cleanup confirmed arbitration",
            len(_arbitration_terminated(guard)) >= 1,
            True,
            False,
        )
    finally:
        guard._stop_stream()


def test_comm_disconnected_confirmed_via_comm_health(fake_kernel, fake_bridge):
    """GREEN：与 comm_health 对接——仅 disconnected_confirmed 判死并清理。"""
    import comm_health

    _child_tree(fake_kernel)
    run_dir = h._run_dir("M17-5-GREEN-comm-death")
    try:
        comm_health.reset()
        comm_health.register_channel("f34_to_kernel", "f34<->kernel")
        comm_health.report_death("f34_to_kernel", "process_exit_evidenced")
        view = comm_health.transport_health_view()
        h.red_green(
            "M17-5 comm dead -> disconnected_confirmed",
            view.get("f34_to_kernel"),
            "disconnected_confirmed",
            "abnormal",
        )
        guard = h.make_guard(
            fake_kernel,
            fake_bridge,
            run_dir,
            transport_terminate_retired=True,
            death_evidence_provider=None,
        )
        try:
            hit = h.run_until(guard, lambda: len(fake_kernel.terminate_calls) > 0)
            h.red_green("M17-5 comm death cleanup", hit, True, False)
            h.red_green(
                "M17-5 comm death target", h.terminate_ids(fake_kernel), ["ses_child"], []
            )
        finally:
            guard._stop_stream()
    finally:
        comm_health.reset()


def test_comm_unknown_never_terminates_via_comm_health(fake_kernel, fake_bridge):
    """GREEN：comm slow/unknown（无死亡证据）→ abnormal 观察，永不 terminate。"""
    import comm_health

    _child_tree(fake_kernel)
    run_dir = h._run_dir("M17-5-GREEN-comm-unknown")
    try:
        comm_health.reset()
        comm_health.register_channel("f34_to_kernel", "f34<->kernel")
        comm_health.report_unobservable("f34_to_kernel", "injected_unobservable")
        view = comm_health.transport_health_view()
        h.red_green(
            "M17-5 comm unknown -> abnormal",
            view.get("f34_to_kernel"),
            "abnormal",
            "disconnected_confirmed",
        )
        guard = h.make_guard(
            fake_kernel,
            fake_bridge,
            run_dir,
            transport_terminate_retired=True,
            death_evidence_provider=None,
        )
        try:
            hit = h.run_until(
                guard, lambda: len(_observe_events(guard)) >= 1, timeout_s=8.0
            )
            h.red_green("M17-5 comm unknown observes", hit, True, False)
            h.red_green(
                "M17-5 comm unknown never kills",
                len(fake_kernel.terminate_calls),
                0,
                1,
            )
        finally:
            guard._stop_stream()
    finally:
        comm_health.reset()


# ---------------------------------------------------------------------------
# 根起搏保留：resume-not-redo（不重投已完成副作用）
# ---------------------------------------------------------------------------


def test_root_repacing_resume_not_redo(fake_kernel, fake_bridge):
    """GREEN：确死清理后根起搏续跑——同一 root、续跑 prompt 明示不重复副作用、单次投递。

    RED 反事实：若续跑重投（重复 message.user / 第二次 prompt）= 2，则断言能红。
    """
    fake_kernel.add_session("ses_root")
    run_dir = h._run_dir("M17-5-resume-not-redo")
    guard = h.make_guard(
        fake_kernel,
        fake_bridge,
        run_dir,
        window_ms=250,
        root_strict_windows=3,
        max_root_attempts=42,
        transport_terminate_retired=True,
        death_evidence_provider=lambda: "process_exit_confirmed",
    )
    try:
        hit = h.run_until(
            guard,
            lambda: any(
                e.get("kind") == "root_repacing_result" and e.get("delivered")
                for e in _events(guard)
            ),
            timeout_s=8.0,
        )
        h.red_green("M17-5 resume root repaced", hit, True, False)
        prompts = h.bridge_prompts(fake_bridge)
        h.red_green("M17-5 resume single prompt (no redo)", len(prompts), 1, 2)
        payload = prompts[0]["payload"] if prompts else {}
        text = (payload.get("prompt") or {}).get("text") if payload else None
        h.red_green(
            "M17-5 resume continuation text",
            text,
            e_guard.CONTINUATION_TEXT,
            "从头重做任务",
        )
        h.red_green(
            "M17-5 resume not-redo clause present",
            "不要重复已完成的副作用" in (text or ""),
            True,
            False,
        )
        h.red_green(
            "M17-5 resume same root session",
            prompts[0]["sessionId"] if prompts else None,
            "ses_root",
            "ses_root_new",
        )
        # 未新建会话（不重来）。
        h.red_green(
            "M17-5 resume no new session",
            sorted(fake_kernel.sessions),
            ["ses_root"],
            ["ses_root", "ses_root_new"],
        )
        # 守卫未向核注入重复 message.user（副作用重投观测面）。
        h.red_green(
            "M17-5 resume no duplicate kernel user message",
            len(fake_kernel.messages),
            0,
            1,
        )
        h.selfcheck(
            "M17-5 resume",
            prompts=len(prompts),
            prompt_text=text,
            kernel_sessions=sorted(fake_kernel.sessions),
        )
    finally:
        guard._stop_stream()
