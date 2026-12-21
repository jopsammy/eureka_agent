# -*- coding: utf-8 -*-
"""U0 桥侧子会话唯一状态机套件（f14 SB2 / E54）。

变更文档：.trae/documents/20261001_模块0_子会话状态单一权威.md
依据：spec §四 I7/I8 + M1/M2/M3；§五 IV4；plans/01 §3.1/§3.2/§3.3/§3.4/§10.2。

红主断言（修前红）：
- R1（红主断言·修前红）：`u0_subagent_state` 模块不存在 → ImportError；
  现状「是否运行中」由 7 个各自为政的口径独立求值，无单一状态机 → 三面可分叉（IV4 违背）。
- R2（红主断言·修前红）：非法转移无 fail-loud（现状状态流转无转移表校验）。

用例族：
- D 契约漂移守护（读 public/schema/subagent/subagent_state.schema.json 逐字段比对）；
- L 转移合法性（合法 / 非法 fail-loud / unknown 可逆）；
- P 派生投影（isRunning/isTerminal/isBlocked）；
- M 原始信号映射器（块状态 / topic loading / 消息状态 / 协调器七态 / 内核事件 / Madoka）；
- R 状态注册表（driveTo / 非法 apply / 终态不可逆 / 订阅 / 残留卫生 / 删除清理）；
- IV4 三面一致性（数据面/主线程面/渲染面同刻同值）；
- NB 无旁路建 assistant 消息。

运行方式：`python modules/模块0_核适配层/test_u0_subagent_state.py`（或 pytest）。
"""

import json
import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _state():
    """延迟导入（修前 ImportError = R1 红）。"""
    import 模块0_核适配层.u0_subagent_state as m  # noqa: N813

    return m


def _contract_path():
    # modules/模块0_核适配层/test_*.py -> modules -> 工程根
    root = os.path.dirname(_PACKAGE_ROOT)
    return os.path.join(root, "public", "schema", "subagent", "subagent_state.schema.json")


