# -*- coding: utf-8 -*-
"""U0 运行时治理消费者单测（临时锚点目录 + 内存 ledger 隔离，不污染真实数据）。

运行方式：在模块目录下执行 `python test_u0_governance_consumer.py`。

验证范围（S2 运行时接入闭环）：
1. B2 检测：agent "第N步已完成" 声明 → checkpoint 信号 → 锚点写入 + U1 落账
2. 无完成声明事件 → 无信号无锚点
3. 事件级去重：同一事件 id 重复 feed 不重复落账
4. Homura 写前判定："已闭合"无治理支撑 → 拒绝写锚点
5. B7 对账：手动篡改锚点 → 检测人类介入并落 U1（不阻断）
6. 断面查询：投影视图返回 checkpoint 列表
"""

import asyncio
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

# 注入 modules/ 到 sys.path（与 test_u0_http_bridge.py 同惯例）
_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块2_状态投影引擎.u2_checkpoint_detection as u2_detection  # noqa: E402


class _MemoryLedger:
    """内存 U1 治理事件日志（鸭子类型：replay/append，与 U1 pyi 对齐）。"""

    def __init__(self) -> None:
        self.events: list[dict] = []

    def replay(self, checkpoint_ref: str) -> list[dict]:
        return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]

    def append(self, event: dict) -> None:
        self.events.append(event)


def _kernel_event(etype: str, text: str | None = None, ev_id: str = "evt_x") -> dict:
    """构造核事件（对齐 opencode SSE 形状：{id, type, data:{...}}）。"""
    data: dict = {"sessionID": "ses_mock"}
    if text is not None:
        data["text"] = text
    return {"id": ev_id, "type": etype, "data": data}


class GovernanceConsumerTestCase(unittest.TestCase):
    HOMURA_MODE = "direct"  # 治理逻辑测试用直接写锚点（隔离 Homura 拉起）

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="gov_consumer_")
        self.ledger = _MemoryLedger()
        gov.configure(
            stage_id="S2",
            anchors_dir=self.tmpdir,
            homura_mode=self.HOMURA_MODE,
        )
        # 内存 ledger 存入 _STATE：_init_governance 注入此 ledger（而非默认真实 U1）
        gov._STATE["ledger"] = self.ledger
        # Task 9 flaky 根治：进程级全局状态（_PENDING_ANCHORS/_SEEN_EVENT_IDS）跨用例清理——
        # 前序用例残留的 pending 锚点条目会污染本用例 step.ended 结算断言
        # （test_step_complete_detected_writes_anchor_and_ledger 偶发失败根因，见
        #  .trae/documents/20260813_S3a_阶段集成验证.md 第一章 1.2 遗留 B）。
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()  # E28：待补发登记跨用例清理（同级纪律）
        gov._SEEN_EVENT_IDS.clear()
        u2_detection.reset_checkpoint_round()  # P2-2 回合幂等键集跨用例清理（Task 9 flaky 根治同级纪律）
        gov._STATE["ready"] = False  # 触发重新接线（使用已注入的内存 ledger）
        self.assertTrue(gov._ensure_ready(), "治理消费者应接线成功")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmpdir, ignore_errors=True)
        # 恢复默认环境（后续测试用真实 U1 + 默认锚点目录 + 真实 Homura 拉起）
        from 模块1_治理事件日志 import u1_governance_ledger
        from 模块2_状态投影引擎 import set_ledger

        set_ledger(u1_governance_ledger)
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()  # E28：待补发登记跨用例清理（同级纪律）  # Task 9 flaky 根治：tearDown 双保险清理
        gov._SEEN_EVENT_IDS.clear()
        u2_detection.reset_checkpoint_round()  # P2-2 回合幂等键集清理（双保险）
        gov.configure(
            stage_id="S2",
            anchors_dir=gov.DEFAULT_ANCHORS_DIR,
            homura_mode="real",
            spawn_fn=None,
            send_prompt_fn=None,
        )

    def _anchor_path(self, checkpoint_ref: str) -> str:
        return os.path.join(self.tmpdir, gov._safe_ref(checkpoint_ref) + ".json")

    # ---- 1. B2 检测 → 锚点 + U1 -------------------------------------------------

    def test_step_complete_detected_writes_anchor_and_ledger(self) -> None:
        """text.ended 含"第一步已完成" → checkpoint 信号：锚点写入 + U1 落账。"""
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_1"))
        # 显式引导语义（2026-08-11）：信号仅登记 pending，回合结束（step.ended）兜底写锚点
        gov.feed_kernel_event(_kernel_event("session.next.step.ended", ev_id="evt_1e"))

        path = self._anchor_path("S2:步1")
        self.assertTrue(os.path.isfile(path), "锚点文件应生成: %s" % path)
        with open(path, encoding="utf-8") as fh:
            anchor = json.load(fh)
        self.assertEqual(anchor["id"], "S2:步1")
        self.assertEqual(anchor["status"], "当前不可判定")  # S2 无 GN-004 默认
        handover = anchor["handover_sections"]
        for field in (
            "process", "handover_status", "final_result",
            "progress", "rationale", "closed_items", "open_items",
            "undecided_items", "next_steps", "fallback_points",
            "decision_basis", "excluded_alternatives", "contract_version",
            "closure_criteria", "evidence_refs", "dependency_notes",
        ):
            self.assertIn(field, handover, "handover_sections 缺字段 %s" % field)
            self.assertTrue(
                str(handover[field]).strip(), "handover_sections %s 非空" % field
            )
        self.assertEqual(handover["handover_status"], "当前不可判定")
        self.assertEqual(handover["contract_version"], "2.0.0")
        final_result = handover["final_result"]
        self.assertIn("verification_conclusion", final_result)
        self.assertIn("artifact_list", final_result)
        self.assertEqual(
            len(final_result["content_fingerprint"]), 32, "内容指纹应为 MD5 32 位 hex"
        )

        matched = [e for e in self.ledger.events if e.get("checkpoint_ref") == "S2:步1"]
        # 架构修复（2026-08-11）：S2:步1 应有 2 条 U1 记录——
        # ① checkpoint 检测（B2）② 兜底补写留痕（显式引导未生效）
        self.assertEqual(len(matched), 2, "应有 checkpoint 检测 + 兜底留痕两条")
        detect = [e for e in matched if "checkpoint 边界显式检测" in e.get("rationale", "")]
        miss = [e for e in matched if "显式引导未生效" in e.get("rationale", "")]
        self.assertEqual(len(detect), 1)
        self.assertEqual(len(miss), 1)
        self.assertEqual(detect[0]["event_type"], "状态_标注")
        self.assertEqual(detect[0]["source"], "系统自动")
        self.assertIn("桥接兜底补写锚点", miss[0]["decision"])

    # ---- 2. 无完成声明 → 无信号 -------------------------------------------------

    def test_no_completion_text_no_signal(self) -> None:
        """无完成声明文本 → 不产生 checkpoint 信号、不写锚点、不落 U1。"""
        before = len(self.ledger.events)
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "你好", "evt_2"))
        self.assertEqual(len(self.ledger.events), before, "不应产生治理事件")
        self.assertFalse(os.listdir(self.tmpdir), "锚点目录应为空")

    # ---- 3. 事件级去重 ---------------------------------------------------------

    def test_event_id_dedup(self) -> None:
        """同一事件 id 重复 feed（多订阅/重连）→ 只落账一次。"""
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第二步已完成", "evt_3"))
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第二步已完成", "evt_3"))
        matched = [e for e in self.ledger.events if e.get("checkpoint_ref") == "S2:步2"]
        self.assertEqual(len(matched), 1, "重复事件不应重复落账")

    # ---- 4. Homura 写前判定："已闭合"无支撑被拒 ---------------------------------

    def test_closed_write_rejected_without_support(self) -> None:
        """claimed=已闭合 且无治理支撑 → 拒绝写锚点（S2 无 GN-004）。"""
        gov._write_checkpoint_anchor({
            "checkpoint_ref": "S2:步9",
            "closure_status": "已闭合",
            "rationale": "声称已完成",
            "decision": "标记已闭合",
            "id": "evt_9",
        })
        self.assertFalse(
            os.path.isfile(self._anchor_path("S2:步9")),
            "无治理支撑的'已闭合'写入应被拒绝",
        )

    # ---- 5. B7 对账：篡改检测 --------------------------------------------------

    def test_reconcile_detects_tampering(self) -> None:
        """手动把锚点改为"已闭合" → B7 检测人类介入并落 U1（不阻断）。"""
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_5"))
        gov.feed_kernel_event(_kernel_event("session.next.step.ended", ev_id="evt_5e"))  # 回合末写锚点
        path = self._anchor_path("S2:步1")
        with open(path, encoding="utf-8") as fh:
            anchor = json.load(fh)
        anchor["status"] = "已闭合"  # 模拟人类篡改
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(anchor, fh, ensure_ascii=False)

        results = gov.reconcile_all()
        result = results.get("S2:步1")
        self.assertIsNotNone(result, "对账应覆盖被篡改 checkpoint")
        self.assertFalse(result["consistent"])
        self.assertTrue(result["human_intervention"], "篡改应标记为人类介入")

        intervention = [
            e for e in self.ledger.events
            if e.get("event_type") == "状态_标注" and "锚点变更检测" in e.get("rationale", "")
        ]
        self.assertEqual(len(intervention), 1, "人类介入应落 U1 留痕")

    # ---- 6. 断面查询 -----------------------------------------------------------

    def test_cross_section_returns_checkpoints(self) -> None:
        """feed 步1/步2 后断面含 2 个 checkpoint。"""
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_6a"))
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第二步已完成", "evt_6b"))
        section = gov.cross_section()
        ids = [cp["id"] for cp in section["checkpoints"]]
        self.assertEqual(ids, ["S2:步1", "S2:步2"])


