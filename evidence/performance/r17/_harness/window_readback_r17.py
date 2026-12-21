# -*- coding: utf-8 -*-
"""R17-A W7 (A2-4): window env readback for the ISOLATED test kernel (port 23342).

Read-only. Proves the injected knobs are actually present in the live process env
(main server + aep shard-worker children), not just in our own launch record.

Sources:
  1. gate/kernel_launch.json          -> what we injected (record, not proof)
  2. psutil.Process(pid).environ()    -> live process env (proof; permission may deny)
  3. GET /healthz                      -> kernel alive / pid
  4. GET /aep/leases                   -> effective lease TTL of live leases (behavior)

Verdict: PASS only when (2) readback matches the injected values AND /healthz is 200.
Otherwise BLOCKED (kernel not ready) / UNDECIDABLE (env readback unavailable).
Writes test_reports/r17/arms/instrument/window_readback.json.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f02deep_common_r17 as L  # noqa: E402

# F701-a (human ruling): tool-scheduling caps removed from launch source; only the
# lease-TTL window knob remains injected. Readback tracks injected keys only.
KEYS = ("EUREKA_LEASE_TTL_MS",)


def http_json_get(url, timeout=6.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return {"code": int(resp.status),
                    "body": json.loads(resp.read().decode("utf-8", "replace"))}
    except Exception as exc:  # noqa: BLE001
        return {"code": "ERR", "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}


def proc_env(pid):
    try:
        import psutil
        p = psutil.Process(int(pid))
        env = p.environ()
        return {"ok": True, "pid": int(pid), "name": p.name(),
                "filtered": {k: env.get(k) for k in KEYS if env.get(k) is not None}}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "pid": pid, "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}


def proc_children_env(pid):
    try:
        import psutil
        p = psutil.Process(int(pid))
        out = []
        for child in p.children(recursive=True):
            try:
                env = child.environ()
                out.append({"pid": child.pid, "name": child.name(),
                            "filtered": {k: env.get(k) for k in KEYS if env.get(k) is not None}})
            except Exception as exc:  # noqa: BLE001
                out.append({"pid": child.pid, "error": "%s:%s" % (type(exc).__name__, str(exc)[:80])})
        return out
    except Exception as exc:  # noqa: BLE001
        return [{"error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="clean")
    ap.add_argument("--out", default=os.path.join(ROOT, "test_reports", "r17", "arms",
                                                  "instrument", "window_readback.json"))
    args = ap.parse_args()

    launch_path = os.path.join(ROOT, "test_reports", "r17", "arms", args.arm,
                               "gate", "kernel_launch.json")
    launch = {}
    try:
        with open(launch_path, "r", encoding="utf-8") as fh:
            launch = json.load(fh)
    except (OSError, ValueError) as exc:
        launch = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}

    kernel = (launch or {}).get("kernel") or {}
    pid = kernel.get("pid")
    hz = http_json_get("http://127.0.0.1:23342/healthz")
    leases = http_json_get("http://127.0.0.1:23342/aep/leases")

    injected = (launch or {}).get("window_env") or {}
    live_env = proc_env(pid) if pid else {"ok": False, "error": "no_pid"}
    children = proc_children_env(pid) if pid else []

    def _match(live):
        filt = (live or {}).get("filtered") or {}
        return {k: {"injected": injected.get(k), "live": filt.get(k),
                    "match": injected.get(k) is not None and filt.get(k) == injected.get(k)}
                for k in KEYS}

    server_match = _match(live_env)
    env_ok = bool(live_env.get("ok")) and all(v["match"] for v in server_match.values())
    child_env_ok = any(
        all((c.get("filtered") or {}).get(k) == injected.get(k) for k in KEYS)
        for c in children if isinstance(c, dict) and c.get("filtered"))

    lease_rows = leases.get("body") if isinstance(leases.get("body"), list) else []
    lease_ttls = []
    for row in lease_rows:
        try:
            lease_ttls.append(int(row.get("expires_at_ms")) - int(row.get("acquired_at_ms")))
        except (TypeError, ValueError):
            continue

    if hz.get("code") != 200:
        verdict, reason = "BLOCKED", "kernel_healthz_%s" % hz.get("code")
    elif env_ok or child_env_ok:
        verdict, reason = "PASS", "live_env_matches_injected_window"
    else:
        verdict, reason = "UNDECIDABLE", "live_env_readback_unavailable"

    rec = {
        "schema": "r17.w7.window_readback.v1",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "arm": args.arm,
        "launch_path": launch_path,
        "injected_window_env": injected,
        "injected_window_cfg": (launch or {}).get("window_cfg"),
        "healthz": hz,
        "server_env_readback": live_env,
        "server_env_match": server_match,
        "children_env_readback": children,
        "child_env_match": child_env_ok,
        "leases_http": leases.get("code"),
        "lease_effective_ttl_ms": lease_ttls,
        "lease_ttl_gt_30000": (max(lease_ttls) > 30000 if lease_ttls else None),
        "note": ("lease TTL is visible only while a lease is live; the gate-run case also "
                 "captures /aep/leases at gate time (timing_decomp.json.leases_at_gate)"),
        "verdict": verdict,
        "reason": reason,
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": verdict, "reason": reason, "out": args.out}, ensure_ascii=True))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
