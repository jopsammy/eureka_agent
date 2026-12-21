# -*- coding: utf-8 -*-
"""f28 I4 · 能力语义投影生产者自测（模块3 → public 契约形状）。

运行：
    ``python -m pytest modules/模块3_控制面闸门/test_capability_semantics_projection.py -q``

覆盖：
1. 投影值与机制层权威逐项一致（12 / 顺序 / 集合 / 版本 / keySource）；
2. 投影通过 ``public/schema/capability/capability_semantics.schema.json``；
3. 渲染稳定 + 写盘原子 + ``--check`` 漂移门禁；
4. 语义表被破坏时 fail-closed（拒绝生成投影）；
5. 已提交 artifact 新鲜（``--check`` 绿）。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_REPO_ROOT = os.path.dirname(_PACKAGE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门.capability_keys as keys  # noqa: E402
import 模块3_控制面闸门.capability_semantics as semantics  # noqa: E402
import 模块3_控制面闸门.capability_semantics_projection as producer  # noqa: E402

PUBLIC_SCHEMA = os.path.join(
    _REPO_ROOT, "public", "schema", "capability", "capability_semantics.schema.json"
)


class TestProjectionShape(unittest.TestCase):
    def test_matches_mechanism_authority(self):
        payload = producer.build_projection()
        items = semantics.all_capabilities()

        self.assertEqual(payload["schemaVersion"], producer.CONTRACT_SCHEMA_VERSION)
        self.assertEqual(payload["semanticVersion"], semantics.SEMANTIC_VERSION)
        self.assertEqual(payload["keySource"], semantics.KEY_SOURCE)
        self.assertEqual(payload["count"], 12)
        self.assertEqual([i["capability"] for i in payload["capabilities"]], list(keys.CAPABILITIES))
        self.assertEqual(
            {i["capability"] for i in payload["capabilities"]}, set(keys.CAPABILITIES)
        )
        for projected, source in zip(payload["capabilities"], items):
            self.assertEqual(projected["capability"], source.capability)
            self.assertEqual(projected["idempotency"], source.idempotency)
            self.assertEqual(projected["requiresTarget"], source.requires_target)
            self.assertEqual(projected["eurekaSemantic"], source.eureka_semantic)

    def test_projection_validates_against_public_schema(self):
        import jsonschema

        with open(PUBLIC_SCHEMA, "r", encoding="utf-8") as handle:
            schema = json.load(handle)
        jsonschema.Draft7Validator.check_schema(schema)
        jsonschema.Draft7Validator(schema).validate(producer.build_projection())

    def test_render_is_stable_and_ends_with_newline(self):
        payload = producer.build_projection()
        first = producer.render_projection(payload)
        second = producer.render_projection(producer.build_projection())
        self.assertEqual(first, second)
        self.assertTrue(first.endswith("\n"))
        self.assertEqual(json.loads(first), payload)


class TestWriteAndDriftGate(unittest.TestCase):
    def test_write_check_and_drift_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "projection.json")
            written = producer.write_projection(target)
            self.assertEqual(os.path.abspath(written), os.path.abspath(target))
            producer.check_projection(target)

            with open(target, "r", encoding="utf-8") as handle:
                payload = json.load(handle)
            payload["count"] = 11
            with open(target, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)

            with self.assertRaises(AssertionError):
                producer.check_projection(target)

    def test_committed_artifact_is_fresh(self):
        artifact = producer.default_projection_path()
        self.assertTrue(os.path.isfile(artifact), artifact)
        producer.check_projection(artifact)


class TestFailClosed(unittest.TestCase):
    def test_invalid_semantics_module_refuses_to_build(self):
        class BrokenSemantics:
            SEMANTIC_VERSION = "0.0.0"
            KEY_SOURCE = "broken"

            @staticmethod
            def validate_semantics():
                raise AssertionError("semantics drift")

            @staticmethod
            def all_capabilities():
                return ()

        with self.assertRaises(AssertionError):
            producer.build_projection(BrokenSemantics)

    def test_cli_check_exit_code_on_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "projection.json")
            self.assertEqual(producer.main(["--out", target]), 0)
            self.assertEqual(producer.main(["--out", target, "--check"]), 0)
            with open(target, "w", encoding="utf-8") as handle:
                handle.write("{}\n")
            self.assertNotEqual(producer.main(["--out", target, "--check"]), 0)


if __name__ == "__main__":
    unittest.main()
