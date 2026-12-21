# -*- coding: utf-8 -*-
"""U6 人机信号网关自测脚本（S2 Task 6 填肉 + S4.5 T6 投递链路 + T7 真阻塞）。

运行方式：工程根目录 `python -m pytest modules/模块6_人机信号网关/test_u6.py -q`。

验证范围（S2 Task 6 闭合判据，保留）：
1. notify()：调用后 U1 日志（mock ledger append）可见记录且事件字段正确
   （event_type=状态_标注 / source=系统自动 / rationale 含 level 与 content 摘要 /
   8 字段齐全 / closure_status 三值 / id UUID / timestamp ISO 8601）；
   L1/L2/L3 三个层级均合法；非法 SignalLevel 抛 SignalFormatError；
   content 为空抛 SignalFormatError；ledger 未注入时降级 warning 不抛异常
2. ask_user()：真阻塞语义（T7 升级）——阻塞等待 resolve 唤醒返回真实决策；
   超时退化 deferred；详见下方 T7 段
3. 格式校验：2/3/4 选项合法；5 选项抛 SignalFormatError；1 选项抛 SignalFormatError；
   选项缺字段（缺 risk）/字段为空（label=""）/选项非 dict/options 非 list/
   question 非 dict/context_summary 缺失 → 均抛 SignalFormatError
4. set_ledger：注入合法 mock ledger 成功；注入缺 append 的对象抛 ValueError

S4.5 T6 扩展（契约 2.0.0，变更文档 20260901_模块6_U6投递链路.md）：
5. publish() 四类信号格式校验：signal_type/level/session_id/payload 分形
   （question_card source 二分形、submission_id 条件必填、permission_ask
   request_id per_ 前缀与 submission_id=None、awaiting_human state 枚举、
   notification/governance_status 字段）；
6. 入口生成：signal_id/question_id/question.session_id 缺失时 uuid4 生成/回填，
   调用方 dict 不被污染（深拷贝）；
7. 投递失败分级：question_card 上浮 SignalDeliveryError（fail-closed）；
   awaiting_human 首败重试一次成功不抛、两败降级落账；notification/
   governance_status 一败降级落账；通道未注入同分级；
8. signal_id 幂等：重复 publish 同 signal_id 落账跳过事件且不重复投递；
9. notify session_id 两态：None → 仅落账 1 条 EC-6 事件不投递；L2/L3+session_id
   → delivery 收到 notification 信号；L1+session_id → 仅落账；session_id 非法类型抛错；
10. set_delivery：注入非 callable 抛 ValueError；
11. SSE 信封链路：publish → 桥接帧（type=id/data 信封，u6_signal.v2.published）
    → 有订阅 sink 收帧；无订阅进待投队列、订阅建立补投（F-F 选型钉子测试）；
12. B8 接线：_wire_u6_delivery 真实执行断言三注入点生效（u0 gateway/u2 B8 出口/
    u6 delivery）；B8 场景 notify 带 session_id 到达 delivery（现有双参调用走
    1.0.0 落账，结构化迁移归 T8——契约两态忠实验证）。

S4.5 T7 扩展（ask_user 真阻塞 + resolve，变更文档 20260901_模块6_U6真升级与裁决中心.md）：
13. ask_user 真阻塞：publish(question_card) → 阻塞 → resolve 唤醒返回真实
    UserDecision（decision/selected_option/comment 透传）；
14. question_id 入口生成：调用方不提供时 uuid4 生成，delivery 收到的请示卡与
    resolve 唤醒键同键（T1 §2.5 渲染卡与回传永远同键）；
15. 超时退化：deadline 已过/极短 → 立即 deferred（comment=
    SUBMISSION_PENDING_TIMEOUT）+ governance_status 信号投递（status=
    submission_pending_timeout）+ _PENDING_ASK 无泄漏；
16. 投递失败上浮：delivery 抛错 → ask_user 抛 SignalDeliveryError（fail-closed
    接线），不登记 _PENDING_ASK；
17. resolve 幂等：重复 resolve 同 question_id 第二次 False；无匹配 False；
    超时弹出后 resolve False；decision dict 宽容归一化；
18. 寻址 fail-closed：session_id/submission_id 缺失或为空 → SignalFormatError；
19. 线程约束 docstring 锚定：ask_user 文档含「请求处理线程」「SSE 事件泵」声明
    （观-5，防回归删除）；
20. 调用方 dict 不被污染（深拷贝）：ask_user 不回写 question_id 到调用方 dict。
"""

import asyncio
import json
import os
import re
import sys
import threading
import time
import unittest
import uuid as uuid_mod
from datetime import datetime

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块6_人机信号网关 as u6  # noqa: E402
import 模块6_人机信号网关.u6_human_signal_gateway as gateway  # noqa: E402


# ---- Mock Ledger / 测试数据 --------------------------------------------------------


class _MockLedger:
    """满足 U1 Ledger 协议（append）的 mock：记录 append 收到的全部事件。"""

    def __init__(self) -> None:
        self.events: list = []

    def append(self, event) -> None:
        self.events.append(event)


class _NoAppend:
    """故意不实现 append 的非法 ledger（用于 set_ledger 注入校验测试）。"""


def _build_question(options_count: int, **overrides) -> dict:
    """构造合法 EC-7 选择题（options_count 个选项，每个含非空 label/impact/risk）。

    T7 真阻塞适配：默认携带寻址字段（session_id/submission_id）+ 已过期的
    deadline_if_any——存量「合法边界」测试（2/3/4 选项）无需真实等待即走
    超时退化路径返回 deferred，断言不变；阻塞/唤醒语义由 AskUserBlockingTest
    显式覆盖（overrides 覆盖 deadline 提供长超时窗口）。
    """
    options = [
        {"label": f"选项{i}", "impact": f"影响{i}", "risk": f"风险{i}"}
        for i in range(options_count)
    ]
    question = {
        "options": options,
        "context_summary": "测试请示上下文摘要：当前检查点状态与决策理由",
        "deadline_if_any": "2000-01-01T00:00:00+08:00",
        "session_id": "ses_u6_test",
        "submission_id": "sub_u6_test_001",
    }
    question.update(overrides)
    return question


