# -*- coding: utf-8 -*-
"""SI 私面验证（桥 28770）：WP3 准入 / WP5 三档应用 / f28 能力路由。"""
import json
import pathlib
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:28770"
OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\wp3_compaction")
OUT.mkdir(parents=True, exist_ok=True)
T0 = time.monotonic()
res = {"base": BASE, "steps": [], "verdict": "undecidable"}


def call(method, path, body=None, timeout=15):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            return {"status": r.status, "body": raw[:500]}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "body": e.read().decode("utf-8", "replace")[:500]}
    except Exception as e:  # noqa: BLE001
        return {"status": None, "error": f"{type(e).__name__}: {e}"}


def step(name, r):
    res["steps"].append({"name": name, "at_s": round(time.monotonic() - T0, 1), **r})
    print(name, r.get("status"), (r.get("body") or r.get("error") or "")[:160], flush=True)


# wait bridge
for _ in range(120):
    h = call("GET", "/healthz", timeout=3)
    if h.get("status") == 200:
        break
    time.sleep(2)
step("healthz", h)

step("mode_default", call("GET", "/api/governance/mode"))
step("summarize_sage", call("POST", "/api/session/si-probe/summarize", {}))

step("apply_command", call("POST", "/api/governance/mode", {"mode": "command"}))
step("mode_command", call("GET", "/api/governance/mode"))
step("summarize_command", call("POST", "/api/session/si-probe/summarize", {}))

step("apply_madness", call("POST", "/api/governance/mode", {"mode": "madness"}))
step("mode_madness", call("GET", "/api/governance/mode"))

step("apply_sage", call("POST", "/api/governance/mode", {"mode": "sage"}))
step("mode_sage", call("GET", "/api/governance/mode"))
step("summarize_sage_again", call("POST", "/api/session/si-probe/summarize", {}))

# f28 capability routes with a real session
created = call("POST", "/api/session", {"agent": "eureka"}, timeout=30)
step("create_session", created)
sid = None
try:
    sid = json.loads(created.get("body") or "{}").get("data", {}).get("id")
except Exception:
    sid = None
res["session_id"] = sid
if sid:
    step("revert_route", call("POST", f"/api/session/{sid}/revert", {"messageID": "msg_fake"}))
    step("fork_route", call("POST", f"/api/session/{sid}/fork", {"messageID": "msg_fake"}))
    step("unrevert_route", call("POST", f"/api/session/{sid}/unrevert", {}))
    step("title_route", call("PATCH", f"/api/session/{sid}", {"title": "si-probe"}))

# summarize 403 vs non-403 judgments
by = {s["name"]: s for s in res["steps"]}
ok_gate = (
    by.get("summarize_sage", {}).get("status") == 403
    and by.get("summarize_sage_again", {}).get("status") == 403
    and by.get("summarize_command", {}).get("status") not in (403, None)
)
ok_mode = (
    by.get("apply_command", {}).get("status") == 200
    and by.get("mode_command", {}).get("body", "").find('"mode": "指挥档"') >= 0
    and by.get("mode_madness", {}).get("body", "").find('"self_compaction_exposed": true') >= 0
)
ok_routes = all(
    by.get(n, {}).get("status") not in (404, None)
    for n in ("revert_route", "fork_route", "unrevert_route", "title_route")
) if sid else False
res["judgments"] = {"gate_403_vs_open": ok_gate, "mode_apply_readback": ok_mode, "capability_routes_hit": ok_routes}
res["verdict"] = "green" if (ok_gate and ok_mode and ok_routes) else "partial"
res["note"] = "SI 私面替代覆盖，非共享面执行（AGENTS §4.13 R-04 #3）"
(OUT / "si_verification.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
print("VERDICT", res["verdict"], json.dumps(res["judgments"], ensure_ascii=False))
