# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf N21-V13: boot the dev-70 OWN stack behind the V13 memory gate.

Boot order (per N21-V13 brief): startup gate (avail >= 7500MB, bounded 10s x <=120s)
-> kernel_launcher_r17 -> run_r17 --start-bridge -> launch_dev70_r17, driven through the
audited V4 runner `restart_instance` (own-stack only, recorded PID / own tree; never kills
by name/port; never touches shared 23336/8770, Cherry 23333, dev-77, or other branches).

Evidence (run-scoped, fresh dir): runs/_BOOT_N21V13/{boot_gate.json,restart.json,
readiness.json,observation.json,boot.json}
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
OUT = os.path.join(V4, "runs", "_BOOT_N21V13")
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
    "R17_FLIP_WATCH_S": "55",
}
OWN_PORTS = [5243, 9403, 23342, 8781, 23403, 23404]
CDP = "http://127.0.0.1:9403/json/version"
CDP_LIST = "http://127.0.0.1:9403/json/list"
HEALTHZ = "http://127.0.0.1:23342/healthz"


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
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    return p


def _free_ports():
    import socket
    out = {}
    for p in OWN_PORTS:
        s = socket.socket()
        s.settimeout(0.4)
        try:
            out[str(p)] = s.connect_ex(("127.0.0.1", p)) != 0
        finally:
            s.close()
    return out


def _ready_probes():
    v1 = _get(CDP)
    v2 = _get(CDP)
    lst = _get(CDP_LIST)
    n_agents = None
    try:
        arr = json.loads(lst.get("body") or "[]")
        n_agents = len([t for t in arr if str(t.get("url", "")).find("#/agents") >= 0])
    except Exception:  # noqa: BLE001
        n_agents = None
    sess = _get("http://127.0.0.1:23342/session")
    return {"cdp_version_1": v1["ok"], "cdp_version_2": v2["ok"],
            "cdp_version_2_of_2": bool(v1["ok"] and v2["ok"]),
            "cdp_list_ok": lst["ok"], "cdp_list_agents_tabs": n_agents,
            "cdp_list_has_agents": bool(lst["ok"] and n_agents and n_agents >= 1),
            "kernel_session_status": sess.get("status"),
            "kernel_session_200": sess.get("status") == 200}


def main():
    os.environ.update(BOOT_ENV)
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    free_before = _free_ports()
    report = {"ts": started, "free_ports_before": free_before,
              "all_six_free_before": all(free_before.values()),
              "cfg_exists_before_boot": os.path.isfile(CFG70),
              "env_keys": list(BOOT_ENV.keys())}
    if not all(free_before.values()):
        report["ok"] = False
        report["blocked"] = "ports_not_free_before_boot"
        _write("boot.json", report)
        print(json.dumps({"boot_ok": False, "blocked": report["blocked"],
                          "free_ports_before": free_before, "out": OUT}))
        return 2

    import run_r17_root_n21_v4 as R  # audited restart path (own-stack only)
    gate = R.startup_mem_gate()
    report["startup_mem_gate"] = gate
    _write("boot_gate.json", {"ts": started, "startup_mem_gate": gate,
                              "floor_mb": R.STARTUP_AVAIL_FLOOR_MB})
    if not gate.get("ok"):
        report["ok"] = False
        report["blocked"] = "resource_pressure"
        _write("boot.json", report)
        print(json.dumps({"boot_ok": False, "blocked": "resource_pressure",
                          "avail_mb": gate.get("avail_mb"),
                          "floor_mb": R.STARTUP_AVAIL_FLOOR_MB,
                          "waited_ms": gate.get("waited_ms"), "out": OUT}))
        return 2

    seg = os.path.join(OUT, "seg-01")
    os.makedirs(seg, exist_ok=True)
    rec = R.restart_instance(seg, "n21v13_boot")
    report["restart"] = rec
    ready = R.readiness()
    report["readiness"] = ready
    probes = _ready_probes()
    report["ready_probes"] = probes
    report["ok"] = bool(rec.get("ok") and ready.get("ok")
                        and probes["cdp_version_2_of_2"]
                        and probes["cdp_list_has_agents"]
                        and probes["kernel_session_200"])
    report["cfg_exists_after_boot"] = os.path.isfile(CFG70)
    _write("restart.json", rec)
    _write("readiness.json", {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                              "readiness": ready, "ready_probes": probes})

    # ---- bounded observation: 6 x 10s, code-level deadline ----
    obs = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "samples": [],
           "cdp_fail_n": 0, "kernel_respawn_n": 0, "deadline_s": 90}
    t_obs = time.monotonic()
    last_pid = None
    for i in range(6):
        if time.monotonic() - t_obs > obs["deadline_s"]:
            obs["deadline_hit"] = True
            break
        cdp = _get(CDP)
        hz = _get(HEALTHZ)
        try:
            kb = json.loads(hz.get("body") or "{}")
        except Exception:  # noqa: BLE001
            kb = {}
        pid = kb.get("pid")
        inst = (kb.get("instance") or {}) if isinstance(kb.get("instance"), dict) else {}
        s = {"i": i + 1, "t_s": round(time.monotonic() - t_obs, 1),
             "cdp_ok": cdp["ok"], "cdp_status": cdp.get("status"),
             "kernel_ready": kb.get("ready"), "kernel_pid": pid,
             "kernel_offset": inst.get("offset"), "avail_mb": R._avail_mb()}
        if not cdp["ok"]:
            obs["cdp_fail_n"] += 1
        if pid is not None:
            if last_pid is not None and pid != last_pid:
                obs["kernel_respawn_n"] += 1
            last_pid = pid
        obs["samples"].append(s)
        R._timeline("boot_observe", s["avail_mb"], R.AVAIL_FLOOR_MB,
                    s["avail_mb"] >= R.AVAIL_FLOOR_MB, None,
                    {"cdp_ok": cdp["ok"], "kernel_ready": kb.get("ready")})
        if i < 5:
            time.sleep(10.0)
    obs["wall_s"] = round(time.monotonic() - t_obs, 1)
    _write("observation.json", obs)

    boot = {"ts": started, "ok": report["ok"], "blocked": None,
            "free_ports_before": free_before,
            "startup_mem_gate": gate,
            "readiness_ok": ready.get("ok"),
            "failed_checks": [k for k, v in (ready.get("checks") or {}).items() if not v],
            "ready_probes": probes, "restart_ok": rec.get("ok"),
            "after_pids": rec.get("after_pids"),
            "env_keys": list(BOOT_ENV.keys()),
            "cfg_exists_after_boot": report["cfg_exists_after_boot"],
            "observation": {"cdp_fail_n": obs["cdp_fail_n"],
                            "kernel_respawn_n": obs["kernel_respawn_n"],
                            "wall_s": obs["wall_s"]}}
    _write("boot.json", boot)
    print(json.dumps({"boot_ok": report["ok"],
                      "startup_gate": {"ok": gate.get("ok"),
                                       "avail_mb": gate.get("avail_mb"),
                                       "waited_ms": gate.get("waited_ms")},
                      "readiness_ok": ready.get("ok"),
                      "failed_checks": boot["failed_checks"],
                      "ready_probes": probes,
                      "after_pids": rec.get("after_pids"),
                      "cdp_fail_n": obs["cdp_fail_n"],
                      "kernel_respawn_n": obs["kernel_respawn_n"],
                      "out": OUT}, ensure_ascii=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
