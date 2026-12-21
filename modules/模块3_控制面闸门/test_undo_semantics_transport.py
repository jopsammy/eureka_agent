# -*- coding: utf-8 -*-
"""URSL V-URSL-3 · 混合传输 loopback 契约测试。

运行：
    ``python -m pytest modules/模块3_控制面闸门/test_undo_semantics_transport.py -q``

覆盖：
- ``ExecutionRequest`` 统一信封（plan / request_intent_key / undo_key / receipt_id）；
- in-process / HTTP / IPC 三种 transport 结果等值；
- 非法信封在 transport 边界被拒（不进入语义）；
- plan 通过 ``public/schema/undo/undo_plan.schema.json`` 校验（只读）；
- F38 与 module3 的 import 边界（静态扫描）。
"""

import json
import os
import sys
import unittest
from pathlib import Path

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _path in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from _undo_semantics_test_support import (  # noqa: E402
    change,
    compile_plan,
    cp,
    intent,
    view,
)
from 模块3_控制面闸门.undo_semantics import UndoPlan  # noqa: E402
from 模块3_控制面闸门.undo_semantics.transport import (  # noqa: E402
    ExecutionRequest,
    ExecutionResult,
    HttpPlanTransport,
    HttpTransportServer,
    InProcessTransport,
    IpcPlanTransport,
    IpcTransportServer,
    TransportError,
)

_REPO_ROOT = Path(_MODULE_ROOT).resolve().parents[1]


def _plan():
    view_obj = view(
        checkpoints=[cp(1, "c1", covered=["file"])],
        changes=[
            change(
                5,
                "x5",
                "file",
                capability="part.update",
                leg="artifact",
                action_id="act1",
                post_image="sha:new",
            )
        ],
    )
    plan = compile_plan(intent(), view_obj)
    assert isinstance(plan, UndoPlan)
    return plan


def _request():
    plan = _plan()
    return plan, plan.to_execution_request(receipt_id="rcpt-loopback")


def _fake_executor(request):
    plan = request["plan"]
    target = plan["target"]
    return {
        "v": "cui.undo.execution/1",
        "profile": "undo",
        "request_id": plan["request_id"],
        "session_id": plan["session_id"],
        "target": {
            "seq": target["seq"],
            "root": target["root"],
            "coverage": target["coverage"],
        },
        "applied": list(plan["reversible"]),
        "conflict": [],
        "skipped": [],
        "legs": {
            "session": {"applied": [], "conflict": [], "skipped": [], "status": "ok"},
            "artifact": {
                "applied": list(plan["reversible"]),
                "conflict": [],
                "skipped": [],
                "status": "ok",
            },
        },
        "coverage": "complete",
        "status": "applied",
        "request_intent_key": request["request_intent_key"],
        "undo_key": request["undo_key"],
        "receipt_id": request["receipt_id"],
        "ts": "2026-11-05T00:00:01+00:00",
    }


