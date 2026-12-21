# -*- coding: utf-8 -*-
"""URSL T2-R6 instrument self-check (the observations really happened).

A green result only counts if the observation actions really occurred:
  * new/changed tests are collected (counts > 0 and match expectations);
  * the F38 entry really saw the malformed plan and blocked it (file unchanged);
  * ``_plan_paths`` really stopped appending undeclared objects;
  * ``RecoveryPlan`` really raises for missing/overlapping legs;
  * import boundary counters are all zero;
  * the public schema manifest is byte-identical to the P2b baseline.
"""

import hashlib
import json
import subprocess
import sys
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

from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    RECOVERY_PLAN_VERSION,
    RecoveryPlan,
)
from cui.api import _plan_paths, create_control  # noqa: E402
from test_cui_ursl_p0_repair import _two_checkpoints  # noqa: E402
from test_cui_ursl_p1 import _plan_request  # noqa: E402

EVIDENCE = Path(__file__).resolve().parent
BASELINE = ROOT / "test_reports/ursl/p2b_20261105/self_check.json"
TEST_FILES = {
    "modules/模块3_控制面闸门/test_undo_semantics_p2b.py": 28,
    "modules/模块3_控制面闸门/test_undo_semantics_transport.py": 15,
    "modules/模块14_崔判官系统/tests/test_cui_ursl_p2b.py": 17,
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
    return sum(1 for line in proc.stdout.splitlines() if "::" in line)


def _malformed_request():
    runtime, c1, _c2 = _two_checkpoints()
    request = _plan_request(
        runtime,
        ["a.txt"],
        request_intent_key="t2r6-selfcheck",
        receipt_id="rcpt-t2r6-selfcheck",
        target={
            "seq": c1.seq,
            "root": c1.root,
            "coverage": "complete",
            "reason": "explicit",
        },
    )
    request["plan"]["legs"] = {"session": [], "artifact": []}
    return runtime, request


def _recovery_plan(**overrides):
    data = {
        "v": RECOVERY_PLAN_VERSION,
        "request_id": "rec-selfcheck",
        "session_id": "s1",
        "legs": {"session": ("msg_1",), "artifact": ("file_1",)},
        "target": {"seq": 1, "root": "c1", "coverage": "complete"},
        "reversible": ("msg_1",),
        "dependencies": ("file_1",),
        "out_of_scope": (),
        "expected_post_image": {},
        "capability_id": "cap:rec",
        "mode": "in_place",
        "confirmation_required": False,
        "confirmation_scope": (),
        "recovery": {"reason": "incident", "authority": "guard", "quarantine": False},
    }
    data.update(overrides)
    return RecoveryPlan(**data)


def _manifest() -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((ROOT / "public/schema/undo").glob("*.json"))
    }


def main() -> int:
    checks = {}

    counts = {path: _collect_count(path) for path in TEST_FILES}
    checks["collection"] = {
        "ok": counts == TEST_FILES,
        "counts": counts,
        "expected": TEST_FILES,
    }

    runtime, request = _malformed_request()
    before = runtime.fs.files["a.txt"]
    result = create_control(runtime).undo(request)
    after = runtime.fs.files["a.txt"]
    checks["raw_plan_blocked"] = {
        "ok": (
            result.get("status") == "blocked"
            and result.get("evidence", {}).get("reason") == "plan_legs_invalid"
            and result.get("evidence", {}).get("missing") == ["a.txt"]
            and before == b"newer-a"
            and after == b"newer-a"
        ),
        "status": result.get("status"),
        "evidence": result.get("evidence"),
        "before": before.decode("utf-8", "replace"),
        "after": after.decode("utf-8", "replace"),
    }
    runtime.close()

    plan = {
        "v": "eureka.undo.plan/1",
        "legs": {"session": [], "artifact": []},
        "reversible": ["a.txt"],
    }
    _session, artifact, ordered = _plan_paths(plan)
    checks["plan_paths_no_fallback"] = {
        "ok": artifact == [] and ordered == [] and plan["legs"]["artifact"] == [],
        "artifact": artifact,
        "ordered": ordered,
        "legs_after": plan["legs"],
    }

    def _raises(**overrides) -> bool:
        try:
            _recovery_plan(**overrides)
        except ValueError:
            return True
        return False

    checks["recovery_plan_leg_invariants"] = {
        "ok": (
            _raises(legs={"session": ("msg_1",), "artifact": ()})
            and _raises(
                legs={"session": ("msg_1", "file_1"), "artifact": ("file_1",)}
            )
            and not _raises()
        ),
        "missing_leg_raises": _raises(legs={"session": ("msg_1",), "artifact": ()}),
        "overlap_raises": _raises(
            legs={"session": ("msg_1", "file_1"), "artifact": ("file_1",)}
        ),
        "valid_constructs": not _raises(),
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

    current = _manifest()
    baseline = {}
    if BASELINE.exists():
        baseline = json.loads(BASELINE.read_text(encoding="utf-8")).get("checks", {}).get(
            "public_schema_manifest", {}
        ).get("files", {})
    checks["public_schema_unchanged"] = {
        "ok": bool(baseline) and current == baseline,
        "files": current,
        "baseline": str(BASELINE.relative_to(ROOT)),
        "note": "read-only; T2-R6 未写 public/",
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
                "checks": {
                    name: {"ok": item["ok"]} for name, item in checks.items()
                },
            },
            ensure_ascii=False,
        )
    )
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
