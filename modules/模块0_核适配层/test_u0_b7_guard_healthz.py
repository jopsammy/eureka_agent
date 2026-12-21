# -*- coding: utf-8 -*-
"""f37 W5-01 `healthz.b7` 传输契约套件（通道 A；红先证两跑制）。

契约：`test_reports/f37/w5/healthz.md`（add-only；传输/单位/缺省/stale；不解释
`reason_code`、不定义计数规则）。语料：`test_reports/f37/w5/fixtures/healthz_b7_*.json`。

钉住的判据：
- C1 fixture **双通过 / 双拒绝**（≥2 合法通过、≥2 非法拒绝；本文语料 4/6）。
- C2 add-only：`b7` 缺席 ⇒ 缺省投影 `{present:false, integrity:"off", stale:false}`，不失败。
- C3 单位/取值：`lagMs` ms≥0；`queueDepth ∈ {0,1}`；计数 int≥0；`pid` int≥0；
  `watermark.{last_seq,committed_bytes}` int≥0；枚举 `state`/`integrity`。
- C4 stale 传输判定：`pid==0 OR state=="failed" OR integrity=="failed"`；
  `degraded` 不判 stale；缺席不判 stale。
- C5 不解释语义：未知字段（含 `reason_code`）必须通过；投影不含分类/取值解释；
  契约文档与语料不出现 `R-*` 取值作为判据。
- 红先证：每个新判据先证明能红（反事实断言 → AssertionError）再判绿。

运行：python -m pytest modules/模块0_核适配层/test_u0_b7_guard_healthz.py -q
"""

import glob
import http.client
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import unittest
from datetime import datetime

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

_W5_DIR = os.path.abspath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests", "fixtures", "f37", "w5"))
_FIXTURE_DIR = os.path.join(_W5_DIR, "fixtures")
_CONTRACT = os.path.join(_W5_DIR, "healthz.md")

B7_STATES = ("idle", "running", "degraded", "failed")
B7_INTEGRITY = ("ok", "off", "failed")
REQUIRED_FIELDS = (
    "state", "lagMs", "queueDepth", "coalesced", "annotationsEmitted",
    "persistentInconsistencies", "supportedCount", "watermark", "integrity",
    "pid", "startedAt",
)
_ISO_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})?$")


def _require_int(block: dict, name: str, *, minimum: int = 0) -> int:
    value = block[name]
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("%s 须为 JSON int（拒收 bool/float/字符串）" % name)
    if value < minimum:
        raise ValueError("%s 须 >= %d" % (name, minimum))
    return value


def _require_str(block: dict, name: str) -> str:
    value = block[name]
    if not isinstance(value, str):
        raise ValueError("%s 须为字符串" % name)
    return value


def _is_iso8601(value: str) -> bool:
    text = value.strip()
    if not _ISO_RE.match(text):
        return False
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        datetime.fromisoformat(normalized)
    except ValueError:
        return False
    return True


def validate_healthz(payload: dict) -> dict:
    """校验 healthz 应答并返回传输投影；非法抛 ValueError（不静默）。"""
    if not isinstance(payload, dict):
        raise ValueError("healthz 应答须为 object")
    inner = payload
    if isinstance(payload.get("data"), dict):
        inner = payload["data"]
    if "b7" not in inner:
        return {"present": False, "integrity": "off", "stale": False, "block": None}
    block = inner["b7"]
    if not isinstance(block, dict):
        raise ValueError("b7 须为 object")
    for name in REQUIRED_FIELDS:
        if name not in block:
            raise ValueError("b7 缺必填字段: %s" % name)
    state = _require_str(block, "state")
    if state not in B7_STATES:
        raise ValueError("state 枚举外取值: %r" % state)
    integrity = _require_str(block, "integrity")
    if integrity not in B7_INTEGRITY:
        raise ValueError("integrity 枚举外取值: %r" % integrity)
    lag_ms = _require_int(block, "lagMs")
    queue_depth = _require_int(block, "queueDepth")
    if queue_depth not in (0, 1):
        raise ValueError("queueDepth 须 ∈ {0,1}（tick 容量 1）")
    _require_int(block, "coalesced")
    _require_int(block, "annotationsEmitted")
    _require_int(block, "persistentInconsistencies")
    _require_int(block, "supportedCount")
    pid = _require_int(block, "pid")
    started_at = _require_str(block, "startedAt")
    if started_at and not _is_iso8601(started_at):
        raise ValueError("startedAt 非 ISO-8601: %r" % started_at)
    watermark = block["watermark"]
    if not isinstance(watermark, dict):
        raise ValueError("watermark 须为 object")
    for key in ("last_seq", "committed_bytes"):
        if key not in watermark:
            raise ValueError("watermark 缺必填字段: %s" % key)
        _require_int(watermark, key)

    stale = (pid == 0) or (state == "failed") or (integrity == "failed")
    return {
        "present": True,
        "integrity": integrity,
        "stale": stale,
        "state": state,
        "lagMs": lag_ms,
        "queueDepth": queue_depth,
        "pid": pid,
        "startedAt": started_at,
        "block": block,
    }