class ExecutionRequestContractTests(unittest.TestCase):
    def test_unified_fields_are_required(self):
        plan, request = _request()
        parsed = ExecutionRequest.from_mapping(request)
        self.assertEqual(parsed.request_intent_key, request["request_intent_key"])
        self.assertEqual(parsed.undo_key, request["undo_key"])
        self.assertEqual(parsed.receipt_id, "rcpt-loopback")
        self.assertEqual(parsed.plan["v"], "eureka.undo.plan/1")
        self.assertEqual(parsed.to_mapping(), request)
        self.assertTrue(plan.to_execution_request(receipt_id="x")["session_ops"] is not None)

    def test_missing_receipt_id_is_rejected(self):
        _, request = _request()
        broken = dict(request)
        broken.pop("receipt_id")
        with self.assertRaises(TransportError):
            ExecutionRequest.from_mapping(broken)

    def test_plan_legs_must_cover_required_objects(self):
        _, request = _request()
        broken = json.loads(json.dumps(request))
        broken["plan"]["legs"] = {"session": [], "artifact": []}
        with self.assertRaises(TransportError):
            ExecutionRequest.from_mapping(broken)

    def test_incomplete_plan_is_rejected(self):
        _, request = _request()
        broken = json.loads(json.dumps(request))
        broken["plan"].pop("reversible")
        with self.assertRaises(TransportError):
            ExecutionRequest.from_mapping(broken)

    def test_unknown_plan_field_is_rejected(self):
        _, request = _request()
        broken = json.loads(json.dumps(request))
        broken["plan"]["unknown_field"] = True
        with self.assertRaises(TransportError):
            ExecutionRequest.from_mapping(broken)

    def test_uncompiled_intent_is_rejected(self):
        with self.assertRaises(TransportError):
            ExecutionRequest.from_mapping(
                {
                    "v": "eureka.undo.intent/1",
                    "request_intent_key": "k",
                    "undo_key": "u",
                    "receipt_id": "r",
                }
            )

    def test_plan_validates_against_public_schema(self):
        plan = _plan()
        schema_path = _REPO_ROOT / "public" / "schema" / "undo" / "undo_plan.schema.json"
        if not schema_path.exists():
            self.skipTest("public undo_plan schema not present")
        from jsonschema import Draft7Validator

        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft7Validator(schema).validate(plan.to_dict())

    def test_transport_required_fields_match_public_schema(self):
        schema_path = _REPO_ROOT / "public" / "schema" / "undo" / "undo_plan.schema.json"
        if not schema_path.exists():
            self.skipTest("public undo_plan schema not present")
        from 模块3_控制面闸门.undo_semantics.transport import _PLAN_REQUIRED

        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(set(_PLAN_REQUIRED), set(schema["required"]))


class LoopbackTransportTests(unittest.TestCase):
    def test_inprocess_matches_direct_executor(self):
        _, request = _request()
        expected = _fake_executor(request)
        transport = InProcessTransport(_fake_executor)
        result = transport.execute(request)
        self.assertEqual(result, expected)
        self.assertEqual(result["receipt_id"], request["receipt_id"])
        ExecutionResult.from_mapping(result)

    def test_http_loopback_matches_inprocess(self):
        _, request = _request()
        expected = InProcessTransport(_fake_executor).execute(request)
        with HttpTransportServer(_fake_executor) as server:
            result = HttpPlanTransport(server.endpoint).execute(request)
        self.assertEqual(result, expected)

    def test_http_rejects_malformed_envelope(self):
        from urllib.error import HTTPError
        from urllib.request import Request, urlopen

        with HttpTransportServer(_fake_executor) as server:
            bad = Request(
                server.endpoint,
                data=b'{"not":"a request"}',
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(HTTPError) as ctx:
                urlopen(bad, timeout=5.0)
            self.assertEqual(ctx.exception.code, 400)

    def test_ipc_loopback_matches_inprocess(self):
        _, request = _request()
        expected = InProcessTransport(_fake_executor).execute(request)
        with IpcTransportServer(_fake_executor) as server:
            host, port = server.address
            result = IpcPlanTransport(host, port).execute(request)
        self.assertEqual(result, expected)

    def test_transport_does_not_add_or_drop_envelope_fields(self):
        _, request = _request()
        result = InProcessTransport(_fake_executor).execute(request)
        self.assertEqual(set(result), set(_fake_executor(request)))
        self.assertEqual(result["request_intent_key"], request["request_intent_key"])
        self.assertEqual(result["undo_key"], request["undo_key"])


class ImportBoundaryTests(unittest.TestCase):
    def test_module3_transport_does_not_import_cui(self):
        source = (
            Path(_MODULE_ROOT) / "undo_semantics" / "transport.py"
        ).read_text(encoding="utf-8")
        self.assertNotIn("import cui", source)
        self.assertNotIn("from cui", source)

    def test_f38_does_not_import_undo_semantics(self):
        cui_root = _REPO_ROOT / "modules" / "模块14_崔判官系统" / "cui"
        for path in cui_root.rglob("*.py"):
            if "__pycache__" in str(path):
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            self.assertNotIn("undo_semantics", text, msg=str(path))


if __name__ == "__main__":
    unittest.main()
