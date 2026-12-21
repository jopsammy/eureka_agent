# -*- coding: utf-8 -*-
"""F41 桥恢复验证（方案A 后）：healthz / POST /api/session / SSE 建连。"""
import json
import socket
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8770"
out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "now_epoch_ms": int(time.time() * 1000)}


def get(path, timeout=25):
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), round((time.perf_counter() - t0) * 1000, 1)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), round((time.perf_counter() - t0) * 1000, 1)


# 1) healthz（本身会触发探针）
st, body, ms = get("/healthz")
try:
    payload = json.loads(body)
except Exception:
    payload = None
data = (payload or {}).get("data", {}) if isinstance(payload, dict) else {}
out["healthz"] = {
    "status": st,
    "elapsed_ms": ms,
    "kernelChannel": data.get("kernelChannel"),
    "kernelCheckedAtMs": data.get("kernelCheckedAtMs"),
    "raw_head": body[:400],
}
ck = data.get("kernelCheckedAtMs") or 0
out["healthz"]["checked_age_ms"] = out["now_epoch_ms"] - ck if ck else None
out["healthz"]["fresh"] = bool(ck) and (out["now_epoch_ms"] - ck) < 120000

# 2) POST /api/session body {}
t0 = time.perf_counter()
req = urllib.request.Request(BASE + "/api/session", data=b"{}", method="POST",
                             headers={"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        pst, pbody = r.status, r.read().decode("utf-8", "replace")
except urllib.error.HTTPError as e:
    pst, pbody = e.code, e.read().decode("utf-8", "replace")
out["post_session"] = {
    "status": pst,
    "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
    "body_head": pbody[:200],
    "body_full": pbody[:800],
    "not_502": pst != 502,
    "channel_down_marker_present": ("backend_state=down" in pbody or "fail-closed" in pbody),
}

# 2b) 补充：GET /api/session/status（非变更型，真实转发到核）
st2, body2, ms2 = get("/api/session/status", timeout=25)
out["get_session_status"] = {"status": st2, "elapsed_ms": ms2, "body_head": body2[:200]}

# 3) SSE 建连：读到首个字节即通过，随后立即关闭
sse = {"ok": False, "first_byte": None, "detail": None}
try:
    req2 = urllib.request.Request(BASE + "/api/event", headers={"Accept": "text/event-stream"})
    with urllib.request.urlopen(req2, timeout=3) as r:
        sse["status"] = r.status
        chunk = r.read(1)
        sse["first_byte"] = chunk.decode("utf-8", "replace") if chunk else ""
        sse["ok"] = r.status != 500 and chunk != b""
except urllib.error.HTTPError as e:
    sse["status"] = e.code
    sse["detail"] = e.read().decode("utf-8", "replace")[:200]
except (socket.timeout, TimeoutError) as e:
    sse["detail"] = "timeout waiting first byte: %r" % (e,)
except Exception as e:
    sse["detail"] = "%s: %s" % (type(e).__name__, e)
out["sse"] = sse

print(json.dumps(out, ensure_ascii=False, indent=2))
with open("D:/eureka_agent/test_reports/f41/bridge_fix/after/verify.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