def _accepts(payload: dict) -> bool:
    try:
        validate_healthz(payload)
    except ValueError:
        return False
    return True


def _load(name: str) -> dict:
    with open(os.path.join(_FIXTURE_DIR, name), "r", encoding="utf-8") as fh:
        return json.load(fh)


class TestW5HealthzContract(unittest.TestCase):
    def test_c1_fixture_double_pass(self) -> None:
        names = ["healthz_b7_valid_full.json", "healthz_b7_valid_stale.json",
                 "healthz_b7_valid_absent.json", "healthz_b7_valid_extra_fields.json"]
        for name in names:
            with self.subTest(fixture=name):
                self.assertTrue(_accepts(_load(name)), "C1：合法 fixture 应通过: %s" % name)
        self.assertGreaterEqual(len(names), 2, "C1：双通过至少 2 例")

    def test_c1_fixture_double_reject(self) -> None:
        names = ["healthz_b7_invalid_state.json", "healthz_b7_invalid_negative_lag.json",
                 "healthz_b7_invalid_queue_depth.json", "healthz_b7_invalid_missing_watermark.json",
                 "healthz_b7_invalid_not_object.json", "healthz_b7_invalid_started_at.json"]
        for name in names:
            with self.subTest(fixture=name):
                self.assertFalse(_accepts(_load(name)), "C1：非法 fixture 应拒绝: %s" % name)
        self.assertGreaterEqual(len(names), 2, "C1：双拒绝至少 2 例")

    def test_c1_red_first_fixture_discriminates(self) -> None:
        valid = _accepts(_load("healthz_b7_valid_full.json"))
        invalid = _accepts(_load("healthz_b7_invalid_missing_watermark.json"))
        # RED：反事实断言（把合法当拒绝）必须 AssertionError —— 证明判据非恒真
        with self.assertRaises(AssertionError):
            self.assertFalse(valid)
        # GREEN：正向断言
        self.assertTrue(valid)
        self.assertFalse(invalid)

    def test_c2_add_only_absent_defaults(self) -> None:
        projection = validate_healthz(_load("healthz_b7_valid_absent.json"))
        self.assertEqual(projection, {"present": False, "integrity": "off",
                                      "stale": False, "block": None},
                         "C2：缺席 ⇒ 固定缺省投影，不补 gauge")
        # RED：把缺席当失败/当一致都必须被缺省投影反驳
        with self.assertRaises(AssertionError):
            self.assertEqual(projection["present"], True)
        with self.assertRaises(AssertionError):
            self.assertEqual(projection["integrity"], "ok")

    def test_c3_units_and_ranges(self) -> None:
        projection = validate_healthz(_load("healthz_b7_valid_full.json"))
        self.assertIsInstance(projection["lagMs"], int)
        self.assertGreaterEqual(projection["lagMs"], 0)
        self.assertIn(projection["queueDepth"], (0, 1))
        block = projection["block"]
        for key in ("coalesced", "annotationsEmitted", "persistentInconsistencies",
                    "supportedCount"):
            self.assertIsInstance(block[key], int)
            self.assertGreaterEqual(block[key], 0)
        self.assertGreaterEqual(block["watermark"]["last_seq"], 0)
        self.assertGreaterEqual(block["watermark"]["committed_bytes"], 0)
        # RED：把 queueDepth 的合法域放宽到 {0,1,2} 必须被拒绝逻辑反驳
        mutated = json.loads(json.dumps(block))
        mutated["queueDepth"] = 2
        with self.assertRaises(AssertionError):
            self.assertTrue(_accepts({"data": {"b7": mutated}}))

    def test_c4_stale_transport_rule(self) -> None:
        valid = validate_healthz(_load("healthz_b7_valid_full.json"))
        stale = validate_healthz(_load("healthz_b7_valid_stale.json"))
        self.assertFalse(valid["stale"], "C4：running/ok/pid>0 不 stale")
        self.assertTrue(stale["stale"], "C4：failed/pid=0/integrity=failed ⇒ stale")
        for key, value in (("pid", 0), ("state", "failed"), ("integrity", "failed")):
            mutated = json.loads(json.dumps(valid["block"]))
            mutated[key] = value
            self.assertTrue(validate_healthz({"data": {"b7": mutated}})["stale"],
                            "C4：%s 触发 stale" % key)
        degraded = json.loads(json.dumps(valid["block"]))
        degraded["state"] = "degraded"
        self.assertFalse(validate_healthz({"data": {"b7": degraded}})["stale"],
                         "C4：degraded 是诚实滞后，不判 stale")
        # RED：断言 stale 场景不 stale 必须失败
        with self.assertRaises(AssertionError):
            self.assertFalse(stale["stale"])

    def test_c5_opaque_counters_and_unknown_fields(self) -> None:
        projection = validate_healthz(_load("healthz_b7_valid_extra_fields.json"))
        self.assertTrue(projection["present"], "C5：未知字段必须通过（add-only 前向兼容）")
        self.assertEqual(projection["block"]["reason_code"], "R-UNVERIFIED",
                         "C5：字段原样透传，不解释取值")
        for forbidden in ("reason_code", "evidence_state", "consistent", "semantics"):
            self.assertNotIn(forbidden, projection,
                             "C5：投影不得夹带 W4 语义解释字段: %s" % forbidden)

    def test_c5_doc_has_no_reason_code_dictionary(self) -> None:
        with open(_CONTRACT, "r", encoding="utf-8") as fh:
            doc = fh.read()
        for field in REQUIRED_FIELDS:
            self.assertIn(field, doc, "C5：契约须列全字段: %s" % field)
        self.assertIn("add-only", doc)
        self.assertIn("不解释 `reason_code`", doc)
        for value in ("R-SUPPORTED", "R-CONTRADICTED", "R-UNVERIFIED", "R-NO-CLAIM"):
            self.assertNotIn(value, doc, "C5：契约不得固化 reason_code 取值: %s" % value)

    def test_self_check_fixture_corpus_present(self) -> None:
        names = sorted(os.path.basename(p) for p in
                       glob.glob(os.path.join(_FIXTURE_DIR, "healthz_b7_*.json")))
        self.assertGreaterEqual(len(names), 8, "自检：契约语料缺失（观测动作未发生）")
        for name in names:
            _load(name)
        self.assertTrue(os.path.isfile(_CONTRACT), "自检：契约文档缺席")


