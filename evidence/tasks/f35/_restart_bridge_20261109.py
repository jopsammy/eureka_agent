# -*- coding: utf-8 -*-
"""One-shot: start U0 bridge (new code) + verify /api/u6/signal route.

Bounded waits only (<=30s health). Does not kill; bridge already stopped by caller.
Writes evidence to test_reports/f35/root_pacing_deploy_20261109.json.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
import urllib.error

ROOT = r"D:\eureka_agent"
MOD = os.path.join(ROOT, "modules")
SIDE = os.path.join(MOD, "模块0_核适配层", "data", "logs", "bridge_instance.json")
OUT_LOG = os.path.join(ROOT, "test_reports", "f35", "bridge_restart_20261109.out.log")
ERR_LOG = os.path.join(ROOT, "test_reports", "f35", "bridge_restart_20261109.err.log")
RESULT = os.path.join(ROOT, "test_reports", "f35", "root_pacing_deploy_20261109.json")

BASE = "http://127.0.0.1:8770"
KERNEL = "http://127.0.0.1:4096"


def http(method, url, body=None, headers=None, timeout=3):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return None, repr(e)


def main():
    env = os.environ.copy()
    env["PYTHONPATH"] = MOD
    os.makedirs(os.path.dirname(OUT_LOG), exist_ok=True)
    out = open(OUT_LOG, "ab")
    err = open(ERR_LOG, "ab")
    proc = subprocess.Popen(
        [sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
        cwd=ROOT,
        env=env,
        creationflags=0x08000000,
        stdout=out,
        stderr=err,
    )
    new_pid = proc.pid
    health = {"ok": False, "status": None, "waited_s": 0.0}
    t0 = time.monotonic()
    status = None
    body = ""
    for _ in range(60):  # <=30s
        time.sleep(0.5)
        status, body = http("GET", BASE + "/healthz")
        if status == 200:
            health = {"ok": True, "status": 200, "waited_s": round(time.monotonic() - t0, 2)}
            break
        health["status"] = status
    health["waited_s"] = round(time.monotonic() - t0, 2)

    side = {}
    try:
        with open(SIDE, "r", encoding="utf-8") as f:
            side = json.load(f)
    except Exception as e:  # noqa: BLE001
        side = {"error": repr(e)}

    token = None
    tok_path = side.get("modeControlTokenPath")
    if isinstance(tok_path, str) and os.path.exists(tok_path):
        try:
            token = open(tok_path, "r", encoding="utf-8").read().strip() or None
        except OSError:
            token = None

    def payload(kind, stype="notification"):
        return {
            "signal_id": "f35-deploy-probe-%d" % int(time.time() * 1000),
            "signal_type": stype,
            "level": "L2",
            "session_id": "ses_f35_deploy_probe",
            "parent_session_id": None,
            "payload": {"kind": kind},
            "created_at": "2026-11-09T13:00:00+08:00",
        }

    def post(sig, tok):
        h = {"Content-Type": "application/json"}
        if tok:
            h["X-Eureka-Mode-Token"] = tok
        return http("POST", BASE + "/api/u6/signal", json.dumps(sig).encode("utf-8"), h)

    probes = {}
    probes["no_token"] = post(payload("root_pacing"), None)
    probes["wrong_token"] = post(payload("root_pacing"), "wrong-token")
    if token:
        probes["valid_root_pacing"] = post(payload("root_pacing"), token)
        probes["non_whitelist"] = post(payload("other_kind"), token)
        probes["bad_signal_type"] = post(payload("root_pacing", "question_card"), token)
    else:
        probes["valid_root_pacing"] = ("no_token_file", None)

    kstatus, kbody = http("GET", KERNEL + "/api/health")
    hstatus, _ = http("GET", BASE + "/healthz")

    result = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "new_bridge_pid": new_pid,
        "health": health,
        "sidecar": side,
        "token_available": bool(token),
        "probes": {
            k: {"status": v[0], "body": (v[1] or "")[:300]}
            for k, v in probes.items()
        },
        "kernel_health": {"status": kstatus, "body": (kbody or "")[:200]},
        "bridge_health_recheck": hstatus,
    }
    with open(RESULT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