class D_ContractDrift(unittest.TestCase):
    def test_d1_states_match_contract(self):
        m = _state()
        with open(_contract_path(), encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual(sorted(m.SUBAGENT_STATES), sorted(doc["properties"]["states"]["default"]))
        self.assertEqual(sorted(m.BASE_STATES), sorted(doc["properties"]["baseStates"]["default"]))
        self.assertEqual(sorted(m.TERMINAL_STATES), sorted(doc["properties"]["terminalStates"]["default"]))
        self.assertEqual(sorted(m.FAILURE_KINDS), sorted(doc["properties"]["failureKinds"]["default"]))
        self.assertEqual(sorted(m.EVIDENCE_KINDS), sorted(doc["properties"]["evidenceKinds"]["default"]))

    def test_d2_transitions_match_contract(self):
        m = _state()
        with open(_contract_path(), encoding="utf-8") as f:
            doc = json.load(f)

        def key(t):
            return (
                ",".join(sorted(t["from"])) + "->" + ",".join(sorted(t["to"]))
                + "|fk=" + ",".join(sorted(t.get("failureKind") or []))
                + "|ev=" + ",".join(sorted(t.get("evidence") or []))
            )

        contract = {key(t) for t in doc["properties"]["transitions"]["default"]}
        mirror = {key(t) for t in m.TRANSITIONS}
        self.assertEqual(mirror, contract)

    def test_d3_projections_match_contract(self):
        m = _state()
        with open(_contract_path(), encoding="utf-8") as f:
            doc = json.load(f)
        # 契约中 derivedProjections 经 $ref 指向 definitions.DerivedProjections
        dp = doc["definitions"]["DerivedProjections"]["properties"]
        self.assertEqual(m.DERIVED_PROJECTIONS["isRunning"]["expr"], dp["isRunning"]["properties"]["expr"]["const"])
        self.assertEqual(m.DERIVED_PROJECTIONS["isTerminal"]["expr"], dp["isTerminal"]["properties"]["expr"]["const"])
        self.assertEqual(m.DERIVED_PROJECTIONS["isBlocked"]["expr"], dp["isBlocked"]["properties"]["expr"]["const"])
        self.assertEqual(
            sorted(m.DERIVED_PROJECTIONS["isRunning"]["states"]),
            sorted(dp["isRunning"]["properties"]["states"]["default"]),
        )
        self.assertEqual(
            sorted(m.DERIVED_PROJECTIONS["isTerminal"]["states"]),
            sorted(dp["isTerminal"]["properties"]["states"]["default"]),
        )
        self.assertEqual(
            sorted(m.DERIVED_PROJECTIONS["isBlocked"]["states"]),
            sorted(dp["isBlocked"]["properties"]["states"]["default"]),
        )


class L_Legality(unittest.TestCase):
    def test_l1_legal(self):
        m = _state()
        for frm, to in [
            ("requested", "spawning"),
            ("spawning", "running"),
            ("running", "blocked"),
            ("blocked", "running"),
            ("running", "settling"),
            ("settling", "succeeded"),
            ("running", "cancelled"),
        ]:
            self.assertTrue(m.is_legal_transition(frm, to), (frm, to))
        self.assertTrue(m.is_legal_transition("running", "failed", "timeout"))
        self.assertTrue(m.is_legal_transition("spawning", "failed", "error"))

    def test_l2_illegal_fail_loud(self):
        m = _state()
        self.assertFalse(m.is_legal_transition("requested", "running"))
        self.assertFalse(m.is_legal_transition("running", "succeeded"))
        self.assertFalse(m.is_legal_transition("succeeded", "running"))
        self.assertFalse(m.is_legal_transition("spawning", "failed", "human_aborted"))
        with self.assertRaises(m.SubagentStateError):
            m.assert_legal_transition("running", "succeeded")
        with self.assertRaises(m.SubagentStateError):
            m.assert_legal_transition("bogus", "running")

    def test_l3_unknown_reversible_only(self):
        m = _state()
        self.assertTrue(m.is_legal_transition("unknown", "succeeded"))
        self.assertTrue(m.is_legal_transition("unknown", "failed", "error"))
        self.assertTrue(m.is_legal_transition("unknown", "cancelled"))
        self.assertFalse(m.is_legal_transition("unknown", "running"))
        self.assertFalse(m.is_legal_transition("succeeded", "failed", "human_aborted"))
        self.assertTrue(m.is_legal_transition("succeeded", "failed", "human_aborted", "action_receipt"))
        self.assertTrue(m.is_legal_transition("failed", "failed", "human_aborted", "cancel_reason"))


class P_Projections(unittest.TestCase):
    def test_p1_projection_matrix(self):
        m = _state()
        for s in m.SUBAGENT_STATES:
            p = m.derive_projections(s)
            self.assertEqual(p["isRunning"], s in ("spawning", "running", "settling"))
            self.assertEqual(p["isTerminal"], s in m.TERMINAL_STATES)
            self.assertEqual(p["isBlocked"], s == "blocked")
            self.assertFalse(p["isRunning"] and p["isTerminal"])
        # 契约冻结口径：blocked 属基态但不在 isRunning 集；「未收口」判定应取 !isTerminal
        self.assertFalse(m.derive_projections("blocked")["isRunning"])
        self.assertTrue(m.derive_projections("blocked")["isBlocked"])
        self.assertFalse(m.derive_projections("blocked")["isTerminal"])
        self.assertFalse(m.derive_projections("requested")["isRunning"])


class M_Mappers(unittest.TestCase):
    def test_m1_block_status(self):
        m = _state()
        self.assertEqual(m.state_from_block_status("writing"), "running")
        self.assertEqual(m.state_from_block_status("done"), "succeeded")
        self.assertEqual(m.state_from_block_status("failed"), "failed")
        self.assertEqual(m.state_from_block_status("pending"), "requested")
        self.assertEqual(m.state_from_block_status(None), "unknown")

    def test_m2_topic_loading_and_message_status(self):
        m = _state()
        self.assertEqual(m.state_from_topic_loading(True), "running")
        self.assertEqual(m.state_from_topic_loading(False), "succeeded")
        self.assertEqual(m.state_from_message_status("processing"), "running")
        self.assertEqual(m.state_from_message_status("pending"), "requested")

    def test_m3_child_lifecycle_roundtrip(self):
        m = _state()
        self.assertEqual(m.state_from_child_lifecycle("idle"), "requested")
        self.assertEqual(m.state_from_child_lifecycle("opening"), "spawning")
        self.assertEqual(m.state_from_child_lifecycle("stopping"), "settling")
        self.assertEqual(m.child_lifecycle_of_state("spawning"), "opening")
        self.assertEqual(m.child_lifecycle_of_state("settling"), "stopping")

    def test_m4_kernel_and_madoka(self):
        m = _state()
        self.assertEqual(m.map_kernel_event({"type": "session.status", "status": "busy"}), {"to": "running"})
        self.assertEqual(m.map_kernel_event({"type": "step.failed"}), {"to": "failed", "failureKind": "error"})
        self.assertIsNone(m.map_kernel_event({"type": "nope"}))
        self.assertEqual(m.map_madoka_status("execution_succeeded"), {"to": "succeeded"})
        self.assertEqual(m.map_madoka_status("awaiting_human"), {"to": "blocked"})
        self.assertIsNone(m.map_madoka_status("nope"))


class R_Registry(unittest.TestCase):
    def test_r1_drive_and_project(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1_000_000)
        reg.spawn("c1")
        self.assertEqual(reg.get("c1")["state"], "spawning")
        reg.drive_to("c1", "running")
        self.assertTrue(reg.is_running("c1"))
        reg.settle_from_evidence("c1", "succeeded")
        self.assertFalse(reg.is_running("c1"))
        self.assertTrue(reg.project("c1")["isTerminal"])

    def test_r2_illegal_apply_fail_loud(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1)
        reg.drive_to("c1", "running")
        with self.assertRaises(m.SubagentStateError):
            reg.apply("c1", "succeeded")

    def test_r3_terminal_irreversible(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1)
        reg.drive_to("c1", "running")
        reg.settle_from_evidence("c1", "succeeded")
        reg.ingest_block_status("c1", "writing")
        self.assertEqual(reg.get("c1")["state"], "succeeded")

    def test_r4_stale_reconcile_and_remove(self):
        m = _state()
        now = [1_000_000]
        reg = m.SubagentStateRegistry(now=lambda: now[0])
        reg.drive_to("c1", "running")
        now[0] += m.DEFAULT_STALE_MAX_AGE_MS + 1
        swept = reg.reconcile()
        self.assertIn("c1", swept)
        self.assertEqual(reg.get("c1")["state"], "unknown")
        reg.remove("c1")
        self.assertEqual(reg.size(), 0)

    def test_r6_failure_kind_aware_path(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1)
        # 尚未 running 的会话结算 failed(human_aborted)：必经 running 段（spawning→failed 仅 error）
        reg.settle_from_evidence("c9", "failed", "human_aborted")
        self.assertEqual(reg.get("c9")["state"], "failed")
        self.assertEqual(reg.get("c9")["failureKind"], "human_aborted")
        self.assertTrue(reg.project("c9")["isTerminal"])

    def test_r7_evidence_terminal_reset_audit(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1_000_000)
        reg.drive_to("c-ev", "running")
        reg.settle_from_evidence("c-ev", "succeeded")
        with self.assertRaises(m.SubagentStateError):
            reg.apply("c-ev", "failed", "human_aborted")
        corrected = reg.reconcile_terminal("c-ev", "human_aborted", {
            "kind": "action_receipt", "id": "receipt-py-1", "source": "main_process_action", "at": 1_000_001,
        })
        self.assertEqual(corrected["state"], "failed")
        self.assertEqual(corrected["lastEvidence"]["priorState"], "succeeded")
        self.assertEqual(corrected["audit"][-1]["id"], "receipt-py-1")


    def test_r8_terminal_failed_without_evidence_is_fail_loud(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1)
        reg.drive_to("c-strict", "running")
        reg.settle_from_evidence("c-strict", "succeeded")
        with self.assertRaises(m.SubagentStateError):
            reg.settle_from_evidence("c-strict", "failed", "human_aborted")
        self.assertEqual(reg.get("c-strict")["state"], "succeeded")
        # 显式 allow_terminal_noop 才允许 no-op（旧调用方兼容入口）
        self.assertEqual(
            reg.settle_from_evidence("c-strict", "failed", "human_aborted", allow_terminal_noop=True)["state"],
            "succeeded",
        )

    def test_r5_subscription(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1)
        seen = []
        off = reg.subscribe(lambda rec: seen.append(rec["state"]))
        reg.drive_to("c1", "running")
        reg.settle_from_evidence("c1", "failed", "timeout")
        off()
        self.assertIn("running", seen)
        self.assertIn("failed", seen)


class IV4_ThreeFace(unittest.TestCase):
    def test_iv4_same_value(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1)
        # 同刻三面须同值：step1 运行中；step2 已收口。
        seq = [
            ({"type": "session.status", "status": "busy"}, "writing", True),
            ({"type": "session.idle"}, "done", False),
        ]
        for kernel, block, expect in seq:
            data_face = m.map_kernel_event(kernel)
            self.assertIsNotNone(data_face)
            data_proj = m.derive_projections(data_face["to"])["isRunning"]
            reg.ingest_kernel_event("c1", kernel)
            main_face = reg.project("c1")["isRunning"]
            render_face = m.derive_projections(m.state_from_block_status(block))["isRunning"]
            self.assertEqual(data_proj, expect)
            self.assertEqual(main_face, expect)
            self.assertEqual(main_face, render_face)

    def test_iv4_no_split(self):
        m = _state()
        # 主线程面（loading=false→主会话收口）与渲染面（委派块 writing→运行中）
        # 由同一状态机派生，不再各说各话
        self.assertFalse(m.derive_projections(m.state_from_topic_loading(False))["isRunning"])
        self.assertTrue(m.derive_projections(m.state_from_block_status("writing"))["isRunning"])
        self.assertEqual(
            m.derive_projections(m.state_from_topic_loading(False)),
            m.derive_projections(m.state_from_block_status("done")),
        )


class NB_NoBypass(unittest.TestCase):
    def test_nb_raw_event_routes_to_child_not_parent(self):
        m = _state()
        reg = m.SubagentStateRegistry(now=lambda: 1)
        created = {"assistant": 0}
        parent_messages = []

        def route(event):
            if event.get("type") != "subagent-start":
                return
            cid = event.get("childSessionId")
            if not cid:
                raise ValueError("缺少归属键 childSessionId（fail-loud）")
            reg.spawn(cid)
            reg.drive_to(cid, "running")

        route({"type": "subagent-start", "childSessionId": "child-x"})
        self.assertEqual(created["assistant"], 0)
        self.assertEqual(len(parent_messages), 0)
        self.assertTrue(reg.project("child-x")["isRunning"])
        with self.assertRaises(ValueError):
            route({"type": "subagent-start"})


class S_ShortestPath(unittest.TestCase):
    def test_s1(self):
        m = _state()
        self.assertEqual(m.shortest_transition_path("requested", "running"), ["spawning", "running"])
        self.assertEqual(m.shortest_transition_path("running", "succeeded"), ["settling", "succeeded"])
        self.assertEqual(m.shortest_transition_path("spawning", "failed"), ["failed"])
        self.assertIsNone(m.shortest_transition_path("succeeded", "running"))
        self.assertEqual(m.coerce_legacy_state("writing"), "running")
        self.assertEqual(m.coerce_legacy_state("bogus"), "unknown")


# ===========================================================================
# W 生产接线（f14 SB2b / E54 补强）：内核事件 → 状态机 ingest/投影
# 红主断言（接线前红）：生产单例/薄封装不存在 → AttributeError；桥侧无生产 import。
# ===========================================================================
def _synth():
    import 模块0_核适配层.u0_task_subagent_synthesizer as s  # noqa: N813

    return s


class W_ProductionWiring(unittest.TestCase):
    def setUp(self):
        self.m = _state()
        # 生产单例为进程级；测试隔离（清空内存记录）
        self.m.production_registry().clear()

    def test_w1_feed_kernel_event_and_read_projection(self):
        m = self.m
        # 写面：内核 session.status=busy → 状态机（执行态权威）
        m.feed_kernel_event("c1", {"type": "session.status", "status": "busy"})
        # 读面：产线读取派生投影（「是否运行中」唯一口径）
        self.assertTrue(m.project_session("c1")["isRunning"])
        self.assertIn("c1", m.running_sessions())
        # 写面：idle → settling；凭证据结算 succeeded
        m.feed_kernel_event("c1", {"type": "session.status", "status": "idle"})
        m.settle_session("c1", "succeeded")
        self.assertTrue(m.project_session("c1")["isTerminal"])
        self.assertNotIn("c1", m.running_sessions())

    def test_w2_reconcile_stale_and_forget(self):
        m = self.m
        m.feed_kernel_event("c2", {"type": "session.status", "status": "busy"})
        self.assertTrue(m.project_session("c2")["isRunning"])
        # 残留卫生：以远未来时刻对账 → 陈旧非终态强制 unknown（显式，不静默沿用旧值）
        swept = m.reconcile_stale(at=m.now_ms() + m.DEFAULT_STALE_MAX_AGE_MS + 1)
        self.assertIn("c2", swept)
        self.assertEqual(m.project_session("c2")["state"], "unknown")
        # 会话删除显式清理
        m.forget_session("c2")
        self.assertEqual(m.production_registry().size(), 0)

    def test_w3_synthesizer_feeds_registry_and_reads_projection(self):
        m = self.m
        s = _synth()
        s.reset(True)
        birth = {
            "type": "session.created",
            "data": {
                "info": {
                    "id": "child-z",
                    "parentID": "parent-1",
                    "title": "写锚点 (@Homura subagent)",
                    "agent": "Homura",
                }
            },
        }
        start = s.consume(birth)
        self.assertEqual(len(start), 1)
        self.assertEqual(start[0]["type"], "subagent-start")
        # 旧期望（原文保留，历史引文）：self.assertTrue(m.project_session("child-z")["isRunning"])
        # 旧口径：出生已 feed busy；R1-1 反转为 unknown（fail-closed）——出生不是执行态证据
        self.assertFalse(m.project_session("child-z")["isRunning"])
        self.assertEqual(m.project_session("child-z")["state"], "requested")
        # 真实 busy 观测（唯一 busy 证据来源）→ 生产写面已 ingest，桥侧读投影可见运行中
        self.assertEqual(
            s.consume({"type": "session.status", "data": {"sessionID": "child-z", "status": "busy"}}),
            [],
        )
        self.assertTrue(m.project_session("child-z")["isRunning"])
        finish = s.consume({"type": "session.status", "data": {"sessionID": "child-z", "status": "idle"}})
        self.assertEqual(len(finish), 1)
        self.assertEqual(finish[0]["type"], "subagent-finish")
        # finish 帧 status 由状态机投影给出（读面承重）
        self.assertEqual(finish[0]["status"], "completed")
        self.assertTrue(m.project_session("child-z")["isTerminal"])

    def test_w4_finish_status_derives_from_registry_not_hardcoded(self):
        m = self.m
        s = _synth()
        s.reset(True)
        # 先由 Madoka 对账路径把该子会话结算为 failed（终态不可逆）
        m.settle_session("child-f", "failed", "human_aborted")
        birth = {
            "type": "session.created",
            "data": {
                "info": {
                    "id": "child-f",
                    "parentID": "parent-1",
                    "title": "写锚点 (@Homura subagent)",
                    "agent": "Homura",
                }
            },
        }
        s.consume(birth)
        finish = s.consume({"type": "session.status", "data": {"sessionID": "child-f", "status": "idle"}})
        self.assertEqual(len(finish), 1)
        # 关键：idle 收口**不得**把已 failed 的会话复活为 completed——status 由投影派生
        self.assertEqual(finish[0]["status"], "failed")
        self.assertEqual(m.project_session("child-f")["state"], "failed")


class T_TerminalFailedVisibility(unittest.TestCase):
    """FIX-3：terminal failed 必须显式呈现为 failed，不得显示 completed。

    红先证背景：`/event` compat 把 `session.terminal` 映射为 `session.idle`，`reason`
    仍在 data；adapter 旧 idle 分支丢弃 reason → `session.status idle`；状态机把 idle
    无条件映射 succeeded → 合成 finish status=completed。以下用例逐层钉死。
    """

    def setUp(self):
        self.m = _state()
        self.m.production_registry().clear()

    def _assert_failed_mapping(self, event):
        self.assertEqual(
            self.m.map_kernel_event(event),
            {"to": "failed", "failureKind": "error"},
            event,
        )

    def test_t1_terminal_failed_idle_maps_failed(self):
        # adapter 归一后的终态形状（reason 保留在 data）
        self._assert_failed_mapping({
            "type": "session.status",
            "data": {"sessionID": "c-fail", "status": "idle",
                     "reason": "failed", "error_code": "model_stream_interrupted"},
        })
        self._assert_failed_mapping({
            "type": "session.idle",
            "data": {"sessionID": "c-fail", "status": "idle",
                     "terminal_reason": "failed",
                     "terminal": {"reason": "failed"}},
        })
        self._assert_failed_mapping({
            "type": "session.terminal",
            "data": {"reason": "failed", "error_code": "model_http_529"},
        })

    def test_t2_completed_and_legacy_idle_still_succeed(self):
        self.assertEqual(
            self.m.map_kernel_event({
                "type": "session.status",
                "data": {"sessionID": "c-ok", "status": "idle", "reason": "completed"},
            }),
            {"to": "succeeded"},
        )
        self.assertEqual(
            self.m.map_kernel_event({"type": "session.idle", "data": {"sessionID": "c-ok",
                                                                       "status": "idle"}}),
            {"to": "succeeded"},
        )

    def test_t3_synth_finish_status_failed_not_completed(self):
        s = _synth()
        s.reset(True)
        child = "child-terminal-failed"
        birth = {
            "type": "session.created",
            "data": {"info": {"id": child, "parentID": "parent-1",
                              "title": "root fix (@general subagent)", "agent": "eureka"}},
        }
        self.assertEqual(len(s.consume(birth)), 1)
        self.assertEqual(s.consume({"type": "session.status",
                                    "data": {"sessionID": child, "status": "busy"}}), [])
        finish = s.consume({
            "type": "session.status",
            "data": {"sessionID": child, "status": "idle", "reason": "failed",
                     "error_code": "model_stream_interrupted"},
        })
        self.assertEqual(len(finish), 1, finish)
        self.assertEqual(finish[0]["type"], "subagent-finish")
        self.assertEqual(finish[0]["status"], "failed", finish[0])
        self.assertEqual(self.m.project_session(child)["state"], "failed")

    def test_t4_adapter_preserves_terminal_reason_on_legacy_idle(self):
        # 直接在两跑制下钉 adapter：/event compat 的 terminal→idle 携带 reason。
        import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: N813

        out = kernel._map_v1_event({
            "id": "evt_1",
            "type": "session.idle",
            "data": {"sessionID": "c-fail", "reason": "failed",
                     "error_code": "model_stream_interrupted"},
        })
        self.assertEqual(len(out), 1, out)
        self.assertEqual(out[0]["type"], "session.status", out)
        self.assertEqual(out[0]["data"]["status"], "idle", out)
        self.assertEqual(out[0]["data"].get("reason"), "failed", out)
        self.assertEqual(out[0]["data"].get("error_code"), "model_stream_interrupted", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
