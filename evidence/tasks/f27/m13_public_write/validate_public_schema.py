"""M13 public schema 1.1.0 local verification (2026-10-23).

Checks the written public schema against the M13 decision package:
- JSON parse + Draft-07 meta-schema
- TerminalRecord field set / allOf semantic matrix
- request/result optional compatibility
- selected fixture positive/negative records
Outputs a machine-readable evidence JSON. No network, no writes outside this dir.
"""
import json
import hashlib
from datetime import datetime
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
SCHEMA = ROOT / "public/schema/subagent/subagent_cluster_actions.schema.json"
CHANGELOG = ROOT / "public/schema/subagent/CHANGELOG.md"
FIXTURES = ROOT / "test_reports/f27/v10_3_contract/m13/fixtures.json"
OUT = Path(__file__).with_name("validate_public_schema.json")

from jsonschema import Draft7Validator

checks = []
def check(name, ok, detail=None):
    checks.append({"name": name, "ok": bool(ok), "detail": detail})
    print(("[ OK ] " if ok else "[FAIL] ") + name + ((" | " + str(detail)) if detail else ""))

raw = SCHEMA.read_bytes()
schema = json.loads(raw)
check("schema JSON parses", True, {"bytes": len(raw), "md5": hashlib.md5(raw).hexdigest()})
Draft7Validator.check_schema(schema)
check("Draft-07 meta-schema", True)

defs = schema["definitions"]
record = defs["TerminalRecord"]
required = set(record["required"])
props = set(record["properties"])
expected_required = {"frameId", "idempotencyKey", "targetSessionId", "parentSessionId", "scope",
                     "affected", "actor", "state", "cause", "requestedAt", "confirmedAt", "evidence"}
expected_optional = {"note", "tags", "reasonCode"}
check("TerminalRecord 15 public fields", props == expected_required | expected_optional,
      {"required": sorted(required), "props": sorted(props)})
check("TerminalRecord required = 12", required == expected_required, sorted(required - expected_required))

validator = Draft7Validator({"definitions": defs, "$ref": "#/definitions/TerminalRecord"})

def rec(**over):
    base = {
        "frameId": "trm_0001",
        "idempotencyKey": "term:ses_child_a:req_0001",
        "targetSessionId": "ses_child_a",
        "parentSessionId": "ses_root",
        "scope": "subtree",
        "affected": ["ses_child_b", "ses_child_c"],
        "actor": "human",
        "state": "cancelled",
        "cause": "human_terminated",
        "requestedAt": "2026-10-23T09:00:00Z",
        "confirmedAt": "2026-10-23T09:00:02Z",
        "evidence": [
            {"kind": "action_receipt", "id": "act_0001", "source": "main", "at": "2026-10-23T09:00:01Z"},
            {"kind": "idle_confirm", "id": "idle_0001", "source": "kernel", "at": "2026-10-23T09:00:02Z"},
        ],
    }
    base.update(over)
    return base

cases = [
    ("human cancelled + note/tags/reasonCode", rec(note="方向偏离，先停", tags=["drift"], reasonCode="direction_drift"), True),
    ("guard failed timeout", rec(actor="guard", state="failed", cause="timeout"), True),
    ("system failed failed", rec(actor="system", state="failed", cause="failed"), True),
    ("subagent cancelled arbitrated", rec(actor="subagent", state="cancelled", cause="arbitrated"), True),
    ("guard + human_terminated rejected", rec(actor="guard", state="cancelled", cause="human_terminated"), False),
    ("system + human_terminated rejected", rec(actor="system", state="cancelled", cause="human_terminated"), False),
    ("subagent failed rejected", rec(actor="subagent", state="failed", cause="arbitrated"), False),
    ("missing confirmedAt rejected", {k: v for k, v in rec().items() if k != "confirmedAt"}, False),
    ("evidence < 2 rejected", rec(evidence=[{"kind": "action_receipt", "id": "a", "source": "main", "at": "t"}]), False),
    ("cause completed rejected", rec(cause="completed"), False),
]
for name, payload, expected in cases:
    actual = validator.is_valid(payload)
    check(name, actual is expected, {"actual": actual, "expected": expected})

