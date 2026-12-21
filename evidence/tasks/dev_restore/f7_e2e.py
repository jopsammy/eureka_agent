import json, os, time, urllib.request, urllib.error

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "f7_e2e.json")


def http(method, url, body=None, timeout=20):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            return {"status": r.status, "ms": int((time.time() - t0) * 1000), "body": raw}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        return {"status": e.code, "ms": int((time.time() - t0) * 1000), "body": raw}
    except Exception as e:
        return {"status": None, "ms": int((time.time() - t0) * 1000), "error": repr(e)}


res = {}

# 1) kernel health x2 (timing + counters)
h1 = http("GET", "http://127.0.0.1:23336/api/health")
res["kernel_health_1"] = {k: h1.get(k) for k in ("status", "ms", "error")}
try:
    b1 = json.loads(h1["body"])
except Exception:
    b1 = {}
res["kernel_health_1_body"] = b1

# 2) bridge healthz
bz = http("GET", "http://127.0.0.1:8770/healthz")
res["bridge_healthz"] = {"status": bz.get("status"), "ms": bz.get("ms"), "error": bz.get("error")}
try:
    bzj = json.loads(bz["body"])
except Exception:
    bzj = {}
res["bridge_healthz_body_keys"] = list(bzj.keys())
res["bridge_healthz_body"] = bzj

# 3) create session
s = http("POST", "http://127.0.0.1:8770/api/session", {"agent": "eureka"})
res["post_session"] = {"status": s.get("status"), "ms": s.get("ms"), "error": s.get("error")}
try:
    sj = json.loads(s["body"])
except Exception:
    sj = {}
res["post_session_body"] = sj

time.sleep(2)

# 4) kernel health again -> counters delta
h2 = http("GET", "http://127.0.0.1:23336/api/health")
res["kernel_health_2"] = {k: h2.get(k) for k in ("status", "ms", "error")}
try:
    b2 = json.loads(h2["body"])
except Exception:
    b2 = {}
res["kernel_health_2_body"] = b2

c1 = b1.get("counters") or {}
c2 = b2.get("counters") or {}
res["counters_delta"] = {
    k: {"before": c1.get(k), "after": c2.get(k),
        "delta": (c2.get(k) - c1.get(k)) if isinstance(c1.get(k), (int, float)) and isinstance(c2.get(k), (int, float)) else None}
    for k in ("events_appended_total", "lease_acquired_total")
}
res["counters_all_before"] = c1
res["counters_all_after"] = c2

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

print(json.dumps({
    "kernel_health_1": res["kernel_health_1"],
    "kernel_health_2": res["kernel_health_2"],
    "bridge_healthz": res["bridge_healthz"],
    "bridge_kernelChannel": bzj.get("kernelChannel"),
    "bridge_kernelBaseUrl": bzj.get("kernelBaseUrl"),
    "post_session": res["post_session"],
    "post_session_body": res["post_session_body"],
    "counters_delta": res["counters_delta"],
}, ensure_ascii=False, indent=2))
