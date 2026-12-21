# -*- coding: utf-8 -*-
"""U0 桥侧子会话并列与并发治理套件（f14 SB4 / E56）。

变更文档：.trae/documents/20261001_模块0_子会话并列与并发治理.md
依据：spec §三 E56 / §四 I7·I8·I9·M1/M2/M3 / §6.5 SB4 / §九 白名单 / §十 Skill；
      plans/01 §5.1（并列语义）/§5.2（消灭单指针族）/§5.3（并发治理·现状无执行点）
      /§5.4（聚合层）/§10.2（E56 判据）；
      契约（只读消费）= public/config_template/subagent_limits.schema.json（SB0① 冻结）。

钉住的消费方契约（batch 模型 + 并发预算 = 配置契约的唯一运行期消费口）：
- R0（红主断言·修前红）：`u0_subagent_batch` 模块不存在 → ImportError（结构性导入红）。
- R1（红主断言·修前红）：现状桥侧**无并发执行点**——当时契约默认（maxParallelPerBatch=2
  / maxParallelGlobal=3）超限**不报错**（无 fail-loud）。契约 2.0.0 起默认改为 0/0 = 该维不设硬上限
  （桥侧固定并发锁退役，容量由新核 AEP 承担）；本套件对「默认 0/0」与「显式 2/3」两条路径分别钉住。
- R2（红主断言·修前红）：合成器幂等集为模块级单例、**无父域 namespace**、无上限。

用例族（判据照抄 plans/01 §10.2 E56 行）：
- B batch 模型：有序 children / 唯一性 fail-loud / 非法值 fail-loud；
- P 并发上限执行点：显式 2/3 超限 **fail-loud**（红→绿）/ 默认 0/0 = 该维不设硬上限 /
  幂等 release / 合法放行；
- I batch 幂等隔离：父域 namespace 隔离（同 key 不同父域不串扰）+ 有界（无界增长消除）+
  溢出不得整体 clear（防重放）；
- A 聚合层：按 batch/depth/role 计数（totalCount/activeCount/omittedCount）；
- F 契约位：orchestrator（集群调度器）仅契约位，归 F15。

mock 手法（popper-sword-coding 手法 #5/#7）：limits 用**真实冻结契约**（非手写镜像）；
消融 = 摘并发执行点（reserve 校验）→ 超限红重现。
窗口常量：本套件为纯函数单测（同步求值），无时间窗。

运行方式：`python -m pytest modules/模块0_核适配层/test_u0_subagent_batch.py -v`
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _m():
    """延迟导入（修前 ImportError = R0 结构性红）。"""
    import 模块0_核适配层.u0_subagent_batch as m  # noqa: N813

    return m


class TestBatchModel(unittest.TestCase):
    """B：DelegationBatch 模型（§5.1）。"""

    def test_create_batch_ordered_children(self) -> None:
        m = _m()
        b = m.create_batch("batch_1", "parent_1", ["c1", "c2", "c3", "c4", "c5", "c6", "c7", "c8"])
        self.assertEqual(b.batch_id, "batch_1")
        self.assertEqual(b.parent_id, "parent_1")
        self.assertEqual(list(b.children), ["c1", "c2", "c3", "c4", "c5", "c6", "c7", "c8"])
        self.assertEqual(b.index_of("c5"), 4)
        self.assertTrue(b.contains("c8"))

    def test_duplicate_children_fail_loud(self) -> None:
        m = _m()
        with self.assertRaises(m.BatchError):
            m.create_batch("batch_1", "parent_1", ["c1", "c1"])

    def test_invalid_ids_fail_loud(self) -> None:
        m = _m()
        with self.assertRaises(m.BatchError):
            m.create_batch("", "parent_1", ["c1"])
        with self.assertRaises(m.BatchError):
            m.create_batch("batch_1", "", ["c1"])
        with self.assertRaises(m.BatchError):
            m.create_batch("batch_1", "parent_1", [""])


class TestConcurrencyBudget(unittest.TestCase):
    """P：并发上限执行点（§5.3）——超限 **fail-loud**；0 = 该维不设硬上限（契约 2.0.0）。"""

    def _budget(self, m, per_batch=2, global_=3):
        return m.ConcurrencyBudget({"maxParallelPerBatch": per_batch, "maxParallelGlobal": global_, "timeouts": {}})

    def test_over_batch_limit_fail_loud(self) -> None:
        m = _m()
        b = self._budget(m, per_batch=2, global_=3)
        b.reserve("c1", parent_id="p1", batch_id="batch_1")
        b.reserve("c2", parent_id="p1", batch_id="batch_1")
        # 红锚（修前）：无执行点 ⇒ 不抛；修后：必须 fail-loud
        with self.assertRaises(m.ConcurrencyLimitError):
            b.reserve("c3", parent_id="p1", batch_id="batch_1")
        # 失败不产生副作用（未记入活跃）
        self.assertEqual(b.batch_active_count("batch_1"), 2)

    def test_over_global_limit_fail_loud(self) -> None:
        m = _m()
        b = self._budget(m, per_batch=0, global_=3)  # per_batch=0 ⇒ 不设该批上限
        b.reserve("c1", parent_id="p1", batch_id="b1")
        b.reserve("c2", parent_id="p1", batch_id="b2")
        b.reserve("c3", parent_id="p1", batch_id="b3")
        with self.assertRaises(m.ConcurrencyLimitError):
            b.reserve("c4", parent_id="p1", batch_id="b4")
        self.assertEqual(b.global_active_count(), 3)

    def test_release_and_idempotent_reserve(self) -> None:
        m = _m()
        b = self._budget(m, per_batch=2, global_=3)
        self.assertTrue(b.reserve("c1", parent_id="p1", batch_id="batch_1"))
        # 幂等：重复 reserve 同一 child 不重复计数
        self.assertFalse(b.reserve("c1", parent_id="p1", batch_id="batch_1"))
        self.assertEqual(b.global_active_count(), 1)
        b.release("c1")
        self.assertEqual(b.global_active_count(), 0)
        b.release("c1")  # release 幂等

    def test_invalid_limits_fail_loud(self) -> None:
        m = _m()
        with self.assertRaises(m.BatchError):
            m.ConcurrencyBudget({"maxParallelPerBatch": -1, "maxParallelGlobal": 3, "timeouts": {}})
        with self.assertRaises(m.BatchError):
            m.ConcurrencyBudget({"maxParallelPerBatch": True, "maxParallelGlobal": 3, "timeouts": {}})

    def test_default_limits_from_frozen_contract(self) -> None:
        m = _m()
        # 只读消费冻结契约的 default（契约 2.0.0：0 / 0 = 该维不设硬上限）
        self.assertEqual(m.DEFAULT_LIMITS["maxParallelPerBatch"], 0)
        self.assertEqual(m.DEFAULT_LIMITS["maxParallelGlobal"], 0)

    def test_admit_batch_execution_point(self) -> None:
        """batch 准入执行点：N=8 批次在显式单批上限 2 下 **fail-loud**（红→绿）。"""
        m = _m()
        b = m.create_batch("batch_8", "p1", ["c%d" % i for i in range(8)])
        budget = self._budget(m, per_batch=2, global_=3)
        # 修前：无执行点 ⇒ 静默全放行；修后：第 3 个即 fail-loud
        with self.assertRaises(m.ConcurrencyLimitError):
            m.admit_batch(b, budget)
        # 批次内前 2 个已准入（有序），第 3 个被拒
        self.assertEqual(budget.batch_active_count("batch_8"), 2)

    def test_admit_batch_within_budget(self) -> None:
        m = _m()
        b = m.create_batch("batch_2", "p1", ["c1", "c2"])
        budget = self._budget(m, per_batch=2, global_=3)
        admitted = m.admit_batch(b, budget)
        self.assertEqual(admitted, ["c1", "c2"])
        self.assertEqual(budget.batch_active_count("batch_2"), 2)

    # ---- 契约 2.0.0：0 = 该维不设硬上限（正向钉定） ----------------------------------
    # 红先证配对（判据非恒真）：同一 N=8 probe 形态在**显式上限 2/3** 下必抛
    # ConcurrencyLimitError（见 test_admit_batch_execution_point / test_over_*_fail_loud），
    # 故下列「0/0 下不抛」断言具备区分力，不是恒真断言。

    def test_zero_limits_no_cap_same_batch(self) -> None:
        """默认 0/0：同一 batch 准入 N=16 不设上限（不抛）+ 计数正确累计。"""
        m = _m()
        n = 16
        b = m.create_batch("batch_n16", "p1", ["c%d" % i for i in range(n)])
        budget = m.ConcurrencyBudget(m.DEFAULT_LIMITS)
        admitted = m.admit_batch(b, budget)  # 0 = 不设该维上限 ⇒ 不得抛
        self.assertEqual(admitted, ["c%d" % i for i in range(n)])
        self.assertEqual(budget.batch_active_count("batch_n16"), n)
        self.assertEqual(budget.global_active_count(), n)
        # 0 = 不设上限 ⇒ 预算咨询恒有容量（has_capacity_for 不得把 0 当「满槽」）
        self.assertTrue(budget.has_capacity_for("batch_n16"))

    def test_zero_limits_no_cap_across_batches(self) -> None:
        """默认 0/0：跨多个 batch 的 N=16 全局准入同样不设上限。"""
        m = _m()
        n = 16
        budget = m.ConcurrencyBudget(m.DEFAULT_LIMITS)
        for i in range(n):
            bid = "b%d" % i
            self.assertTrue(budget.reserve("c%d" % i, parent_id="p%d" % i, batch_id=bid))
            self.assertEqual(budget.batch_active_count(bid), 1)
        self.assertEqual(budget.global_active_count(), n)
        self.assertTrue(budget.has_capacity_for("b0"))

    def test_zero_limits_explicit_dict_no_cap(self) -> None:
        """显式 0/0（非契约加载路径）：N=8 不设上限，并可与 fail-loud 路径并存。"""
        m = _m()
        budget = m.ConcurrencyBudget({"maxParallelPerBatch": 0, "maxParallelGlobal": 0, "timeouts": {}})
        for i in range(8):
            budget.reserve("c%d" % i, parent_id="p1", batch_id="batch_8")
        self.assertEqual(budget.global_active_count(), 8)
        self.assertEqual(budget.batch_active_count("batch_8"), 8)
        # release 后计数回落（0 不设限不改变幂等/释放语义）
        for i in range(8):
            budget.release("c%d" % i)
        self.assertEqual(budget.global_active_count(), 0)
        self.assertEqual(budget.batch_active_count("batch_8"), 0)


class TestBatchIdempotencyIsolation(unittest.TestCase):
    """I：batch 幂等隔离（§5.3）——父域 namespace 隔离 + 有界 + 无整体 clear 重放。"""

    def test_namespace_isolation(self) -> None:
        m = _m()
        s = m.NamespacedIdempotencySet(max_per_namespace=8, max_namespaces=4)
        self.assertTrue(s.add("parent_A", "task_c1"))
        # 同 key 不同父域 ⇒ 独立（不串扰、不误判重复）
        self.assertTrue(s.add("parent_B", "task_c1"))
        # 同 key 同父域 ⇒ 幂等（第二次 False）
        self.assertFalse(s.add("parent_A", "task_c1"))
        self.assertEqual(s.namespace_size("parent_A"), 1)
        self.assertEqual(s.namespace_size("parent_B"), 1)

    def test_bounded_no_unbounded_growth(self) -> None:
        m = _m()
        s = m.NamespacedIdempotencySet(max_per_namespace=3, max_namespaces=4)
        for i in range(3):
            self.assertTrue(s.add("parent_A", "k%d" % i))
        # 达每命名空间上限后，新 key 走显式按命名空间 FIFO 淘汰（不得整体 clear）
        self.assertTrue(s.add("parent_A", "k3"))
        self.assertEqual(s.namespace_size("parent_A"), 3)
        # 最旧被淘汰（k0），最近保留（k3）
        self.assertFalse(s.contains("parent_A", "k0"))
        self.assertTrue(s.contains("parent_A", "k3"))
        self.assertGreaterEqual(s.evicted_count(), 1)

    def test_overflow_never_clears_other_namespace(self) -> None:
        m = _m()
        s = m.NamespacedIdempotencySet(max_per_namespace=2, max_namespaces=2)
        s.add("parent_A", "a1")
        s.add("parent_B", "b1")
        # parent_A 溢出只影响自身；parent_B 条目不得被牵连清除（防重放）
        s.add("parent_A", "a2")
        s.add("parent_A", "a3")
        self.assertTrue(s.contains("parent_B", "b1"))

    def test_namespace_cap_fail_loud(self) -> None:
        m = _m()
        s = m.NamespacedIdempotencySet(max_per_namespace=2, max_namespaces=2)
        s.add("parent_A", "a1")
        s.add("parent_B", "b1")
        # 新命名空间超上限 ⇒ fail-loud（须显式 evict_namespace，不得静默无界增长）
        with self.assertRaises(m.BatchError):
            s.add("parent_C", "c1")
        s.evict_namespace("parent_A")
        self.assertTrue(s.add("parent_C", "c1"))


class TestAggregation(unittest.TestCase):
    """A：集群级聚合（§5.4）——totalCount/activeCount/omittedCount 雏形。"""

    def test_aggregate_by_depth_role_batch(self) -> None:
        m = _m()
        states = [
            {"role": "worker", "depth": 1, "state": "running", "batch": "b1"},
            {"role": "worker", "depth": 1, "state": "succeeded", "batch": "b1"},
            {"role": "reviewer", "depth": 2, "state": "blocked", "batch": "b1"},
            {"role": "worker", "depth": 1, "state": "spawning", "batch": "b2"},
        ]
        agg = m.aggregate_states(states)
        self.assertEqual(agg["totalCount"], 4)
        # running/spawning/settling 计为 active（blocked 非 active）
        self.assertEqual(agg["activeCount"], 2)
        self.assertEqual(agg["byDepth"][1]["total"], 3)
        self.assertEqual(agg["byRole"]["worker"]["total"], 3)
        self.assertEqual(agg["byBatch"]["b1"]["total"], 3)
        self.assertEqual(agg["omittedCount"], 0)

    def test_omitted_count_explicit(self) -> None:
        m = _m()
        states = [{"role": "worker", "depth": 1, "state": "running", "batch": "b1"} for _ in range(10)]
        agg = m.aggregate_states(states, window_limit=4)
        self.assertEqual(agg["totalCount"], 10)
        self.assertEqual(agg["omittedCount"], 6)
        self.assertTrue(agg["truncated"])


class TestOrchestratorSlot(unittest.TestCase):
    """F：集群调度器仅契约位，归 F15（本批不实现本体）。"""

    def test_orchestrator_slot_contract_only(self) -> None:
        m = _m()
        slot = m.orchestrator_slot()
        self.assertFalse(slot["scheduled"])
        self.assertEqual(slot["owner"], "F15")
        self.assertTrue(slot["contractSlot"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
