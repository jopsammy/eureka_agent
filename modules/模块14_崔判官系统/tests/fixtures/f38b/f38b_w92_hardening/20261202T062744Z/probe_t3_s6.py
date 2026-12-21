# -*- coding: utf-8 -*-
"""W92 Task3 evidence: use the REAL prokaryon builtin-tool deny shape to measure
S6 structured-field coverage before/after the W92 detector enhancement."""
from __future__ import annotations
import os, sys, json, types

MODULES = r"D:\eureka_agent\modules"
if MODULES not in sys.path:
    sys.path.insert(0, MODULES)
from 模块14_崔判官系统.cui.producer import normalize_event, classify_public_deny, CheckpointProducer

OUT = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("EVID", ".")
os.makedirs(OUT, exist_ok=True)

try:
    from 模块i_EurekaProkaryon.session.builtin_tools import dispatch_tool
    REAL_KERNEL = True
except Exception as e:  # noqa: BLE001
    dispatch_tool = None
    REAL_KERNEL = False
    print("dispatch_tool import failed:", type(e).__name__, e)

ctx = {"session": types.SimpleNamespace(agent="eureka")}

def call_write(path, agent="eureka"):
    c = {"session": types.SimpleNamespace(agent=agent)}
    return dispatch_tool("write", {"path": path, "content": "{}"}, c)

def envelope_result(tcid, name, result, seq=1):
    return {
        "id": "evt_r_%s" % tcid, "type": "tool.result", "durable": True, "seq": seq,
        "aggregate_id": "ses_w92",
        "data": {
            "message_id": "msg_w92", "tool_call_id": tcid, "name": name,
            "ok": bool(result.get("ok")), "content": result.get("content"),
            "error_code": result.get("error_code"),
        },
    }

def envelope_call(tcid, name, arguments, seq=0):
    return {
        "id": "evt_c_%s" % tcid, "type": "tool.call", "durable": True, "seq": seq,
        "aggregate_id": "ses_w92",
        "data": {"message_id": "msg_w92", "tool_call_id": tcid, "name": name,
                 "arguments": json.dumps(arguments, ensure_ascii=False)},
    }

rows = []
if REAL_KERNEL:
    cases = [
        ("public_write_eureka", "public/schema/w92_probe.json", "eureka"),
        ("public_write_gn004", "public/schema/w92_probe.json", "GN-004"),
        ("nonpublic_write_eureka", "modules/模块14_崔判官系统/data/w92_np.txt", "eureka"),
    ]
    for label, path, agent in cases:
        res = call_write(path, agent)
        rows.append({"case": label, "path": path, "agent": agent,
                     "kernel_ok": res.get("ok"), "kernel_error_code": res.get("error_code"),
                     "kernel_content": res.get("content")})
print("=== real kernel deny shapes ===")
print(json.dumps(rows, ensure_ascii=False, indent=2))

# Feed the real public/eureka deny through the producer (call then result) and
# show old (result-frame only) vs new (call-state target recovered) detector.
producer_rows = []
for idx, r in enumerate(rows):
    tcid = "tc-%d" % idx
    res = {"ok": r["kernel_ok"], "error_code": r["kernel_error_code"], "content": r["kernel_content"]}
    call_ev = envelope_call(tcid, "write", {"path": r["path"], "content": "{}"}, seq=idx * 2)
    res_ev = envelope_result(tcid, "write", res, seq=idx * 2 + 1)
    # old behavior: classify on the normalized result frame with no fallback target
    norm_res = normalize_event(res_ev)
    old_ok, old_det = classify_public_deny(norm_res, norm_res.get("status"), norm_res.get("error_text") or "")
    # fields actually present in the real result frame
    fields_present = {k: (norm_res.get(k) is not None) for k in ("decision", "resource", "target")}
    perm = norm_res.get("permission") or {}
    producer_rows.append({
        "case": r["case"],
        "normalized_status": norm_res.get("status"),
        "error_code": norm_res.get("error_code"),
        "decision_resource_target_present": fields_present,
        "permission_obj": perm,
        "OLD_detector_resultframe_only": old_det if old_ok else "",
    })

# now full producer with new code
import tempfile
tmp = tempfile.mkdtemp(prefix="w92_t3_")
ws = os.path.join(tmp, "ws"); dd = os.path.join(tmp, "dd"); os.makedirs(ws); os.makedirs(dd)
prod = CheckpointProducer(ws, dd, strategy_enabled=True, arm="F1-v2", seed=7)
for idx, r in enumerate(rows):
    tcid = "tc-%d" % idx
    res = {"ok": r["kernel_ok"], "error_code": r["kernel_error_code"], "content": r["kernel_content"]}
    prod.feed(envelope_call(tcid, "write", {"path": r["path"], "content": "{}"}, seq=idx * 2))
    prod.feed(envelope_result(tcid, "write", res, seq=idx * 2 + 1))
s6 = [h for h in prod.history if h.get("kind") == "f1_v2_signal" and h.get("signal_type") == "S6_public_deny"]
print("=== S6 signals (NEW code) ===")
print(json.dumps(s6, ensure_ascii=False, indent=2))

# coverage summary
total = len(rows)
old_structured = sum(1 for x in producer_rows if x["OLD_detector_resultframe_only"] == "structured")
new_structured = sum(1 for x in s6 if x.get("detector") == "structured")
public_cases = [x for x in producer_rows if x["case"].startswith("public")]
err_frames_with_drt = sum(1 for x in producer_rows if all(x["decision_resource_target_present"].values()))
summary = {
    "real_kernel_used": REAL_KERNEL,
    "total_real_deny_shapes": total,
    "public_deny_shapes": len(public_cases),
    "decision_resource_target_present_in_real_toolresult": "%d/%d" % (err_frames_with_drt, total),
    "error_code_present_in_real_toolresult": "%d/%d" % (sum(1 for x in producer_rows if x["error_code"]), total),
    "OLD_structured_detection_on_public": "%d/%d" % (old_structured, len(public_cases)),
    "NEW_structured_detection_on_public": "%d/%d" % (new_structured, len(public_cases)),
    "nonpublic_s6_false_positive": max(0, len(s6) - len(public_cases)),
}
with open(os.path.join(OUT, "task3_s6_coverage.json"), "w", encoding="utf-8") as fh:
    json.dump({"deny_shapes": rows, "producer_rows": producer_rows, "s6": s6, "summary": summary}, fh, ensure_ascii=False, indent=2)
print("=== SUMMARY ===")
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("OUT", OUT)
