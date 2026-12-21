# -*- coding: utf-8 -*-
"""U0 桥侧并发预算接入真实 spawn 执行点套件（f14 SB4c / E56 · 闭合 O3）。

变更文档：.trae/documents/20261001_模块0_子会话并发预算接入spawn执行点.md
依据：plans/01 §5.3（并发治理·现状桥侧零执行点）/§5.4（只给契约位，调度器归 F15）；
      rules-0 §四-4（平行上限已解锁——不设固定上限；本套件测的阈值 = 配置契约，非 rules 常量）；
      冻结契约（只读消费）= public/config_template/subagent_limits.schema.json。

钉住「真实 spawn 执行点」的并发准入（**不驱动 ConcurrencyBudget 等价局部函数**）：
- 真实入口 = u0_governance_consumer._spawn_homura（非 submission 路径；`await spawn(...)` 前的准入点）；
- 修前红（无产线调用点）：超限**不报错**（静默全放行）——R1/R2/R4 必红；
- 修后绿：超限 ⇒ ConcurrencyLimitError（fail-loud，不静默放行/丢弃）；释放后再准入成功。

mock 手法（popper-sword-coding 手法 #1 双路并发 / #7 消融）：
- spawn_fn 注入「挂起型」mock（在 await 上阻塞）⇒ **结构性制造并发**，reserve 槽位被真实持有；
- 消融 = 摘除真实入口的准入调用 ⇒ 超限红重现。

窗口常量：`_HOLD_MS` = 让已准入 spawn 进入挂起态的**结构性等待**（asyncio.sleep 让出调度，
非概率撞窗）；标定依据：reserve 为同步 O(1)（无需等待），sleep 仅用于确保 `_admit_spawn` 已执行。

运行方式：`python -m pytest modules/模块0_核适配层/test_u0_subagent_spawn_budget.py -v`
"""

import asyncio
import logging
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块0_核适配层.u0_subagent_batch as batch  # noqa: E402

# 结构性等待窗口（毫秒）：确保所有并发任务的 _admit_spawn 已执行（reserve 为同步 O(1)）。
_HOLD_MS = 60


class _HoldSpawn:
    """挂起型 spawn mock：进入即计数并阻塞，直到 release——结构性持有 reserve 槽位。"""

    def __init__(self) -> None:
        self.entered = 0
        self.release = asyncio.Event()

    async def __call__(self, config):
        self.entered += 1
        await self.release.wait()
        return SimpleNamespace(
            agent_id=str(config.get("id") or "x"),
            session_id="ses_%s_%d" % (config.get("id"), self.entered),
            status="running",
        )


async def _noop_send_prompt(session_id, prompt, agent=None):
    return {"id": session_id}


def _gov_event(parent_id: str, ref: str = "S2:步1"):
    """非 submission 的 Homura gov_event（避免耦合 Madoka 事务账本）。"""
    return {
        "checkpoint_ref": ref,
        "closure_status": "当前不可判定",
        "rationale": "并发预算接入测试",
        "decision": "test",
        "parent_session_id": parent_id,
        "id": "evt_%s" % ref,
    }


