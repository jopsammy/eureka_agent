import json, time, urllib.request, urllib.error, statistics, sys, datetime

OUT = r"d:/eureka_agent/test_reports/f27/r7/speed_baseline.json"

def pct(vals, p):
    if not vals:
        return None
    s = sorted(vals)
    if len(s) == 1:
        return s[0]
    k = (len(s)-1) * p
    lo = int(k); hi = min(lo+1, len(s)-1); frac = k - lo
    return round(s[lo] + (s[hi]-s[lo])*frac, 2)

def measure(url, n=15):
    samples = []
    for i in range(n):
        t0 = time.perf_counter()
        status = None; err = None; body_len = None
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=3.0) as r:
                status = r.status
                body = r.read()
                body_len = len(body)
        except urllib.error.HTTPError as e:
            status = e.code; err = None
        except Exception as e:
            status = None; err = type(e).__name__ + ": " + str(e)[:200]
        ms = round((time.perf_counter()-t0)*1000, 2)
        samples.append({
            "i": i+1, "ts": datetime.datetime.now().astimezone().isoformat(timespec="milliseconds"),
            "ms": ms, "status": status, "body_len": body_len, "error": err
        })
        time.sleep(0.15)
    ok = [s["ms"] for s in samples if s["error"] is None and s["status"] is not None]
    return {
        "url": url, "n": n, "ok_count": len(ok), "samples": samples,
        "p50_ms": pct(ok, 0.50), "p95_ms": pct(ok, 0.95), "max_ms": max(ok) if ok else None,
        "min_ms": min(ok) if ok else None,
        "selfcheck_http_status_present": sum(1 for s in samples if s["status"] is not None),
    }

result = {
    "measured_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    "kernel_session_api": measure("http://127.0.0.1:4096/session", 15),
    "bridge_healthz": measure("http://127.0.0.1:8770/healthz", 15),
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "samples"} for k, v in result.items() if isinstance(v, dict)}, ensure_ascii=False, indent=2))
sys.stdout.flush()
