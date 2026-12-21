# -*- coding: utf-8 -*-
"""MDLT: can the three governance agents SEE / LOAD their own named instrument skill?

Live target: running opencode core at 127.0.0.1:4096 (dev instance dev-49 attaches here).
Evidence: tool part (tool=="skill") in the real session transcript + registry list from GET /skill.
Time walls: per-request 30s, per-case 45s, whole 240s (code-level).
"""
import json
import os
import sys
import time
import urllib.request

BASE = os.environ.get("MDLT_KERNEL", "http://127.0.0.1:4096")
OUT_DIR = r"D:\eureka_agent\test_reports\mdlt_gov_skill_20261110"
REQ_TIMEOUT = 30
CASE_DEADLINE = 45
WHOLE_DEADLINE = 240
PROGRESS = os.environ.get("TEST_WALL_PROGRESS_FILE", "")

t_start = time.monotonic()


def progress(tag, **kv):
    if not PROGRESS:
        return
    try:
        with open(PROGRESS, "a", encoding="utf-8") as f:
            f.write("PROGRESS %s %s\n" % (tag, json.dumps(kv, ensure_ascii=False)))
    except Exception:
        pass


def req(method, path, payload=None, timeout=REQ_TIMEOUT):
    url = BASE + path
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        body = resp.read().decode("utf-8", "replace")
        return resp.status, (json.loads(body) if body.strip() else None)


def registry_check():
    status, arr = req("GET", "/skill")
    if status != 200 or not isinstance(arr, list):
        return {"ok": False, "reason": "GET /skill status=%s" % status}
    by_name = {}
    for item in arr:
        if isinstance(item, dict) and item.get("name"):
            by_name[item["name"]] = item
    want = {
        "G3-gn004-eurekaspec-review": "this skill is G3-gn004-eurekaspec-review",
        "G1-geass-contract-forge": "this skill is G1-geass-contract-forge",
        "G2-homura-agentsmd-forge": "this skill is G2-homura-agentsmd-forge",
    }
    res = {}
    for name, desc in want.items():
        it = by_name.get(name)
        res[name] = {
            "present": it is not None,
            "description": (it or {}).get("description"),
            "description_ok": bool(it) and (it.get("description") == desc),
            "location": (it or {}).get("location"),
        }
    return {"ok": all(v["present"] and v["description_ok"] for v in res.values()),
            "total": len(arr), "entries": res}


def run_case(agent, skill_name, prompt, is_control=False):
    t0 = time.monotonic()
    out = {"agent": agent, "skill": skill_name, "control": is_control, "chec": {}}
    try:
        status, sess = req("POST", "/session", {})
        sid = (sess or {}).get("id")
        out["session_id"] = sid
        if not sid:
            out.update(verdict="UNDECIDABLE", reason="session_create_failed:%s" % status)
            return out
        status, msg = req("POST", "/session/%s/message" % sid,
                          {"agent": agent, "parts": [{"type": "text", "text": prompt}]})
        out["prompt_http"] = status
        _, msgs = req("GET", "/session/%s/message" % sid)
        msgs = msgs or []
        parts = [p for m in msgs for p in (m.get("parts") or [])]
        tool_parts = [p for p in parts if p.get("type") == "tool" and p.get("tool") == "skill"]
        texts = [p.get("text", "") for p in parts if p.get("type") == "text" and p.get("text")]
        target = [p for p in tool_parts
                  if ((p.get("state") or {}).get("input") or {}).get("name") == skill_name]
        out["chec"] = {
            "session_id": sid,
            "messages": len(msgs),
            "parts": len(parts),
            "skill_tool_parts": len(tool_parts),
            "target_tool_parts": len(target),
            "observed_skill_names": sorted({
                ((p.get("state") or {}).get("input") or {}).get("name") for p in tool_parts} - {None}),
            "assistant_text": (" \n ".join(texts))[:600],
        }
        out["elapsed_s"] = round(time.monotonic() - t0, 1)
        if not msgs:
            out.update(verdict="UNDECIDABLE", reason="no_messages")
            return out
        if not target:
            out.update(verdict="UNDECIDABLE", reason="skill_tool_not_called_for_target")
            return out
        st = (target[0].get("state") or {})
        st_status = st.get("status")
        payload = json.dumps(st.get("output") or st.get("error") or "", ensure_ascii=False)
        out["tool_state"] = {"status": st_status, "payload_head": payload[:400]}
        if is_control:
            ok = st_status != "completed" and ("not found" in payload)
            out.update(verdict="PASS" if ok else "FAIL",
                       reason="control_error_observed" if ok else "control_did_not_error")
            return out
        ok = st_status == "completed" and "Base directory for this skill:" in payload
        out.update(verdict="PASS" if ok else "FAIL",
                   reason="skill_loaded" if ok else "skill_load_failed:%s" % st_status)
        return out
    except Exception as exc:
        out["elapsed_s"] = round(time.monotonic() - t0, 1)
        out.update(verdict="UNDECIDABLE", reason="exception:%s" % exc)
        return out