class SpawnBudgetGateCase(unittest.TestCase):
    """真实 spawn 入口（u0_governance_consumer._spawn_homura）的并发准入。"""

    def setUp(self) -> None:
        gov._STATE["anchors_dir"] = os.path.join(_MODULE_ROOT, ".test_anchors_sb4c")
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["homura_mode"] = "real"
        # 预算重建（修前无此 API ⇒ getattr None；不阻断，红由功能断言承载）
        reset = getattr(gov, "reset_spawn_budget", None)
        if callable(reset):
            reset({"maxParallelPerBatch": 2, "maxParallelGlobal": 3, "timeouts": {}})

    def tearDown(self) -> None:
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        dirp = gov._STATE.get("anchors_dir")
        if dirp and os.path.isdir(dirp):
            for n in os.listdir(dirp):
                try:
                    os.remove(os.path.join(dirp, n))
                except OSError:
                    pass
            try:
                os.rmdir(dirp)
            except OSError:
                pass

    def _install_hold(self):
        hold = _HoldSpawn()
        gov._STATE["spawn_fn"] = hold
        gov._STATE["send_prompt_fn"] = _noop_send_prompt
        return hold

    def _run_concurrent(self, parents, per_batch=2, global_=3):
        """并发拉起 N 路 Homura（不同 parent 或同 parent），返回结果列表。"""
        reset = getattr(gov, "reset_spawn_budget", None)
        if callable(reset):
            reset({"maxParallelPerBatch": per_batch, "maxParallelGlobal": global_, "timeouts": {}})
        hold = self._install_hold()

        async def scenario():
            tasks = [
                asyncio.ensure_future(gov._spawn_homura(_gov_event(p, ref="S2:r%d" % i)))
                for i, p in enumerate(parents)
            ]
            await asyncio.sleep(_HOLD_MS / 1000.0)  # 结构性等待：让全部准入执行
            admitted = hold.entered
            hold.release.set()
            results = await asyncio.gather(*tasks, return_exceptions=True)
            return admitted, results

        return asyncio.run(scenario())

    # ---- R1：单批超限 fail-loud（真实入口） --------------------------------------

    def test_over_batch_limit_fail_loud_at_real_entry(self) -> None:
        """同 parent 并发 3 路，单批上限 2 ⇒ 第 3 路 ConcurrencyLimitError（修前红：全放行）。"""
        admitted, results = self._run_concurrent(["p_batch"] * 3, per_batch=2, global_=3)
        errs = [r for r in results if isinstance(r, Exception)]
        self.assertTrue(
            any(isinstance(e, batch.ConcurrencyLimitError) for e in errs),
            "同批并发超 maxParallelPerBatch 应在真实 spawn 入口 fail-loud；实得 admitted=%d errs=%r"
            % (admitted, [type(e).__name__ for e in errs]),
        )
        self.assertEqual(admitted, 2, "超限请求不得进入 spawn（准入失败不产生副作用）")

    # ---- R2：全局超限 fail-loud（跨 parent） -------------------------------------

    def test_over_global_limit_fail_loud_across_parents(self) -> None:
        """4 个不同 parent 各 1 路，全局上限 3 ⇒ 第 4 路 fail-loud（修前红）。"""
        admitted, results = self._run_concurrent(["p1", "p2", "p3", "p4"], per_batch=0, global_=3)
        errs = [r for r in results if isinstance(r, Exception)]
        self.assertTrue(
            any(isinstance(e, batch.ConcurrencyLimitError) for e in errs),
            "跨 parent 全局超 maxParallelGlobal 应 fail-loud；实得 admitted=%d errs=%r"
            % (admitted, [type(e).__name__ for e in errs]),
        )
        self.assertEqual(admitted, 3)

    # ---- R4：释放后再准入 ---------------------------------------------------------

    def test_release_then_readmit(self) -> None:
        """持有 2 路（达单批上限）→ 释放 → 再准入 1 路成功（修前/修后均绿的后半段）。"""
        reset = getattr(gov, "reset_spawn_budget", None)
        if callable(reset):
            reset({"maxParallelPerBatch": 2, "maxParallelGlobal": 3, "timeouts": {}})
        hold = self._install_hold()

        async def scenario():
            t1 = asyncio.ensure_future(gov._spawn_homura(_gov_event("pX", ref="S2:a")))
            t2 = asyncio.ensure_future(gov._spawn_homura(_gov_event("pX", ref="S2:b")))
            await asyncio.sleep(_HOLD_MS / 1000.0)
            # 释放 2 路已持有槽位 → 完成后槽位应回收
            hold.release.set()
            await asyncio.gather(t1, t2)
            # 释放后再准入：第 3 路应可成功准入（不抛 ConcurrencyLimitError）
            hold2 = self._install_hold()
            hold2.release.set()
            await gov._spawn_homura(_gov_event("pX", ref="S2:c"))
            return True

        self.assertTrue(asyncio.run(scenario()))

    # ---- 饱和矩阵：N=1/2/3/8 × 单批/全局 × 并发/串行 -----------------------------

    def test_saturation_matrix(self) -> None:
        """N=1/2/3/8 并发（同批）与串行对照；覆盖单批上限 2 / 全局上限 3。"""
        matrix = {}
        for n in (1, 2, 3, 8):
            admitted, results = self._run_concurrent(["pN"] * n, per_batch=2, global_=3)
            raised = sum(1 for r in results if isinstance(r, batch.ConcurrencyLimitError))
            matrix["batch_n%d" % n] = {
                "admitted": admitted,
                "raised": raised,
                # 期望：admitted == min(n, 2)，raised == max(0, n-2)
                "expect_admitted": min(n, 2),
                "expect_raised": max(0, n - 2),
            }
        # 串行（逐路 await + 完成，释放后准入）——N=8 全隔离，超限 0
        for n in (1, 3, 8):
            admitted, results = self._run_serial(["pS"] * n, per_batch=2, global_=3)
            raised = sum(1 for r in results if isinstance(r, batch.ConcurrencyLimitError))
            matrix["serial_n%d" % n] = {
                "admitted": admitted, "raised": raised,
                "expect_admitted": n, "expect_raised": 0,
            }
        # 断言矩阵每格符合期望（修前：并发格 raised 恒 0 ⇒ 红）
        bad = {k: v for k, v in matrix.items()
               if v["admitted"] != v["expect_admitted"] or v["raised"] != v["expect_raised"]}
        self.assertFalse(bad, "饱和矩阵存在不符期望的格：%r" % bad)

    def _run_serial(self, parents, per_batch=2, global_=3):
        """串行逐路拉起：每路完成后释放（不并发），期望零超限。"""
        reset = getattr(gov, "reset_spawn_budget", None)
        if callable(reset):
            reset({"maxParallelPerBatch": per_batch, "maxParallelGlobal": global_, "timeouts": {}})
        hold = self._install_hold()
        hold.release.set()  # 串行：spawn 立即可完成

        async def scenario():
            results = []
            entered = 0
            for i, p in enumerate(parents):
                try:
                    await gov._spawn_homura(_gov_event(p, ref="S2:s%d" % i))
                    results.append(None)
                except Exception as exc:  # noqa: BLE001
                    results.append(exc)
                entered = hold.entered
            return entered, results

        return asyncio.run(scenario())

    # ---- 消融探测：确认准入调用是承重件 -------------------------------------------

    def test_production_call_site_present(self) -> None:
        """静态铁证：**三处**真实 spawn 入口源码均存在并发准入调用点（修前红：无）。"""
        import inspect
        for entry in ("_spawn_homura", "_spawn_geass", "_spawn_gn004"):
            src = inspect.getsource(getattr(gov, entry))
            self.assertIn("_admit_spawn", src, "真实 spawn 入口 %s 应存在并发准入调用点（O3）" % entry)