class HomuraSpawnTestCase(unittest.TestCase):
    """真实 Homura 拉起路径（注入 mock spawn/send_prompt，断言拉起参数与指令）。"""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="gov_homura_")
        self.ledger = _MemoryLedger()
        self.spawn_calls: list[dict] = []
        self.prompt_calls: list[tuple] = []
        gov.configure(
            stage_id="S2",
            anchors_dir=self.tmpdir,
            homura_mode="real",
            spawn_fn=self._mock_spawn,
            send_prompt_fn=self._mock_send_prompt,
        )
        gov._STATE["ledger"] = self.ledger
        gov._STATE["ready"] = False
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()  # E28：待补发登记跨用例清理（同级纪律）  # Task 9 flaky 根治：跨用例全局状态清理
        gov._SEEN_EVENT_IDS.clear()
        u2_detection.reset_checkpoint_round()  # P2-2 回合幂等键集跨用例清理（同级纪律）
        self.assertTrue(gov._ensure_ready())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmpdir, ignore_errors=True)
        from 模块1_治理事件日志 import u1_governance_ledger
        from 模块2_状态投影引擎 import set_ledger

        set_ledger(u1_governance_ledger)
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()  # E28：待补发登记跨用例清理（同级纪律）  # Task 9 flaky 根治：tearDown 双保险清理
        gov._SEEN_EVENT_IDS.clear()
        u2_detection.reset_checkpoint_round()  # P2-2 回合幂等键集清理（双保险）
        gov.configure(
            stage_id="S2",
            anchors_dir=gov.DEFAULT_ANCHORS_DIR,
            homura_mode="real",
            spawn_fn=None,
            send_prompt_fn=None,
        )

    async def _mock_spawn(self, config: dict) -> object:
        """mock Homura 拉起：记录调用，返回带 session_id 的句柄。"""
        self.spawn_calls.append(config)
        return type("Handle", (), {"agent_id": "homura", "session_id": "ses_homura_1", "status": "running"})()

    async def _mock_send_prompt(self, session_id: str, prompt: str, agent: str = "") -> None:
        self.prompt_calls.append((session_id, prompt))

    def test_homura_spawned_on_checkpoint(self) -> None:
        """real 模式：checkpoint 信号 →（回合末兜底）spawn homura + 下发写锚点指令。"""
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_h1"))
        # 显式引导语义：agent 未显式请求 Homura 时，回合结束兜底拉起 Homura 写锚点
        gov.feed_kernel_event(_kernel_event("session.next.step.ended", ev_id="evt_h1e"))

        self.assertEqual(len(self.spawn_calls), 1, "应拉起一次 Homura")
        self.assertEqual(self.spawn_calls[0]["id"], "Homura")
        # 架构修复（2026-08-11）：不显式传 model——dist 内核 subagent 显式传 model
        # 报 ModelUnavailableError，不带 model 走全局默认（config.model）反而可用。
        self.assertNotIn("model", self.spawn_calls[0], "spawn 不应显式传 model（走内核默认）")
        self.assertEqual(len(self.prompt_calls), 1)
        session_id, prompt = self.prompt_calls[0]
        self.assertEqual(session_id, "ses_homura_1")
        # 指令应含 checkpoint 信息 + 锚点路径 + 三段交接要求
        self.assertIn("S2:步1", prompt)
        self.assertIn(self.tmpdir, prompt)
        self.assertIn("当前不可判定", prompt)
        self.assertIn("handover_sections", prompt)
        # Homura 指令本身不落 U1（锚点由 Homura 写）；U1 记检测事件 + 兜底留痕
        matched = [e for e in self.ledger.events if e.get("checkpoint_ref") == "S2:步1"]
        self.assertEqual(len(matched), 2, "checkpoint 检测 + 兜底留痕两条")
        detect = [e for e in matched if "checkpoint 边界显式检测" in e.get("rationale", "")]
        self.assertEqual(len(detect), 1)
        # 锚点文件由 Homura 写——治理消费者（real 模式）不直接写
        self.assertFalse(os.listdir(self.tmpdir), "real 模式治理消费者不应直接写锚点")

    def test_homura_spawn_failure_falls_back_direct(self) -> None:
        """Homura 拉起失败（核不识别 homura）→ 降级直接写锚点（治理链不断）。"""

        async def _mock_spawn_fail(config: dict) -> object:
            raise RuntimeError("agent homura not found")

        gov._STATE["spawn_fn"] = _mock_spawn_fail
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第二步已完成", "evt_h2"))
        gov.feed_kernel_event(_kernel_event("session.next.step.ended", ev_id="evt_h2e"))  # 回合末兜底
        path = os.path.join(self.tmpdir, "S2_步2.json")
        self.assertTrue(os.path.isfile(path), "Homura 失败应降级直接写锚点")