CASES = [
    ("GN-004", "G3-gn004-eurekaspec-review", False),
    ("Geass", "G1-geass-contract-forge", False),
    ("Homura", "G2-homura-agentsmd-forge", False),
    ("GN-004", "G3-nonexistent-probe-xyz-0000", True),
]


def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "kernel": BASE, "cases": []}
    progress("start", kernel=BASE)

    try:
        status, health = req("GET", "/api/health", None, timeout=10)
        result["kernel_health"] = {"status": status, "body": str(health)[:200]}
    except Exception as exc:
        result["kernel_health"] = {"error": str(exc)}
        result["verdict"] = "BLOCKED"
        result["reason"] = "kernel_unreachable"
        emit(result)
        return 3

    reg = registry_check()
    reg["note"] = ("GET /skill is informational only: it may reflect a process-cached "
                   "instance state; not used as oracle")
    result["registry"] = reg
    progress("registry", ok=reg.get("ok"), total=reg.get("total"))

    for agent, skill, is_control in CASES:
        if time.monotonic() - t_start > WHOLE_DEADLINE:
            result["cases"].append({"agent": agent, "skill": skill,
                                    "verdict": "UNDECIDABLE", "reason": "whole_deadline"})
            break
        if is_control:
            prompt = ("Observation only. Do not write files and do not submit governance. "
                      "Call the skill tool with name=%s. Then reply with the raw tool error text only." % skill)
        else:
            prompt = ("Observation only. Do not write files and do not submit governance. "
                      "Call the skill tool with name=%s. Then reply in one line: "
                      "VISIBLE=<YES or NO>; SKILLS_COUNT=<number of entries in your available_skills list>." % skill)
        progress("case_start", agent=agent, skill=skill)
        case = run_case(agent, skill, prompt, is_control)
        result["cases"].append(case)
        progress("case_done", agent=agent, skill=skill, verdict=case.get("verdict"))

    verdicts = [c.get("verdict") for c in result["cases"]]
    main_verdicts = [c.get("verdict") for c in result["cases"] if not c.get("control")]
    control_verdicts = [c.get("verdict") for c in result["cases"] if c.get("control")]
    if any(v == "FAIL" for v in verdicts):
        result["verdict"] = "FAIL"
    elif any(v == "UNDECIDABLE" for v in verdicts):
        result["verdict"] = "UNDECIDABLE"
    elif main_verdicts and all(v == "PASS" for v in main_verdicts) and all(v == "PASS" for v in control_verdicts):
        result["verdict"] = "PASS"
    else:
        result["verdict"] = "UNDECIDABLE"
    result["elapsed_s"] = round(time.monotonic() - t_start, 1)
    emit(result)
    return 0 if result["verdict"] == "PASS" else (1 if result["verdict"] == "FAIL" else 3)


def emit(result):
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
        path = os.path.join(OUT_DIR, "result.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print("RESULT_PATH=%s" % path)
    except Exception as exc:
        print("RESULT_WRITE_ERROR=%s" % exc)
    print("MDLT_VERDICT=%s" % result.get("verdict"))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.stdout.flush()


if __name__ == "__main__":
    sys.exit(main())