def _assert_event_contract(testcase, event: dict) -> None:
    """断言治理事件符合 governance_event_log.schema.json 的核心约束。"""
    # 8 个必含字段齐全
    required = {
        "event_type", "checkpoint_ref", "decision", "rationale",
        "source", "closure_status", "id", "timestamp",
    }
    testcase.assertTrue(required <= set(event), f"事件缺字段：{required - set(event)}")
    # id 为合法 UUID（RFC 4122）
    uuid_mod.UUID(event["id"])
    # timestamp 为可解析 ISO 8601
    datetime.fromisoformat(event["timestamp"])
    # event_type / source / closure_status 均为契约枚举值
    testcase.assertIn(event["event_type"], ("permission_裁决", "状态_标注", "审查_结论", "档位_切换", "契约_违规"))
    testcase.assertIn(event["source"], ("人类裁决", "规则引擎", "GN-004", "系统自动"))
    testcase.assertIn(event["closure_status"], ("已闭合", "未闭合", "当前不可判定"))


class NotifyTest(unittest.TestCase):
    """notify() 行为测试（6.1）。"""

    def setUp(self) -> None:
        self.ledger = _MockLedger()
        gateway.set_ledger(self.ledger)

    def test_notify_appends_event_to_ledger(self):
        """notify(L2) 调用后 mock ledger 中可见 1 条事件且事件字段正确。"""
        gateway.notify("L2", "测试通知内容")
        self.assertEqual(len(self.ledger.events), 1)
        event = self.ledger.events[0]
        self.assertEqual(event["event_type"], "状态_标注")
        self.assertEqual(event["source"], "系统自动")
        self.assertEqual(event["closure_status"], "未闭合")
        self.assertEqual(event["checkpoint_ref"], "")
        self.assertIn("level=L2", event["rationale"])
        self.assertIn("测试通知内容", event["rationale"])
        self.assertIn("EC-L2", event["decision"])
        _assert_event_contract(self, event)

    def test_notify_three_levels_all_valid(self):
        """L1/L2/L3 三个层级均合法（不抛 SignalFormatError），各落账 1 条。"""
        for level in ("L1", "L2", "L3"):
            gateway.notify(level, f"层级{level}内容")
        self.assertEqual(len(self.ledger.events), 3)
        for event, expect_level in zip(self.ledger.events, ("L1", "L2", "L3")):
            match = re.search(r"level=(\w+)", event["rationale"])
            self.assertIsNotNone(match, f"rationale 未包含 level 标记：{event['rationale']}")
            self.assertEqual(match.group(1), expect_level)

    def test_notify_invalid_level_raises(self):
        """非法 SignalLevel（L4/INFO/None/数字/列表）抛 SignalFormatError 且不落账。"""
        for bad_level in ("L4", "INFO", None, 42, ["L1"]):
            with self.assertRaises(gateway.SignalFormatError):
                gateway.notify(bad_level, "内容")
        self.assertEqual(len(self.ledger.events), 0)

    def test_notify_empty_content_raises(self):
        """content 为空字符串/空白/缺失抛 SignalFormatError 且不落账。"""
        for bad_content in ("", "   ", None):
            with self.assertRaises(gateway.SignalFormatError):
                gateway.notify("L2", bad_content)
        self.assertEqual(len(self.ledger.events), 0)

    def test_notify_long_content_summary_truncated(self):
        """超长 content 摘要被截断（rationale 含省略号），不阻断落账。"""
        long_content = "长" * 200
        gateway.notify("L1", long_content)
        self.assertEqual(len(self.ledger.events), 1)
        self.assertIn("...", self.ledger.events[0]["rationale"])


class NoLedgerTest(unittest.TestCase):
    """ledger 未注入场景（降级不阻断，6.1 关键约束）。"""

    def setUp(self) -> None:
        gateway._LEDGER = None  # 显式模拟未注入
        gateway._DELIVERY = _RecorderDelivery()  # ask_user 真路径需可投递问卡

    def tearDown(self) -> None:
        gateway._LEDGER = None
        gateway._DELIVERY = None
        gateway._PENDING_ASK.clear()

    def test_notify_without_ledger_degraded(self):
        """notify 在 ledger 未注入时降级 warning，不抛异常。"""
        gateway.notify("L2", "未注入场景")  # 不应抛异常

    def test_ask_user_without_ledger_degraded(self):
        """ask_user 在 ledger 未注入时仍正常投递问卡并按 deadline 超时退化，不阻断。"""
        result = gateway.ask_user(_build_question(3))  # 默认已过期 deadline → 立即超时
        self.assertEqual(result.decision, "deferred")
        self.assertEqual(result.comment, "SUBMISSION_PENDING_TIMEOUT")
        self.assertEqual(len(gateway._DELIVERY.signals), 2)  # 问卡 + 超时状态信号

