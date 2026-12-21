# -*- coding: utf-8 -*-
"""U0 桥接黑盒观测端点自测（f9-blackbox T2/P1，2026-09-18 add-only 补口）。

运行方式：在模块目录下执行 `python test_u0_blackbox.py`。

验证范围（对应 tasks.md T2 闭合判据）：
1. N1–N4 四端点 HTTP GET 可通且返回契约字段（httpx 直连随机端口桥接实例，
   等价 curl 证据；N3/N4 经注入临时数据源隔离，不触碰真实账本）
2. 既有 17 条路由逐条零改动（逐字冻结断言）+ 总数 42
3. N2 纪律 1 机械化断言：u0_http_bridge.py 源码零 stat/mtime 调用
   （强于「仅针对 events.jsonl/.anchors 两路径」的判据下限，全文件级封禁）
4. 端点只读性：POST 命中黑盒只读路径返回 404（路由表除 touch 上报端点外无 POST 条目）
5. touch 跨进程 HTTP 上报端点（2026-09-21，变更档 20260921_模块0_touch_unit跨进程HTTP化.md）：
   POST /api/blackbox/units/touch 上报后 GET units 报告该 Unit；非法 unitId 拒 400
"""

import json
import os
import re
import sys
import tempfile
import threading
import time
import unittest

import httpx

# 以包方式导入（保证 u0 包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402

# 既有 17 条路由逐字冻结表（2026-09-18 改前导出，变更文档 20260918_模块0_黑盒后端补口.md）
_FROZEN_ROUTES = [
    ("POST", r"^/api/session$", "_handle_create_session"),
    ("POST", r"^/api/session/(?P<sid>[^/]+)/prompt$", "_handle_send_prompt"),
    ("POST", r"^/api/session/(?P<sid>[^/]+)/interrupt$", "_handle_interrupt_session"),
    ("GET", r"^/api/session/(?P<sid>[^/]+)/message$", "_handle_fetch_session_messages"),
    ("POST", r"^/api/session/(?P<sid>[^/]+)/permission/(?P<rid>[^/]+)/reply$", "_handle_reply_permission"),
    ("POST", r"^/api/session/(?P<sid>[^/]+)/question/(?P<rid>[^/]+)/reply$", "_handle_reply_question"),
    ("GET", r"^/api/event$", "_handle_sse"),
    ("GET", r"^/api/governance/cross-section$", "_handle_cross_section"),
    ("POST", r"^/api/governance/reconcile$", "_handle_reconcile"),
    ("GET", r"^/api/governance/checkpoint$", "_handle_checkpoint"),
    ("POST", r"^/api/governance/submit$", "_handle_governance_submit"),
    ("POST", r"^/api/governance/submission/(?P<sid>[^/]+)/reply$", "_handle_submission_reply"),
    ("GET", r"^/api/governance/submission/(?P<sid>[^/]+)/status$", "_handle_submission_status"),
    ("GET", r"^/api/governance/child/(?P<sid>[^/]+)/status$", "_handle_child_submission_status"),
    ("POST", r"^/api/governance/child/(?P<sid>[^/]+)/interrupt$", "_handle_child_interrupt"),
    ("GET", r"^/api/governance/session/(?P<sid>[^/]+)/submissions$", "_handle_session_submissions"),
    ("POST", r"^/api/governance/submission/(?P<sid>[^/]+)/execution$", "_handle_submission_execution"),
]

