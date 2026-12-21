# -*- coding: utf-8 -*-
"""U0 桥侧 task 子会话合成器套件（T9-C.2 E4-A2 主路，2026-09-27）。

变更文档：.trae/documents/20260927_模块0_普通子会话通路融合落地.md。
裁决：人类 2026-09-27 [V]「融合：A2主 + B2兜底」+「纳入 madoka 开关」。

钉住的消费方契约（cherry handleSubagentStart 两入口消费的合成帧形态）：
- R-1（红主断言·修前红）task 子会话 session.created → 产出 subagent-start
  {subagent:{name,kind:'task'}, ref:'task_<childId>', childSessionId,
   parentSessionId, task:title}——修前合成器不存在（ImportError = 红）；
- G-1【B7 新语义，2026-11-26 · INV-C-3】治理桥 spawn 帧（title="Child session -
  <ISO>" 但 **parentID 存在**）→ 旧语义「零合成」已反转：按 parentID 结构化主判据
  **入账/合成为 spawn 类**（RED-B7-11：parentID 非空即候选）；title 正则降为
  仅当 parentID 缺失时兜底；
- B7 四类入账：parentID 非空即候选，按其 origin/kind 归 fork/branch/compact/spawn
  之一；每次首合成同时向 `u0_capability_ledger` 四类入账表登记（child/parent/kind），
  供 `audit_session_admissions` 计算 misattributed_entry_count / cluster_tree_parent_correct；
- G-3【保留】root 会话（parentID 为 null 且无 task 签名）→ 零合成；
- G-2 agent∈治理三族但 title 带 task 签名（经核 task 拉起三族 = 合法委派
  形态）→ 照常合成（呈现无缺口——排除表弃用的设计定案）；
- G-3 主会话帧（parentID null）→ 零合成；
- G-4 session.updated 兜底（created 丢失窗）→ 首见合成 start；
- G-5 写放大短路：已合成子会话的后续 session.updated → 零输出（案66 同款防护）；
- G-6 finish：首 session.status idle → subagent-finish + 出表；重复 idle →
  零输出（U-2 裁决：首 idle 即 finish）；busy → 零输出；
- G-7 开关关（EUREKA_SUBAGENT_DELEGATION=0）→ 全部零合成（madoka 单一配置点）；
- G-8 多客户端双发防护：同帧重复 consume（多 /api/event loop 并发）→ 第二次
  零输出（模块级幂等集）。

mock 手法（popper-sword-coding 手法 #5）：帧 fixture 从实锚派生——
session.created/updated/status 形态取自 evidence/T9B/forensics_frames_round1.json
kernel_raw 实帧（{id,type,properties}）经桥归一链（u0_kernel_adapter
_normalize_event + _map_v1_event）转写为 {id,type,data}；title 两形态取自
2026-09-27 GET :4096/session 实测（task='写md文件 (@general subagent)' 型 vs
治理='Child session - 2026-09-27T10:09:09.860Z' 型）。非手写镜像实现。

窗口常量：本套件为纯函数单测（consume 同步判定），无时间窗。

运行方式：模块目录下 `python test_u0_task_subagent_synthesizer.py`。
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


def _created(child_id: str, parent_id: str, title: str, agent: str) -> dict:
    """session.created 帧（桥归一形态：data = 原 properties）。"""
    return {
        "id": "evt_c_" + child_id,
        "type": "session.created",
        "data": {
            "sessionID": child_id,
            "info": {
                "id": child_id,
                "parentID": parent_id,
                "title": title,
                "agent": agent,
                "time": {"created": 1, "updated": 1},
            },
        },
    }


def _updated(child_id: str, parent_id: str, title: str, agent: str) -> dict:
    return {
        "id": "evt_u_" + child_id,
        "type": "session.updated",
        "data": {
            "sessionID": child_id,
            "info": {
                "id": child_id,
                "parentID": parent_id,
                "title": title,
                "agent": agent,
                "time": {"created": 1, "updated": 2},
            },
        },
    }


def _status(child_id: str, status: str) -> dict:
    """session.status 帧（桥 _map_v1_event 归一后字符串形态——核原始对象形态
    {"type":"idle"} 已被 :1212-1221 归一，治理 consumer :1807-1826 同款消费口径）。"""
    return {"id": "evt_s_" + child_id + "_" + status, "type": "session.status", "data": {"sessionID": child_id, "status": status}}


# 实测 title 两形态（2026-09-27 GET :4096/session）
TASK_TITLE = "T9C1R2-probe (@eureka subagent)"  # task.ts:159 签名（task 拉起）
GOV_TITLE = "Child session - 2026-09-27T10:09:09.860Z"  # 桥 spawn POST 无 title 的核默认


class TaskSynthesizerContract(unittest.TestCase):
    """合成器消费方契约（红→绿主体）。"""

    def setUp(self) -> None:
        import 模块0_核适配层.u0_task_subagent_synthesizer as synth  # 修前 ImportError = R-1 红
        import 模块0_核适配层.u0_capability_ledger as ledger  # B7 四类入账内存表

        synth.reset()
        ledger.reset_admissions_for_tests()
        self.synth = synth
        self.ledger = ledger

    def test_r1_task_created_synthesizes_start(self):
        """R-1 红→绿主断言：task 子会话 created → subagent-start(kind=task)。"""
        out = self.synth.consume(_created("ses_child_1", "ses_parent_1", TASK_TITLE, "eureka"))
        self.assertEqual(len(out), 1, "task 子会话 created 应产出恰好 1 帧")
        ev = out[0]
        self.assertEqual(ev["type"], "subagent-start")
        self.assertEqual(ev["subagent"]["kind"], "task")
        self.assertEqual(ev["subagent"]["name"], "eureka")
        self.assertEqual(ev["ref"], "task_ses_child_1", "ref 确定性（渲染层配对去重键）")
        self.assertEqual(ev["childSessionId"], "ses_child_1")
        self.assertEqual(ev["parentSessionId"], "ses_parent_1")
        self.assertEqual(ev["task"], TASK_TITLE, "task 字段 = 核 title（E5 摘要源）")

    def test_g1_gov_spawn_admitted_as_spawn(self):
        """G-1【B7 新语义】治理桥 spawn（Child session title，parentID 存在）→ 合成为 spawn 类。

        旧语义原文（逐字保留，已反转）：「G-1 治理桥 spawn（Child session title）→ 零合成（双发防护主判据）。」
        新语义（INV-C-3 / RED-B7-11）：parentID 非空即候选 → 归 spawn 类入账，title 正则不再门控。
        """
        expected_kind = {"Homura": "governance", "GN-004": "independent", "Geass": "authority"}
        for agent in ("Homura", "GN-004", "Geass"):
            child = "ses_gov_" + agent
            out = self.synth.consume(_created(child, "ses_parent_1", GOV_TITLE, agent))
            self.assertEqual(len(out), 1, f"治理 spawn（parentID 存在，agent={agent}）应入账为 spawn")
            self.assertEqual(out[0]["type"], "subagent-start")
            self.assertEqual(out[0]["session_kind"], "spawn", "四类归属应为 spawn")
            self.assertEqual(out[0]["childSessionId"], child)
            self.assertEqual(out[0]["parentSessionId"], "ses_parent_1", "集群树 parent 正确")
            self.assertEqual(out[0]["subagent"]["kind"], expected_kind[agent],
                             "治理族 agent 派生的展示 kind")
            # 四类入账表登记（结构归属，无错配）
            entries = [e for e in self.ledger.admitted_entries() if e["child_session_id"] == child]
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["kind"], "spawn")
            self.assertTrue(entries[0]["admitted"])

    def test_g2_governance_agent_via_task_still_synthesizes(self):
        """G-2 经核 task 拉起三族（title 带签名）→ 照常合成（合法委派形态）。"""
        out = self.synth.consume(_created("ses_child_g", "ses_parent_1", "audit task (@GN-004 subagent)", "GN-004"))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["subagent"]["kind"], "task")

    def test_g3_root_session_zero_synthesis(self):
        """G-3 主会话（无 parentID）→ 零合成。"""
        out = self.synth.consume(_created("ses_root", "", "New session - 2026-09-27T00:00:00.000Z", "eureka"))
        self.assertEqual(out, [])

    def test_g4_updated_fallback_synthesizes(self):
        """G-4 created 丢失窗：session.updated 首见 → 合成 start（兜底）。"""
        out = self.synth.consume(_updated("ses_child_2", "ses_parent_1", TASK_TITLE, "eureka"))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["type"], "subagent-start")
        self.assertEqual(out[0]["childSessionId"], "ses_child_2")

    def test_g5_write_amplification_short_circuit(self):
        """G-5 已合成子会话的后续 session.updated → 零输出（写放大防护）。"""
        self.synth.consume(_created("ses_child_3", "ses_parent_1", TASK_TITLE, "eureka"))
        for _ in range(5):
            out = self.synth.consume(_updated("ses_child_3", "ses_parent_1", TASK_TITLE, "eureka"))
            self.assertEqual(out, [])

    def test_g6_idle_finish_once(self):
        """G-6 首 idle → subagent-finish + 出表；重复 idle/busy → 零输出。"""
        self.synth.consume(_created("ses_child_4", "ses_parent_1", TASK_TITLE, "eureka"))
        self.assertEqual(self.synth.consume(_status("ses_child_4", "busy")), [], "busy 不得 finish")
        out = self.synth.consume(_status("ses_child_4", "idle"))
        self.assertEqual(len(out), 1)
        fin = out[0]
        self.assertEqual(fin["type"], "subagent-finish")
        self.assertEqual(fin["ref"], "task_ses_child_4")
        self.assertEqual(fin["childSessionId"], "ses_child_4")
        self.assertEqual(fin["parentSessionId"], "ses_parent_1")
        self.assertEqual(self.synth.consume(_status("ses_child_4", "idle")), [], "重复 idle 不得二次 finish")
        self.assertEqual(self.synth.consume(_updated("ses_child_4", "ses_parent_1", TASK_TITLE, "eureka")), [], "finish 出表后 updated 不得复活")

    def test_g6b_idle_for_unknown_child_ignored(self):
        """G-6b 未合成 start 的会话 idle → 零输出（孤儿 finish 防护）。"""
        self.assertEqual(self.synth.consume(_status("ses_unknown", "idle")), [])

    def test_g7_switch_off_zero_synthesis(self):
        """G-7 madoka 开关关（EUREKA_SUBAGENT_DELEGATION=0）→ 零合成。"""
        s = self.synth.TaskSubagentSynthesizer(enabled=False)
        self.assertEqual(s.consume(_created("ses_c", "ses_p", TASK_TITLE, "eureka")), [])
        self.assertEqual(s.consume(_status("ses_c", "idle")), [])

    def test_g8_multi_client_duplicate_consume_dedup(self):
        """G-8 多 SSE 客户端（多 loop）同帧并发消费 → 恰一次合成。"""
        frame = _created("ses_child_5", "ses_parent_1", TASK_TITLE, "eureka")
        first = self.synth.consume(frame)
        second = self.synth.consume(frame)  # 第二个 loop 同帧
        self.assertEqual(len(first), 1)
        self.assertEqual(second, [], "模块级幂等集防多客户端双发")

    def test_g9_switch_default_on_and_env_parse(self):
        """G-9 开关解析：env 缺省开；'0'/'false'/'off' 关；其余开。"""
        self.assertTrue(self.synth._switch_enabled_from_env({}))
        self.assertFalse(self.synth._switch_enabled_from_env({"EUREKA_SUBAGENT_DELEGATION": "0"}))
        self.assertFalse(self.synth._switch_enabled_from_env({"EUREKA_SUBAGENT_DELEGATION": "false"}))
        self.assertFalse(self.synth._switch_enabled_from_env({"EUREKA_SUBAGENT_DELEGATION": "off"}))
        self.assertTrue(self.synth._switch_enabled_from_env({"EUREKA_SUBAGENT_DELEGATION": "1"}))
        self.assertTrue(self.synth._switch_enabled_from_env({"EUREKA_SUBAGENT_DELEGATION": "yes"}))

    def test_g10_governance_spawn_updated_admitted_once(self):
        """G-10【B7 新语义】治理 spawn updated 高频 → 首帧合成 spawn start，后续写放大短路。

        旧语义原文（逐字保留，已反转）：「G-10 治理 spawn → updated 高频 → 全程零合成（风暴形态防双发）。」
        新语义：parentID 结构化主判据下，首见合成恰一次，后续 updated 幂等短路。
        """
        first = self.synth.consume(_updated("ses_gov_h", "ses_parent_1", GOV_TITLE, "Homura"))
        self.assertEqual(len(first), 1, "首见治理 spawn updated 应合成")
        self.assertEqual(first[0]["session_kind"], "spawn")
        for i in range(9):
            out = self.synth.consume(_updated("ses_gov_h", "ses_parent_1", GOV_TITLE, "Homura"))
            self.assertEqual(out, [], f"后续 updated#{i} 不得重复合成（写放大短路）")

    # ---- B7（F702 面-C）：parentID 结构化主判据 + 四类入账 ----------------------

    def test_b7_parentid_primary_arbitrary_title_admitted(self):
        """B7 主判据：parentID 非空即候选，title 无签名也入账（title 不再是门控）。"""
        child = "ses_child_arbitrary_title"
        out = self.synth.consume(_created(child, "ses_parent_1", "完全无关的标题", "eureka"))
        self.assertEqual(len(out), 1, "parentID 非空即候选——title 无签名也应入账（旧语义会零合成=红）")
        self.assertEqual(out[0]["session_kind"], "spawn")
        self.assertEqual(out[0]["parentSessionId"], "ses_parent_1")
        self.assertTrue(
            any(e["child_session_id"] == child and e["kind"] == "spawn"
                for e in self.ledger.admitted_entries())
        )

    def test_b7_structured_origin_four_kinds(self):
        """B7 四类：结构化 origin/session_kind 优先归 fork/branch/compact/spawn。"""
        for declared in ("fork", "branch", "compact", "spawn"):
            child = "ses_kind_" + declared
            frame = _created(child, "ses_parent_1", "opaque", "eureka")
            # 结构化类别字段优先于 title（title 无签名也按声明归类）
            frame["data"]["info"]["origin"] = declared
            out = self.synth.consume(frame)
            self.assertEqual(len(out), 1, declared)
            self.assertEqual(out[0]["session_kind"], declared, declared)
            entry = [e for e in self.ledger.admitted_entries() if e["child_session_id"] == child][0]
            self.assertEqual(entry["kind"], declared)
            self.assertTrue(entry["admitted"])

    def test_b7_title_fallback_when_parent_missing(self):
        """B7 兜底：parentID 缺失时 title 正则兜底；有签名则合成（父锚取 metadata）。"""
        frame = _created("ses_fb", "", TASK_TITLE, "eureka")
        frame["data"]["info"]["metadata"] = {"parent_session_id": "ses_parent_fb"}
        out = self.synth.consume(frame)
        self.assertEqual(len(out), 1, "parentID 缺失但 title 带签名 → 兜底合成")
        self.assertEqual(out[0]["parentSessionId"], "ses_parent_fb", "父锚优先取 metadata")

    def test_b7_root_parent_null_zero_synthesis(self):
        """B7 + G-3：root 会话（parentID null 且 title 无签名）→ 零合成、零入账。"""
        out = self.synth.consume(_created("ses_root_b7", "", "New session - x", "eureka"))
        self.assertEqual(out, [])
        self.assertFalse(
            any(e["child_session_id"] == "ses_root_b7" for e in self.ledger.admitted_entries())
        )

    def test_b7_ledger_audit_zero_misattribution(self):
        """B7 账：正常 task+spawn 入账后 misattributed_entry_count=0、集群树父正确。"""
        self.synth.consume(_created("ses_task_a", "ses_p_root", TASK_TITLE, "eureka"))
        self.synth.consume(_created("ses_gov_b", "ses_p_root", GOV_TITLE, "Homura"))
        audit = self.ledger.audit_admissions()
        self.assertEqual(audit["misattributed_entry_count"], 0)
        self.assertTrue(audit["cluster_tree_parent_correct"])

    def test_b7_red_first_title_gate_would_drop_gov_spawn(self):
        """B7 红先证（反事实）：若仍以 title 签名为门控，治理 spawn 会被丢弃（错配根）。

        仅在 B7_RED_FIRST=1 时运行。反事实：旧 title 门控下治理 spawn 帧为空 → 本断言 pass；
        新实现（已修）下 out 非空 → AssertionError = 红先证成立（证明判据能分辨新/旧）。
        """
        if os.environ.get("B7_RED_FIRST") != "1":
            self.skipTest("仅红先证跑收集")
        out = self.synth.consume(_created("ses_red_gov", "ses_parent_1", GOV_TITLE, "Homura"))
        self.assertEqual(out, [], "旧 title 门控下治理 spawn 零合成（红先证反事实）")

    def test_a_cancel_reason_before_idle_finishes_failed(self):
        """A（2026-10-21）：父 task part cancelReason 先到 → idle 结算 failed。"""
        child = "ses_child_cancel_a"
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        self.synth.consume(
            {
                "type": "message.part.updated",
                "data": {
                    "part": {
                        "type": "tool",
                        "tool": "task",
                        "state": {
                            "status": "error",
                            "metadata": {
                                "cancelReason": {
                                    "reason": "interrupted",
                                    "sessionId": child,
                                    "source": "arbiter",
                                }
                            },
                        },
                    }
                },
            }
        )
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["type"], "subagent-finish")
        self.assertEqual(out[0]["status"], "failed", "cancelReason 存在时不得被 idle 洗成 completed")
        self.assertEqual(self.synth._SYNTHESIZER._terminal_causes.get(child), None, "cause 消费后应清理")

    def test_a_idle_without_cause_stays_completed(self):
        """A 边界：无 cancelReason 的正常 idle 仍为 completed（不误杀）。"""
        child = "ses_child_cancel_b"
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["status"], "completed")


    def test_a_late_cancel_reason_corrects_already_completed(self):
        """A HARD-1：idle 先 completed，随后 cancelReason 到 → correction failed（证据门）。"""
        child = "ses_child_cancel_late"
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        first = self.synth.consume(_status(child, "idle"))
        self.assertEqual(first[0]["status"], "completed")
        late = self.synth.consume(
            {
                "id": "evt_late_cause",
                "type": "message.part.updated",
                "data": {
                    "part": {
                        "type": "tool",
                        "tool": "task",
                        "state": {
                            "status": "error",
                            "metadata": {
                                "cancelReason": {
                                    "reason": "interrupted",
                                    "sessionId": child,
                                    "source": "arbiter",
                                }
                            },
                        },
                    }
                },
            }
        )
        self.assertEqual(len(late), 1)
        self.assertEqual(late[0]["type"], "subagent-finish")
        self.assertEqual(late[0]["status"], "failed")
        self.assertTrue(late[0]["correction"])
        self.assertEqual(self.synth._state.project_session(child)["state"], "failed")
        self.assertEqual(
            self.synth.consume(
                {
                    "id": "evt_late_cause",
                    "type": "message.part.updated",
                    "data": {"part": {"state": {"metadata": {"cancelReason": {"reason": "interrupted", "sessionId": child}}}}},
                }
            ),
            [],
        )

    def test_f_c1_birth_no_complete_01(self):
        """F-C1-BIRTH-NO-COMPLETE-01：出生后立即 idle（中间无真实 busy）⇒ unknown，不得 completed。"""
        child = "ses_child_f_c1_birth_no_complete"
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["type"], "subagent-finish")
        self.assertEqual(out[0]["status"], "unknown", "出生无 busy 证据时 finish 不得为 completed")
        self.assertNotEqual(self.synth._state.project_session(child)["state"], "succeeded")

    def test_f_c1_birth_complete_neg_01(self):
        """F-C1-BIRTH-COMPLETE-NEG-01（反事实）：出生 + updated 后（全程无真实 busy）不得出现 completed/succeeded。"""
        child = "ses_child_f_c1_birth_complete_neg"
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.assertNotIn(child, self.synth._SYNTHESIZER._seen_busy, "_seen_busy 只能由真实 session.status=busy 写入")
        self.synth.consume(_updated(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.assertNotIn(child, self.synth._SYNTHESIZER._seen_busy, "updated 旁路不得写 _seen_busy")
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(len(out), 1)
        self.assertNotEqual(
            out[0].get("status"),
            "completed",
            "反事实断言：无 running/busy 证据时 completed 必须失败",
        )
        self.assertNotEqual(self.synth._state.project_session(child)["state"], "succeeded")

    def test_a_idle_without_busy_finishes_completed_for_real_short_task(self):
        """A HARD-1 liveness（R1-1 反转；函数名沿用历史标识，语义已改）。

        旧口径原文（逐字保留）：「A HARD-1 liveness：出生即 idle（但 birth 已 feed busy）不再永久 settling。」
        旧口径：出生已 feed busy；R1-1 反转为 unknown（fail-closed）
        """
        child = "ses_child_short"
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(len(out), 1)
        # 旧期望（原文保留，历史引文）：self.assertEqual(out[0]["status"], "completed")
        # 旧口径：出生已 feed busy；R1-1 反转为 unknown（fail-closed）
        self.assertEqual(out[0]["status"], "unknown")
        # 旧期望（原文保留，历史引文）：self.assertEqual(self.synth._state.project_session(child)["state"], "succeeded")
        # 旧口径：出生已 feed busy；R1-1 反转为 unknown（fail-closed）
        self.assertEqual(self.synth._state.project_session(child)["state"], "unknown")

    def test_a_engine_interrupted_is_not_human_aborted(self):
        """A HARD-1 归因：source=engine 的 interrupted 不得冒充 human_aborted。"""
        child = "ses_child_cancel_engine"
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        self.synth.consume(
            {
                "type": "message.part.updated",
                "data": {
                    "part": {
                        "state": {
                            "metadata": {
                                "cancelReason": {"reason": "interrupted", "sessionId": child, "source": "engine"}
                            }
                        }
                    }
                },
            }
        )
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(out[0]["status"], "failed")
        self.assertEqual(self.synth._state.project_session(child)["failureKind"], "error")


    def test_a_parent_form_cancel_reason_uses_metadata_child_id(self):
        """A HARD-1 父形：cause.sessionId=父，metadata.sessionId=子，必须识别子。"""
        child = "ses_child_parent_form"
        parent = "ses_parent_form"
        self.synth.consume(_created(child, parent, TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        self.synth.consume(
            {
                "id": "evt_parent_form",
                "type": "message.part.updated",
                "data": {
                    "part": {
                        "type": "tool",
                        "tool": "task",
                        "state": {
                            "status": "error",
                            "metadata": {
                                "sessionId": child,
                                "parentSessionId": parent,
                                "cancelReason": {
                                    "reason": "hung",
                                    "sessionId": parent,
                                    "silenceMs": 42_000,
                                    "source": "arbiter",
                                },
                            },
                        },
                    }
                },
            }
        )
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["status"], "failed")
        self.assertEqual(self.synth._state.project_session(child)["state"], "failed")
        self.assertEqual(self.synth._state.project_session(child)["failureKind"], "timeout")


    def test_a_cause_does_not_override_presettled_success(self):
        """A HARD-1：registry 已预结算 succeeded 时，cause 到达不得让 finish 硬编码 failed。"""
        child = "ses_child_presettled"
        self.synth._state.settle_session(child, "succeeded")
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        self.synth.consume(
            {
                "id": "evt_presettled_cause",
                "type": "message.part.updated",
                "data": {
                    "part": {
                        "state": {
                            "metadata": {
                                "cancelReason": {"reason": "interrupted", "sessionId": child, "source": "arbiter"}
                            }
                        }
                    }
                },
            }
        )
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["status"], "completed")
        self.assertEqual(self.synth._state.project_session(child)["state"], "succeeded")


    def test_a_finish_status_covers_pre_settled_succeeded_and_cancelled(self):
        """A P1：finish status 必须覆盖预结算 succeeded/cancelled，不能落 unknown。"""
        for terminal, expected in (("succeeded", "completed"), ("cancelled", "failed")):
            child = "ses_child_pre_" + terminal
            self.synth._state.settle_session(child, terminal)
            self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
            out = self.synth.consume(_status(child, "idle"))
            self.assertEqual(len(out), 1, terminal)
            self.assertEqual(out[0]["status"], expected, terminal)
            self.assertEqual(self.synth._state.project_session(child)["state"], terminal)

    def test_a_cancelled_with_cause_stays_failed(self):
        child = "ses_child_cancelled_cause"
        self.synth._state.settle_session(child, "cancelled")
        self.synth.consume(_created(child, "ses_parent_1", TASK_TITLE, "eureka"))
        self.synth.consume(_status(child, "busy"))
        self.synth.consume(
            {
                "type": "message.part.updated",
                "data": {
                    "part": {
                        "state": {
                            "metadata": {
                                "cancelReason": {"reason": "interrupted", "sessionId": child, "source": "arbiter"}
                            }
                        }
                    }
                },
            }
        )
        out = self.synth.consume(_status(child, "idle"))
        self.assertEqual(out[0]["status"], "failed")
        self.assertEqual(self.synth._state.project_session(child)["state"], "cancelled")


if __name__ == "__main__":
    unittest.main(verbosity=2)