class FormatValidationTest(unittest.TestCase):
    """信号格式校验测试（6.3）。"""

    def setUp(self) -> None:
        self.ledger = _MockLedger()
        gateway.set_ledger(self.ledger)
        # T7 真阻塞适配：2/3/4 选项合法边界走 publish（需投递通道）；非法用例在
        # publish 之前抛 SignalFormatError，不受通道影响。
        self._old_delivery = gateway._DELIVERY
        gateway._DELIVERY = _RecorderDelivery()

    def tearDown(self) -> None:
        gateway._DELIVERY = self._old_delivery
        gateway._PENDING_ASK.clear()

    def test_question_with_2_options_valid(self):
        """2 选项合法（min 边界）。"""
        result = gateway.ask_user(_build_question(2))
        self.assertEqual(result.decision, "deferred")

    def test_question_with_3_options_valid(self):
        """3 选项合法（契约默认场景）。"""
        result = gateway.ask_user(_build_question(3))
        self.assertEqual(result.decision, "deferred")

    def test_question_with_4_options_valid(self):
        """4 选项合法（max 边界）。"""
        result = gateway.ask_user(_build_question(4))
        self.assertEqual(result.decision, "deferred")

    def test_question_with_5_options_raises(self):
        """5 选项抛 SignalFormatError（超出 max 4）且不落账。"""
        with self.assertRaises(gateway.SignalFormatError):
            gateway.ask_user(_build_question(5))
        self.assertEqual(len(self.ledger.events), 0)

    def test_question_with_1_option_raises(self):
        """1 选项抛 SignalFormatError（低于 min 2）且不落账。"""
        with self.assertRaises(gateway.SignalFormatError):
            gateway.ask_user(_build_question(1))
        self.assertEqual(len(self.ledger.events), 0)

    def test_option_missing_field_raises(self):
        """选项缺字段（缺 risk）抛 SignalFormatError。"""
        question = _build_question(3)
        del question["options"][0]["risk"]
        with self.assertRaises(gateway.SignalFormatError):
            gateway.ask_user(question)

    def test_option_empty_field_raises(self):
        """选项字段为空字符串（label=""）抛 SignalFormatError。"""
        question = _build_question(3)
        question["options"][1]["label"] = ""
        with self.assertRaises(gateway.SignalFormatError):
            gateway.ask_user(question)

    def test_option_not_dict_raises(self):
        """选项不是 dict 抛 SignalFormatError。"""
        question = _build_question(3)
        question["options"][0] = "not-a-dict"
        with self.assertRaises(gateway.SignalFormatError):
            gateway.ask_user(question)

    def test_options_not_list_raises(self):
        """options 不是 list 抛 SignalFormatError。"""
        question = _build_question(3)
        question["options"] = "not-a-list"
        with self.assertRaises(gateway.SignalFormatError):
            gateway.ask_user(question)

    def test_question_not_dict_raises(self):
        """question 不是 dict 抛 SignalFormatError。"""
        with self.assertRaises(gateway.SignalFormatError):
            gateway.ask_user("not-a-dict")

    def test_context_summary_missing_raises(self):
        """context_summary 缺失抛 SignalFormatError（契约 required）。"""
        question = _build_question(3)
        del question["context_summary"]
        with self.assertRaises(gateway.SignalFormatError):
            gateway.ask_user(question)

    def test_context_summary_empty_raises(self):
        """context_summary 为空字符串抛 SignalFormatError（契约 required）。"""
        question = _build_question(3)
        question["context_summary"] = ""
        with self.assertRaises(gateway.SignalFormatError):
            gateway.ask_user(question)


class SetLedgerTest(unittest.TestCase):
    """set_ledger 注入测试。"""

    def setUp(self) -> None:
        gateway._LEDGER = None

    def tearDown(self) -> None:
        gateway._LEDGER = None

    def test_inject_valid_ledger(self):
        """注入含可调用 append 的 mock ledger 成功。"""
        ledger = _MockLedger()
        gateway.set_ledger(ledger)
        self.assertIs(gateway._LEDGER, ledger)

    def test_inject_without_append_raises(self):
        """注入缺 append 的对象抛 ValueError（不满足 U1 Ledger 协议）。"""
        with self.assertRaises(ValueError):
            gateway.set_ledger(_NoAppend())


# =====================================================================================
# S4.5 T6 扩展：契约 2.0.0 投递链路（publish / set_delivery / notify 两态 / 链路 / B8）
# ====================================================================================================================================


class _RecorderDelivery:
    """记录投递信号的可控 delivery mock（可编程失败次数）。"""

    def __init__(self, fail_first_n: int = 0) -> None:
        self.signals: list = []
        self.fail_first_n = fail_first_n
        self.calls = 0

    def __call__(self, signal: dict) -> None:
        self.calls += 1
        if self.calls <= self.fail_first_n:
            raise ConnectionError(f"模拟投递失败（第 {self.calls} 次）")
        self.signals.append(signal)


class _GatewayStateIsolatedTest(unittest.TestCase):
    """U6 模块级状态（_LEDGER/_DELIVERY/_SEEN_SIGNAL_IDS）保存恢复基类。"""

    def setUp(self) -> None:
        self._old_ledger = gateway._LEDGER
        self._old_delivery = gateway._DELIVERY
        self._old_seen = dict(gateway._SEEN_SIGNAL_IDS)
        gateway._LEDGER = _MockLedger()
        gateway._DELIVERY = _RecorderDelivery()
        gateway._SEEN_SIGNAL_IDS.clear()

    def tearDown(self) -> None:
        gateway._LEDGER = self._old_ledger
        gateway._DELIVERY = self._old_delivery
        gateway._SEEN_SIGNAL_IDS.clear()
        gateway._SEEN_SIGNAL_IDS.update(self._old_seen)

    @property
    def ledger(self) -> _MockLedger:
        return gateway._LEDGER  # type: ignore[return-value]

    @property
    def delivery(self) -> _RecorderDelivery:
        return gateway._DELIVERY  # type: ignore[return-value]


def _build_question_card(source: str = "governance_submission", **overrides) -> dict:
    """构造合法 question_card 信号（source 二分形；overrides 覆盖指定键）。"""
    question = {
        "options": [
            {"label": "批准", "impact": "契约变更生效", "risk": "影响面大"},
            {"label": "拒绝", "impact": "维持现状", "risk": "无"},
        ],
        "context_summary": "契约变更上交请示",
        "deadline_if_any": None,
        "submission_id": "sub_t6_001",
    }
    payload = {"source": source, "question": question}
    if source == "permission_ask":
        question["submission_id"] = None
        payload["request_id"] = "per_t6_001"
    signal = {
        "signal_id": "",
        "signal_type": "question_card",
        "level": "L3",
        "session_id": "ses_t6",
        "parent_session_id": None,
        "payload": payload,
        "created_at": "",
    }
    signal.update(overrides)
    return signal


def _build_signal(signal_type: str, payload: dict, level: str = "L2", **overrides) -> dict:
    """构造非 question_card 三类信号（payload 由调用方给分形结构）。"""
    signal = {
        "signal_id": "",
        "signal_type": signal_type,
        "level": level,
        "session_id": "ses_t6",
        "parent_session_id": None,
        "payload": payload,
        "created_at": "",
    }
    signal.update(overrides)
    return signal