_NEW_ROUTES = [
    ("GET", r"^/healthz$", "_handle_healthz"),
    ("GET", r"^/api/blackbox/units$", "_handle_blackbox_units"),
    ("GET", r"^/api/blackbox/ledger-tail$", "_handle_blackbox_ledger_tail"),
    ("GET", r"^/api/blackbox/pending$", "_handle_blackbox_pending"),
    # 第 5 条新增依据（2026-09-21）：变更档 20260921_模块0_touch_unit跨进程HTTP化.md
    # §二-1 人类已裁决——touch 跨进程上报端点；新增行，不动 _FROZEN_ROUTES 冻结 17 条
    ("POST", r"^/api/blackbox/units/touch$", "_handle_blackbox_units_touch"),
    # 第 6 条新增依据（2026-09-24）：变更档 20260924_模块0_门控活跃信号核真相派生修复.md（D-B6-F）
    # 门控 busy 腿核真相查询端点（尾部 append）；新增行，不动 _FROZEN_ROUTES 冻结 17 条
    ("GET", r"^/api/session/status$", "_handle_session_status"),
    # 第 7 条新增依据（2026-10-17）：变更档 20261017_模块0_U0契约回传载荷扩展.md（f23 E5b-3）
    # question 拒绝出口端点（尾部 append）；新增行，不动 _FROZEN_ROUTES 冻结 17 条
    ("POST", r"^/api/session/(?P<sid>[^/]+)/question/(?P<rid>[^/]+)/reject$", "_handle_reject_question"),
    # 2026-11-02 f26 WP5 / f28 WP2：档位应用 + 核能力端点（尾部 append，add-only）
    ("POST", r"^/api/governance/mode$", "_handle_apply_mode"),
    ("GET", r"^/api/governance/mode$", "_handle_get_mode"),
    # 2026-11-02 f26 W4-M1 WP1：madoka 抽象层启闭状态（GET 公开读 / POST 机器令牌门）
    ("GET", r"^/api/madoka/state$", "_handle_get_madoka_state"),
    ("POST", r"^/api/madoka/state$", "_handle_set_madoka_state"),
    ("POST", r"^/api/session/(?P<sid>[^/]+)/revert$", "_handle_session_revert"),
    ("POST", r"^/api/session/(?P<sid>[^/]+)/unrevert$", "_handle_session_unrevert"),
    ("POST", r"^/api/session/(?P<sid>[^/]+)/summarize$", "_handle_session_summarize"),
    ("POST", r"^/api/session/(?P<sid>[^/]+)/fork$", "_handle_session_fork"),
    ("PATCH", r"^/api/session/(?P<sid>[^/]+)$", "_handle_session_title_update"),
    ("DELETE", r"^/api/session/(?P<sid>[^/]+)$", "_handle_session_delete"),
    ("DELETE", r"^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)$", "_handle_message_delete"),
    (
        "DELETE",
        r"^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)/part/(?P<pid>[^/]+)$",
        "_handle_part_delete",
    ),
    (
        "PATCH",
        r"^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)/part/(?P<pid>[^/]+)$",
        "_handle_part_update",
    ),
    # 2026-11-04 f37 C-HSG-16 S5：HSG push 只读观测面（尾部 append，add-only）
    ("GET", r"^/api/hsg/signal/latest$", "_handle_hsg_signal_latest"),
    ("GET", r"^/api/hsg/signal/log$", "_handle_hsg_signal_log"),
    # 2026-11-11 f37 WP5：HSG 声明头段拼接面只读观测（尾部 append，add-only）
    ("GET", r"^/api/hsg/header/context$", "_handle_hsg_header_context"),
    # 2026-11-04 f28 C2：能力语义只读投影（尾部 append，add-only）
    ("GET", r"^/api/capability/semantics$", "_handle_capability_semantics"),
    # 2026-11-09 f35：受限 U6 信号注入（尾部 append，add-only）
    ("POST", r"^/api/u6/signal$", "_handle_u6_signal"),
]

# N2 纪律 1 机械化断言：文件元数据反推调用全文件级封禁（含 pathlib .stat()）
_FORBIDDEN_METADATA_PATTERNS = [
    r"\bos\.stat\s*\(",
    r"\bos\.lstat\s*\(",
    r"\.stat\s*\(",
    r"\bgetmtime\b",
    r"\bgetctime\b",
    r"\bst_mtime\b",
    r"\bst_ctime\b",
]