class SubagentEventPublishTestCase(unittest.TestCase):
    """S2-b 委派显式展示：Homura 委派经 bus_publish_fn 发布 subagent-start / finish。

    模拟真实拉起路径（注入 mock spawn/send_prompt + 事件发布回调），断言：
    1. _spawn_homura 拉起成功 -> 发布 subagent-start（childSessionId 非空、parent null）
    2. request_checkpoint_anchor -> Homura 委派完成 -> 发布 subagent-finish（锚点路径/状态）
    3. S2-b 阶段 publish 的 session_id 参数恒为空字符串（主会话 id 槽位留作 S3b）
    4. Homura 拉起失败 -> 降级直接写锚点，不发布任何 subagent 事件（避免误导）
    """

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="gov_bus_")
        self.ledger = _MemoryLedger()
        self.spawn_calls: list[dict] = []
        self.prompt_calls: list[tuple] = []
        self.published: list[tuple] = []  # [(session_id, event), ...]
        gov.configure(
            stage_id="S2",
            anchors_dir=self.tmpdir,
            homura_mode="real",
            spawn_fn=self._mock_spawn,
            send_prompt_fn=self._mock_send_prompt,
            bus_publish_fn=self._mock_bus_publish,
        )
        gov._STATE["ledger"] = self.ledger
        gov._STATE["ready"] = False
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()  # E28：待补发登记跨用例清理（同级纪律）  # Task 9 flaky 根治：跨用例全局状态清理
        gov._SEEN_EVENT_IDS.clear()
        u2_detection.reset_checkpoint_round()  # P2-2 回合幂等键集跨用例清理（同级纪律）
        self.assertTrue(gov._ensure_ready())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmpdir, ignore_errors=True)
        from 模块1_治理事件日志 import u1_governance_ledger
        from 模块2_状态投影引擎 import set_ledger

        set_ledger(u1_governance_ledger)
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov._STATE["bus_publish_fn"] = None  # configure(None) 不覆盖，须直接重置
        gov._STATE["bus_publish_sync_fn"] = None  # F05-D10：同步发布替身跨用例清理
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()  # E28：待补发登记跨用例清理（同级纪律）  # Task 9 flaky 根治：tearDown 双保险清理
        gov._SEEN_EVENT_IDS.clear()
        u2_detection.reset_checkpoint_round()  # P2-2 回合幂等键集清理（双保险）
        gov.configure(
            stage_id="S2",
            anchors_dir=gov.DEFAULT_ANCHORS_DIR,
            homura_mode="real",
            spawn_fn=None,
            send_prompt_fn=None,
        )

    async def _mock_spawn(self, config: dict) -> object:
        """mock Homura 拉起：返回带 session_id 的句柄（childSessionId 来源）。"""
        self.spawn_calls.append(config)
        return type("Handle", (), {"agent_id": "homura", "session_id": "ses_homura_1", "status": "running"})()

    async def _mock_send_prompt(self, session_id: str, prompt: str, agent: str = "") -> None:
        self.prompt_calls.append((session_id, prompt))

    async def _mock_bus_publish(self, session_id: str, event: dict) -> None:
        self.published.append((session_id, event))

    def _mock_bus_publish_sync(self, session_id: str, event: dict) -> None:
        """F05-D10：同步发布替身（与 async 版同签名落同一 published 列表）。"""
        self.published.append((session_id, event))

    def _gov_event(self) -> dict:
        return {
            "checkpoint_ref": "S2:步1",
            "closure_status": "当前不可判定",
            "rationale": "agent 显式上报",
            "decision": "agent 显式上报",
            "id": "evt_bus_1",
        }

    def test_spawn_homura_publishes_subagent_start(self) -> None:
        """拉起 Homura 成功后 -> 发布 subagent-start，childSessionId 非空、parent 为 null。"""
        asyncio.run(gov._spawn_homura(self._gov_event()))

        starts = [e for sid, e in self.published if e["type"] == "subagent-start"]
        self.assertEqual(len(starts), 1, "应发布一次 subagent-start")
        start = starts[0]
        self.assertEqual(start["subagent"], {"name": "Homura", "kind": "governance"})
        self.assertEqual(start["ref"], "S2:步1")
        self.assertEqual(start["childSessionId"], "ses_homura_1")
        self.assertTrue(start["childSessionId"], "childSessionId 应非空")
        self.assertIsNone(start["parentSessionId"], "S2-b parentSessionId 恒为 null（不造主会话上下文）")
        self.assertIn("S2:步1", start["task"])

    def test_request_checkpoint_anchor_publishes_subagent_finish(self) -> None:
        """agent 显式上报 -> Homura 委派完成 -> 发布 subagent-finish（锚点路径/状态/决策）。"""
        result = asyncio.run(gov.request_checkpoint_anchor("S2:步1", process="工程过程p", decision="判定d"))
        self.assertTrue(result["ok"])

        types = [e["type"] for _sid, e in self.published]
        self.assertEqual(types, ["subagent-start", "subagent-finish"], "委派应成对发布 start/finish")
        finish = self.published[-1][1]
        self.assertEqual(finish["type"], "subagent-finish")
        self.assertEqual(finish["ref"], "S2:步1")
        self.assertEqual(finish["anchorPath"], os.path.join(self.tmpdir, "S2_步1.json"))
        self.assertEqual(finish["status"], "当前不可判定")
        self.assertEqual(finish["decision"], "判定d")

    def test_bus_publish_session_id_empty_in_s2b(self) -> None:
        """S2-b 阶段 publish 的 session_id 参数恒为空字符串（主会话 id 槽位留空）。"""
        asyncio.run(gov._spawn_homura(self._gov_event()))
        self.assertEqual(len(self.published), 2, "start + finish 两条")
        for session_id, _event in self.published:
            self.assertEqual(session_id, "", "S2-b 阶段主会话 id 槽位应为空字符串")

    def test_spawn_failure_publishes_no_events(self) -> None:
        """Homura 拉起失败 -> 降级直接写锚点，不发布任何 subagent 事件（Homura 未存在）。"""
        async def _mock_spawn_fail(config: dict) -> object:
            raise RuntimeError("agent homura not found")

        gov._STATE["spawn_fn"] = _mock_spawn_fail
        result = asyncio.run(gov.request_checkpoint_anchor("S2:步1"))
        self.assertTrue(result["ok"], "降级直接写锚点应成功")
        self.assertEqual(self.published, [], "Homura 未拉起，不应发布 subagent 事件")
        self.assertTrue(os.path.isfile(os.path.join(self.tmpdir, "S2_步1.json")))

    # ---- P1 事件归属寻址（2026-09-01，变更文档 20260901_模块0_P1事件归属寻址.md） ----
    # 冻结条款：20260831_模块0_四端幂等性设计勘察与增强方案.md §二 P1-1。
    # 缺陷锚：subagent-start/finish 载荷不带 sessionID 键 → 客户端 GlobalEventStream.dispatch
    # 广播给全部订阅者 → 每个存活父上下文各自具现一次（F-Q 双注册根因）。

    def test_parented_subagent_start_carries_session_id(self) -> None:
        """P1-1：有父归属的 subagent-start 载荷必须带 sessionID 键（=父核会话 id）。

        dispatch 按 sessionID 定向；缺键即广播——先红锚：修复前载荷无 sessionID。
        """
        event = self._gov_event()
        event["parent_session_id"] = "ses_parent_p1"
        asyncio.run(gov._spawn_homura(event))

        starts = [e for _sid, e in self.published if e["type"] == "subagent-start"]
        self.assertEqual(len(starts), 1, "应发布一次 subagent-start")
        self.assertEqual(
            starts[0].get("sessionID"), "ses_parent_p1",
            "P1-1: 有归属载荷必须注入 sessionID=父核会话 id（复制 parentSessionId）",
        )
        self.assertEqual(starts[0].get("parentSessionId"), "ses_parent_p1")

    def test_parented_subagent_finish_carries_session_id(self) -> None:
        """P1-1/H2：subagent-finish 与 start 同机理，有归属时载荷必须带 sessionID。"""
        event = self._gov_event()
        event["parent_session_id"] = "ses_parent_p1"
        asyncio.run(gov._spawn_homura(event))

        finishes = [e for _sid, e in self.published if e["type"] == "subagent-finish"]
        self.assertEqual(len(finishes), 1, "无 submission 路径应发布一次 subagent-finish")
        self.assertEqual(
            finishes[0].get("sessionID"), "ses_parent_p1",
            "P1-1/H2: finish 载荷必须注入 sessionID（广播错归属同机理）",
        )

    def test_unowned_subagent_events_do_not_inject_session_id(self) -> None:
        """P1-4 边界：无归属（S2-b）事件不注入 sessionID，保持显式广播语义（透传 fail-open）。"""
        asyncio.run(gov._spawn_homura(self._gov_event()))
        self.assertTrue(self.published, "S2-b 场景应照常发布事件")
        for _sid, event in self.published:
            self.assertNotIn(
                "sessionID", event,
                "无归属事件不得伪造 sessionID（广播语义由空 session_id 显式表达）",
            )

    # ---- A2 兜底子会话归属补全（2026-09-14，变更文档
    #      20260914_模块0_A补归属与双resolve收敛.md §1.2） ----
    # 缺陷锚：兜底拉起 Homura（_settle_pending_anchors -> _dispatch_homura -> _spawn_homura）
    # 的 gov_event 源出 emit_checkpoint_signal，而 signal_to_event 丢弃了源核事件的
    # sessionID ⇒ _parent_session_id 返回空 ⇒ _publish_subagent_event 不注入 sessionID
    # ⇒ 主进程消费侧 P1-4 具现 fail-closed 早退，子会话界面必然不可见。
    # 归属真实源 = 源核事件（session.next.step.ended）的 sessionID（_normalize_event 保留顶层键）。

    def test_fallback_subagent_events_carry_owner_session_id(self) -> None:
        """A2：兜底拉起发布的 subagent-start/finish 必须带真实归属（源事件 sessionID）。

        先红锚（修复前）：载荷缺 sessionID/parentSessionId（=None）⇒ 本用例 FAIL。
        修复后：sessionID == parentSessionId == 源核事件 sessionID。
        """
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_a2a"))
        # 回合末兜底拉起（同 test_homura_spawned_on_checkpoint 的驱动方式）
        gov.feed_kernel_event(_kernel_event("session.next.step.ended", ev_id="evt_a2e"))

        starts = [e for _sid, e in self.published if e["type"] == "subagent-start"]
        self.assertEqual(len(starts), 1, "兜底应发布一次 subagent-start")
        self.assertEqual(
            starts[0].get("sessionID"), "ses_mock",
            "A2: 兜底 subagent-start 必须带真实主会话 sessionID（源=核事件 sessionID）",
        )
        self.assertEqual(
            starts[0].get("parentSessionId"), "ses_mock",
            "A2: 兜底 subagent-start 的 parentSessionId 须为真实父核会话",
        )
        finishes = [e for _sid, e in self.published if e["type"] == "subagent-finish"]
        self.assertEqual(len(finishes), 1, "兜底应发布一次 subagent-finish")
        self.assertEqual(
            finishes[0].get("sessionID"), "ses_mock",
            "A2: 兜底 subagent-finish 必须带真实主会话 sessionID（广播错归属同机理）",
        )
        self.assertEqual(finishes[0].get("parentSessionId"), "ses_mock")

    # ---- 未闭合项 #1：agent 显式上报路径补真实归属（2026-09-14，变更文档
    #      20260914_模块0_显式上报补归属与U6幂等.md §1.2） ----
    # 缺陷锚：request_checkpoint_anchor 命中 _PENDING_ANCHORS[ref]（B2 信号本回合先登记、
    # 其 event 经 A2 注入源核事件真实 parent_session_id）时，仍用自建无归属 gov_event
    # 拉起 Homura ⇒ 发布载荷缺 sessionID/parentSessionId。
    # 真实源 = B2 登记条目的 event.parent_session_id（非伪造）。

    def test_explicit_report_reuses_real_owner_from_pending_entry(self) -> None:
        """任务1：显式上报路径复用 B2 条目中的真实归属（A2 注入的源核事件 sessionID）。

        先红锚（修复前）：_PENDING_ANCHORS 已有含真实 parent_session_id 的条目，但
        request_checkpoint_anchor 用自建 gov_event 拉起 ⇒ 载荷缺 sessionID ⇒ 本用例 FAIL。
        修复后：start/finish 均带 sessionID == parentSessionId == 真实归属。
        """
        gov._PENDING_ANCHORS["S2:步9"] = {
            "time": time.time(),
            "event": {
                "checkpoint_ref": "S2:步9",
                "closure_status": "当前不可判定",
                "parent_session_id": "ses_mock_main",
            },
            "in_flight": False,
        }
        result = asyncio.run(gov.request_checkpoint_anchor("S2:步9"))
        self.assertTrue(result["ok"])

        starts = [e for _sid, e in self.published if e["type"] == "subagent-start"]
        self.assertEqual(len(starts), 1, "显式上报应发布一次 subagent-start")
        self.assertEqual(
            starts[0].get("sessionID"), "ses_mock_main",
            "任务1: 显式上报路径须复用 B2 条目中的真实归属（源=核事件 sessionID），而非缺键",
        )
        self.assertEqual(starts[0].get("parentSessionId"), "ses_mock_main")
        finishes = [e for _sid, e in self.published if e["type"] == "subagent-finish"]
        self.assertEqual(len(finishes), 1, "显式上报应发布一次 subagent-finish")
        self.assertEqual(
            finishes[0].get("sessionID"), "ses_mock_main",
            "任务1: 显式上报 subagent-finish 归属须与 start 对称",
        )
        self.assertEqual(finishes[0].get("parentSessionId"), "ses_mock_main")

    # ---- E28（2026-09-29，变更文档 20260929_模块0_E28委派归属键补发修复.md §2.2）----
    # 缺陷锚（取证 evidence/T9N/e28/recon_three_state.json，B 态成立）：agent 先于
    # B2 信号上报（request_checkpoint_anchor 无 pending 条目 → else 分支自建无归属
    # gov_event）→ _spawn_homura 发布缺键 subagent-start/finish → 主进程消费侧
    # P1-4 fail-closed 丢弃 → 委派全 UI 不可见。B2 信号后到达时吸收分支不补发。
    # 修复：B2 到达（源核事件携带真实归属，A2 同源取法）对已发布缺键 ref 补发带
    # 归属副本；恰一次（ownership_republished 标志）+ 同核 child id（消费侧
    # registerChildSession 幂等/补锚锚点）+ 渲染层 ref 幂等 → 三端防双条目。

    def test_b2_signal_backfills_ownership_for_unowned_publish(self) -> None:
        """E28 主用例：无归属发布后 B2 信号到达 → 补发带归属事件（恰一次 + 同核 child id）。

        先红锚（修复前）：吸收分支不补发 ⇒ published 中无带归属 start ⇒ 本用例 FAIL。
        """
        # 1) agent 先于 B2 信号上报：无 pending 条目 → else 补建 in_flight + 缺键发布
        result = asyncio.run(gov.request_checkpoint_anchor("S2:步1"))
        self.assertTrue(result["ok"])
        first_starts = [e for _sid, e in self.published if e["type"] == "subagent-start"]
        self.assertEqual(len(first_starts), 1, "显式上报应发布一次缺键 subagent-start")
        self.assertIsNone(
            first_starts[0].get("parentSessionId"),
            "改前基线（B 态缺陷行为）：无归属发布 parentSessionId=None",
        )

        # 2) B2 信号到达（源核事件带真实归属 ses_mock）→ 吸收分支触发补发
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_e28_b2"))

        # 3) 补发断言：恰一次带归属 start（sessionID 定向注入 + 同核 child id）
        backfilled = [
            e for _sid, e in self.published
            if e["type"] == "subagent-start" and e.get("parentSessionId") == "ses_mock"
        ]
        self.assertEqual(
            len(backfilled), 1,
            "E28: B2 到达应对已发布缺键 ref 补发恰一次带归属 start（改前红：0 次）",
        )
        self.assertEqual(
            backfilled[0].get("sessionID"), "ses_mock",
            "补发 start 须注入定向分发键 sessionID（P1-1 同构）",
        )
        self.assertEqual(
            backfilled[0].get("childSessionId"), "ses_homura_1",
            "补发须复用原发布的同一核 child id（消费侧 registerChildSession 幂等/补锚锚点）",
        )
        self.assertEqual(backfilled[0].get("ref"), "S2:步1")
        backfilled_finishes = [
            e for _sid, e in self.published
            if e["type"] == "subagent-finish" and e.get("parentSessionId") == "ses_mock"
        ]
        self.assertEqual(
            len(backfilled_finishes), 1,
            "E28: 补发 finish 与 start 对称（委派条目终态可见）",
        )
        self.assertEqual(backfilled_finishes[0].get("sessionID"), "ses_mock")

        # 4) 同回合重复 B2 信号（不同事件 id）→ 幂等：不二次补发（恰一次）
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_e28_b2b"))
        again = [
            e for _sid, e in self.published
            if e["type"] == "subagent-start" and e.get("parentSessionId") == "ses_mock"
        ]
        self.assertEqual(
            len(again), 1,
            "E28: 同回合重复 B2 信号不得二次补发（ownership_republished 恰一次幂等）",
        )

    def test_b2_backfill_skips_when_publish_owned(self) -> None:
        """E28 补发条件3：pending event 已带归属（未闭合项 #1 复用域）→ 不补发。"""
        gov._PENDING_ANCHORS["S2:步1"] = {
            "time": time.time(),
            "event": {
                "checkpoint_ref": "S2:步1",
                "closure_status": "当前不可判定",
                "parent_session_id": "ses_owner_real",
            },
            "in_flight": True,
            "child_session_id": "ses_homura_1",
        }
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_e28_own"))
        self.assertEqual(
            [e for _sid, e in self.published if e["type"] == "subagent-start"],
            [],
            "有归属路径（未闭合项 #1 域）不触发补发——与 A2/既有修复互斥不叠加",
        )

    def test_b2_backfill_requires_child_session_id(self) -> None:
        """E28 补发条件4：无核 child id（发布未落定/回填未发生）→ fail-closed 不补发。"""
        gov._PENDING_ANCHORS["S2:步1"] = {
            "time": time.time(),
            "event": {"checkpoint_ref": "S2:步1", "closure_status": "当前不可判定"},
            "in_flight": True,
        }
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_e28_noc"))
        self.assertEqual(
            [e for _sid, e in self.published if e["type"] == "subagent-start"],
            [],
            "无核 child id 的补发无法命中消费侧幂等锚，fail-closed 不发布（防无锚点事件）",
        )

    def test_b2_backfill_after_step_pop(self) -> None:
        """E28-补强（活测暴露时序）：step.ended 先 pop 在飞条目 → B2 后到 → else 分支补发。

        真实回合结构（活测 19:29 实录）：GET 缺键发布（t0）→ 模型 thinking step 先
        step.ended（_settle pop 在飞条目）→ text.ended 含完成声明（B2 到达时 pending
        已不在）→ 改前红：吸收分支不进、else 只登记无补发 ⇒ 补发依赖回合末兜底
        （迟到 + 二次 Homura 拉起）。修复：pop 时转存待补发登记，B2 else 分支
        消费登记即时补发，且新登记条目置 in_flight 防回合末兜底双拉起。
        """
        # 1) agent 先于 B2 上报：缺键发布 + child id 回填
        result = asyncio.run(gov.request_checkpoint_anchor("S2:步1"))
        self.assertTrue(result["ok"])

        # 2) 模型第一步 step.ended（thinking step 先结束）：_settle pop 在飞条目
        gov.feed_kernel_event(_kernel_event("session.next.step.ended", ev_id="evt_e28_pop"))

        # 3) B2 后到（text.ended 含完成声明）→ else 分支须消费待补发登记即时补发
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_e28_b2late"))

        backfilled = [
            e for _sid, e in self.published
            if e["type"] == "subagent-start" and e.get("parentSessionId") == "ses_mock"
        ]
        self.assertEqual(
            len(backfilled), 1,
            "E28-补强: pending 被 step.ended pop 后 B2 到达，else 分支应消费待补发登记即时补发（改前红：0）",
        )
        self.assertEqual(backfilled[0].get("childSessionId"), "ses_homura_1")
        backfilled_finishes = [
            e for _sid, e in self.published
            if e["type"] == "subagent-finish" and e.get("parentSessionId") == "ses_mock"
        ]
        self.assertEqual(len(backfilled_finishes), 1, "补强路径 finish 与 start 对称")

        # 4) 防双拉起：补发后新登记条目 in_flight=True → 回合末兜底跳过（无二次 Homura）
        entry = gov._PENDING_ANCHORS.get("S2:步1")
        self.assertIsNotNone(entry, "B2 else 分支应已重新登记 pending")
        self.assertTrue(
            entry.get("in_flight"),
            "补发已使委派可见，新登记条目须 in_flight=True 防回合末兜底双拉起（DB 双行）",
        )
        gov.feed_kernel_event(_kernel_event("session.next.step.ended", ev_id="evt_e28_settle"))
        spawns_after = len(self.spawn_calls)
        self.assertEqual(
            spawns_after, 1,
            "回合末结算不得二次拉起 Homura（补发场景锚点已由首次拉起在写）",
        )

    # ---- F05-D10（2026-11-08）：E28 归属补发同步化（先于后续 settle 入流）----
    # 缺陷锚（B03-D10 产品红）：旧实现 `_backfill_ownership_publish` 用
    # `asyncio.get_running_loop().create_task(_run())` 异步投递；补发 subagent-start
    # 实际写入 SSE 的时机被推迟到下一 loop tick，常晚于同一回合 text.ended→step.ended
    # ⇒ 消费侧 turn 已 settle ⇒ DROPPED(settled)/SKIPPED(active-turn) ⇒ registerChildSession
    # 未调用 ⇒ 委派区「暂无委派」+ DB 孩子未挂父。
    # 修复：桥绑定 `bus_publish_sync_fn` 时，在 feed_kernel_event 调用栈内**同步**写帧。

    def test_e28_backfill_async_deferral_baseline_red(self) -> None:
        """红侧（修复前机理）：有 running loop 时未同步发布 → feed 返回补发未落。

        本用例钉住「旧的 create_task 异步路径在 feed 返回时补发帧尚未落到 published」——
        即 D10 的时序根因。修复后桥绑定 sync 发布，生产走同步路径（见下一用例）。
        """
        async def _scenario() -> list:
            await gov.request_checkpoint_anchor("S2:步1")
            # running loop 内 feed：旧实现 create_task 延迟，返回时补发不应已落。
            gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_e28_async"))
            return [
                e for _sid, e in self.published
                if e["type"] == "subagent-start" and e.get("parentSessionId") == "ses_mock"
            ]

        backfilled = asyncio.run(_scenario())
        self.assertEqual(
            len(backfilled), 0,
            "红侧基线（旧异步路径）：feed 返回时补发尚未落 → 与 D10 ERROR 机理一致",
        )

    def test_e28_backfill_sync_publish_lands_within_event(self) -> None:
        """绿侧：绑定 sync 发布后，feed_kernel_event 返回时补发已同步落（先于后续 settle）。"""
        gov._STATE["bus_publish_sync_fn"] = self._mock_bus_publish_sync

        async def _scenario() -> tuple:
            await gov.request_checkpoint_anchor("S2:步1")
            gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_e28_sync"))
            # 同 tick 立即读（不给 loop 二次调度机会）——同步发布的判别点。
            starts = [
                e for _sid, e in self.published
                if e["type"] == "subagent-start" and e.get("parentSessionId") == "ses_mock"
            ]
            finishes = [
                e for _sid, e in self.published
                if e["type"] == "subagent-finish" and e.get("parentSessionId") == "ses_mock"
            ]
            return starts, finishes

        starts, finishes = asyncio.run(_scenario())
        self.assertEqual(len(starts), 1, "同步发布：start 须在 feed_kernel_event 返回前已落")
        self.assertEqual(len(finishes), 1, "同步发布：finish 与 start 对称同步落")
        self.assertEqual(starts[0].get("sessionID"), "ses_mock")
        self.assertEqual(starts[0].get("childSessionId"), "ses_homura_1",
                         "补发须复用同一核 child id（消费侧 registerChildSession 幂等锚）")
        self.assertEqual(finishes[0].get("sessionID"), "ses_mock")

    def test_e28_backfill_sync_publish_exactly_once(self) -> None:
        """绿侧幂等：同步补发路径同回合重复 B2 信号不得二次补发（恰一次）。"""
        gov._STATE["bus_publish_sync_fn"] = self._mock_bus_publish_sync

        async def _scenario() -> list:
            await gov.request_checkpoint_anchor("S2:步1")
            gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_e28_sync_a"))
            gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_e28_sync_b"))
            return [
                e for _sid, e in self.published
                if e["type"] == "subagent-start" and e.get("parentSessionId") == "ses_mock"
            ]

        backfilled = asyncio.run(_scenario())
        self.assertEqual(
            len(backfilled), 1,
            "同步补发路径须 ownership_republished 恰一次（同回合重复 B2 不二次发布）",
        )
        self.assertEqual(backfilled[0].get("childSessionId"), "ses_homura_1",
                         "补发须复用同一核 child id（消费侧幂等锚）")

    def test_configure_accepts_sync_publisher(self) -> None:
        """契约：configure 接受并保存 bus_publish_sync_fn（桥接接线注入面）。"""
        gov.configure(stage_id="S2", anchors_dir=self.tmpdir, bus_publish_sync_fn=self._mock_bus_publish_sync)
        stored = gov._STATE.get("bus_publish_sync_fn")
        self.assertEqual(getattr(stored, "__func__", stored), self._mock_bus_publish_sync.__func__,
                         "bus_publish_sync_fn 须被 configure 保存")
        # 兼容：未传时不覆盖既有值（与 bus_publish_fn 同语义）
        gov._STATE["bus_publish_sync_fn"] = self._mock_bus_publish_sync
        gov.configure(stage_id="S2", anchors_dir=self.tmpdir)
        stored2 = gov._STATE.get("bus_publish_sync_fn")
        self.assertEqual(getattr(stored2, "__func__", stored2), self._mock_bus_publish_sync.__func__)