class PublishFormatTest(_GatewayStateIsolatedTest):
    """publish 四类信号格式校验（契约 2.0.0 分形）。"""

    def test_question_card_governance_submission_valid(self):
        """governance_submission 分形合法：submission_id 非空 + 无 request_id。"""
        gateway.publish(_build_question_card("governance_submission"))
        self.assertEqual(len(self.delivery.signals), 1)
        delivered = self.delivery.signals[0]
        self.assertEqual(delivered["payload"]["question"]["submission_id"], "sub_t6_001")
        self.assertNotIn("request_id", delivered["payload"])
        # question_id/question.session_id/signal_id 入口生成
        uuid_mod.UUID(delivered["signal_id"])
        uuid_mod.UUID(delivered["payload"]["question"]["question_id"])
        self.assertEqual(delivered["payload"]["question"]["session_id"], "ses_t6")

    def test_question_card_permission_ask_valid(self):
        """permission_ask 分形合法：request_id per_ 前缀 + submission_id=None。"""
        gateway.publish(_build_question_card("permission_ask"))
        self.assertEqual(len(self.delivery.signals), 1)
        delivered = self.delivery.signals[0]
        self.assertEqual(delivered["payload"]["request_id"], "per_t6_001")
        self.assertIsNone(delivered["payload"]["question"]["submission_id"])

    def test_question_card_invalid_source_raises(self):
        """source 不在二分形集合 → SignalFormatError 且不落账不投递。"""
        signal = _build_question_card()
        signal["payload"]["source"] = "mystery_source"
        with self.assertRaises(gateway.SignalFormatError):
            gateway.publish(signal)
        self.assertEqual(len(self.ledger.events), 0)
        self.assertEqual(self.delivery.calls, 0)

    def test_question_card_gov_missing_submission_id_raises(self):
        """governance_submission 缺 submission_id → 条件必填校验拦截。"""
        signal = _build_question_card("governance_submission")
        signal["payload"]["question"]["submission_id"] = ""
        with self.assertRaises(gateway.SignalFormatError):
            gateway.publish(signal)

    def test_question_card_permission_with_submission_id_raises(self):
        """permission_ask 携带 submission_id → 键错配防御（T1 修-2）拦截。"""
        signal = _build_question_card("permission_ask")
        signal["payload"]["question"]["submission_id"] = "sub_wrong"
        with self.assertRaises(gateway.SignalFormatError):
            gateway.publish(signal)

    def test_question_card_permission_request_id_prefix_raises(self):
        """permission_ask request_id 非 per_ 前缀 → 三键映射校验拦截。"""
        for bad in ("", "req_001", None):
            signal = _build_question_card("permission_ask")
            signal["payload"]["request_id"] = bad
            with self.assertRaises(gateway.SignalFormatError):
                gateway.publish(signal)

    def test_awaiting_human_valid_and_state_enum(self):
        """awaiting_human enter/clear 合法；非法 state 抛错。"""
        for state in ("enter", "clear"):
            gateway.publish(_build_signal("awaiting_human", {
                "state": state, "submission_id": "sub_t6_001", "reason": "等待人类裁决",
            }))
        self.assertEqual(len(self.delivery.signals), 2)
        bad = _build_signal("awaiting_human", {
            "state": "waiting", "submission_id": "sub_t6_001", "reason": "x",
        })
        with self.assertRaises(gateway.SignalFormatError):
            gateway.publish(bad)

    def test_notification_and_governance_status_valid(self):
        """notification/governance_status 分形合法路径各投递 1 条。"""
        gateway.publish(_build_signal("notification", {"content": "治理等待已进入"}))
        gateway.publish(_build_signal("governance_status", {
            "status": "awaiting_human", "detail": "submission sub_t6_001 等待人类",
        }))
        self.assertEqual(len(self.delivery.signals), 2)

    def test_invalid_signal_type_level_session_raises(self):
        """signal_type/level/session_id 非法 → SignalFormatError（fail-closed 无键不投）。"""
        with self.assertRaises(gateway.SignalFormatError):
            gateway.publish(_build_signal("toast", {"content": "x"}))
        with self.assertRaises(gateway.SignalFormatError):
            gateway.publish(_build_signal("notification", {"content": "x"}, level="L4"))
        with self.assertRaises(gateway.SignalFormatError):
            gateway.publish(_build_signal("notification", {"content": "x"}, session_id="  "))
        self.assertEqual(self.delivery.calls, 0)


class PublishEntryGenerationTest(_GatewayStateIsolatedTest):
    """入口生成契约：signal_id/question_id/question.session_id 调用方不负责。"""

    def test_entry_generation_and_no_caller_mutation(self):
        """缺失 id 字段入口生成；调用方 dict 不被污染（深拷贝写回副本）。"""
        caller_signal = _build_question_card("governance_submission")
        gateway.publish(caller_signal)
        self.assertEqual(caller_signal["signal_id"], "", "调用方 dict 不得被入口生成污染")
        self.assertEqual(caller_signal["payload"]["question"].get("question_id", ""), "")
        delivered = self.delivery.signals[0]
        self.assertTrue(delivered["signal_id"], "投递副本应携带入口生成的 signal_id")
        self.assertTrue(delivered["payload"]["question"]["question_id"])
        self.assertTrue(delivered["created_at"])

    def test_explicit_ids_preserved(self):
        """调用方显式提供的 signal_id 原样投递（不覆盖）。"""
        signal = _build_signal("notification", {"content": "x"}, signal_id="sig_explicit_1")
        gateway.publish(signal)
        self.assertEqual(self.delivery.signals[0]["signal_id"], "sig_explicit_1")


