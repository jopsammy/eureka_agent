# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf FRESH-RUN (B): boot dev-70 OWN stack + readiness + 3-min CDP observe.

Env (exported to every child; passthrough keys are re-applied on restart):
  EUREKA_LEASE_TTL_MS=180000
  EUREKA_EXEC_CONFIG / EUREKA_KERNEL_CONFIG_PATH = <abs kernel-data-70/kernel_config_70.json>
  EUREKA_KERNEL_WRITE_LAG_MS_MAX=120000
  TASK_MAX_DEPTH=3 / MAX_TOOL_ROUNDS=12 / MAX_MODEL_CALLS=16
  R17_OFFSET=70 / R17_INSTANCE_TAG=dev-70
  R17_ROOT_KEEPALIVE_STYLE=segmented / R17_FLIP_WATCH_S=55

Boot order: kernel_launcher_r17 -> run_r17 --start-bridge -> launch_dev70_r17,
driven through the audited V4 runner `restart_instance` (own-stack only).

Gates:
  * six own ports must be FREE before boot (else BLOCKED(ports_occupied))
  * startup mem gate (runner STARTUP_AVAIL_FLOOR_MB)
  * readiness (runner.readiness(): 14 checks)
  * ready probes: CDP /json/version 2/2, /json/list #/agents, GET /session 200,
    kernel /healthz instance.offset==70, bridge kernelChannel=up
  * provider/model binding (F41 seed): /v1/agents eureka agent model non-empty
    -> agent_model_bound=true else BLOCKED(agent_unbound)
  * 3-min bounded CDP observation: /json/version every 15s x12

Evidence: runs/_BOOT_V14/{boot.json,readiness.json,ready_probes.json,
model_binding.json,observation_3min.json}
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
OUT = os.path.join(V4, "runs", "_BOOT_V14")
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
OWN_PORTS = [5243, 9403, 23403, 23404, 8781, 23342]
CDP = "http://127.0.0.1:9403/json/version"
CDP_LIST = "http://127.0.0.1:9403/json/list"
HEALTHZ = "http://127.0.0.1:23342/healthz"
# NOTE (post-run correction, see BOOT_V14_NOTE.md): /v1/agents is served by the eureka
# API server on the api port (23403) with header `x-api-key`, NOT by the kernel (23342).
API_AGENTS = "http://127.0.0.1:23403/v1/agents"
API_CFG = os.path.join(ROOT, "test_reports", "r17", "arms", "clean", "userData-70",
                       "api-server-config-cache.json")


def _get(url, timeout=5.0, headers=None):
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(url, headers=headers or {})
        with urllib.request.urlopen(req, timeout=timeout) as r:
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


def _provider_auth_header():
    """`x-api-key` from the eureka API server config cache (never printed/persisted)."""
    try:
        cfg = json.load(open(API_CFG, encoding="utf-8"))
        key = (cfg.get("apiKey") or "").strip()
        return {"x-api-key": key} if key else {}
    except Exception:  # noqa: BLE001
        return {}


def _agent_binding():
    resp = _get(API_AGENTS, timeout=8.0, headers=_provider_auth_header())
    out = {"url": API_AGENTS, "status": resp.get("status"), "ok": resp.get("ok"),
           "error": resp.get("error"), "agent_models": [], "agent_model_bound": False,
           "l2_source": "/v1/agents", "model_id": None, "body_head": None}
    try:
        obj = json.loads(resp.get("body") or "{}")
    except Exception:  # noqa: BLE001
        obj = {}
    models = []
    for agent in (obj.get("data") or []) if isinstance(obj, dict) else []:
        if isinstance(agent, dict) and agent.get("type") == "eureka":
            models.append(agent.get("model") or "")
    out["agent_models"] = models
    out["agent_model_bound"] = bool(models) and all(bool(m) for m in models)
    out["model_id"] = next((m for m in models if m), None)
    if not out["agent_model_bound"]:
        out["body_head"] = (resp.get("body") or "")[:600]
    return out


def _ready_probes():
    v1 = _get(CDP)
    v2 = _get(CDP)
    lst = _get(CDP_LIST)
    n_agents = None
    arr = []
    try:
        arr = json.loads(lst.get("body") or "[]")
        n_agents = len([t for t in arr if str(t.get("url", "")).find("#/agents") >= 0])
    except Exception:  # noqa: BLE001
        n_agents = None
    sess = _get("http://127.0.0.1:23342/session")
    hz = _get(HEALTHZ)
    try:
        kb = json.loads(hz.get("body") or "{}")
    except Exception:  # noqa: BLE001
        kb = {}
    inst = (kb.get("instance") or {}) if isinstance(kb.get("instance"), dict) else {}
    br = _get("http://127.0.0.1:8781/healthz")
    try:
        bb = json.loads(br.get("body") or "{}")
    except Exception:  # noqa: BLE001
        bb = {}
    bd = bb.get("data") if isinstance(bb.get("data"), dict) else bb
    return {"cdp_version_1": v1["ok"], "cdp_version_2": v2["ok"],
            "cdp_version_2_of_2": bool(v1["ok"] and v2["ok"]),
            "cdp_list_ok": lst["ok"], "cdp_list_agents_tabs": n_agents,
            "cdp_list_has_agents": bool(lst["ok"] and n_agents and n_agents >= 1),
            "cdp_list_agent_surface": bool(lst["ok"] and (
                (n_agents and n_agents >= 1)
                or any("5243" in str(t.get("url") or "") for t in (arr or [])
                       if isinstance(t, dict)))),
            "cdp_list_note": ("fresh userData opens at `/`; `#/agents` is normalized to "
                              "`#/` in this build; the agent surface (madoka switch + "
                              "textarea) is what readiness needs"),
            "kernel_session_status": sess.get("status"),
            "kernel_session_200": sess.get("status") == 200,
            "kernel_ready": kb.get("ready"),
            "kernel_pid": kb.get("pid"),
            "kernel_offset": inst.get("offset"),
            "kernel_offset_70": inst.get("offset") == 70,
            "bridge_up": br.get("ok") and bool(bd.get("pid")),
            "bridge_kernel_channel": bd.get("kernelChannel"),
            "bridge_kernel_channel_up": bd.get("kernelChannel") == "up",
            "bridge_points_to_kernel": str(bd.get("kernelBaseUrl") or "").rstrip("/")
                                       == "http://127.0.0.1:23342"}


