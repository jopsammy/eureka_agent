# -*- coding: utf-8 -*-
"""F701-a G1=A：租约过期收口语义（idle + reason=lease_expired）消费者侧钉死。

背景（人类裁决 2026-11-27 G1=A）：
- prokaryon 租约过期回收的 durable 事实是
  `session.status{status:"idle", reason:"lease_expired"}`（E12 语义，**无**
  `session.terminal`，`TERMINAL_REASONS` 冻结不改）。
- 裁决：不改契约，要求消费者把「idle + reason=lease_expired」当终态等价处理，
  且**能够区分**「正常 idle」与「租约过期收口」。

本套件钉三件事（均为模块0 写面内）：
1. 适配层 `_map_v1_event` 对 `session.status` 的映射必须 **add-only 保留 reason**
   （修复前 reason 被丢弃 → 下游无法区分，RED）。
2. 无 reason 的普通 idle 映射形状不变（不得凭空写入 reason）。
3. 桥侧转发放行且不误标 canonical：`_bp3_is_terminal_bearing` 对普通
   `session.status` 返回 False；`_sse_track_turn` 把 idle 当回合终态；
   序列化帧保留 reason 且无 `canonical:true`。
   这正是渲染层 `isTurnComplete` 的既有判据所需形状
   （`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:2372-2401`：
   非 canonical 的 `session.status` status=idle ⇒ true）。

纪律：无真实核/桥/网络；全部纯函数 + 假 handle；不触碰共享面。
运行（模块目录下）：python -m pytest test_f701a_g1_lease_reclaim_consumer.py -q
"""

from __future__ import annotations

import json
import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


def _kernel_status_event(status, **extra):
    """核 durable 事件原始形状（V1：properties 载荷；`_normalize_event` 转 data）。"""
    properties = {"sessionID": "ses_lease", "status": status}
    properties.update(extra)
    return {"id": "evt_lease_1", "type": "session.status", "properties": properties}


def _mapped_frames(status, **extra):
    normalized = kernel._normalize_event(_kernel_status_event(status, **extra))
    assert normalized is not None
    return kernel._map_v1_event(normalized)


def _cherry_is_turn_complete(frame: dict) -> bool:
    """渲染层既有判据的等价投影（只读文档化，不新增产品判据）。

    来源：EurekaAgentService.ts:2372-2401——`session.status` 且 canonical !== true
    且 status ∈ {idle, terminal} ⇒ 回合结束。canonical 合成帧显式排除。
    """
    if frame.get("type") != "session.status":
        return False
    if frame.get("canonical") is True:
        return False
    return frame.get("data", {}).get("status") in ("idle", "terminal")


def test_lease_expired_reason_preserved_by_adapter():
    """GREEN 判据：idle + reason=lease_expired 映射后 reason 必须保留（add-only）。"""
    frames = _mapped_frames("idle", reason="lease_expired")
    assert len(frames) == 1
    data = frames[0]["data"]
    assert data["status"] == "idle"
    assert data.get("reason") == "lease_expired", (
        "租约过期收口的 reason 在适配层被丢弃：下游无法区分正常 idle 与 lease_expired（G1=A）"
    )


def test_plain_idle_has_no_reason_key():
    """反侧：普通 idle（无 reason）映射形状不变，不得凭空写入 reason。"""
    frames = _mapped_frames("idle")
    data = frames[0]["data"]
    assert data == {"sessionID": "ses_lease", "status": "idle"}
    assert "reason" not in data


def test_lease_expired_frame_is_forwarded_and_terminal_for_consumers():
    """桥侧：放行转发（非 canonical / 非 terminal-bearing）+ 终态跟踪 + reason 随帧透传。"""
    frames = _mapped_frames("idle", reason="lease_expired")
    frame = frames[0]

    # 1. 桥不把普通 session.status 当 terminal-bearing（不投影、不 fail-closed）
    assert bridge._bp3_is_terminal_bearing(frame) is False

    # 2. 桥 D1 回合跟踪把 idle 当终态（lease_expired 因此能收口，不挂超时）
    active: dict = {"ses_lease": {"last_frame": 0.0}}
    assert bridge._sse_track_turn(active, frame, 1.0) == "ses_lease"
    assert "ses_lease" not in active

    # 3. SSE 写出即 json.dumps(event)：reason 必须原样到达客户端
    wire = json.loads(json.dumps(frame, ensure_ascii=False))
    assert wire["data"].get("reason") == "lease_expired"
    assert wire.get("canonical") is not True

    # 4. 该形状命中渲染层既有终态判据（消费者可区分 + 当终态处理）
    assert _cherry_is_turn_complete(wire) is True


def test_busy_status_remains_non_terminal_and_keeps_reason_additive():
    """反侧：busy 仍非终态；reason（若核带）只作附加字段，不改变 status 语义。"""
    frames = _mapped_frames("busy", reason="whatever")
    frame = frames[0]
    assert frame["data"]["status"] == "busy"
    assert frame["data"].get("reason") == "whatever"
    active: dict = {}
    assert bridge._sse_track_turn(active, frame, 1.0) is None
    assert active.get("ses_lease") is not None, "busy 应进入活跃回合跟踪"
    assert _cherry_is_turn_complete(frame) is False