class PublishDeliveryGradingTest(_GatewayStateIsolatedTest):
    """投递失败分级（失败关闭）：question_card 上浮 / awaiting_human 重试 / 其余降级。"""

    def test_question_card_failure_raises_fail_closed(self):
        """question_card 投递异常 → SignalDeliveryError 上浮（不可降级）。"""
        gateway._DELIVERY = _RecorderDelivery(fail_first_n=99)
        with self.assertRaises(gateway.SignalDeliveryError):
            gateway.publish(_build_question_card("governance_submission"))

    def test_question_card_no_channel_raises(self):
        """通道未注入 + question_card → SignalDeliveryError（通道不可达 fail-closed）。"""
        gateway._DELIVERY = None
        with self.assertRaises(gateway.SignalDeliveryError):
            gateway.publish(_build_question_card("governance_submission"))

    def test_awaiting_human_retry_once_success(self):
        """awaiting_human 首败重试一次成功：不抛异常，warning 不降级落失败账。"""
        gateway._DELIVERY = _RecorderDelivery(fail_first_n=1)
        gateway.publish(_build_signal("awaiting_human", {
            "state": "enter", "submission_id": "sub_t6_001", "reason": "等待",
        }))
        delivered = gateway._DELIVERY.signals
        self.assertEqual(len(delivered), 1, "重试成功后信号应已投递")
        self.assertEqual(len(self.ledger.events), 1, "重试成功不产生投递失败降级账")

    def test_awaiting_human_retry_then_degrade(self):
        """awaiting_human 两次均失败 → 降级：不抛异常 + 落投递失败账（信号账仍在）。"""
        gateway._DELIVERY = _RecorderDelivery(fail_first_n=99)
        gateway.publish(_build_signal("awaiting_human", {
            "state": "enter", "submission_id": "sub_t6_001", "reason": "等待",
        }))
        self.assertEqual(gateway._DELIVERY.calls, 2, "至少重试一次（共 2 次尝试）")
        self.assertEqual(len(self.ledger.events), 2, "信号发布账 + 投递失败降级账")
        self.assertIn("投递失败降级", self.ledger.events[1]["decision"])

    def test_notification_and_status_degrade_without_raise(self):
        """notification/governance_status 一败即降级：不抛异常 + 落降级账。"""
        gateway._DELIVERY = _RecorderDelivery(fail_first_n=99)
        gateway.publish(_build_signal("notification", {"content": "通知内容"}))
        gateway.publish(_build_signal("governance_status", {"status": "dispatching", "detail": "x"}))
        self.assertEqual(gateway._DELIVERY.calls, 2, "通知类不重试（各 1 次尝试）")
        self.assertEqual(len(self.ledger.events), 4, "每信号：发布账 + 降级账")

    def test_degrade_without_channel(self):
        """通道未注入 + 通知类 → 降级落账不阻断。"""
        gateway._DELIVERY = None
        gateway.publish(_build_signal("notification", {"content": "通知内容"}))
        self.assertEqual(len(self.ledger.events), 2)


class PublishIdempotencyTest(_GatewayStateIsolatedTest):
    """signal_id 幂等：重复 publish 跳过投递。"""

    def test_duplicate_signal_id_skipped(self):
        """同 signal_id 二次 publish → 落幂等跳过账、不重复投递。"""
        signal = _build_signal("notification", {"content": "x"}, signal_id="sig_dup_1")
        gateway.publish(signal)
        gateway.publish(signal)
        self.assertEqual(self.delivery.calls, 1, "重复 signal_id 不得重复投递")
        self.assertEqual(len(self.ledger.events), 2, "发布账 + 幂等跳过账")
        self.assertIn("幂等跳过", self.ledger.events[1]["decision"])


class NotifySessionIdTest(_GatewayStateIsolatedTest):
    """notify session_id 两态（契约 2.0.0 兼容扩展）。"""

    def test_notify_without_session_ledger_only(self):
        """session_id=None → 1.0.0 行为：仅落账 1 条 EC-6 事件，不投递。"""
        gateway.notify("L2", "兼容态通知")
        self.assertEqual(len(self.ledger.events), 1)
        self.assertIn("EC-L2", self.ledger.events[0]["decision"])
        self.assertEqual(self.delivery.calls, 0)

    def test_notify_with_session_l2_delivers_notification(self):
        """L2 + session_id → notification 信号经投递通道（恰好落账 1 条）。"""
        gateway.notify("L2", "结构化通知", session_id="ses_t6")
        self.assertEqual(len(self.delivery.signals), 1)
        delivered = self.delivery.signals[0]
        self.assertEqual(delivered["signal_type"], "notification")
        self.assertEqual(delivered["level"], "L2")
        self.assertEqual(delivered["session_id"], "ses_t6")
        self.assertEqual(delivered["payload"]["content"], "结构化通知")
        uuid_mod.UUID(delivered["signal_id"])
        self.assertEqual(len(self.ledger.events), 1, "扩展态恰好落账一条（经 publish）")

    def test_notify_l3_with_session_delivers(self):
        """L3 + session_id → 同样构造 notification 投递。"""
        gateway.notify("L3", "高优通知", session_id="ses_t6")
        self.assertEqual(len(self.delivery.signals), 1)

    def test_notify_l1_with_session_ledger_only(self):
        """L1 + session_id → 静默记录语义，不投 UI（永不产生缺键信号）。"""
        gateway.notify("L1", "静默记录", session_id="ses_t6")
        self.assertEqual(self.delivery.calls, 0)
        self.assertEqual(len(self.ledger.events), 1)

    def test_notify_invalid_session_type_raises(self):
        """session_id 非法类型 → SignalFormatError（fail-closed 拒绝非法寻址键）。"""
        with self.assertRaises(gateway.SignalFormatError):
            gateway.notify("L2", "内容", session_id=12345)


class SetDeliveryTest(unittest.TestCase):
    """set_delivery 注入校验。"""

    def setUp(self) -> None:
        self._old = gateway._DELIVERY

    def tearDown(self) -> None:
        gateway._DELIVERY = self._old

    def test_inject_callable_delivery(self):
        """注入可调用 delivery 成功。"""
        recorder = _RecorderDelivery()
        gateway.set_delivery(recorder)
        self.assertIs(gateway._DELIVERY, recorder)

    def test_inject_non_callable_raises(self):
        """注入不可调用对象 → ValueError。"""
        for bad in (None, "not-callable", 42, object()):
            with self.assertRaises(ValueError):
                gateway.set_delivery(bad)


# ---- SSE 信封链路 + B8 接线（跨模块：仅测试文件 import 模块0/模块2）------------------

try:
    import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
    import 模块2_状态投影引擎.u2_upgrade_reconcile as u2  # noqa: E402
    _BRIDGE_IMPORT_OK = True
except Exception:  # noqa: BLE001 —— 模块0 依赖缺失时跳过链路测试组（不阻断模块6 自测）
    _BRIDGE_IMPORT_OK = False


