# -*- coding: utf-8 -*-
"""W6-G1d2: consolidate authoritative per-case results from F40 adapter +
run_case_offset case_runs, classify six-value, emit selfcheck/defects.

No execution, read-only over evidence.
"""
import json, os, glob, time

ROOT = r"D:\eureka_agent"
EV = os.path.join(ROOT, "test_reports", "f24gb", "w6_g1d2")
CASE_RUNS = os.path.join(EV, "case_runs")
ADAPTER = os.path.join(EV, "adapter_runs")

# authoritative adapter run dir per case (latest good attempt)
AUTH = {
    "B01-G02": "B01-G02",
    "B01-G08": "B01-G08b",
    "B01-G09": "B01-G09",
    "B02-V12": "B02-V12",
    "B02-V13": None,   # BLOCKED: shared .anchors target, not run
    "B03-D06": "B03-D06",
    "B03-D08": "B03-D08c",
    "B03-D09": "B03-D09d",
    "B05-E14": "B05-E14",
}

def load(p):
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

def latest_summary_for(case_id):
    best = None
    for p in glob.glob(os.path.join(CASE_RUNS, "**", "summary.json"), recursive=True):
        d = load(p)
        if not d:
            continue
        for c in d.get("cases", []):
            if c.get("case_id") == case_id:
                mt = os.path.getmtime(p)
                if best is None or mt > best[0]:
                    best = (mt, c, p)
    return best[1] if best else None

def classify(case_id, run_dir, crun):
    if run_dir is None:
        return "BLOCKED", "shared_anchors_target_not_migrated_no_legal_executable"
    rp = os.path.join(ADAPTER, run_dir, case_id, "result.json")
    r = load(rp) or {}
    st = r.get("status")
    ex = (crun or {}).get("execute") or {}
    if st == "TIMEOUT":
        return "TIMEOUT", r.get("reason", "case_deadline_exceeded")
    if st == "PASS" and ex.get("exit") == 0:
        return "PASS", "executed_and_probe_oracle_ok"
    err = ex.get("error") or ""
    if "connect_over_cdp" in err or "TimeoutError" in err or "no page target" in err:
        return "UNDECIDABLE", "observation_not_established: " + err.split("\n")[0][:160]
    if st == "FAIL":
        return "FAIL", (err or r.get("reason") or "")[:200]
    return "UNDECIDABLE", "adapter_status=%s exec=%s" % (st, ex.get("status"))

results = []
for cid, run_dir in AUTH.items():
    crun = latest_summary_for(cid)
    verdict, why = classify(cid, run_dir, crun)
    rp = os.path.join(ADAPTER, run_dir, cid, "result.json") if run_dir else ""
    r = load(rp) or {}
    ex = (crun or {}).get("execute") or {}
    results.append({
        "case_id": cid,
        "adapter_run": run_dir,
        "adapter_status": r.get("status"),
        "wall_actual": r.get("wall_actual"),
        "wall_trigger": r.get("wall_trigger"),
        "execute_status": ex.get("status"),
        "execute_exit": ex.get("exit"),
        "execute_error": (ex.get("error") or "")[:300],
        "six_value": verdict,
        "reason": why,
    })

out = {
    "schema": "f24gb.w6_g1d2.live_results.v1",
    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "offset": 47,
    "ports": {"vite": 5220, "cdp": 9380, "api": 23380, "kernel": 4096, "bridge": 8770},
    "counts": {},
    "cases": results,
    "note": "PASS requires adapter status PASS AND execute.exit==0 AND probe oracle ok. "
            "Adapter rc alone is NOT trusted (D-T2 false-green fixed/verified).",
}
for v in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE", "STALL", "TIMEOUT"):
    out["counts"][v] = sum(1 for x in results if x["six_value"] == v)

with open(os.path.join(EV, "live_results.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

# per-case selfcheck + defects
cases_dir = os.path.join(EV, "cases")
for x in results:
    d = os.path.join(cases_dir, x["case_id"])
    os.makedirs(d, exist_ok=True)
    selfcheck = {
        "case_id": x["case_id"],
        "observation_type": "live_probe(CDP/kernel/instance)",
        "observation_happened": x["execute_exit"] == 0,
        "adapter_status": x["adapter_status"],
        "execute_status": x["execute_status"],
        "execute_exit": x["execute_exit"],
        "six_value": x["six_value"],
    }
    with open(os.path.join(d, "selfcheck.json"), "w", encoding="utf-8") as f:
        json.dump(selfcheck, f, ensure_ascii=False, indent=1)
    defects = []
    if x["six_value"] == "UNDECIDABLE":
        defects.append({"class": "D-T2", "detail": x["reason"],
                        "elimination": "raw CDP /json/version ok; raw CDP lib (e1) works; "
                                       "Playwright connect_over_cdp handshake timeout"})
    with open(os.path.join(d, "defects.json"), "w", encoding="utf-8") as f:
        json.dump(defects, f, ensure_ascii=False, indent=1)

print(json.dumps({"counts": out["counts"], "cases": [
    {"id": x["case_id"], "six": x["six_value"], "adapter": x["adapter_status"],
     "exec": x["execute_exit"], "reason": x["reason"]} for x in results]},
    ensure_ascii=False, indent=1))
