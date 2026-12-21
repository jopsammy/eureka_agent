# -*- coding: utf-8 -*-
"""f28 I4 · 桥层能力语义契约消费者自测（模块0 只读 public 契约）。

运行：
    ``python -m pytest modules/模块0_核适配层/test_f28_capability_semantics_consumer.py -q``

覆盖：
1. 子进程导入生产桥**不加载** ``模块3_控制面闸门.capability_semantics``；
2. 生产者 artifact → 消费者 schema 校验 → 读回一致（回路）；
3. 消费者 schema 正/反例 + 跨字段守卫（count / 唯一 id / 幂等分类等）；
4. mtime 缓存 + 深拷贝（端点热路径不重复跑校验器、调用方不可改缓存）；
5. ``GET /api/capability/semantics`` 真实 HTTP：200 / 12 / schemaVersion=1.0.0；
6. 红先证：关闭跨字段守卫后反例不再被拒（证明守卫有区分力）。
"""

from __future__ import annotations

import copy
import inspect
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from unittest import mock

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_REPO_ROOT = os.path.dirname(_PACKAGE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_capability_semantics_consumer as consumer  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

PUBLIC_SCHEMA = os.path.join(
    _REPO_ROOT, "public", "schema", "capability", "capability_semantics.schema.json"
)


def _matching_route(method: str, path: str):
    for pattern, route_method, handler in bridge._BridgeHandler._ROUTES:
        if route_method == method and pattern.match(path):
            return handler
    return None


def _base_payload():
    return consumer.load_projection()


class TestNoModule3Import(unittest.TestCase):
    def test_bridge_source_has_no_module3_capability_semantics_import(self):
        source = inspect.getsource(bridge)
        self.assertNotIn(
            "from 模块3_控制面闸门 import capability_semantics", source
        )
        self.assertIn("u0_capability_semantics_consumer", source)

    def test_consumer_source_does_not_import_module3(self):
        source = inspect.getsource(consumer)
        self.assertNotIn("import 模块3_控制面闸门", source)
        self.assertNotIn("from 模块3_控制面闸门", source)

    def test_fresh_subprocess_bridge_import_does_not_load_module3_semantics(self):
        code = r"""
import json
import sys
sys.path.insert(0, r"%(modules_dir)s")
import 模块0_核适配层.u0_http_bridge as bridge
loaded = "模块3_控制面闸门.capability_semantics" in sys.modules
payload = bridge.CAPABILITY_SEMANTICS
print(json.dumps({
    "module3_loaded": loaded,
    "count": payload["count"],
    "schemaVersion": payload["schemaVersion"],
    "semanticVersion": payload["semanticVersion"],
    "ids": [item["capability"] for item in payload["capabilities"]],
}, ensure_ascii=False))
""" % {"modules_dir": _PACKAGE_ROOT.replace("\\", "\\\\")}
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=_REPO_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertFalse(result["module3_loaded"])
        self.assertEqual(result["count"], 12)
        self.assertEqual(result["schemaVersion"], consumer.SUPPORTED_SCHEMA_VERSION)
        self.assertEqual(result["semanticVersion"], "1.1.0")
        self.assertEqual(len(result["ids"]), 12)


class TestProducerConsumerRoundtrip(unittest.TestCase):
    def test_artifact_roundtrip(self):
        payload = consumer.load_projection()
        self.assertEqual(payload, bridge.CAPABILITY_SEMANTICS)
        self.assertEqual(payload["count"], 12)
        self.assertEqual(payload["schemaVersion"], "1.0.0")

    def test_producer_write_consumer_read(self):
        import 模块3_控制面闸门.capability_semantics_projection as producer

        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "projection.json")
            producer.write_projection(target)
            loaded = consumer.load_projection(path=target, schema_file=PUBLIC_SCHEMA)
            self.assertEqual(loaded, producer.build_projection())
            self.assertEqual(loaded["capabilities"], producer.build_projection()["capabilities"])


class TestSchemaAndSemanticGuards(unittest.TestCase):
    def _expect_reject(self, payload, pointer_fragment):
        with self.assertRaises(consumer.CapabilitySemanticsContractError) as ctx:
            consumer.validate_payload(payload)
        self.assertIn(pointer_fragment, ctx.exception.pointer, str(ctx.exception))
        return ctx.exception

    def test_positive_fixture_passes(self):
        consumer.validate_payload(_base_payload())

    def test_missing_required_schema_version(self):
        payload = _base_payload()
        payload.pop("schemaVersion")
        self._expect_reject(payload, "schemaVersion")

    def test_root_extra_field_rejected(self):
        payload = _base_payload()
        payload["unexpected"] = True
        self._expect_reject(payload, "unexpected")

    def test_bad_idempotency_rejected(self):
        payload = _base_payload()
        payload["capabilities"][0]["idempotency"] = "sometimes"
        self._expect_reject(payload, "/capabilities/0/idempotency")

    def test_requires_target_must_be_boolean(self):
        payload = _base_payload()
        payload["capabilities"][0]["requiresTarget"] = "yes"
        self._expect_reject(payload, "/capabilities/0/requiresTarget")

    def test_empty_eureka_semantic_rejected(self):
        payload = _base_payload()
        payload["capabilities"][0]["eurekaSemantic"] = "   "
        self._expect_reject(payload, "/capabilities/0/eurekaSemantic")

    def test_eleven_capabilities_rejected(self):
        payload = _base_payload()
        payload["capabilities"] = payload["capabilities"][:11]
        payload["count"] = 11
        self._expect_reject(payload, "/capabilities")

    def test_count_mismatch_rejected(self):
        payload = _base_payload()
        payload["count"] = 11
        self._expect_reject(payload, "/count")

    def test_duplicate_capability_id_different_text_rejected(self):
        payload = _base_payload()
        payload["capabilities"][1] = copy.deepcopy(payload["capabilities"][0])
        payload["capabilities"][1]["eurekaSemantic"] = "same id, different text"
        self._expect_reject(payload, "/capabilities/1/capability")

    def test_top_level_must_be_object(self):
        with self.assertRaises(consumer.CapabilitySemanticsContractError):
            consumer.validate_payload([])


