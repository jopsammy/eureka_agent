# -*- coding: utf-8 -*-
"""URSL P2b / V-URSL-3 instrument self-check (observability actually happened).

A green result only counts if the observation actions really occurred:
  * test collection > 0 for every new test file;
  * HTTP endpoint really served /healthz and /undo/execute;
  * IPC endpoint really served a frame;
  * the plan really validated against public/schema/undo/undo_plan.schema.json;
  * import boundary counters are all zero;
  * public schema manifest is recorded (read-only proof).
"""

import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for rel in (
    "modules",
    "modules/模块3_控制面闸门",
    "modules/模块14_崔判官系统",
    "modules/模块14_崔判官系统/tests",
):
    path = str(ROOT / rel)
    if path not in sys.path:
        sys.path.insert(0, path)

from _undo_semantics_test_support import (  # noqa: E402
    change,
    compile_plan,
    cp,
    intent,
    view,
)
from 模块3_控制面闸门.undo_semantics import UndoPlan  # noqa: E402
from 模块3_控制面闸门.undo_semantics.transport import (  # noqa: E402
    HttpPlanTransport,
    HttpTransportServer,
    IpcPlanTransport,
    IpcTransportServer,
)

EVIDENCE = Path(__file__).resolve().parent
TEST_FILES = [
    "modules/模块3_控制面闸门/test_undo_semantics_p2b.py",
    "modules/模块3_控制面闸门/test_undo_semantics_transport.py",
    "modules/模块14_崔判官系统/tests/test_cui_ursl_p2b.py",
]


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


def _executor(request):
    plan = request["plan"]
    target = plan["target"]
    return {
        "v": "cui.undo.execution/1",
        "profile": "undo",
        "request_id": plan["request_id"],
        "session_id": plan["session_id"],
        "target": dict(target),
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


def _collect_count(path: str) -> int:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(ROOT / path), "-q", "--collect-only"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    count = 0
    for line in proc.stdout.splitlines():
        if "::" in line:
            count += 1
    return count


def main() -> int:
    checks = {}

    counts = {path: _collect_count(path) for path in TEST_FILES}
    checks["collection"] = {
        "ok": all(value > 0 for value in counts.values()),
        "counts": counts,
    }

    request = _plan().to_execution_request(receipt_id="rcpt-selfcheck")
    with HttpTransportServer(_executor) as server:
        health = json.loads(
            urllib.request.urlopen(
                server.endpoint.replace("/undo/execute", "/healthz"), timeout=5.0
            ).read()
        )
        http_result = HttpPlanTransport(server.endpoint).execute(request)
    checks["http_observation"] = {
        "ok": health.get("status") == "ok"
        and http_result.get("receipt_id") == request["receipt_id"],
        "health": health,
        "receipt_id": http_result.get("receipt_id"),
    }

    with IpcTransportServer(_executor) as server:
        host, port = server.address
        ipc_result = IpcPlanTransport(host, port).execute(request)
    checks["ipc_observation"] = {
        "ok": ipc_result.get("receipt_id") == request["receipt_id"],
        "receipt_id": ipc_result.get("receipt_id"),
        "address": [host, port],
    }

    schema_path = ROOT / "public" / "schema" / "undo" / "undo_plan.schema.json"
    schema_ok = False
    if schema_path.exists():
        from jsonschema import Draft7Validator

        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft7Validator(schema).validate(_plan().to_dict())
        schema_ok = True
    checks["public_schema_validation"] = {
        "ok": schema_ok,
        "path": str(schema_path.relative_to(ROOT)),
    }

    boundary = subprocess.run(
        [
            sys.executable,
            str(ROOT / "modules/模块14_崔判官系统/cui/tools/check_imports.py"),
            "--json",
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    try:
        boundary_payload = json.loads(boundary.stdout)
    except json.JSONDecodeError:
        boundary_payload = {"ok": False, "stdout": boundary.stdout, "stderr": boundary.stderr}
    checks["import_boundary"] = {
        "ok": bool(boundary_payload.get("ok")),
        "payload": boundary_payload,
    }

    manifest = {}
    for path in sorted((ROOT / "public" / "schema" / "undo").glob("*.json")):
        manifest[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    checks["public_schema_manifest"] = {
        "ok": len(manifest) == 10,
        "files": manifest,
        "note": "read-only; P2b 未写 public/",
    }

    payload = {
        "generated_at": "2026-11-05",
        "checks": checks,
        "pass": all(item["ok"] for item in checks.values()),
    }
    (EVIDENCE / "self_check.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    print(
        json.dumps(
            {
                "pass": payload["pass"],
                "checks": {name: item["ok"] for name, item in checks.items()},
            },
            ensure_ascii=False,
        )
    )
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