class _FakeSink:
    """内存 SSE sink（wfile 等价物）：write 追加帧，flush 空操作（对齐 test_u0_timing）。"""

    def __init__(self) -> None:
        self.frames: list = []

    def write(self, data: bytes) -> None:
        self.frames.append(data)

    def flush(self) -> None:
        pass


class _EofHandle:
    """立即 EOF 的核事件流句柄（aiter 首帧即 StopAsyncIteration）。"""

    def __init__(self) -> None:
        self.closed = False

    async def _gen(self):
        if False:
            yield  # pragma: no cover - 使其成为 async generator
        return

    def aiter(self):
        return self._gen()

    async def aclose(self) -> None:
        self.closed = True


class _StreamHandler:
    """_stream_events 最小宿主：绑定真实方法 + 内存 wfile（对齐 test_u0_timing）。"""

    _stream_events = staticmethod(lambda: None)  # 占位，下方条件绑定真实方法

    def __init__(self) -> None:
        self.wfile = _FakeSink()

    def _client_closed(self) -> bool:
        return False


if _BRIDGE_IMPORT_OK:
    _StreamHandler._stream_events = bridge._BridgeHandler._stream_events


@unittest.skipUnless(_BRIDGE_IMPORT_OK, "模块0 桥接依赖不可用，跳过链路测试组")
class SseEnvelopeLinkTest(_GatewayStateIsolatedTest):
    """链路测试：PY publish → 桥接 SSE 帧（u6_signal.v2.published）→ sink/待投补投。

    F-F 选型钉子测试（变更文档 §2.4）：U6 信号不因渲染层短暂未订阅而静默丢。
    """

    def setUp(self) -> None:
        super().setUp()
        # 保存桥接 SSE 状态（对齐 test_u0_timing._clear_sse_state 惯例）
        self._old_sinks = {sid: set(sinks) for sid, sinks in bridge._active_sse_sinks.items()}
        bridge._active_sse_sinks.clear()
        self._old_pending = {sid: list(q) for sid, q in bridge._pending_governance_events.items()}
        bridge._pending_governance_events.clear()

    def tearDown(self) -> None:
        bridge._active_sse_sinks.clear()
        bridge._active_sse_sinks.update(self._old_sinks)
        bridge._pending_governance_events.clear()
        for sid, items in self._old_pending.items():
            bridge._pending_governance_events[sid].extend(items)
        super().tearDown()

    def test_publish_reaches_subscribed_sink_as_envelope(self):
        """有订阅：publish → sink 收到 data 帧，信封 type/id/data 与 UiSignal 一致。"""
        sink = _FakeSink()
        bridge._active_sse_sinks["ses_t6"].add(sink)
        gateway.set_delivery(bridge._u6_delivery_channel())
        signal = _build_question_card("governance_submission", signal_id="sig_link_1")
        gateway.publish(signal)
        self.assertEqual(len(sink.frames), 1, "订阅 sink 应恰好收到 1 帧")
        payload = json.loads(sink.frames[0].decode("utf-8")[len("data: "):])
        self.assertEqual(payload["type"], "u6_signal.v2.published")
        self.assertEqual(payload["id"], "sig_link_1")
        self.assertEqual(payload["sessionID"], "ses_t6", "P1-3 顶层寻址键注入")
        self.assertEqual(payload["data"]["signal_id"], "sig_link_1")
        self.assertEqual(payload["data"]["signal_type"], "question_card")
        self.assertEqual(payload["data"]["session_id"], "ses_t6")

    def test_publish_without_subscriber_replayed_on_subscribe(self):
        """无订阅：publish → 每会话待投队列 → 订阅建立补投（F-F 钉子：不静默丢）。"""
        gateway.set_delivery(bridge._u6_delivery_channel())
        gateway.publish(_build_signal("awaiting_human", {
            "state": "enter", "submission_id": "sub_t6_001", "reason": "等待",
        }, session_id="ses_t6_replay", signal_id="sig_replay_1"))
        self.assertIn("ses_t6_replay", bridge._pending_governance_events)
        # 订阅建立（_stream_events 注册路径补投，同 T-04 模式）
        handler = _StreamHandler()
        asyncio.run(handler._stream_events(_EofHandle(), "ses_t6_replay"))
        texts = [f.decode("utf-8") for f in handler.wfile.frames]
        self.assertTrue(
            any("u6_signal.v2.published" in t and "sig_replay_1" in t for t in texts),
            "订阅建立后应收到 U6 信号补投帧，实际帧=%s" % texts,
        )


@unittest.skipUnless(_BRIDGE_IMPORT_OK, "模块0 桥接依赖不可用，跳过 B8 接线测试组")
class B8WiringTest(_GatewayStateIsolatedTest):
    """B8 补接线测试：run_bridge 接线段（_wire_u6_delivery）真实执行 + B8 出口链路。"""

    def setUp(self) -> None:
        super().setUp()
        self._old_u0_gateway = bridge._SIGNAL_GATEWAY
        self._old_u2_gateway = u2._GATEWAY

    def tearDown(self) -> None:
        bridge._SIGNAL_GATEWAY = self._old_u0_gateway
        u2._GATEWAY = self._old_u2_gateway
        super().tearDown()

    def test_wire_u6_delivery_wires_all_injection_points(self):
        """真实执行接线函数：三注入点对象同一（u0 gateway / u2 B8 出口 / u6 delivery）。"""
        bridge._wire_u6_delivery()
        self.assertIs(bridge._SIGNAL_GATEWAY, gateway, "u0 治理等待出口应接 U6 模块")
        self.assertIs(u2._GATEWAY, gateway, "B8 升级出口应接 U6 模块（补接线）")
        self.assertIsNotNone(gateway._DELIVERY, "U6 投递通道应已注入（SSE bus 包装）")
        self.assertTrue(callable(gateway._DELIVERY))
        # run_bridge 生产路径调用接线函数（存在性证明，替代源码文本断言）
        import inspect
        self.assertIn(
            "_wire_u6_delivery",
            inspect.getsource(bridge.run_bridge),
            "run_bridge 必须调用 _wire_u6_delivery（生产接线存在）",
        )

    def test_b8_notify_with_session_id_reaches_delivery(self):
        """B8 场景：notify 带 session_id → 到达 delivery 通道（notification 信号）。"""
        u2.set_gateway(gateway)  # B8 出口接 U6
        gateway.notify("L2", "task X 连续 2 次不可判定，请关注", session_id="ses_b8")
        self.assertEqual(len(self.delivery.signals), 1)
        delivered = self.delivery.signals[0]
        self.assertEqual(delivered["signal_type"], "notification")
        self.assertIn("不可判定", delivered["payload"]["content"])

    def test_b8_existing_two_arg_call_stays_ledger_only(self):
        """B8 现有双参 notify（无 session_id）→ 1.0.0 仅落账（结构化迁移归 T7）。"""
        u2.set_gateway(gateway)
        checkpoint = {"id": "S2:步1", "status": "当前不可判定"}
        # 连续 2 次不可判定触发 B8 升级（u2 内部调 gateway.notify("L2", content)）
        first = u2.check_undecidable_upgrade(checkpoint, task_id="task_b8")
        second = u2.check_undecidable_upgrade(checkpoint, task_id="task_b8")
        self.assertIsNone(first)
        self.assertIsNotNone(second, "连续 2 次应触发 B8 升级事件")
        self.assertEqual(self.delivery.calls, 0, "双参调用无寻址键，不投 UI（契约两态）")
        self.assertEqual(len(self.ledger.events), 1, "B8 notify 走 1.0.0 落账 1 条")
        self.assertIn("不可判定", self.ledger.events[0]["rationale"])


