#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""shard 回收根修 A+B 红先证（同一 task_id 续接）。

人类裁决 A+B：
- A：`router._recover` 写 failed 前二次探活；shard 实际可服务 ⇒ 不写 failed、复活、在飞 run 继续。
- B：`pool.mark_dead` 去粘性；`shard_serviceable`/`reprobe` 探活成功可清 dead；真死恒不可复活。

RED（修复前）：①可服务 shard 仍被 `_recover` 写 failed；②`mark_dead` 后 `shard_serviceable` 因 dead
短路恒 False（不可复活）。GREEN（修复后）：①可服务不写终态；②可复活；③真死仍写一次带码；④幂等。

进程内 FakeEventPort + 受控 Pool 子类；无 dev / 无真核 / 无桥 / 无 live。
"""
from __future__ import annotations

import os
import sys
import types
import uuid

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from event_port import Envelope  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402


class _RecoverPort(FakeEventPort):
    """router._recover 以 shard_id= 调 release；生产 GatewayEventPort 接受，测试双补容。"""

    def release(self, *, session_id, executor_id, fencing_token, shard_id=None):  # noqa: ANN001
        return super().release(session_id=session_id, executor_id=executor_id,
                               fencing_token=fencing_token)


class _FakePool:
    """可控探活结果的池桩（shard-1，无存活分片以跳过 _recover 重放分支）。"""

    def __init__(self, *, serviceable: bool, dead: bool = True) -> None:
        self._serviceable = bool(serviceable)
        self.dead = {"shard-1"} if dead else set()
        self.mark_state_calls = 0

    def refresh(self):
        return []

    def dead_shards(self):
        return set(self.dead)

    def alive_shards(self):
        return []

    def shard_serviceable(self, shard_id, timeout_s=1.0):  # noqa: ANN001
        return self._serviceable

    def reprobe(self, shard_id, *, timeout_s=1.0):  # noqa: ANN001
        return self._serviceable

    def mark_state(self, session_id, state):  # noqa: ANN001
        self.mark_state_calls += 1


def _make_inflight():
    port = _RecoverPort()
    sid = "ses_" + uuid.uuid4().hex[:20]
    lease = port.acquire(session_id=sid, executor_id="exec-shard-1",
                         shard_id="shard-1", ttl_ms=30000)
    port.append(Envelope(aggregate_id=sid, type="part.text.delta",
                         data={"message_id": "msg_x", "text": "x"},
                         fencing_token=int(lease.fencing_token)))
    meta = SessionMeta(
        session_id=sid, agent="eureka", model={"provider": "p", "model_id": "m"},
        created_at_ms=0, shard_id="shard-1", state="busy",
        fencing_token=int(lease.fencing_token),
    )
    return port, sid, meta


def _recover(port, pool, meta):
    shim = types.SimpleNamespace(port=port, pool=pool)
    shim._closed_terminal = RouterService._closed_terminal
    RouterService._recover(shim, meta)


def _terminals(port, sid):
    return [r for r in port.fetch_events(session_id=sid, after_seq=-1, limit=5000)
            if r["type"] == "session.terminal"]


# ---------------------------------------------------------------------------
# 1) 可服务（误判/自愈）→ _recover 不写 failed，在飞 run 继续
# ---------------------------------------------------------------------------
def test_recover_skips_failed_when_shard_serviceable():
    port, sid, meta = _make_inflight()
    pool = _FakePool(serviceable=True, dead=True)

    _recover(port, pool, meta)

    assert _terminals(port, sid) == [], "可服务 shard 不得被 _recover 写 failed 终态"
    assert meta.state != "terminal", f"会话不应被判终态: {meta.state}"
    assert meta.recovered_from is None, meta.recovered_from


# ---------------------------------------------------------------------------
# 2) mark_dead 去粘性：serviceable=True 时 shard_serviceable/reprobe 复活成功
# ---------------------------------------------------------------------------
class _ProbePool(Pool):
    """受控 healthz：恒通过（进程级真死由 manage_processes/port 另行判定）。"""

    def _probe_healthz(self, port, timeout_s=1.0):  # noqa: ANN001
        return True


def _probe_pool() -> Pool:
    p = _ProbePool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                   manage_processes=False, shard_ids=["shard-1"])
    p._shards["shard-1"].port = 12345  # 逻辑分片给真实口，供探活路径
    return p


def test_mark_dead_is_revivable_when_serviceable():
    pool = _probe_pool()
    pool.mark_dead("shard-1")
    assert "shard-1" in pool.dead_shards(), "mark_dead 后应处 dead"

    assert pool.shard_serviceable("shard-1") is True, "探活成功应可服务（去粘性）"
    assert "shard-1" not in pool.dead_shards(), "探活成功后应清除 dead"

    # 再次 mark_dead → reprobe 仍可复活
    pool.mark_dead("shard-1")
    assert pool.reprobe("shard-1") is True
    assert "shard-1" not in pool.dead_shards()


# ---------------------------------------------------------------------------
# 3) 真死（serviceable=False）→ W5 分叉1=A：interrupted(resumable=True) 写一次
# ---------------------------------------------------------------------------
def test_recover_true_death_writes_interrupted_resumable():
    port, sid, meta = _make_inflight()
    pool = _FakePool(serviceable=False, dead=True)

    _recover(port, pool, meta)

    terms = _terminals(port, sid)
    assert len(terms) == 1, [r["type"] for r in port.fetch_events(session_id=sid)]
    assert terms[0]["data"]["reason"] == "interrupted"
    assert terms[0]["data"]["resumable"] is True
    assert terms[0]["data"]["failed_shard_id"] == "shard-1"
    assert terms[0]["data"].get("error_code") is None, "interrupted 不得携带 error_code"


# ---------------------------------------------------------------------------
# 4) 幂等：重复 _recover / 重复 mark_dead 不重复 terminal
# ---------------------------------------------------------------------------
def test_recover_and_mark_dead_idempotent_no_duplicate_terminal():
    port, sid, meta = _make_inflight()
    pool = _FakePool(serviceable=False, dead=True)

    _recover(port, pool, meta)   # 第一次写 failed
    _recover(port, pool, meta)   # 第二次：已终态 → 不重复写

    assert len(_terminals(port, sid)) == 1, "重复 _recover 不得重复 terminal"

    # mark_dead 幂等：重复置位无副作用；探活仍可复活
    p = _probe_pool()
    p.mark_dead("shard-1")
    p.mark_dead("shard-1")
    assert "shard-1" in p.dead_shards()
    assert p.shard_serviceable("shard-1") is True
    assert p.shard_serviceable("shard-1") is True  # 幂等
    assert "shard-1" not in p.dead_shards()