class TestW5HealthzBridgeWiring(unittest.TestCase):
    """W5-05 接线核验：W3B 桥 healthz `b7` 输出必须满足 W5-01 线格式契约。

    桥实现只读（owner = W3B）；本类只驱动 `b7_healthz_block()` / 真实 HTTP `/healthz`，
    用 W5 `validate_healthz` 做消费方校验（生产者 → 消费方契约回路）。
    """

    _ENV_KEYS = ("EUREKA_B7_DIR", "EUREKA_B7_LOG_DIR", "EUREKA_B7_ENGINE",
                 "EUREKA_B7_GUARD", "EUREKA_B7_WORKER_HOST")

    def setUp(self) -> None:
        self._saved = {key: os.environ.get(key) for key in self._ENV_KEYS}
        self.tmp = tempfile.mkdtemp(prefix="w5_bridge_healthz_")
        self.b7_dir = os.path.join(self.tmp, "b7")
        os.makedirs(self.b7_dir, exist_ok=True)
        self.status_path = os.path.join(self.b7_dir, bridge._b7_protocol.STATUS_FILENAME)
        os.environ["EUREKA_B7_DIR"] = self.b7_dir
        os.environ["EUREKA_B7_LOG_DIR"] = os.path.join(self.tmp, "logs")
        os.environ["EUREKA_B7_ENGINE"] = "ldr"
        os.environ["EUREKA_B7_WORKER_HOST"] = "off"
        os.environ.pop("EUREKA_B7_GUARD", None)

    def tearDown(self) -> None:
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _status(self, **overrides) -> dict:
        payload = {
            "state": "running",
            "lagMs": 321,
            "queueDepth": 1,
            "coalesced": 7,
            "annotationsEmitted": 3,
            "persistentInconsistencies": 12,
            "supportedCount": 0,
            "watermark": {"last_seq": 42, "committed_bytes": 1024},
            "integrity": "ok",
            # f37 W7 D3：健康态 fixture 的 pid 必须**存活**（healthz 新增 pid_alive 判定；
            # 原 4321 是死 pid，语义变化后必须同步，判据不放松）。
            "pid": os.getpid(),
            "startedAt": "2026-10-29T10:00:00+00:00",
        }
        payload.update(overrides)
        return payload

    def _write_status(self, payload) -> None:
        with open(self.status_path, "w", encoding="utf-8") as fh:
            if isinstance(payload, str):
                fh.write(payload)
            else:
                json.dump(payload, fh, ensure_ascii=False)

    def test_wire_block_matches_contract_and_passes_w5_validator(self) -> None:
        self._write_status(self._status())
        block = bridge.b7_healthz_block()
        for field in REQUIRED_FIELDS:
            self.assertIn(field, block, "W5-05：桥输出缺字段 %s" % field)
        projection = validate_healthz({"data": {"b7": block}})
        self.assertTrue(projection["present"])
        self.assertFalse(projection["stale"], "running/ok/pid>0 不得 stale")
        self.assertEqual(block["pid"], os.getpid(),
                         "pid 必须透传 worker PID（D3 起健康态 pid 必须存活）")
        self.assertEqual(block["lagMs"], 321)
        self.assertEqual(block["queueDepth"], 1)
        self.assertEqual(block["coalesced"], 7)
        self.assertEqual(block["annotationsEmitted"], 3)
        self.assertEqual(block["persistentInconsistencies"], 12)
        self.assertEqual(block["supportedCount"], 0)
        self.assertEqual(block["watermark"], {"last_seq": 42, "committed_bytes": 1024})
        # add-only 扩展（outbox 观测）必须被 W5 校验器接受（额外字段允许）
        self.assertIn("outboxDepth", block)
        self.assertIn("outboxError", block)
        # RED：把 pid 期望成 0（桥自身/缺省）必须失败 —— 证明透传判据非恒真
        with self.assertRaises(AssertionError):
            self.assertEqual(block["pid"], 0)

    def test_state_integrity_matrix_is_wire_valid(self) -> None:
        for state in ("idle", "running", "degraded", "failed"):
            for integrity in ("ok", "off", "failed"):
                with self.subTest(state=state, integrity=integrity):
                    self._write_status(self._status(state=state, integrity=integrity))
                    block = bridge.b7_healthz_block()
                    projection = validate_healthz({"data": {"b7": block}})
                    expected_stale = state == "failed" or integrity == "failed"
                    self.assertEqual(projection["stale"], expected_stale,
                                     "stale 派生必须与 W5 §5 一致")

    def test_persistent_inconsistencies_is_opaque_passthrough(self) -> None:
        for value in (0, 7, 12, 99):
            self._write_status(self._status(persistentInconsistencies=value,
                                            supportedCount=value))
            block = bridge.b7_healthz_block()
            self.assertEqual(block["persistentInconsistencies"], value,
                             "W5 只透传，不得重算/解释")
            self.assertEqual(block["supportedCount"], value)
            self.assertNotIn("reason_code", block,
                             "W5 线格式不夹带 W4 语义解释字段")
        # RED：断言透传值等于常量 12 必须失败（计数规则不归 W5）
        self._write_status(self._status(persistentInconsistencies=7))
        with self.assertRaises(AssertionError):
            self.assertEqual(bridge.b7_healthz_block()["persistentInconsistencies"], 12)

    def test_missing_badjson_oversized_no_cache(self) -> None:
        # 先写合法值，随后移除 → 必须 failed（不得回放上一份成功值）
        self._write_status(self._status())
        self.assertTrue(validate_healthz(
            {"data": {"b7": bridge.b7_healthz_block()}})["present"])
        os.remove(self.status_path)
        missing = bridge.b7_healthz_block()
        self._write_status("{not json")
        bad = bridge.b7_healthz_block()
        self._write_status({"state": "running",
                            "padding": "x" * (bridge.B7_STATUS_MAX_BYTES + 10)})
        oversized = bridge.b7_healthz_block()
        for label, block in (("missing", missing), ("badJson", bad),
                             ("oversized", oversized)):
            with self.subTest(case=label):
                for field in REQUIRED_FIELDS:
                    self.assertIn(field, block, "failed 块必须 11 字段齐全: %s" % field)
                projection = validate_healthz({"data": {"b7": block}})
                self.assertTrue(projection["stale"], "failed 块必须 stale")
                self.assertEqual(block["state"], "failed")
                self.assertEqual(block["integrity"], "failed")
                self.assertEqual(block["pid"], 0)
                self.assertEqual(block["startedAt"], "")

    def test_type_errors_fall_back_to_failed(self) -> None:
        cases = {
            "lag_string": self._status(lagMs="321"),
            "queue_over": self._status(queueDepth=2),
            "missing_watermark": {k: v for k, v in self._status().items()
                                  if k != "watermark"},
            "bad_state": self._status(state="consistent"),
            "bad_integrity": self._status(integrity="OK"),
            "negative_pid": self._status(pid=-1),
        }
        for label, payload in cases.items():
            with self.subTest(case=label):
                self._write_status(payload)
                block = bridge.b7_healthz_block()
                self.assertEqual(block["state"], "failed", label)
                self.assertEqual(block["integrity"], "failed", label)
                self.assertEqual(block["pid"], 0, label)
                self.assertTrue(validate_healthz({"data": {"b7": block}})["stale"])

    def test_http_healthz_200_and_failed_block(self) -> None:
        server = bridge.create_bridge_server("127.0.0.1", 0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]

        def _get_block():
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            try:
                conn.request("GET", "/healthz")
                response = conn.getresponse()
                body = response.read()
                return response.status, json.loads(body.decode("utf-8"))["data"]["b7"]
            finally:
                conn.close()

        result = {}
        try:
            self._write_status(self._status())
            result["healthy"] = _get_block()
            os.remove(self.status_path)
            result["missing"] = _get_block()
            self._write_status("{not json")
            result["bad"] = _get_block()
            self._write_status({"state": "running",
                                "padding": "x" * (bridge.B7_STATUS_MAX_BYTES + 10)})
            result["oversized"] = _get_block()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

        healthy_code, healthy_block = result["healthy"]
        self.assertEqual(healthy_code, 200)
        self.assertEqual(healthy_block["pid"], os.getpid())
        self.assertFalse(validate_healthz({"data": {"b7": healthy_block}})["stale"])
        for label, (code, block) in result.items():
            if label == "healthy":
                continue
            with self.subTest(case=label):
                self.assertEqual(code, 200, "B7 故障不得把 /healthz 升级为 5xx")
                self.assertEqual(block["state"], "failed")
                self.assertEqual(block["pid"], 0)
                self.assertTrue(validate_healthz({"data": {"b7": block}})["stale"])
        # 自检：真实 HTTP 观测动作发生（3 个失败态 + 1 个健康态）
        self.assertEqual(len(result), 4)

    def test_supported_count_absent_is_wire_default_zero(self) -> None:
        """W3-0 `STATUS_OPTIONAL_KEYS`：status 可省 supportedCount；线上块仍 11 字段。"""
        payload = self._status()
        payload.pop("supportedCount")
        self._write_status(payload)
        block = bridge.b7_healthz_block()
        self.assertEqual(block["supportedCount"], 0)
        self.assertEqual(len([f for f in REQUIRED_FIELDS if f in block]), 11)
        self.assertTrue(validate_healthz({"data": {"b7": block}})["present"])

    def test_unknown_status_fields_do_not_leak_semantics(self) -> None:
        """桥丢弃未知 status 字段（含未来 W4 字段）；W5 线格式允许额外字段但不解释。"""
        self._write_status(self._status(reason_code="R-UNVERIFIED",
                                        evidence_state="UNVERIFIED"))
        block = bridge.b7_healthz_block()
        self.assertNotIn("reason_code", block)
        self.assertNotIn("evidence_state", block)
        self.assertTrue(validate_healthz({"data": {"b7": block}})["present"])
        for token in ("R-SUPPORTED", "R-CONTRADICTED", "R-UNVERIFIED", "R-NO-CLAIM"):
            self.assertNotIn(token, json.dumps(block, ensure_ascii=False))

    def test_self_check_status_file_written_and_read(self) -> None:
        self._write_status(self._status())
        self.assertTrue(os.path.isfile(self.status_path), "自检：status 文件应存在")
        self.assertGreater(os.path.getsize(self.status_path), 0, "自检：status 非空")
        self.assertEqual(bridge.b7_healthz_block()["pid"], os.getpid(),
                         "自检：读取动作确实发生（pid 命中）")


if __name__ == "__main__":
    unittest.main(verbosity=2)
