# -*- coding: utf-8 -*-
"""U5p 子会话淘汰 / 周期清理（Wave 5）——RED→GREEN + 合成 soak。

变更档：.trae/documents/20261205_模块0p_子会话淘汰与周期清理.md
冻结策略：test_reports/longrun_soak/GOVERNANCE_POLICY.md §3
授权：approval_ref=human-20261205-longrun-soak

红先证（旧行为反事实，全部对本文件 GREEN 期望断言）：
- RED-1：无终态淘汰 → 2050 终态全留（terminal_count=2050 > 2000）。
- RED-2：reconcile_stale 无生产调用点 / 无 periodic_maintenance → AttributeError。
- RED-3：以现有 remove 语义淘汰后 get() 复活为 requested（无 tombstone）。
- RED-4：桥 `_sidecar_kernel_reconciler` 未接 reconcile_stale/淘汰（无 `_bridge_periodic_tick`）。

GREEN（本文件断言的新行为）：
- G1 终态有界（数量 2000）。
- G2 终态 TTL 淘汰。
- G2b tombstone：archived/unknown，且绝不复活 requested。
- G3 非终态不淘汰。
- G4 周期维护调用 reconcile_stale + 淘汰（合成 soak）。
- G5 桥既有周期看护 tick 调用 periodic_maintenance（不新增线程）。
- G6 周期维护异常有界捕获（不拖垮桥看护）。
- G0 默认 env 值；G7 `EUREKA_SUBAGENT_EVICTION=0` 回退旧行为。

环境：纯内存；无 IO/网络；不碰共享栈/DB。
运行：python -m pytest modules/模块0_核适配层/test_u0_subagent_eviction.py -v
"""

import os
import sys
import unittest
from unittest import mock

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _state():
    import 模块0_核适配层.u0_subagent_state as m  # noqa: N813

    return m


_ENV_KEYS = (
    "EUREKA_SUBAGENT_EVICTION",
    "EUREKA_SUBAGENT_TERMINAL_MAX",
    "EUREKA_SUBAGENT_TERMINAL_TTL_S",
)


class _EnvClean(unittest.TestCase):
    def setUp(self):
        self._saved = {k: os.environ.get(k) for k in _ENV_KEYS}
        for k in _ENV_KEYS:
            os.environ.pop(k, None)

    def tearDown(self):
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


class G0_Defaults(_EnvClean):
    def test_g0_default_env_values(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1)
        self.assertEqual(reg.terminal_max, 2000)
        self.assertEqual(reg.terminal_ttl_ms, 86400 * 1000)
        self.assertTrue(reg.eviction_enabled)


class G1_CountBound(_EnvClean):
    def test_g1_terminal_bounded_by_count_2000(self):
        m = _state()
        n = 2050
        reg = m.SubagentStateRegistry(now=lambda: 1_000_000, terminal_max=2000, terminal_ttl_ms=0)
        for i in range(n):
            reg.settle_from_evidence("c%05d" % i, "succeeded", at=1_000_000 + i)
        # 有界：终态条数不超过 2000
        self.assertEqual(reg.terminal_count(), 2000)
        self.assertEqual(reg.size(), 2000)
        # 最早 50 被淘汰为 tombstone
        self.assertTrue(reg.is_archived("c00000"))
        self.assertFalse(reg.is_archived("c02049"))
        # 淘汰后 get 不得复活为 requested
        g = reg.get("c00000")
        self.assertEqual(g["state"], "unknown")
        self.assertTrue(g.get("archived"))
        self.assertNotEqual(g["state"], "requested")


class G2_Ttl(_EnvClean):
    def test_g2_terminal_ttl_eviction(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1000, terminal_max=2000, terminal_ttl_ms=5000)
        reg.settle_from_evidence("told", "succeeded", at=1000)
        reg.settle_from_evidence("tnew", "succeeded", at=6500)
        evicted = reg.evict_terminal(at=7000)
        self.assertGreaterEqual(evicted, 1)
        self.assertTrue(reg.is_archived("told"))  # age 6000 > 5000
        self.assertFalse(reg.is_archived("tnew"))  # age 500 < 5000


class G2b_Tombstone(_EnvClean):
    def test_g2b_tombstone_no_revival(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1000, terminal_max=2, terminal_ttl_ms=0)
        reg.settle_from_evidence("a", "succeeded", at=1000)
        reg.settle_from_evidence("b", "succeeded", at=1001)
        reg.settle_from_evidence("c", "succeeded", at=1002)  # 触发淘汰 a
        self.assertTrue(reg.is_archived("a"))
        g = reg.get("a")
        self.assertEqual(g["state"], "unknown")
        self.assertTrue(g.get("archived"))
        self.assertNotEqual(g["state"], "requested")
        proj = reg.project("a")
        self.assertTrue(proj["isTerminal"])
        self.assertFalse(proj["isRunning"])
        self.assertTrue(proj.get("archived"))
        self.assertEqual(proj.get("priorState"), "succeeded")
        # 从未出现的 id 仍按缺省 requested（不改变旧读面语义）
        self.assertEqual(reg.get("never-seen")["state"], "requested")