class Ec7AskGateTestCase(unittest.TestCase):
    """S3a Task 3（EC-7 请示闸门）+ S4.5 T8 A8 迁移：permission ask → U3 求值 →
    U6 question_card（source=permission_ask）投递 → 人类裁决 reply → U1 闭环
    （请示→裁决→确认→闭合，source=人类裁决）。

    驱动入口：feed_kernel_event（permission.v2.asked）→ U3 求值（E4 升级）→
    question_card 信号经 signal_gateway 注入（mock 捕获）→ resolve_human_decision
    落 U1。
    """

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="gov_ec7_")
        self.ledger = _MemoryLedger()
        self.published: list[tuple] = []  # [(session_id, event), ...]——SSE bus 事件捕获
        self.u6_signals: list[dict] = []  # U6 publish 信号捕获（S4.5 T8 A8 观测点）
        self.prompt_calls: list[tuple] = []  # [(session_id, prompt, agent), ...]——Geass 接管指令捕获

        class _FakeU6Gateway:
            def publish(signal_self, signal: dict) -> None:  # noqa: N805
                import copy

                signal = copy.deepcopy(signal)
                if not signal.get("signal_id"):
                    signal["signal_id"] = "sig_ec7_%d" % len(self.u6_signals)
                if signal.get("signal_type") == "question_card":
                    question = signal["payload"].get("question") or {}
                    if not question.get("question_id"):
                        question["question_id"] = "q_ec7_%d" % len(self.u6_signals)
                self.u6_signals.append(signal)

        gov.configure(
            stage_id="S3a",
            anchors_dir=self.tmpdir,
            homura_mode="direct",
            bus_publish_fn=self._mock_bus_publish,
            signal_gateway=_FakeU6Gateway(),
        )
        gov._STATE["ledger"] = self.ledger
        gov._STATE["main_agent"] = "eureka"  # 主会话 agent 名（G-2 简单判定）
        gov._PENDING_ASK.clear()
        gov._SEEN_EVENT_IDS.clear()  # 事件级去重全局共享，测试间清空避免误去重
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()  # E28：待补发登记跨用例清理（同级纪律）  # Task 9 flaky 根治：pending 锚点全局共享，跨用例清理
        u2_detection.reset_checkpoint_round()  # P2-2 回合幂等键集跨用例清理（同级纪律）
        # S3a Task 6：批准后 Geass 接管写入用 mock 拉起（防真实核调用 + 防 fallback 留痕污染 U1 断言）
        gov._STATE["spawn_fn"] = self._mock_spawn
        gov._STATE["send_prompt_fn"] = self._mock_send_prompt
        gov._STATE["ready"] = False  # 触发重新接线（U3 注入 ledger + 安装 A3 默认声明）
        self.assertTrue(gov._ensure_ready(), "治理消费者应接线成功（含 U3）")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmpdir, ignore_errors=True)
        gov._PENDING_ASK.clear()
        from 模块1_治理事件日志 import u1_governance_ledger
        from 模块2_状态投影引擎 import set_ledger

        set_ledger(u1_governance_ledger)
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov._STATE["bus_publish_fn"] = None
        gov._STATE["signal_gateway"] = None
        gov._STATE["main_agent"] = "eureka"
        gov._STATE["spawn_fn"] = None  # configure(None) 不覆盖，须直接重置
        gov._STATE["send_prompt_fn"] = None
        gov.configure(
            stage_id="S2",
            anchors_dir=gov.DEFAULT_ANCHORS_DIR,
            homura_mode="real",
            spawn_fn=None,
            send_prompt_fn=None,
        )

    async def _mock_bus_publish(self, session_id: str, event: dict) -> None:
        self.published.append((session_id, event))

    async def _mock_spawn(self, config: dict) -> object:
        """mock Geass 拉起（批准后接管）：记录调用，返回带 session_id 的句柄。"""
        return type("Handle", (), {
            "agent_id": config.get("id", "geass"),
            "session_id": "ses_geass_1",
            "status": "running",
        })()

    async def _mock_send_prompt(self, session_id: str, prompt: str, agent: str = "") -> None:
        self.prompt_calls.append((session_id, prompt))

    def _permission_event(
        self,
        action: str = "write",
        resources: list[str] | None = None,
        rid: str = "per_ec7",
        ev_id: str = "evt_per_1",
    ) -> dict:
        """构造 permission.v2.asked 核事件（对齐 mock 核形状：data 含 id/action/resources）。"""
        return {
            "id": ev_id,
            "type": "permission.v2.asked",
            "sessionID": "ses_mock",
            "data": {
                "id": rid,
                "action": action,
                "resources": resources if resources is not None else ["public/schema/x.json"],
            },
        }

    def _question_events(self) -> list[dict]:
        """S4.5 T8（A8 迁移）：U6 question_card 信号是 ask 呈现的唯一载体
        （旧 question.v2.asked SSE 事件废除，self.published 仅剩委派类事件）。"""
        return [s for s in self.u6_signals if s.get("signal_type") == "question_card"]

    # ---- 1. permission ask → U6 question_card 投递（S4.5 T8 A8） ----------------

    def test_sandbox_public_write_ask_publishes_u6_question_card(self) -> None:
        """声明 effect=ask（沙箱演练资源形态）→ U6 question_card（source=
        permission_ask，request_id=per_ 前缀寻址，submission_id=None 防键错配）
        投递 + _PENDING_ASK 登记——旧 question.v2.asked 通道零残留（S4.5 T8 A8）。
        """
        from 模块3_控制面闸门 import u3_control_plane_gate as u3_gate

        class _AskRule:
            name = "t8-ask-probe"

            def decide(self, context: dict):
                return "ask" if context.get("request_id") == "per_sbx_ec7" else None

        ask_rule = _AskRule()
        u3_gate.register_decision_rule(ask_rule)
        try:
            gov.feed_kernel_event(self._permission_event(
                action="edit", resources=["sandbox/ask_probe/x.json"], rid="per_sbx_ec7", ev_id="evt_sbx_1"
            ))
        finally:
            # 按实例身份移除探针规则（不动默认 A3 声明注册的其他规则）
            for key in [k for k, v in u3_gate._RULE_REGISTRY.items() if v is ask_rule]:
                u3_gate._RULE_REGISTRY.pop(key, None)

        cards = self._question_events()
        self.assertEqual(len(cards), 1, "ask 命中应投递恰好一张 U6 question_card")
        card = cards[0]
        self.assertEqual(card["signal_type"], "question_card")
        self.assertEqual(card["session_id"], "ses_mock")
        self.assertEqual(card["payload"]["source"], "permission_ask")
        self.assertEqual(card["payload"]["request_id"], "per_sbx_ec7")
        question = card["payload"]["question"]
        self.assertIsNone(question["submission_id"], "permission 场景 submission_id 必须为 None（防键错配）")
        self.assertEqual(question["session_id"], "ses_mock")
        self.assertTrue(question["question_id"], "question_id 应由 U6 入口生成（非空）")
        self.assertTrue(2 <= len(question["options"]) <= 4, "EC-7 选项数应在 2-4")
        # 挂起登记（reply 时落 U1 的上下文）
        self.assertIn("per_sbx_ec7", gov._PENDING_ASK)
        # 旧通道零残留：SSE bus 不得出现 question.v2.asked 注入
        self.assertNotIn(
            "question.v2.asked",
            [e.get("type") for _sid, e in self.published],
            "旧 question.v2.asked SSE 注入通道不得复活（双轨红线）",
        )

    def test_main_agent_contract_write_denied_no_question(self) -> None:
        """主链路（eureka）写 public/** → Madoka 绝对规则 deny（不再 ask 弹卡）。

        S3a 语义变更（2026-08-14）：废除 E4「升级 ask」——主链路契约写直接 deny
        （硬拒绝兜底，反馈引导走 governance_submit 上交），不再注入 EC-7 请示卡
        （旧语义批准后 reply once 放行主线程自己写 = 双写根因）。
        """
        gov.feed_kernel_event(self._permission_event())

        self.assertEqual(self._question_events(), [], "主链路写契约应 deny，不再注入 question 事件")
        self.assertNotIn("per_ec7", gov._PENDING_ASK, "deny 不应登记挂起请示")
        # U1 落 deny 账（source=规则引擎，closure_status=已闭合）
        denied = [e for e in self.ledger.events if e.get("decision") == "deny"]
        self.assertEqual(len(denied), 1, "主链路写契约应落一条 deny 账")
        self.assertEqual(denied[0]["source"], "规则引擎")
        self.assertEqual(denied[0]["closure_status"], "已闭合")

    def test_permission_allow_no_question_event(self) -> None:
        """非 ask（读 / 非 public 写）→ 不注入 question 事件、不登记挂起。"""
        gov.feed_kernel_event(self._permission_event(action="read", resources=["/data"], rid="per_read", ev_id="evt_per_2"))
        self.assertEqual(self._question_events(), [], "非 ask 不应注入 question 事件")
        self.assertNotIn("per_read", gov._PENDING_ASK)

    # ---- 2. 人类裁决 reply → U1 闭环（permission ask 链路已随 E4 废除；上交链路的人类裁决落账由 _record_submission_decision 承担，见 test_u0_governance_submission.py） ----

    def test_reply_not_pending_ask_no_event(self) -> None:
        """reply 未命中挂起登记（A3 deny 的 reject / 透传 once）→ 不落人类裁决账。"""
        before = len(self.ledger.events)
        resolved = gov.resolve_human_decision("per_unknown", "allow", rationale="无登记")
        self.assertFalse(resolved, "未命中登记应返回 False（非 EC-7 请示）")
        self.assertEqual(len(self.ledger.events), before, "非 EC-7 请示不应落人类裁决账")


