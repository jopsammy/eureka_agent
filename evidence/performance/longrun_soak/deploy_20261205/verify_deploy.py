import json, time, urllib.request, os, statistics, sys

OUT = r"D:\eureka_agent\test_reports\longrun_soak\deploy_20261205"

def fetch(url, timeout=8):
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            body = r.read()
            ms = (time.perf_counter() - t0) * 1000.0
            return {"ok": True, "status": r.status, "ms": round(ms, 2),
                    "bytes": len(body), "body_head": body[:280].decode("utf-8", "replace")}
    except Exception as e:
        ms = (time.perf_counter() - t0) * 1000.0
        return {"ok": False, "status": None, "ms": round(ms, 2), "error": repr(e)}

def pctl(vals, p):
    if not vals:
        return None
    vals = sorted(vals)
    k = max(0, min(len(vals) - 1, int(round((p/100.0)*(len(vals)-1)))))
    return vals[k]

res = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "samples": {}}

# --- kernel healthz x5 ---
kh = [fetch("http://127.0.0.1:23336/healthz") for _ in range(5)]
res["kernel_healthz"] = {"runs": kh,
    "p50_ms": pctl([x["ms"] for x in kh if x["ok"]], 50),
    "result": "PASS" if all(x["ok"] and x["status"] == 200 for x in kh) else "FAIL"}

# --- D1 first request: /session/status (fresh kernel, readmodel catch-up) ---
res["kernel_session_status_first"] = fetch("http://127.0.0.1:23336/session/status", timeout=30)
# shape
try:
    body = json.loads(res["kernel_session_status_first"]["body_head"]) if False else None
except Exception:
    body = None
# re-fetch small parse via direct (body_head truncated may break json) -> fetch again? do a parse fetch
st = fetch("http://127.0.0.1:23336/session/status", timeout=30)
shape_ok = None
sample_val = None
try:
    import urllib.request as u
    with u.urlopen("http://127.0.0.1:23336/session/status", timeout=30) as r:
        data = json.loads(r.read())
    if isinstance(data, dict):
        # unwrap possible {data:...}
        d = data.get("data", data)
        if isinstance(d, dict):
            keys = list(d.keys())[:3]
            if keys:
                sample_val = d[keys[0]]
                shape_ok = isinstance(sample_val, dict) and ("type" in sample_val)
            else:
                shape_ok = True  # empty dict is valid shape
except Exception as e:
    res["shape_err"] = repr(e)
res["kernel_session_status_shape"] = {"ok": shape_ok, "sample_value": sample_val}

# --- kernel /session?limit=1 ---
res["kernel_session_list"] = fetch("http://127.0.0.1:23336/session?limit=1", timeout=30)

# --- bridge healthz x3 ---
bh = [fetch("http://127.0.0.1:8770/healthz") for _ in range(3)]
res["bridge_healthz"] = {"runs": bh, "p50_ms": pctl([x["ms"] for x in bh if x["ok"]], 50),
    "result": "PASS" if all(x["ok"] and x["status"] == 200 for x in bh) else "FAIL"}

# --- bridge /api/session/status x3 ---
bs = [fetch("http://127.0.0.1:8770/api/session/status", timeout=15) for _ in range(3)]
res["bridge_session_status"] = {"runs": bs, "p50_ms": pctl([x["ms"] for x in bs if x["ok"]], 50),
    "result": "PASS" if all(x["ok"] and x["status"] == 200 for x in bs) else "FAIL"}

# --- bridge /api/session/active x3 ---
ba = [fetch("http://127.0.0.1:8770/api/session/active", timeout=15) for _ in range(3)]
res["bridge_session_active"] = {"runs": ba, "p50_ms": pctl([x["ms"] for x in ba if x["ok"]], 50),
    "result": "PASS" if all(x["ok"] and x["status"] == 200 for x in ba) else "FAIL"}

# --- file mtimes ---
files = {
 "time_wall_grant.py": r"D:\eureka_agent\modules\模块0_核适配层\time_wall_grant.py",
 "u0_http_bridge.py": r"D:\eureka_agent\modules\模块0_核适配层\u0_http_bridge.py",
 "router.py": r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session\router.py",
 "execution.py": r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session\execution.py",
 "gateway.py": r"D:\eureka_agent\modules\模块i_EurekaProkaryon\event\gateway.py",
 "store.py": r"D:\eureka_agent\modules\模块i_EurekaProkaryon\event\store.py",
 "projector.py": r"D:\eureka_agent\modules\模块i_EurekaProkaryon\readmodel\projector.py",
 "u1_ledger_manifest.py": r"D:\eureka_agent\modules\模块1_治理事件日志\u1_ledger_manifest.py",
}
res["file_mtimes"] = {k: time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(v))) if os.path.exists(v) else None for k, v in files.items()}

res["summary"] = {
 "kernel_healthz": res["kernel_healthz"]["result"],
 "bridge_healthz": res["bridge_healthz"]["result"],
 "bridge_session_status": res["bridge_session_status"]["result"],
 "bridge_session_active": res["bridge_session_active"]["result"],
 "kernel_session_status_first_ms": res["kernel_session_status_first"]["ms"],
 "kernel_session_list_ok": res["kernel_session_list"]["ok"],
}
print(json.dumps(res, ensure_ascii=True, indent=2))
