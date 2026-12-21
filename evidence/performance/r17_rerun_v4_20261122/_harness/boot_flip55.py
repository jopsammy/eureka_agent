# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf FLIP55: lean boot of the dev-70 OWN stack + readiness + resource gate.

Same audited path as boot_window.py (own-stack only, recorded PID / own tree; never kills by
name/port; never touches shared 4096/23336/8770/8779, Cherry 23333, dev-77, other branches
8778/9346/9429). Keeps the fresh userData-70 (no re-provision / no archive). Resource gate:
avail<6144MB or CPU>85% sustained 30s -> BLOCKED(resource_pressure). Evidence ->
runs/_BOOT_FLIP55.
"""
import json
import os
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122")
HARNESS = os.path.join(V4, "_harness")
if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

CFG70 = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                     "kernel-data-70", "kernel_config_70.json")
OUT = os.path.join(V4, "runs", "_BOOT_FLIP55")
os.makedirs(OUT, exist_ok=True)

BOOT_ENV = {
    "EUREKA_LEASE_TTL_MS": "180000",
    "EUREKA_EXEC_CONFIG": CFG70,
    "EUREKA_KERNEL_CONFIG_PATH": CFG70,
    "EUREKA_KERNEL_WRITE_LAG_MS_MAX": "120000",
    "TASK_MAX_DEPTH": "3",
    "MAX_TOOL_ROUNDS": "12",
    "MAX_MODEL_CALLS": "16",
    "R17_OFFSET": "70",
    "R17_INSTANCE_TAG": "dev-70",
    "R17_ROOT_KEEPALIVE_STYLE": "segmented",
    "R17_ROOT_KEEPALIVE_N": "25",
}
CDP = "http://127.0.0.1:9403/json/version"
CDP_LIST = "http://127.0.0.1:9403/json/list"
AVAIL_FLOOR_MB = 6144
CPU_HIGH_PCT = 85
CPU_HIGH_SUSTAIN_S = 30


def _get(url, timeout=5.0):
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            return {"ok": 200 <= int(r.status) < 300, "status": int(r.status),
                    "body": body[:4000], "ms": round((time.monotonic() - t0) * 1000, 1)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "status": None,
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:160]),
                "ms": round((time.monotonic() - t0) * 1000, 1)}


def _write(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


def resource_gate():
    import psutil
    vm = psutil.virtual_memory()
    avail = round(vm.available / 1048576.0, 1)
    avail_ok = avail >= AVAIL_FLOOR_MB
    high = 0
    t0 = time.monotonic()
    peak = 0.0
    while time.monotonic() - t0 < CPU_HIGH_SUSTAIN_S:
        c = psutil.cpu_percent(interval=1.0)
        peak = max(peak, c)
        if c > CPU_HIGH_PCT:
            high += 1
        else:
            high = 0
        if high >= CPU_HIGH_SUSTAIN_S:
            break
    cpu_high_sustained = high >= CPU_HIGH_SUSTAIN_S
    blocked = (not avail_ok) or cpu_high_sustained
    return {"avail_mb": avail, "avail_ok": avail_ok, "cpu_peak_pct": peak,
            "cpu_high_sustained": cpu_high_sustained, "blocked": blocked,
            "reason": ("resource_pressure" if blocked else None)}


def main():
    os.environ.update(BOOT_ENV)
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    gate = resource_gate()
    _write("resource_gate.json", gate)
    if gate["blocked"]:
        _write("boot.json", {"ts": started, "ok": False, "blocked": True,
                             "reason": "BLOCKED(resource_pressure)", "resource_gate": gate})
        print(json.dumps({"ok": False, "blocked": True,
                          "reason": "BLOCKED(resource_pressure)"}, ensure_ascii=True))
        return 2

    import run_r17_root_n21_v4 as R
    seg = os.path.join(OUT, "seg-01")
    os.makedirs(seg, exist_ok=True)
    rec = R.restart_instance(seg, "flip55_boot")
    ready = R.readiness()
    v1, v2 = _get(CDP), _get(CDP)
    lst = _get(CDP_LIST)
    n_agents = None
    try:
        arr = json.loads(lst.get("body") or "[]")
        n_agents = len([t for t in arr if str(t.get("url", "")).find("#/agents") >= 0])
    except Exception:  # noqa: BLE001
        n_agents = None
    sess = _get("http://127.0.0.1:23342/session")
    probes = {"cdp_version_1": v1["ok"], "cdp_version_2": v2["ok"],
              "cdp_version_2_of_2": bool(v1["ok"] and v2["ok"]),
              "cdp_list_ok": lst["ok"], "cdp_list_agents_tabs": n_agents,
              "cdp_list_has_agents": bool(lst["ok"] and n_agents and n_agents >= 1),
              "kernel_session_status": sess.get("status"),
              "kernel_session_200": sess.get("status") == 200}
    ok = bool(rec.get("ok") and ready.get("ok") and probes["cdp_version_2_of_2"]
              and probes["cdp_list_has_agents"] and probes["kernel_session_200"])
    _write("restart.json", rec)
    _write("readiness.json", ready)
    _write("ready_probes.json", probes)
    boot = {"ts": started, "leaf": "FLIP55", "ok": ok,
            "readiness_ok": ready.get("ok"),
            "failed_checks": [k for k, v in (ready.get("checks") or {}).items() if not v],
            "ready_probes": probes, "restart_ok": rec.get("ok"),
            "after_pids": rec.get("after_pids"), "wall_s": rec.get("wall_s"),
            "resource_gate": gate, "cfg_exists": os.path.isfile(CFG70),
            "kernel_instance_offset": (ready.get("detail") or {}).get(
                "kernel_instance_offset"),
            "env": {k: v for k, v in BOOT_ENV.items()}}
    _write("boot.json", boot)
    print(json.dumps(boot, ensure_ascii=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