class GeassFailureTestCase(unittest.TestCase):
    """治理上交已批准后的 Geass 执行失败必须 fail closed。"""

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="gov_geass_")
        self.ledger = _MemoryLedger()
        self.published: list[tuple] = []  # [(session_id, event), ...]
        self.spawn_calls: list[dict] = []
        self.prompt_calls: list[tuple] = []
        gov.configure(
            stage_id="S3a",
            anchors_dir=self.tmpdir,
            homura_mode="direct",
            bus_publish_fn=self._mock_bus_publish,
        )
        gov._STATE["ledger"] = self.ledger
        gov._STATE["main_agent"] = "eureka"
        gov._PENDING_ASK.clear()
        gov._SEEN_EVENT_IDS.clear()
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()  # E28：待补发登记跨用例清理（同级纪律）  # Task 9 flaky 根治：pending 锚点全局共享，跨用例清理
        u2_detection.reset_checkpoint_round()  # P2-2 回合幂等键集跨用例清理（同级纪律）
        gov._STATE["spawn_fn"] = self._mock_spawn
        gov._STATE["send_prompt_fn"] = self._mock_send_prompt
        gov._STATE["ready"] = False
        self.assertTrue(gov._ensure_ready(), "治理消费者应接线成功（含 U3）")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmpdir, ignore_errors=True)
        gov._PENDING_ASK.clear()
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()  # E28：待补发登记跨用例清理（同级纪律）  # Task 9 flaky 根治：tearDown 双保险清理
        gov._SEEN_EVENT_IDS.clear()
        u2_detection.reset_checkpoint_round()  # P2-2 回合幂等键集清理（双保险）
        from 模块1_治理事件日志 import u1_governance_ledger
        from 模块2_状态投影引擎 import set_ledger

        set_ledger(u1_governance_ledger)
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov._STATE["bus_publish_fn"] = None
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov.configure(
            stage_id="S2",
            anchors_dir=gov.DEFAULT_ANCHORS_DIR,
            homura_mode="real",
            spawn_fn=None,
            send_prompt_fn=None,
        )

    async def _mock_bus_publish(self, session_id: str, event: dict) -> None:
        self.published.append((session_id, event))

    async def _mock_spawn(self, config: dict) -> object:
        self.spawn_calls.append(config)
        return type("Handle", (), {
            "agent_id": config.get("id", "geass"),
            "session_id": "ses_geass_1",
            "status": "running",
        })()

    async def _mock_send_prompt(self, session_id: str, prompt: str) -> None:
        self.prompt_calls.append((session_id, prompt))

    def _permission_event(self, rid: str = "req_geass", ev_id: str = "evt_g1") -> dict:
        return {
            "id": ev_id,
            "type": "permission.v2.asked",
            "sessionID": "ses_mock",
            "data": {
                "id": rid,
                "action": "write",
                "resources": ["public/schema/x.json"],
            },
        }

    def _sandbox_permission_event(self, rid: str = "req_sbx", ev_id: str = "evt_s1") -> dict:
        """sandbox/public/** 草稿工作区写入（Case 1 沙箱演练资源形态）。"""
        return {
            "id": ev_id,
            "type": "permission.v2.asked",
            "sessionID": "ses_mock",
            "data": {
                "id": rid,
                "action": "edit",
                "resources": ["sandbox/public/schema/governance_event_log.schema.json"],
            },
        }

    def _question_events(self) -> list[dict]:
        """S4.5 T8（A8 迁移）：旧 question.v2.asked SSE 注入已废除——恒空断言基线。"""
        return [event for _sid, event in self.published if event.get("type") == "question.v2.asked"]

    # ---- 1. Geass 拉起失败：受保护写入必须 fail closed ------------------------------

    def test_geass_spawn_failure_fail_closed(self) -> None:
        """即使上交已获批准，Geass 拉起失败也只落 U1 deny/未执行，不放行主线程。"""

        async def _mock_spawn_fail(config: dict) -> object:
            raise RuntimeError("agent geass not found")

        gov._STATE["spawn_fn"] = _mock_spawn_fail
        gov_event = {
            "agent": "eureka", "action": "write",
            "resource": "public/schema/x.json", "request_id": "req_fb1",
        }
        asyncio.run(gov._spawn_geass(gov_event))

        denied = [e for e in self.ledger.events
                  if e.get("decision") == "deny" and "Geass 拉起失败" in e.get("rationale", "")]
        self.assertEqual(len(denied), 1, "Geass 失败必须落 deny/未执行")
        self.assertIn("中止默认 deny", denied[0]["rationale"])
        self.assertEqual(denied[0]["closure_status"], "已闭合")


