import json, time, urllib.request, urllib.error, socket

def req(url, method="GET", body=None, timeout=8.0):
    t0 = time.monotonic()
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return {"url": url, "method": method, "status": resp.status,
                    "ms": round((time.monotonic()-t0)*1000, 1), "body": raw[:1200]}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        return {"url": url, "method": method, "status": e.code,
                "ms": round((time.monotonic()-t0)*1000, 1), "body": raw[:1200]}
    except Exception as e:
        return {"url": url, "method": method, "status": None,
                "ms": round((time.monotonic()-t0)*1000, 1), "error": repr(e)}

out = {}
out["6.1_health"] = req("http://127.0.0.1:23336/api/health")
out["6.2_leases"] = req("http://127.0.0.1:23336/aep/leases")
out["6.3_bridge_healthz"] = req("http://127.0.0.1:8770/healthz")
out["6.3b_bridge_health"] = req("http://127.0.0.1:8770/health")
print(json.dumps(out, ensure_ascii=False, indent=1))
open(r"D:\eureka_agent\test_reports\dev_restore\p6_readonly.json", "w", encoding="utf-8").write(
    json.dumps(out, ensure_ascii=False, indent=1))
