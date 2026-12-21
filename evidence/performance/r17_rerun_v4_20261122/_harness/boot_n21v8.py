# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf N21-V8: boot the dev-70 OWN stack + readiness + bounded CDP observe.

Boot order (per N21-V8 brief): kernel_launcher_r17 -> run_r17 --start-bridge ->
launch_dev70_r17, driven through the audited V4 runner `restart_instance` (own-stack only,
recorded PID / own tree; never kills by name/port; never touches shared 4096/23336/8770/8779,
Cherry 23333, dev-77).

Evidence (run-scoped, separate from the previous _BOOT_V8 dir so nothing is overwritten):
  runs/_BOOT_N21V8/{restart.json,readiness.json,observation_3min.json,boot.json}

Bounded observation: CDP /json/version + kernel /healthz every 15s x12, code-level deadline.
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
OUT = os.path.join(V4, "runs", "_BOOT_N21V8")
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
}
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
        return {"ok": False, "status": None, "error": "%s:%s" % (type(exc).__name__,
                                                                str(exc)[:160]),
                "ms": round((time.monotonic() - t0) * 1000, 1)}


def _write(name, obj):
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    return p


def _ready_probes():
    """Three-source readiness probe: CDP /json/version x2, /json/list #/agents, kernel /session."""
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
    report = {"ts": started, "env_keys": {k: (os.path.exists(v) if k.endswith("CONFIG")
                                              or k.endswith("CONFIG_PATH") else True)
                                          for k, v in BOOT_ENV.items()}}
    report["cfg_exists_before_boot"] = os.path.isfile(CFG70)

    import run_r17_root_n21_v4 as R  # audited restart path (own-stack only)
    seg = os.path.join(OUT, "seg-01")
    os.makedirs(seg, exist_ok=True)
    rec = R.restart_instance(seg, "n21v8_boot")
    report["restart"] = rec
    ready = R.readiness()
    report["readiness"] = ready
    probes = _ready_probes()
    report["ready_probes"] = probes
    report["ok"] = bool(rec.get("ok") and ready.get("ok") and probes["cdp_version_2_of_2"]
                        and probes["cdp_list_has_agents"] and probes["kernel_session_200"])
    report["cfg_exists_after_boot"] = os.path.isfile(CFG70)
    _write("restart.json", rec)
    _write("readiness.json", {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                              "readiness": ready, "ready_probes": probes})

    # ---- bounded 3-min CDP observation (12 x 15s) ----
    obs = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "samples": [],
           "cdp_fail_n": 0, "kernel_respawn_n": 0, "kernel_pid_first": None,
           "kernel_pid_last": None, "deadline_s": 210}
    t_obs = time.monotonic()
    last_pid = None
    for i in range(12):
        if time.monotonic() - t_obs > obs["deadline_s"]:
            obs["deadline_hit"] = True
            break
        cdp = _get(CDP)
        hz = _get(HEALTHZ)
        kb = {}
        try:
            kb = json.loads(hz.get("body") or "{}")
        except Exception:  # noqa: BLE001
            kb = {}
        pid = kb.get("pid")
        inst = (kb.get("instance") or {}) if isinstance(kb.get("instance"), dict) else {}
        s = {"i": i + 1, "t_s": round(time.monotonic() - t_obs, 1),
             "cdp_ok": cdp["ok"], "cdp_status": cdp.get("status"),
             "cdp_error": cdp.get("error"), "cdp_ms": cdp.get("ms"),
             "kernel_health_ok": hz["ok"], "kernel_ready": kb.get("ready"),
             "kernel_pid": pid, "kernel_offset": inst.get("offset"),
             "kernel_error": hz.get("error")}
        if not cdp["ok"]:
            obs["cdp_fail_n"] += 1
        if pid is not None:
            if obs["kernel_pid_first"] is None:
                obs["kernel_pid_first"] = pid
            if last_pid is not None and pid != last_pid:
                obs["kernel_respawn_n"] += 1
            last_pid = pid
            obs["kernel_pid_last"] = pid
        obs["samples"].append(s)
        if i < 11:
            time.sleep(15.0)
    obs["wall_s"] = round(time.monotonic() - t_obs, 1)
    obs["kernel_respawn_gt0"] = obs["kernel_respawn_n"] > 0
    obs["cdp_fail_ge2"] = obs["cdp_fail_n"] >= 2
    _write("observation_3min.json", obs)

    boot = {"ts": started, "ok": report["ok"],
            "readiness_ok": ready.get("ok"),
            "readiness_checks": ready.get("checks"),
            "ready_probes": probes,
            "restart_ok": rec.get("ok"),
            "after_pids": rec.get("after_pids"),
            "env_keys": report["env_keys"],
            "cfg_exists_after_boot": report["cfg_exists_after_boot"],
            "observation": {"cdp_fail_n": obs["cdp_fail_n"],
                            "kernel_respawn_n": obs["kernel_respawn_n"],
                            "kernel_pid_first": obs["kernel_pid_first"],
                            "kernel_pid_last": obs["kernel_pid_last"],
                            "wall_s": obs["wall_s"]}}
    _write("boot.json", boot)
    print(json.dumps({"boot_ok": report["ok"], "readiness_ok": ready.get("ok"),
                      "failed_checks": [k for k, v in (ready.get("checks") or {}).items()
                                        if not v],
                      "ready_probes": probes,
                      "after_pids": rec.get("after_pids"),
                      "cdp_fail_n": obs["cdp_fail_n"],
                      "kernel_respawn_n": obs["kernel_respawn_n"],
                      "kernel_pid_first": obs["kernel_pid_first"],
                      "kernel_pid_last": obs["kernel_pid_last"],
                      "out": OUT}, ensure_ascii=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