class InFlightRegistryTestCase(unittest.TestCase):
    """P2-1/P2-2 双拉起事故回归（2026-08-31，bridge.log:4208-4220 事故形态实证）。

    事故序列（同 ref=S2:步N 单回合内）：回合中段 text.ended#1 → B2 登记
    pending(T1) → agent webfetch 显式上报 → pop + spawn Homura#1（锚点数秒后
    才落盘）→ 回合尾部 text.ended#2（不同事件 id，_SEEN_EVENT_IDS 去重闸拦不住）
    → pending 再登记(T2) → step.ended 结算：mtime < T2 或文件未存在 → 兜底拉起
    Homura#2。三缺口叠加：无在飞标记 / 登记与结算同拍 / pop 只防「登记早于上报」。

    注入设计（popper-sword-coding：结构性事件序列注入，禁 sleep 撞概率）：
    - mock spawn 不落锚点 → 确定性制造「文件未存在」结算分支；
    - os.utime 回填旧 mtime → 确定性制造「mtime < T2」结算分支（锚点晚落盘窗口）；
    - 全程同步调用、无窗口常量（无需标定依据）。
    """

    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="gov_inflight_")
        self.ledger = _MemoryLedger()
        self.spawn_calls: list[dict] = []
        self.prompt_calls: list[tuple] = []
        gov.configure(
            stage_id="S2",
            anchors_dir=self.tmpdir,
            homura_mode="real",
            spawn_fn=self._mock_spawn,
            send_prompt_fn=self._mock_send_prompt,
        )
        gov._STATE["ledger"] = self.ledger
        gov._STATE["ready"] = False
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()  # E28：待补发登记跨用例清理（同级纪律）  # 跨用例全局状态清理（Task 9 flaky 根治同级纪律）
        gov._SEEN_EVENT_IDS.clear()
        # P2-2 回合幂等键集跨用例清理（getattr 守卫：先红阶段该函数尚不存在）
        from 模块2_状态投影引擎 import u2_checkpoint_detection as _det

        _reset = getattr(_det, "reset_checkpoint_round", None)
        if _reset is not None:
            _reset()
        self.assertTrue(gov._ensure_ready())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmpdir, ignore_errors=True)
        from 模块1_治理事件日志 import u1_governance_ledger
        from 模块2_状态投影引擎 import set_ledger
        from 模块2_状态投影引擎 import u2_checkpoint_detection as _det

        set_ledger(u1_governance_ledger)
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()  # E28：待补发登记跨用例清理（同级纪律）  # tearDown 双保险清理
        gov._SEEN_EVENT_IDS.clear()
        _reset = getattr(_det, "reset_checkpoint_round", None)
        if _reset is not None:
            _reset()
        gov.configure(
            stage_id="S2",
            anchors_dir=gov.DEFAULT_ANCHORS_DIR,
            homura_mode="real",
            spawn_fn=None,
            send_prompt_fn=None,
        )

    async def _mock_spawn(self, config: dict) -> object:
        """mock Homura 拉起：记录调用计数（不落锚点 → 确定性「文件未存在」分支）。"""
        self.spawn_calls.append(config)
        return type("Handle", (), {"agent_id": "homura", "session_id": "ses_homura_p2", "status": "running"})()

    async def _mock_send_prompt(self, session_id: str, prompt: str, agent: str = "") -> None:
        self.prompt_calls.append((session_id, prompt))

    def _anchor_path(self, checkpoint_ref: str) -> str:
        return os.path.join(self.tmpdir, gov._safe_ref(checkpoint_ref) + ".json")

    def test_same_ref_same_round_single_homura_launch(self) -> None:
        """事故形态复现（real 模式，「文件未存在」分支）：同 ref 同回合只拉起一次 Homura。"""
        # 回合中段 text.ended#1 → B2 登记 pending(T1)
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_p2_1a"))
        # agent webfetch 显式上报 → 拉起 Homura#1（锚点数秒后才落盘，mock 不落盘）
        result = asyncio.run(gov.request_checkpoint_anchor("S2:步1", process="工程过程p", decision="判定d"))
        self.assertTrue(result["ok"])
        self.assertEqual(len(self.spawn_calls), 1, "显式上报应拉起 Homura#1")
        # 回合尾部 text.ended#2（不同事件 id，事件级去重闸拦不住）→ 再登记(T2)
        gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第一步已完成", "evt_p2_1b"))
        # step.ended 结算：锚点文件未存在 → 兜底拉起 Homura#2（修复前事故形态）
        gov.feed_kernel_event(_kernel_event("session.next.step.ended", ev_id="evt_p2_1e"))

        self.assertEqual(len(self.spawn_calls), 1, "同一 ref 同一回合不得双拉起 Homura")
        miss = [e for e in self.ledger.events if "显式引导未生效" in e.get("rationale", "")]
        self.assertEqual(len(miss), 0, "显式上报后不得再触发兜底留痕")
        detect = [e for e in self.ledger.events if "checkpoint 边界显式检测" in e.get("rationale", "")]
        self.assertEqual(len(detect), 1, "同一 ref 同一回合只落账一条检测事件（P2-2 ref 级幂等键）")

    def test_same_ref_same_round_single_anchor_write(self) -> None:
        """事故形态复现（direct 模式，「mtime < T2」分支）：同 ref 同回合只写一次锚点。"""
        gov._STATE["homura_mode"] = "direct"
        writes: list[str] = []
        orig_write = gov._write_checkpoint_anchor

        def _spy_write(event: dict) -> None:
            writes.append(event["checkpoint_ref"])
            orig_write(event)

        gov._write_checkpoint_anchor = _spy_write
        try:
            gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第二步已完成", "evt_p2_2a"))
            result = asyncio.run(gov.request_checkpoint_anchor("S2:步2", process="工程过程p", decision="判定d"))
            self.assertTrue(result["ok"])
            self.assertEqual(writes.count("S2:步2"), 1, "显式上报应写锚点 #1")
            # 事故形态：锚点落盘晚于回合尾部再登记时刻 T2（锚点数秒后才落盘）——
            # os.utime 回填旧 mtime，确定性制造 mtime < T2 判定窗口（禁 sleep 撞概率）
            os.utime(self._anchor_path("S2:步2"), (1000000000, 1000000000))
            gov.feed_kernel_event(_kernel_event("session.next.text.ended", "第二步已完成", "evt_p2_2b"))
            gov.feed_kernel_event(_kernel_event("session.next.step.ended", ev_id="evt_p2_2e"))

            self.assertEqual(writes.count("S2:步2"), 1, "同一 ref 同一回合不得双写锚点（last-writer-wins 双写事故）")
            self.assertTrue(os.path.isfile(self._anchor_path("S2:步2")), "锚点文件应存在且为唯一一次写入")
        finally:
            gov._write_checkpoint_anchor = orig_write


if __name__ == "__main__":
    unittest.main(verbosity=2)