# =====================================================================================
# S4.5 T7 扩展：ask_user 真阻塞 + resolve 唤醒（变更文档 20260901_模块6_U6真升级与裁决中心.md）
# =====================================================================================


def _deadline_in(seconds: float) -> str:
    """构造距当前 seconds 秒后的 ISO 8601 时刻（ask_user deadline 窗口）。"""
    return datetime.fromtimestamp(
        datetime.now().astimezone().timestamp() + seconds
    ).astimezone().isoformat()


class AskUserBlockingTest(_GatewayStateIsolatedTest):
    """ask_user 真阻塞 + resolve 唤醒（S4.5 T7，契约 2.0.0 核心语义）。"""

    def setUp(self) -> None:
        super().setUp()
        gateway._PENDING_ASK.clear()

    @staticmethod
    def _long_window() -> str:
        """长超时窗口（1 小时）：测试内 ask_user 只可能被 resolve 唤醒。

        不用 2099 等远期时刻——Windows Event.wait 超时上限约 24.8 天，远期秒数
        会触发 OverflowError。
        """
        return _deadline_in(3600.0)

    def tearDown(self) -> None:
        gateway._PENDING_ASK.clear()
        super().tearDown()

    def _ask_in_thread(self, question: dict) -> threading.Thread:
        """工作线程发起 ask_user（模拟请求处理线程），结果挂到 self._result。"""
        self._result: list = []

        def _worker() -> None:
            self._result.append(gateway.ask_user(question))

        thread = threading.Thread(target=_worker, name="test-request-handler")
        thread.start()
        return thread

    def _wait_pending_registered(self, timeout: float = 5.0) -> str:
        """等待 ask_user 登记 _PENDING_ASK（publish 之后），返回 question_id。"""
        deadline = time.monotonic() + timeout
        while not gateway._PENDING_ASK and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertTrue(bool(gateway._PENDING_ASK), "ask_user 应登记 _PENDING_ASK 后阻塞")
        return next(iter(gateway._PENDING_ASK))

    def test_ask_user_blocks_until_resolve(self):
        """阻塞 → resolve 唤醒 → 返回真实 UserDecision（字段透传）。"""
        thread = self._ask_in_thread(_build_question(3, deadline_if_any=self._long_window()))
        question_id = self._wait_pending_registered()

        ok = gateway.resolve(question_id, gateway.UserDecision(
            decision="批准执行", selected_option="选项1", comment="附带说明",
        ))
        self.assertTrue(ok)
        thread.join(timeout=5.0)
        self.assertFalse(thread.is_alive())

        result = self._result[0]
        self.assertIsInstance(result, gateway.UserDecision)
        self.assertEqual(result.decision, "批准执行")
        self.assertEqual(result.selected_option, "选项1")
        self.assertEqual(result.comment, "附带说明")
        # 唤醒后注册项弹出（无泄漏）
        self.assertNotIn(question_id, gateway._PENDING_ASK)

    def test_ask_user_generates_question_id_same_key_as_resolve(self):
        """question_id 入口生成：delivery 收到的请示卡与 resolve 唤醒键同键（§2.5）。"""
        question = _build_question(2, deadline_if_any=self._long_window())
        self.assertNotIn("question_id", question)  # 调用方不负责生成
        thread = self._ask_in_thread(question)
        self._wait_pending_registered()

        delivered = self.delivery.signals[0]
        self.assertEqual(delivered["signal_type"], "question_card")
        self.assertEqual(delivered["payload"]["source"], "governance_submission")
        delivered_question_id = delivered["payload"]["question"]["question_id"]
        self.assertTrue(delivered_question_id, "入口生成的 question_id 应随问卡投递")
        # 深拷贝：调用方 dict 未被回写
        self.assertNotIn("question_id", question)

        self.assertTrue(gateway.resolve(delivered_question_id, gateway.UserDecision(decision="ok")))
        thread.join(timeout=5.0)
        self.assertEqual(self._result[0].decision, "ok")

    def test_ask_user_timeout_deferred_with_governance_status(self):
        """deadline 已过 → 立即超时：deferred + SUBMISSION_PENDING_TIMEOUT + 状态信号。"""
        result = gateway.ask_user(_build_question(2))  # 默认 deadline=2000 年（已过期）

        self.assertEqual(result.decision, "deferred")
        self.assertIsNone(result.selected_option)
        self.assertEqual(result.comment, "SUBMISSION_PENDING_TIMEOUT")
        # 投递两帧：question_card + governance_status(submission_pending_timeout)
        types = [s["signal_type"] for s in self.delivery.signals]
        self.assertEqual(types, ["question_card", "governance_status"])
        status_signal = self.delivery.signals[1]
        self.assertEqual(status_signal["payload"]["status"], "submission_pending_timeout")
        # 超时路径同样弹出注册项（无泄漏）
        self.assertEqual(len(gateway._PENDING_ASK), 0)

    def test_ask_user_short_deadline_expires(self):
        """极短 deadline：阻塞数毫秒后超时退化（非立即路径验证）。"""
        question = _build_question(2, deadline_if_any=_deadline_in(0.2))
        started = time.monotonic()
        result = gateway.ask_user(question)
        elapsed = time.monotonic() - started
        self.assertEqual(result.comment, "SUBMISSION_PENDING_TIMEOUT")
        self.assertGreaterEqual(elapsed, 0.15)
        self.assertLess(elapsed, 5.0)

    def test_ask_user_delivery_failure_raises_no_pending(self):
        """question_card 投递失败 → SignalDeliveryError 上浮且不登记 _PENDING_ASK。"""
        self.delivery.fail_first_n = 99  # 全部投递失败
        with self.assertRaises(gateway.SignalDeliveryError):
            gateway.ask_user(_build_question(2, deadline_if_any=self._long_window()))
        self.assertEqual(len(gateway._PENDING_ASK), 0, "投递失败不得登记悬挂注册项")

    def test_ask_user_addressing_fail_closed(self):
        """session_id / submission_id 缺失或为空 → SignalFormatError（fail-closed）。"""
        for overrides in (
            {"session_id": None},
            {"session_id": ""},
            {"submission_id": None},
            {"submission_id": "  "},
        ):
            with self.assertRaises(gateway.SignalFormatError):
                gateway.ask_user(_build_question(2, **overrides))
        self.assertEqual(len(self.delivery.signals), 0)

    def test_resolve_idempotent_and_no_match(self):
        """resolve 幂等：重复 resolve 第二次 False；无匹配 / 非法键 / 非法 decision False。"""
        # 无匹配（未发起 ask_user）
        self.assertFalse(gateway.resolve("q-nonexistent", gateway.UserDecision(decision="x")))
        # 非法 question_id
        self.assertFalse(gateway.resolve("", gateway.UserDecision(decision="x")))
        self.assertFalse(gateway.resolve(None, gateway.UserDecision(decision="x")))
        # 非法 decision 类型
        self.assertFalse(gateway.resolve("q-any", "not-a-decision"))

        thread = self._ask_in_thread(_build_question(2, deadline_if_any=self._long_window()))
        question_id = self._wait_pending_registered()
        # dict 宽容归一化（桥接端点 JSON 反序列化形态）
        self.assertTrue(gateway.resolve(question_id, {
            "decision": "批准", "selected_option": "选项0", "comment": None,
        }))
        # 竞态窗口内重复 resolve（ask_user 线程可能尚未弹出）→ 幂等 False
        self.assertFalse(gateway.resolve(question_id, gateway.UserDecision(decision="second")))
        thread.join(timeout=5.0)
        self.assertEqual(self._result[0].decision, "批准")
        self.assertEqual(self._result[0].selected_option, "选项0")

    def test_resolve_after_timeout_popped_returns_false(self):
        """超时弹出后 resolve 到达 → False（幂等重放安全）。"""
        result = gateway.ask_user(_build_question(2, deadline_if_any=_deadline_in(0.1)))
        self.assertEqual(result.comment, "SUBMISSION_PENDING_TIMEOUT")
        # 从已投递问卡取 question_id（渲染层回传同键），超时后回执到达
        delivered_question_id = self.delivery.signals[0]["payload"]["question"]["question_id"]
        self.assertFalse(gateway.resolve(delivered_question_id, gateway.UserDecision(decision="late")))

    # ---- 彻底幂等设计（2026-09-14，人类裁定「根本原则就是要彻底幂等设计」；
    #      变更文档 20260914_模块0_显式上报补归属与U6幂等.md §1.3） ----
    # 缺陷锚：resolve 无匹配/重复分支向 U1 _append_event 写一条 closure_status=未闭合
    # 的「U6 resolve 幂等拒绝」永久噪声记录 ⇒ 无匹配调用产生副作用、重复调用产生新记录。
    # 彻底幂等 = 无匹配/重复调用**零副作用**（不写 U1、不改状态），返回值仍为契约 bool。

    def test_resolve_no_match_is_pure_idempotent_noop(self):
        """任务2：无匹配 pending 的 resolve = 真幂等空操作（不写 U1 噪声）。"""
        before = len(self.ledger.events)
        self.assertFalse(gateway.resolve("q-nonexistent", gateway.UserDecision(decision="x")))
        self.assertEqual(
            len(self.ledger.events), before,
            "任务2: 无匹配 resolve 不得写 U1『幂等拒绝』记录（真幂等空操作，零副作用）",
        )

    def test_resolve_duplicate_is_pure_idempotent_noop(self):
        """任务2：同一 question_id 重复 resolve 恒无副作用（不写 U1、不改状态）。"""
        question_id = "q-dup-task2"
        signal = threading.Event()
        gateway._PENDING_ASK[question_id] = {
            "event": signal,
            "decision": gateway.UserDecision(decision="first"),
            "source": "governance_submission",
            "routing": {"submission_id": "sub_task2"},
        }
        before = len(self.ledger.events)
        self.assertFalse(gateway.resolve(question_id, gateway.UserDecision(decision="second")))
        self.assertEqual(
            len(self.ledger.events), before,
            "任务2: 重复 resolve 不得新增 U1 记录（真幂等）",
        )
        self.assertFalse(signal.is_set(), "任务2: 重复 resolve 不得改状态（不得再 set 唤醒事件）")

    def test_ask_user_thread_constraint_docstring(self):
        """线程约束 docstring 锚定（观-5）：声明仅请求处理线程、严禁 SSE 事件泵。"""
        doc = gateway.ask_user.__doc__ or ""
        self.assertIn("请求处理线程", doc)
        self.assertIn("SSE 事件泵", doc)
        # resolve 路由声明同步锚定（渲染卡与回传永远同键）
        resolve_doc = gateway.resolve.__doc__ or ""
        self.assertIn("question_id", resolve_doc)


if __name__ == "__main__":
    unittest.main(verbosity=2)