def main():
    os.environ.update(BOOT_ENV)
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    free_before = _free_ports()
    report = {"ts": started, "free_ports_before": free_before,
              "all_six_free_before": all(free_before.values()),
              "cfg_exists_before_boot": os.path.isfile(CFG70),
              "env": {k: (os.path.isfile(v) if k in ("EUREKA_EXEC_CONFIG",
                                                     "EUREKA_KERNEL_CONFIG_PATH")
                          else "set") for k, v in BOOT_ENV.items()},
              "env_keys": list(BOOT_ENV.keys())}
    _write("preflight_ports.json", {"ts": started, "free_ports_before": free_before,
                                    "all_six_free_before": all(free_before.values())})
    if not all(free_before.values()):
        report["ok"] = False
        report["blocked"] = "ports_occupied"
        _write("boot.json", report)
        print(json.dumps({"boot_ok": False, "blocked": "ports_occupied",
                          "free_ports_before": free_before, "out": OUT}))
        return 2

    import run_r17_root_n21_v4 as R  # audited restart path (own-stack only)
    gate = R.startup_mem_gate()
    report["startup_mem_gate"] = gate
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
    rec = R.restart_instance(seg, "v14_boot")
    report["restart"] = rec
    ready = R.readiness()
    report["readiness"] = ready
    probes = _ready_probes()
    report["ready_probes"] = probes
    binding = _agent_binding()
    report["model_binding"] = binding
    report["ok"] = bool(rec.get("ok") and ready.get("ok")
                        and probes["cdp_version_2_of_2"]
                        and probes["cdp_list_agent_surface"]
                        and probes["kernel_session_200"]
                        and probes["kernel_offset_70"]
                        and probes["bridge_kernel_channel_up"]
                        and binding["agent_model_bound"])
    report["cfg_exists_after_boot"] = os.path.isfile(CFG70)
    _write("restart.json", rec)
    _write("readiness.json", {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                              "readiness": ready, "ready_probes": probes})
    _write("model_binding.json", binding)

    # ---- 3-min bounded CDP observation: 12 x 15s, code-level deadline ----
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
             "kernel_error": hz.get("error"), "avail_mb": R._avail_mb()}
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

    boot = {"ts": started, "ok": report["ok"], "blocked": None,
            "free_ports_before": free_before,
            "startup_mem_gate": gate,
            "readiness_ok": ready.get("ok"),
            "failed_checks": [k for k, v in (ready.get("checks") or {}).items() if not v],
            "ready_probes": probes,
            "model_binding": {k: binding.get(k) for k in
                              ("agent_model_bound", "agent_models", "model_id",
                               "status", "l2_source")},
            "restart_ok": rec.get("ok"),
            "after_pids": rec.get("after_pids"),
            "env_keys": list(BOOT_ENV.keys()),
            "cfg_exists_before_boot": report["cfg_exists_before_boot"],
            "cfg_exists_after_boot": report["cfg_exists_after_boot"],
            "observation": {"cdp_fail_n": obs["cdp_fail_n"],
                            "kernel_respawn_n": obs["kernel_respawn_n"],
                            "kernel_pid_first": obs["kernel_pid_first"],
                            "kernel_pid_last": obs["kernel_pid_last"],
                            "wall_s": obs["wall_s"]}}
    _write("boot.json", boot)
    print(json.dumps({"boot_ok": report["ok"],
                      "startup_gate": {"ok": gate.get("ok"),
                                       "avail_mb": gate.get("avail_mb"),
                                       "waited_ms": gate.get("waited_ms")},
                      "readiness_ok": ready.get("ok"),
                      "failed_checks": boot["failed_checks"],
                      "ready_probes": probes,
                      "agent_model_bound": binding.get("agent_model_bound"),
                      "agent_models": binding.get("agent_models"),
                      "after_pids": rec.get("after_pids"),
                      "cdp_fail_n": obs["cdp_fail_n"],
                      "kernel_respawn_n": obs["kernel_respawn_n"],
                      "out": OUT}, ensure_ascii=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