class G3_NonTerminalKept(_EnvClean):
    def test_g3_non_terminal_not_evicted(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1, terminal_max=2, terminal_ttl_ms=0)
        for i in range(10):
            reg.drive_to("r%d" % i, "running", at=1)
        evicted = reg.evict_terminal(at=10_000_000)
        self.assertEqual(evicted, 0)
        self.assertEqual(reg.size(), 10)
        for i in range(10):
            self.assertEqual(reg.get("r%d" % i)["state"], "running")
            self.assertFalse(reg.is_archived("r%d" % i))


class G4_PeriodicMaintenance(_EnvClean):
    def test_g4_periodic_maintenance_synthetic_soak(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1_000_000, terminal_max=1, terminal_ttl_ms=0)
        orig = m._PRODUCTION_REGISTRY
        m._PRODUCTION_REGISTRY = reg
        try:
            reg.drive_to("stale-run", "running", at=1_000_000)
            reg.settle_from_evidence("t0", "succeeded", at=1_000_000)
            reg.settle_from_evidence("t1", "succeeded", at=1_000_001)  # 淘汰 t0（max=1）
            self.assertTrue(reg.is_archived("t0"))
            calls = {"n": 0}
            real = m.reconcile_stale

            def _spy(at=None):
                calls["n"] += 1
                return real(at)

            with mock.patch.object(m, "reconcile_stale", _spy):
                stats = m.periodic_maintenance(at=1_000_000 + m.DEFAULT_STALE_MAX_AGE_MS + 1)
            self.assertEqual(calls["n"], 1)  # 周期维护确实调用 reconcile_stale
            self.assertGreaterEqual(stats["swept"], 1)  # 陈旧非终态被扫
            self.assertEqual(reg.get("stale-run")["state"], "unknown")
        finally:
            m._PRODUCTION_REGISTRY = orig


class G5_BridgeWiring(_EnvClean):
    def test_g5_bridge_periodic_tick_invokes_maintenance(self):
        import 模块0_核适配层.u0_http_bridge as bridge  # noqa: N813

        self.assertTrue(hasattr(bridge, "_bridge_periodic_tick"))
        seen = []
        with mock.patch.object(
            bridge._subagent_state, "periodic_maintenance", lambda *a, **k: seen.append(1)
        ):
            with mock.patch.object(bridge, "_sidecar_kernel_reconcile_once", lambda *a, **k: None):
                bridge._bridge_periodic_tick(12345)
        self.assertEqual(seen, [1])

    def test_g6_periodic_exception_bounded(self):
        import 模块0_核适配层.u0_http_bridge as bridge  # noqa: N813

        before = bridge._SUBAGENT_MAINT_ERR[0]

        def _boom(*a, **k):
            raise RuntimeError("synthetic maintenance failure")

        with mock.patch.object(bridge._subagent_state, "periodic_maintenance", _boom):
            with mock.patch.object(bridge, "_sidecar_kernel_reconcile_once", lambda *a, **k: None):
                bridge._bridge_periodic_tick(12345)  # 不得抛出
        self.assertGreaterEqual(bridge._SUBAGENT_MAINT_ERR[0], before + 1)


class G7_EnvOff(_EnvClean):
    def test_g7_eviction_off_reverts_old_behavior(self):
        m = _state()
        os.environ["EUREKA_SUBAGENT_EVICTION"] = "0"
        reg = m.SubagentStateRegistry(now=lambda: 1, terminal_max=2, terminal_ttl_ms=0)
        self.assertFalse(reg.eviction_enabled)
        for i in range(5):
            reg.settle_from_evidence("s%d" % i, "succeeded", at=1)
        self.assertEqual(reg.terminal_count(), 5)  # 旧行为：不淘汰
        self.assertFalse(reg.is_archived("s0"))


class R_RegressionReadPath(_EnvClean):
    def test_r1_remove_clears_tombstone(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1, terminal_max=1, terminal_ttl_ms=0)
        reg.settle_from_evidence("a", "succeeded", at=1)
        reg.settle_from_evidence("b", "succeeded", at=2)  # 淘汰 a
        self.assertTrue(reg.is_archived("a"))
        reg.remove("a")  # 显式删除：彻底遗忘（非淘汰）
        self.assertFalse(reg.is_archived("a"))
        self.assertEqual(reg.get("a")["state"], "requested")

    def test_r2_clear_resets_new_structures(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1, terminal_max=1, terminal_ttl_ms=0)
        reg.settle_from_evidence("a", "succeeded", at=1)
        reg.settle_from_evidence("b", "succeeded", at=2)
        self.assertTrue(reg.is_archived("a"))
        reg.clear()
        self.assertEqual(reg.size(), 0)
        self.assertEqual(reg.terminal_count(), 0)
        self.assertFalse(reg.is_archived("a"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