class _BlackboxTestCase(unittest.TestCase):
    """基类：起随机端口桥接实例（不依赖核），提供 httpx 消费者。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_url = f"http://127.0.0.1:{cls.bridge_server.server_address[1]}"
        # trust_env=False 直连；复用单客户端消除 Windows httpx 构造开销
        cls.client = httpx.Client(trust_env=False, timeout=10.0)

    @classmethod
    def tearDownClass(cls) -> None:
        if getattr(cls, "client", None):
            cls.client.close()
        if cls.bridge_server:
            cls.bridge_server.shutdown()
            cls.bridge_server.server_close()

    def setUp(self) -> None:
        with bridge._unit_last_seen_lock:
            bridge._unit_last_seen.clear()


class TestRouteFreeze(unittest.TestCase):
    """闭合判据②：既有 17 条路由逐条零改动（机械化冻结断言）。"""

    def test_existing_17_routes_frozen_verbatim(self) -> None:
        actual = [(method, pattern.pattern, handler) for pattern, method, handler in bridge._BridgeHandler._ROUTES]
        self.assertEqual(actual[:17], _FROZEN_ROUTES, "既有 17 条路由出现改动（add-only 红线）")
        self.assertEqual(len(actual), 42, "路由总数应为 42（17 既有 + 4 黑盒补口 + 1 touch 上报 + 1 session/status 门控腿 20260924 D-B6-F + 1 question/reject 20261017 f23 E5b-3 + 13 f26/f28 20261102（含 madoka/state GET/POST） + 2 HSG 20261104 f37 + 1 hsg/header/context 20261111 f37 WP5 + 1 capability/semantics 20261104 f28 + 1 u6/signal 20261109 f35）")
        self.assertEqual(actual[17:], _NEW_ROUTES, "新增 25 条路由（4 补口 + touch 20260921 + session/status 20260924 D-B6-F + question/reject 20261017 f23 E5b-3 + 13 f26/f28 20261102（含 madoka/state GET/POST） + 2 HSG 20261104 f37 + 1 hsg/header/context 20261111 f37 WP5 + 1 capability/semantics 20261104 f28 + 1 u6/signal 20261109 f35）与清单不一致")

    def test_no_stat_mtime_anywhere_in_bridge_source(self) -> None:
        """闭合判据③：N2 纪律 1 机械化断言——源码零 stat/mtime 调用（全文件级）。"""
        source_path = os.path.join(_MODULE_ROOT, "u0_http_bridge.py")
        with open(source_path, "r", encoding="utf-8") as fh:
            source = fh.read()
        for pattern in _FORBIDDEN_METADATA_PATTERNS:
            self.assertIsNone(
                re.search(pattern, source),
                f"桥接源码出现文件元数据反推调用（命中 {pattern}），违反 N2 纪律 1",
            )


class TestN1Healthz(_BlackboxTestCase):
    def test_healthz_returns_contract_fields(self) -> None:
        resp = self.client.get(f"{self.bridge_url}/healthz")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        # 契约字段（融合稿 §2.3 N1 四字段 + F21 Wave3 F1 核通道三字段 + W10-5 bridgeCounters）
        # f37 W3B-05：healthz 为 **add-only** 扩展面（f37 增加 `b7` 块）——
        # 断言 = 旧必需字段子集必须齐全 + 额外键只允许已登记的 add-only 白名单；
        # 不得用精确键集锁死后续 add-only 字段（规范见 f37 spec §六.1 / w5/healthz.md §2）。
        required = {"pid", "uptimeMs", "version", "startedAt",
                    "kernelChannel", "kernelBaseUrl", "kernelCheckedAtMs",
                    "bridgeCounters"}
        add_only = {"b7", "kernel_backend", "kernel_timing", "anchorD2", "prewarm", "governance",
                    # 2026-12-15：healthz 通道真值护栏 add-only 观测字段（龄期/来源）。
                    "kernelChannelAgeMs", "kernelChannelSource",
                    # 既有已登记的 add-only 扩展面（R6 契约握手 / wave-6 守卫在岗 / f37 HSG）。
                    "contract_version", "contracts", "build", "kernel_handshake",
                    "f34_guard", "hsg",
                    # 模块17 §八#6（2026-12-12）：comm 通道健康块（纯缓存读，add-only）。
                    "comm",
                    # 2026-12-16 P1：readiness 聚合块（纯缓存读，add-only）。
                    "readiness"}
        self.assertLessEqual(required, set(data.keys()))
        self.assertLessEqual(set(data.keys()) - required, add_only,
                             "healthz 出现未登记的额外字段：%s" % (set(data.keys()) - required - add_only))
        if "b7" in data:
            self.assertIsInstance(data["b7"], dict)
        # f37 WP-04（add-only）：D2 claim 边界接线状态（按 wire_status() 当前 payload
        # 结构断言，不锁死精确键集，为后续 add-only 留出扩展面）。
        if "anchorD2" in data:
            self.assertIsInstance(data["anchorD2"], dict)
            self.assertIn("wired", data["anchorD2"])
            self.assertIsInstance(data["anchorD2"]["wired"], bool)
        # F701 R13.5 P2（add-only）：kernel_backend 读回块 + A_main_kernel 计时块。
        if "kernel_backend" in data:
            self.assertIsInstance(data["kernel_backend"], dict)
            self.assertLessEqual(
                {"backend", "base_url", "source", "health", "strict", "state"},
                set(data["kernel_backend"].keys()))
        if "kernel_timing" in data:
            self.assertIsInstance(data["kernel_timing"], dict)
            self.assertEqual(data["kernel_timing"].get("metric"), "A_main_kernel")
        # f42 7G-2（add-only）：治理账本健康态（仅账本初始化后出现）。
        if "governance" in data:
            self.assertIsInstance(data["governance"], dict)
            self.assertIn("degraded", data["governance"])
            self.assertIsInstance(data["governance"]["degraded"], bool)
        self.assertEqual(data["pid"], os.getpid())
        self.assertIsInstance(data["uptimeMs"], int)
        self.assertGreaterEqual(data["uptimeMs"], 0)
        self.assertEqual(data["version"], bridge.BRIDGE_VERSION)
        self.assertEqual(data["startedAt"], bridge._BRIDGE_STARTED_AT_MS)
        # 核通道健康三字段（u0_http_bridge._handle_healthz，2026-10-07 F21 Wave3 F1）
        self.assertIn(data["kernelChannel"], {"up", "down", "unknown"})
        self.assertEqual(data["kernelChannel"],
                         bridge._kernel_cfg.KERNEL_CHANNEL_STATE.get("status", "unknown"))
        self.assertEqual(data["kernelBaseUrl"],
                         bridge._kernel_cfg.KERNEL_CHANNEL_STATE.get("baseUrl") or bridge._kernel_cfg.KERNEL_BASE_URL)
        self.assertEqual(data["kernelCheckedAtMs"],
                         bridge._kernel_cfg.KERNEL_CHANNEL_STATE.get("checkedAtMs", 0))
        # 连接层计数器（W10-5，add-only 嵌套对象）：本请求已计入 accepted
        counters = data["bridgeCounters"]
        self.assertIsInstance(counters, dict)
        self.assertLessEqual({"accepted", "rejected", "queueDepth", "queueDepthMax",
                              "workerBusy", "workerCapacity", "listenBacklog"}, set(counters.keys()))
        self.assertGreaterEqual(counters["accepted"], 1)
        self.assertEqual(counters["workerCapacity"], bridge.BRIDGE_MAX_WORKERS)
        self.assertEqual(counters["listenBacklog"], bridge.BRIDGE_LISTEN_BACKLOG)

    def test_healthz_is_read_only(self) -> None:
        resp = self.client.post(f"{self.bridge_url}/healthz")
        self.assertEqual(resp.status_code, 404)


class TestN2Units(_BlackboxTestCase):
    def test_units_empty_before_any_touch(self) -> None:
        resp = self.client.get(f"{self.bridge_url}/api/blackbox/units")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["units"], [])
        self.assertIsInstance(data["asOfMs"], int)

    def test_touch_unit_then_units_reports_last_seen(self) -> None:
        before_ms = int(time.time() * 1000)
        bridge.touch_unit("U1")
        bridge.touch_unit("U6")
        after_ms = int(time.time() * 1000)
        resp = self.client.get(f"{self.bridge_url}/api/blackbox/units")
        self.assertEqual(resp.status_code, 200)
        units = resp.json()["data"]["units"]
        # unitId 升序（rules-0 排序纪律）
        self.assertEqual([u["unitId"] for u in units], ["U1", "U6"])
        for unit in units:
            self.assertIn("lastActivityAtMs", unit)
            self.assertGreaterEqual(unit["lastActivityAtMs"], before_ms)
            self.assertLessEqual(unit["lastActivityAtMs"], after_ms)

    def test_touch_unit_rejects_unknown_unit_id(self) -> None:
        with self.assertRaises(ValueError):
            bridge.touch_unit("NOPE")

    def test_touch_unit_rejects_empty_unit_id(self) -> None:
        with self.assertRaises(ValueError):
            bridge.touch_unit("")


class TestTouchEndpoint(_BlackboxTestCase):
    """touch 跨进程 HTTP 上报端点（变更档 20260921_模块0_touch_unit跨进程HTTP化.md §二）。

    跨进程路径模拟：不直调 touch_unit，经 HTTP POST 上报（与模块1/2/3/6 进程
    实际走的路径一致），BRG handler 侧完成同口径校验并写注册表。
    """

    def test_route_table_contains_touch_endpoint(self) -> None:
        actual = [(method, pattern.pattern, handler) for pattern, method, handler in bridge._BridgeHandler._ROUTES]
        self.assertIn(
            ("POST", r"^/api/blackbox/units/touch$", "_handle_blackbox_units_touch"),
            actual,
            "路由表缺少 touch 跨进程上报端点（20260921 变更档 §二-1）",
        )

    def test_post_touch_then_units_reports_unit(self) -> None:
        resp = self.client.post(f"{self.bridge_url}/api/blackbox/units/touch", json={"unitId": "U1"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"], {"touched": "U1"})
        resp = self.client.get(f"{self.bridge_url}/api/blackbox/units")
        self.assertEqual(resp.status_code, 200)
        units = resp.json()["data"]["units"]
        self.assertEqual([u["unitId"] for u in units], ["U1"])
        self.assertIsInstance(units[0]["lastActivityAtMs"], int)
        self.assertTrue(units[0]["lastActivityAtMs"], "lastActivityAtMs 不得为空/零")

    def test_post_touch_rejects_invalid_unit_id(self) -> None:
        for bad in ("NOPE", ""):
            resp = self.client.post(f"{self.bridge_url}/api/blackbox/units/touch", json={"unitId": bad})
            self.assertEqual(resp.status_code, 400, f"unitId={bad!r} 应拒绝为 400")


class TestN3LedgerTail(_BlackboxTestCase):
    def setUp(self) -> None:
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self.ledger_path = os.path.join(self._tmp.name, "events.jsonl")
        self._old_ledger_path = bridge._BLACKBOX_LEDGER_PATH
        bridge._BLACKBOX_LEDGER_PATH = self.ledger_path

    def tearDown(self) -> None:
        bridge._BLACKBOX_LEDGER_PATH = self._old_ledger_path
        self._tmp.cleanup()

    def _write_ledger(self, valid_count: int, with_corrupt: bool = False) -> None:
        lines = []
        for idx in range(valid_count):
            lines.append(json.dumps({"seq_marker": idx, "event_type": "状态_标注"}, ensure_ascii=False))
        if with_corrupt:
            lines.append("{这不是合法 JSON")
        with open(self.ledger_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")

    def test_ledger_tail_default_n200_and_seq_cursor(self) -> None:
        self._write_ledger(5)
        resp = self.client.get(f"{self.bridge_url}/api/blackbox/ledger-tail")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(len(data["events"]), 5)
        # seq = 账本物理行号（append-only 天然单调）
        self.assertEqual([e["seq"] for e in data["events"]], [1, 2, 3, 4, 5])
        self.assertEqual(data["seqCursor"], 5)
        self.assertEqual(data["corruptLines"], 0)
        self.assertEqual(data["events"][0]["event"]["seq_marker"], 0)

    def test_ledger_tail_n_slices_tail(self) -> None:
        self._write_ledger(5, with_corrupt=True)  # 第 6 行为损坏行
        resp = self.client.get(f"{self.bridge_url}/api/blackbox/ledger-tail?n=3")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual([e["seq"] for e in data["events"]], [3, 4, 5])
        self.assertEqual(data["seqCursor"], 6)
        self.assertEqual(data["corruptLines"], 1)

    def test_ledger_tail_missing_file_is_absent_not_error(self) -> None:
        bridge._BLACKBOX_LEDGER_PATH = os.path.join(self._tmp.name, "nonexistent.jsonl")
        resp = self.client.get(f"{self.bridge_url}/api/blackbox/ledger-tail?n=200")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        # 源缺席 ≠ 桥接故障：events=[]、seqCursor=None（不回填默认值、不伪造）
        self.assertEqual(data["events"], [])
        self.assertIsNone(data["seqCursor"])

    def test_ledger_tail_rejects_bad_n(self) -> None:
        self._write_ledger(1)
        for raw in ("0", "2001", "abc"):
            resp = self.client.get(f"{self.bridge_url}/api/blackbox/ledger-tail?n={raw}")
            self.assertEqual(resp.status_code, 400, f"n={raw} 应拒绝为 400")


class TestN4Pending(_BlackboxTestCase):
    def setUp(self) -> None:
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        # 注入临时 Madoka 账本（既有公开测试钩子，不触碰真实 submission_events.jsonl）
        gov.reset_submission_store(os.path.join(self._tmp.name, "submission_events.jsonl"))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_pending_empty(self) -> None:
        resp = self.client.get(f"{self.bridge_url}/api/blackbox/pending")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["pending"], [])
        self.assertEqual(data["pendingCount"], 0)
        self.assertIsInstance(data["asOfMs"], int)

    def test_pending_lists_awaiting_human_only(self) -> None:
        store = gov._submission_store()
        store.submit({"submission_id": "sub-pending-1", "kind": "anchor"}, session_id="ses-1")
        store.ask_question("sub-pending-1")  # submitted -> awaiting_human
        store.submit({"submission_id": "sub-open-2", "kind": "contract"}, session_id="ses-2")
        # sub-open-2 停在 submitted（非 awaiting_human），不得出现在清单
        resp = self.client.get(f"{self.bridge_url}/api/blackbox/pending")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["pendingCount"], 1)
        entry = data["pending"][0]
        self.assertEqual(entry["submissionId"], "sub-pending-1")
        self.assertEqual(entry["sessionId"], "ses-1")
        self.assertEqual(entry["status"], "awaiting_human")
        self.assertIsInstance(entry["version"], int)
        self.assertTrue(entry["updatedAt"])
        # #9 隐私口径：信封 payload（可能含路径/提示词片段）不出观测面
        self.assertNotIn("payload", entry)


if __name__ == "__main__":
    unittest.main()
