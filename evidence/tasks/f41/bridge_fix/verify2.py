# -*- coding: utf-8 -*-
"""F41 桥恢复验证第二轮（verify2）：重启后立即抓新鲜探针证据。

env 输入（由 PowerShell 传入，避免中文/编码问题）：
  BRIDGE_PID / BRIDGE_PARENT_PID / BRIDGE_STARTED_AT_MS / RESPAWN_ELAPSED_MS / KILLED_PID / HEALTHZ_HIT_AT_MS
"""
import json
import os
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8770"
TS = "D:/eureka_agent/test_reports/f41/bridge_fix"


def env_int(k):
    v = os.environ.get(k)
    return int(v) if v not in (None, "") else None


out = {
    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    "round": 2,
    "killed_pid": env_int("KILLED_PID"),
    "bridge_pid": env_int("BRIDGE_PID"),
    "bridge_parent_pid": env_int("BRIDGE_PARENT_PID"),
    "bridge_parent_cmd": os.environ.get("BRIDGE_PARENT_CMD"),
    "bridge_startedAt": env_int("BRIDGE_STARTED_AT_MS"),
    "respawn_elapsed_ms": env_int("RESPAWN_ELAPSED_MS"),
    "healthz_hit_at_ms": env_int("HEALTHZ_HIT_AT_MS"),
    "measure_delay_note": os.environ.get("MEASURE_DELAY_NOTE"),
}

# 1) healthz（重启后 5s 内）
t0 = time.perf_counter()
try:
    with urllib.request.urlopen(BASE + "/healthz", timeout=20) as r:
        hst, hbody = r.status, r.read().decode("utf-8", "replace")
except urllib.error.HTTPError as e:
    hst, hbody = e.code, e.read().decode("utf-8", "replace")
hms = round((time.perf_counter() - t0) * 1000, 1)
payload = json.loads(hbody)
data = payload.get("data", {})
now_ms = int(time.time() * 1000)
ck = data.get("kernelCheckedAtMs") or 0
out["healthz"] = {
    "status": hst,
    "elapsed_ms": hms,
    "pid": data.get("pid"),
    "startedAt": data.get("startedAt"),
    "kernelChannel": data.get("kernelChannel"),
    "kernelBaseUrl": data.get("kernelBaseUrl"),
    "kernelCheckedAtMs": ck,
    "now_ms": now_ms,
    "checked_age_ms": (now_ms - ck) if ck else None,
    "fresh_lt_120s": bool(ck) and (now_ms - ck) < 120000,
    "fresh_lt_15s": bool(ck) and (now_ms - ck) < 15000,
    "since_started_ms": (now_ms - data.get("startedAt", 0)) if data.get("startedAt") else None,
}

# 2) POST /api/session body {}
t1 = time.perf_counter()
req = urllib.request.Request(BASE + "/api/session", data=b"{}", method="POST",
                             headers={"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        pst, pbody = r.status, r.read().decode("utf-8", "replace")
except urllib.error.HTTPError as e:
    pst, pbody = e.code, e.read().decode("utf-8", "replace")
out["post_session"] = {
    "status": pst,
    "elapsed_ms": round((time.perf_counter() - t1) * 1000, 1),
    "body_head": pbody[:200],
    "channel_down_marker_present": ("backend_state=down" in pbody or "fail-closed" in pbody),
    "kernel_bad_request_present": ("EUREKA_BAD_REQUEST" in pbody),
}

print(json.dumps(out, ensure_ascii=False, indent=2))
with open(TS + "/after/verify2.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
