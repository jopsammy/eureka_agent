import json, time, urllib.request, os, sys

OUT = r"D:\eureka_agent\test_reports\longrun_soak\deploy_20261205_governance"

def fetch(url, timeout=12):
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            body = r.read()
            ms = (time.perf_counter() - t0) * 1000.0
            return {"ok": True, "status": r.status, "ms": round(ms, 2),
                    "bytes": len(body), "body": body}
    except Exception as e:
        ms = (time.perf_counter() - t0) * 1000.0
        return {"ok": False, "status": None, "ms": round(ms, 2), "error": repr(e), "body": b""}

def pctl(vals, p):
    if not vals: return None
    vals = sorted(vals)
    k = max(0, min(len(vals)-1, int(round((p/100.0)*(len(vals)-1)))))
    return vals[k]

def slim(x):
    return {k: v for k, v in x.items() if k != "body"} | {"body_head": x.get("body", b"")[:240].decode("utf-8","replace")}

res = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S")}

kh = [fetch("http://127.0.0.1:23336/healthz") for _ in range(5)]
res["kernel_healthz"] = {"runs":[slim(x) for x in kh], "p50_ms": pctl([x["ms"] for x in kh if x["ok"]],50),
    "result":"PASS" if all(x["ok"] and x["status"]==200 for x in kh) else "FAIL"}

ss = fetch("http://127.0.0.1:23336/session/status", timeout=30)
res["kernel_session_status"] = slim(ss)
shape_ok=None; sample=None
try:
    data = json.loads(ss["body"]) if ss["ok"] else {}
    if isinstance(data, dict):
        ks = list(data.keys())
        if ks:
            sample = data[ks[0]]
            shape_ok = isinstance(sample, dict) and ("type" in sample)
        else:
            shape_ok = True
except Exception as e:
    res["shape_err"]=repr(e)
res["kernel_session_status_shape"] = {"ok": shape_ok, "sample": sample}

sl = fetch("http://127.0.0.1:23336/session?limit=1", timeout=30)
res["kernel_session_list"] = slim(sl)
sid=None
try:
    j=json.loads(sl["body"]); sess=j.get("sessions") or []
    if sess: sid=sess[0].get("session_id")
except Exception as e:
    res["list_err"]=repr(e)
res["picked_sid"]=sid

if sid:
    kh_msg = fetch("http://127.0.0.1:23336/session/%s/message" % sid, timeout=30)
    res["kernel_history_read"] = slim(kh_msg)

bh=[fetch("http://127.0.0.1:8770/healthz") for _ in range(3)]
res["bridge_healthz"]={"runs":[slim(x) for x in bh],"p50_ms":pctl([x["ms"] for x in bh if x["ok"]],50),
    "result":"PASS" if all(x["ok"] and x["status"]==200 for x in bh) else "FAIL"}

bs=[fetch("http://127.0.0.1:8770/api/session/status") for _ in range(3)]
res["bridge_session_status"]={"runs":[slim(x) for x in bs],"p50_ms":pctl([x["ms"] for x in bs if x["ok"]],50),
    "result":"PASS" if all(x["ok"] and x["status"]==200 for x in bs) else "FAIL"}

ba=[fetch("http://127.0.0.1:8770/api/session/active") for _ in range(3)]
res["bridge_session_active"]={"runs":[slim(x) for x in ba],"p50_ms":pctl([x["ms"] for x in ba if x["ok"]],50),
    "result":"PASS" if all(x["ok"] and x["status"]==200 for x in ba) else "FAIL"}

if sid:
    br_msg=fetch("http://127.0.0.1:8770/api/session/%s/message?cursor=0" % sid, timeout=30)
    res["bridge_history_read"]=slim(br_msg)

files={
 "u1_governance_ledger.py": r"D:\eureka_agent\modules\模块1_治理事件日志\u1_governance_ledger.py",
 "submission_store.py": r"D:\eureka_agent\modules\模块3_控制面闸门\submission_store.py",
 "u0_subagent_state.py": r"D:\eureka_agent\modules\模块0_核适配层\u0_subagent_state.py",
 "u0_http_bridge.py": r"D:\eureka_agent\modules\模块0_核适配层\u0_http_bridge.py",
}
res["wave5_mtimes"]={k:(time.strftime("%Y-%m-%dT%H:%M:%S",time.localtime(os.path.getmtime(v))) if os.path.exists(v) else None) for k,v in files.items()}

res["summary"]={
 "kernel_healthz":res["kernel_healthz"]["result"],
 "bridge_healthz":res["bridge_healthz"]["result"],
 "bridge_session_status":res["bridge_session_status"]["result"],
 "bridge_session_active":res["bridge_session_active"]["result"],
 "kernel_status_ok":ss["ok"],"kernel_status_ms":ss["ms"],
 "kernel_list_ok":sl["ok"],
 "kernel_history_ok":res.get("kernel_history_read",{}).get("ok"),
 "bridge_history_ok":res.get("bridge_history_read",{}).get("ok"),
}
print(json.dumps(res, ensure_ascii=True, indent=2))