class TestCacheAndFailClosed(unittest.TestCase):
    def test_deep_copy_and_mtime_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "projection.json")
            import 模块3_控制面闸门.capability_semantics_projection as producer

            producer.write_projection(target)
            first = consumer.get_projection(path=target, schema_file=PUBLIC_SCHEMA)
            first["count"] = 999
            first["capabilities"].clear()
            again = consumer.get_projection(path=target, schema_file=PUBLIC_SCHEMA)
            self.assertEqual(again["count"], 12)
            self.assertEqual(len(again["capabilities"]), 12)

            payload = producer.build_projection()
            payload["capabilities"][0]["eurekaSemantic"] = "mutated for cache test"
            with open(target, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
            stat = os.stat(target)
            os.utime(target, ns=(stat.st_atime_ns + 2_000_000_000, stat.st_mtime_ns + 2_000_000_000))
            reloaded = consumer.get_projection(path=target, schema_file=PUBLIC_SCHEMA)
            self.assertEqual(
                reloaded["capabilities"][0]["eurekaSemantic"], "mutated for cache test"
            )

    def test_missing_projection_fails_closed(self):
        missing = os.path.join(tempfile.gettempdir(), "definitely-missing-cap-sem.json")
        with self.assertRaises(consumer.CapabilitySemanticsContractError):
            consumer.load_projection(path=missing, schema_file=PUBLIC_SCHEMA)
        consumer.clear_cache()
        with self.assertRaises(consumer.CapabilitySemanticsContractError):
            consumer.get_projection(path=missing, schema_file=PUBLIC_SCHEMA)

    def test_missing_schema_fails_closed(self):
        with self.assertRaises(consumer.CapabilitySemanticsContractError):
            consumer.load_schema(os.path.join(tempfile.gettempdir(), "missing-schema.json"))


class TestRouteAndHttp(unittest.TestCase):
    def test_route_registered(self):
        self.assertEqual(
            _matching_route("GET", "/api/capability/semantics"),
            "_handle_capability_semantics",
        )
        self.assertEqual(
            _matching_route("POST", "/api/session/s1/fork"), "_handle_session_fork"
        )

    def test_handler_returns_projection(self):
        handler = object.__new__(bridge._BridgeHandler)
        captured = []
        handler._send_success = lambda result: captured.append(result)  # type: ignore[attr-defined]
        handler._handle_capability_semantics({})
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0], bridge.CAPABILITY_SEMANTICS)
        self.assertEqual(captured[0]["schemaVersion"], "1.0.0")

    def test_real_http_endpoint_200_12_1_0_0(self):
        server = bridge.create_bridge_server("127.0.0.1", 0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = "http://127.0.0.1:%d/api/capability/semantics" % server.server_address[1]
        try:
            with urllib.request.urlopen(url, timeout=10) as response:
                self.assertEqual(response.status, 200)
                body = json.loads(response.read().decode("utf-8"))
            payload = body["data"]
            self.assertEqual(payload["count"], 12)
            self.assertEqual(payload["schemaVersion"], "1.0.0")
            self.assertEqual(payload["semanticVersion"], "1.1.0")
            self.assertEqual(len(payload["capabilities"]), 12)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


class TestRedFirst(unittest.TestCase):
    """两跑制：反事实（关守卫）必须不拒；正向（开守卫）必须拒。"""

    def test_count_guard_has_discriminating_power(self):
        payload = _base_payload()
        payload["count"] = 11
        accepted = consumer.validate_payload(payload, enforce_semantic_guards=False)
        self.assertEqual(accepted["count"], 11)  # RED: guard off -> no rejection
        with self.assertRaises(consumer.CapabilitySemanticsContractError):
            consumer.validate_payload(payload)  # GREEN: guard on -> rejection

    def test_duplicate_guard_has_discriminating_power(self):
        payload = _base_payload()
        payload["capabilities"][1] = copy.deepcopy(payload["capabilities"][0])
        payload["capabilities"][1]["eurekaSemantic"] = "same id, different text"
        consumer.validate_payload(payload, enforce_semantic_guards=False)
        with self.assertRaises(consumer.CapabilitySemanticsContractError):
            consumer.validate_payload(payload)


if __name__ == "__main__":
    unittest.main()