request_schema = defs["ClusterTerminateRequest"]
rv = Draft7Validator({"definitions": defs, "$ref": "#/definitions/ClusterTerminateRequest"})
old_req = {"sessionId": "ses_child_a", "scope": "node"}
new_req = {"sessionId": "ses_child_a", "scope": "node", "actorSessionId": "ses_root",
           "idempotencyKey": "term:1", "note": "停", "tags": ["drift"], "reasonCode": "human_note"}
check("request old 1.0.0 payload remains valid", rv.is_valid(old_req))
check("request new optional fields valid", rv.is_valid(new_req))
check("request extra field rejected", not rv.is_valid({**old_req, "unexpected": 1}))

result_schema = defs["ClusterTerminateResult"]
resv = Draft7Validator({"definitions": defs, "$ref": "#/definitions/ClusterTerminateResult"})
old_res = {"ok": True, "state": "cancelled", "scope": "node"}
new_res = {**old_res, "record": rec()}
check("result old 1.0.0 payload remains valid", resv.is_valid(old_res))
check("result record optional and valid", resv.is_valid(new_res))
check("result record is not required", "record" not in result_schema.get("required", []))

legacy_req = Draft7Validator({"definitions": defs, "$ref": "#/definitions/ClusterParentMessageRequest"})
check("legacy parent-message payload remains valid",
      legacy_req.is_valid({"parentSessionId": "ses_root", "text": "hi", "actorSessionId": "ses_child_a"}))

fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))["fixtures"]
by_id = {f["id"]: f for f in fixtures}
for fid, expected in [
    ("F-CORE-C2-FULL-RECORD-01", True),
    ("F-CORE-C2-MINIMAL-RECORD-01", True),
    ("F-CORE-C2-NOTE-TAGS-REASON-01", True),
    ("F-CORE-C2-HUMAN-CANCELLED-01", True),
    ("F-CORE-C2-NON-HUMAN-BOUNDARY-01", True),
    ("F-CORE-C2-SYSTEM-FAILED-01", True),
    ("F-CORE-C2-SUBAGENT-CANCELLED-ARBITRATED-01", True),
    ("F-CORE-C2-GUARD-HUMAN-TERMINATED-NEG-01", False),
    ("F-CORE-C2-MISSING-REQUIRED-NEG-01", False),
    ("F-CORE-C2-SUBAGENT-FAILED-NEG-01", False),
    ("F-CORE-C2-EVIDENCE-LT2-NEG-01", False),
    ("F-CORE-C2-HUMAN-ABORTED-NEG-01", False),
    ("F-CORE-C2-REASON-LEGACY-NEG-01", False),
]:
    f = by_id.get(fid)
    if f is None or "record" not in f.get("input", {}):
        check("fixture " + fid, False, "missing fixture/input.record")
        continue
    payload = dict(f["input"]["record"])
    legacy = f["input"].get("legacyFields")
    if legacy:
        payload.update(legacy)
    actual = validator.is_valid(payload)
    check("fixture " + fid, actual is expected, {"actual": actual, "expected": expected})

changelog = CHANGELOG.read_text(encoding="utf-8")
check("CHANGELOG has 1.1.0 M13 entry", "1.0.0 → 1.1.0（MINOR，M13 终止记录）" in changelog)
check("CHANGELOG keeps legacy 2.0.0 plan", "2.0.0 MAJOR 删除" in changelog)

failed = [c for c in checks if not c["ok"]]
result = {
    "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "schema": str(SCHEMA),
    "md5": hashlib.md5(raw).hexdigest(),
    "bytes": len(raw),
    "checks": checks,
    "failed": failed,
    "result": "PASS" if not failed else "FAIL",
}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print("checks=%d failed=%d result=%s" % (len(checks), len(failed), result["result"]))
raise SystemExit(0 if not failed else 1)