class _LogCapture(logging.Handler):
    """捕获 u0.governance 日志记录，用于断言「准入拒绝 ⇒ 有告警」。"""

    def __init__(self) -> None:
        super().__init__()
        self.records: list = []

    def emit(self, record) -> None:  # noqa: ANN001
        self.records.append(record)


class SpawnRejectedCommitCase(unittest.TestCase):
    """O-SB4c-1（f14 SB4d）：准入拒绝 ⇒ 上交事务显式失败终态收口（消除悬挂）+ fail-loud 告警。

    对端（popper-sword-coding 判据）：并发准入拒绝这一确定性机制，其副作用是「该
    submission 是否落终态」。断言句式取 (c) 对账收口 / (b) 失败关闭 的结合——
    「拒绝后该 submission 状态 ∈ 终态集 且 error 含并发拒绝语义 且 有 ERROR 告警」；
    反模式「拒绝后状态停在 decision_approved（无出口非终态）= 悬挂」= FAIL。

    三处准入点（homura/geass/gn004）均走**行为级**真实入口（注入孤立 Madoka 账本
    预置 decision_approved 事务 + 挂起型 spawn 占满父域槽位制造结构性拒绝）。
    """

    def setUp(self) -> None:
        self.store_dir = tempfile.TemporaryDirectory()
        gov.reset_submission_store(
            os.path.join(self.store_dir.name, "submission_events.jsonl")
        )
        gov._STATE["anchors_dir"] = os.path.join(_MODULE_ROOT, ".test_anchors_sb4d")
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["homura_mode"] = "real"

    def tearDown(self) -> None:
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        dirp = gov._STATE.get("anchors_dir")
        if dirp and os.path.isdir(dirp):
            for n in os.listdir(dirp):
                try:
                    os.remove(os.path.join(dirp, n))
                except OSError:
                    pass
            try:
                os.rmdir(dirp)
            except OSError:
                pass
        self.store_dir.cleanup()

    # ---- 辅助 ------------------------------------------------------------------

    def _seed_approved(self, submission_id: str, stype: str) -> None:
        """在孤立账本预置一个 decision_approved 事务（等价「人类已批准待派发」）。"""
        store = gov._submission_store()
        payload = {
            "submission_id": submission_id,
            "submission_type": stype,
            "initiator": "eureka",
            "target": "t",
            "what": "w",
            "why": "y",
        }
        store.submit(payload, session_id="pRej", wait=False)
        store.ask_question(submission_id)
        store.decide(submission_id, "allow")
        assert store.snapshot(submission_id)["status"] == "decision_approved"

    def _occupy_then_reject(self, rejected_factory):
        """父域 pRej 单批上限=1：先占 1 路（挂起型 homura）⇒ 目标 spawn 结构性被拒。"""
        gov.reset_spawn_budget({"maxParallelPerBatch": 1, "maxParallelGlobal": 2, "timeouts": {}})
        hold = _HoldSpawn()
        gov._STATE["spawn_fn"] = hold
        gov._STATE["send_prompt_fn"] = _noop_send_prompt

        async def scenario():
            held = asyncio.ensure_future(
                gov._spawn_homura(_gov_event("pRej", ref="S2:hold"))
            )
            await asyncio.sleep(_HOLD_MS / 1000.0)  # 结构性等待：占位者已准入
            rejected = await asyncio.gather(
                rejected_factory(), return_exceptions=True
            )
            hold.release.set()
            await asyncio.gather(held, return_exceptions=True)
            return rejected[0]

        return asyncio.run(scenario())

    def _assert_rejected_and_settled(self, submission_id: str, spawn_coro_factory) -> None:
        handler = _LogCapture()
        handler.setLevel(logging.ERROR)
        gov.logger.addHandler(handler)
        try:
            outcome = self._occupy_then_reject(spawn_coro_factory)
        finally:
            gov.logger.removeHandler(handler)

        self.assertIsInstance(
            outcome, batch.ConcurrencyLimitError,
            "超单批上限应在真实 spawn 入口 fail-loud（实得 %r）" % (outcome,),
        )
        snapshot = gov._submission_store().snapshot(submission_id)
        self.assertIn(
            snapshot["status"], ("execution_failed",),
            "准入拒绝后该 submission 必须落失败终态（不得停在 decision_approved 悬挂）；实得 %r"
            % snapshot["status"],
        )
        self.assertIn(
            "并发上限拒绝", str(snapshot.get("execution", {}).get("error") or ""),
            "失败终态 error 应含并发拒绝语义；实得 %r" % snapshot.get("execution"),
        )
        self.assertTrue(
            any(r.levelno >= logging.ERROR for r in handler.records),
            "准入拒绝必须 fail-loud 显式告警（ERROR），不得静默吞掉",
        )

    # ---- 三处准入点：拒绝 ⇒ 有失败终态 + 有告警 ------------------------------------

    def test_rejected_homura_settles_submission_failed(self) -> None:
        sid = "sub_sb4d_homura"
        self._seed_approved(sid, "anchor")
        payload = {"submission_id": sid, "submission_type": "anchor"}
        event = dict(_gov_event("pRej", ref="S2:rej_homura"))
        event["submission"] = payload
        self._assert_rejected_and_settled(
            sid, lambda: gov._spawn_homura(event)
        )

    def test_rejected_geass_settles_submission_failed(self) -> None:
        sid = "sub_sb4d_geass"
        self._seed_approved(sid, "contract")
        event = {
            "agent": "Geass",
            "action": "write",
            "resource": "t",
            "request_id": sid,
            "parent_session_id": "pRej",
            "submission": {"submission_id": sid, "submission_type": "contract"},
        }
        self._assert_rejected_and_settled(
            sid, lambda: gov._spawn_geass(event)
        )

    def test_rejected_gn004_settles_submission_failed(self) -> None:
        sid = "sub_sb4d_gn004"
        self._seed_approved(sid, "GN-004")
        event = {
            "agent": "GN-004",
            "action": "verify",
            "resource": "t",
            "parent_session_id": "pRej",
            "submission": {"submission_id": sid, "submission_type": "GN-004"},
        }
        self._assert_rejected_and_settled(
            sid, lambda: gov._spawn_gn004(event)
        )

    # ---- 非 submission 的 Homura 路径：按既有失败分支降级（无事务可收口） -----------

    def test_rejected_homura_non_submission_degrades_to_anchor(self) -> None:
        """非 submission Homura 被拒 ⇒ 降级直接写锚点（治理不阻断）+ 上抛 + 告警。"""
        gov.reset_spawn_budget({"maxParallelPerBatch": 1, "maxParallelGlobal": 2, "timeouts": {}})
        hold = _HoldSpawn()
        gov._STATE["spawn_fn"] = hold
        gov._STATE["send_prompt_fn"] = _noop_send_prompt
        handler = _LogCapture()
        handler.setLevel(logging.ERROR)
        gov.logger.addHandler(handler)
        try:
            async def scenario():
                held = asyncio.ensure_future(
                    gov._spawn_homura(_gov_event("pDeg", ref="S2:hold"))
                )
                await asyncio.sleep(_HOLD_MS / 1000.0)
                rejected = await asyncio.gather(
                    gov._spawn_homura(_gov_event("pDeg", ref="S2:degrade")),
                    return_exceptions=True,
                )
                hold.release.set()
                await asyncio.gather(held, return_exceptions=True)
                return rejected[0]

            outcome = asyncio.run(scenario())
        finally:
            gov.logger.removeHandler(handler)

        self.assertIsInstance(outcome, batch.ConcurrencyLimitError)
        anchor = os.path.join(
            gov._STATE["anchors_dir"], gov._safe_ref("S2:degrade") + ".json"
        )
        self.assertTrue(
            os.path.isfile(anchor),
            "非 submission Homura 被拒应按既有失败分支降级写锚点（不丢治理信号）",
        )
        self.assertTrue(
            any(r.levelno >= logging.ERROR for r in handler.records),
            "非 submission Homura 被拒仍须 fail-loud 显式告警",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
