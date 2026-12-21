"""B9（F702 残差 R-1）：容量上限是 **per-shard bound**（每分片自界内存）。

语义（不变量 INV-B-6，见面-B `face-spec.md §二`）：
- ``EUREKA_MAX_SESSIONS``（``ExecConfig.max_sessions``，默认 2048）是**单个执行分片**内
  ``_sessions`` 驻留会话数的上限；**不是**跨分片全局上限。
- 全局总量 = 分片数 × 上限；每分片独立淘汰、互不共享锁（**不引入跨分片全局锁**）。
- 只在插入点触发、超限批量降到低水位；活跃/受保护会话永不误淘汰（本文件只验「单分片有界」）。

跑法（仓库根）：
    python -m pytest "modules/模块i_EurekaProkaryon/session/test_b9_per_shard_bound.py" -q

时间墙：``session/conftest.py``（单案 ≤30s / 整轮 ≤120s；代码级 Timer + os._exit）。
"""

from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402


def _make_service(*, max_sessions: int, instance_id: str) -> ExecutionService:
    """单分片执行面（无 pool / 无 controller：会话不被 lease 保护，便于验纯容量边界）。"""
    config = ExecConfig.from_env(
        env={
            "EUREKA_MAX_SESSIONS": str(max_sessions),
            "EUREKA_INSTANCE_ID": instance_id,
            "EUREKA_TURN_STEPS": "1000",
            "EUREKA_TURN_STEP_MS": "20",
        }
    )
    assert config.max_sessions == max_sessions
    return ExecutionService(port=FakeEventPort(), pool=None, controller=None, config=config)


def _create(service: ExecutionService) -> str:
    sid = new_session_id()
    # FakeEventPort 的 append 需 active lease（fencing）；execution 侧 controller=None
    # ⇒ 会话自身不持 lease（不被 lease 判据保护），便于验纯容量边界。
    service.port.acquire(session_id=sid, executor_id="b9-test", shard_id="shard-1",
                         ttl_ms=300000)
    status, frame = service.create_session(
        {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "session_id": sid}
    )
    assert status == 201, frame
    return sid


def test_single_shard_resident_never_exceeds_limit():
    """单分片：连续建 24 个会话 → 每次 create 返回后 resident ≤ 上限（8）。"""
    limit = 8
    total = 24
    service = _make_service(max_sessions=limit, instance_id="b9-bound-a")
    max_resident = 0
    for _ in range(total):
        _create(service)
        resident = len(service._sessions)
        max_resident = max(max_resident, resident)
        assert resident <= limit, f"单分片 resident {resident} > 上限 {limit}"

    assert max_resident <= limit
    assert len(service._sessions) <= limit
    # 超限确有淘汰发生（不是「从未触发」的假绿）
    assert int(service._counters["sessions_evicted_total"]) > 0


def test_per_shard_bound_total_is_shards_times_limit():
    """两分片独立实例：各建 24 → 各自 ≤8；合计 = 2 × 8（per-shard，非全局 8）。"""
    limit = 8
    total = 24
    shard_a = _make_service(max_sessions=limit, instance_id="b9-bound-shard-a")
    shard_b = _make_service(max_sessions=limit, instance_id="b9-bound-shard-b")
    for _ in range(total):
        _create(shard_a)
        _create(shard_b)

    assert len(shard_a._sessions) <= limit
    assert len(shard_b._sessions) <= limit
    combined = len(shard_a._sessions) + len(shard_b._sessions)
    # per-shard bound：合计允许超过单分片上限（两个分片各自有界），且上界 = 分片数 × 上限
    assert combined > limit, "若合计恒 ≤ 单分片上限，说明误引入跨分片全局上限"
    assert combined <= 2 * limit
    assert int(shard_a._counters["sessions_evicted_total"]) > 0
    assert int(shard_b._counters["sessions_evicted_total"]) > 0


def test_zero_limit_disables_eviction_is_per_shard_switch():
    """``EUREKA_MAX_SESSIONS=0`` = 关闭淘汰（回退开关，仍是每实例单点开关）。"""
    service = _make_service(max_sessions=0, instance_id="b9-bound-off")
    for _ in range(12):
        _create(service)
    assert len(service._sessions) == 12
    assert int(service._counters["sessions_evicted_total"]) == 0
