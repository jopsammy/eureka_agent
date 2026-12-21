# -*- coding: utf-8 -*-
"""R17-RERUN-V3 / WP-2 (instance environment) READ-ONLY probe.

Modes:
  snapshot  -> {avail_mb, port_owners, pids, shared, protected_others}
  ports     -> listening owners for the dev-70 port family + shared/protected
  ready     -> step-5 readiness checks, each true/false, plus raw evidence

Read-only: never starts/stops/kills anything. Second evidence source only
(ports / PIDs / process identity), used to judge self-declared /health payloads.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import time
import urllib.request

import psutil

ROOT = pathlib.Path(r"D:\eureka_agent")
RUNTIME_PORTS = ROOT / "test_reports" / "runtime_ports_dev-70.json"
ENV_DIR = ROOT / "test_reports" / "r17_rerun_v3_20261122" / "env"
BEFORE = pathlib.Path(os.environ.get("PROBE_BEFORE") or str(ENV_DIR / "00_before.json"))

DEV_FAMILY = (5243, 9403, 23403, 23404, 8781, 23342)
SHARED = {23336: "shared_kernel", 8770: "shared_bridge",
          8779: "hsg", 23333: "human_cherry"}
PROTECTED_OTHER = {8788: "dev77_bridge", 23349: "dev77_kernel",
                   9410: "dev77_cdp", 5250: "dev77_vite",
                   5232: "dev59_vite", 9392: "dev59_cdp", 23392: "dev59_api",
                   23407: "external_23407"}

_no_proxy = os.environ.get("NO_PROXY") or ""
for _h in ("127.0.0.1", "localhost"):
    if _h not in _no_proxy:
        _no_proxy = (_no_proxy + "," + _h) if _no_proxy else _h
os.environ["NO_PROXY"] = _no_proxy


def avail_mb():
    return int(psutil.virtual_memory().available / (1024 * 1024))


def listen_map():
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.status == psutil.CONN_LISTEN and c.laddr and c.pid:
            out.setdefault(int(c.laddr.port), set()).add(int(c.pid))
    return {k: sorted(v) for k, v in out.items()}


def proc_info(pid):
    try:
        p = psutil.Process(int(pid))
        cl = " ".join(p.cmdline())
        return {"pid": int(pid), "name": p.name(), "ppid": p.ppid(),
                "alive": p.is_running(), "create_time": p.create_time(),
                "cmdline": cl[:240]}
    except Exception as exc:  # noqa: BLE001
        return {"pid": int(pid), "alive": False, "error": type(exc).__name__}


def owners_map(ports, lm=None):
    lm = lm if lm is not None else listen_map()
    return {str(p): lm.get(int(p), []) for p in ports}


def snapshot():
    lm = listen_map()
    recorded = [27888, 10712, 38800, 26660, 8564, 7628, 36056, 32648]
    return {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "avail_mb": avail_mb(),
        "port_owners": {"dev70": owners_map(DEV_FAMILY, lm),
                        "shared": owners_map(SHARED, lm),
                        "protected_others": owners_map(PROTECTED_OTHER, lm)},
        "recorded_pids": {str(p): proc_info(p) for p in recorded},
        "runtime_ports": json.loads(RUNTIME_PORTS.read_text(encoding="utf-8"))
        if RUNTIME_PORTS.is_file() else None,
    }


def http_json(url, timeout=5.0):
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8", "replace"))
            return int(resp.status), body
    except Exception as exc:  # noqa: BLE001
        return "ERR:%s" % type(exc).__name__, None


def _unwrap(body):
    if isinstance(body, dict) and isinstance(body.get("data"), dict):
        return body["data"]
    return body if isinstance(body, dict) else {}


def ready():
    lm = listen_map()
    dev70_owners = owners_map(DEV_FAMILY, lm)
    shared_now = owners_map(SHARED, lm)
    protected_now = owners_map(PROTECTED_OTHER, lm)

    rp = json.loads(RUNTIME_PORTS.read_text(encoding="utf-8")) if RUNTIME_PORTS.is_file() else None
    ports = (rp or {}).get("ports") or {}
    want_ports = {"vite": 5243, "cdp": 9403, "api": 23403,
                  "bridge": 8781, "kernel": 23342}
    runtime_ok = bool(rp) and all(int(ports.get(k, -1)) == v for k, v in want_ports.items())

    kcode, kbody = http_json("http://127.0.0.1:23342/api/health")
    kready = bool((kbody or {}).get("ready")) if isinstance(kbody, dict) else False
    koff = ((kbody or {}).get("instance") or {}).get("offset") if isinstance(kbody, dict) else None

    bcode, bbody = http_json("http://127.0.0.1:8781/healthz")
    bdata = _unwrap(bbody)
    kback = bdata.get("kernel_backend") or {}
    bridge_ok = (bcode == 200
                 and str(bdata.get("kernelChannel")) == "up"
                 and str(bdata.get("kernelBaseUrl") or "").rstrip("/") == "http://127.0.0.1:23342"
                 and str(kback.get("backend")) == "prokaryon"
                 and str(kback.get("default_model")) == "deepseek:deepseek-flash")

    scode, _sbody = http_json("http://127.0.0.1:8781/api/session/status")

    rp_pid = (rp or {}).get("pid")
    cdp_owners = dev70_owners.get("9403", [])
    cdp_ok = bool(cdp_owners) and rp_pid in cdp_owners
    # the dev node process (vite) is recorded separately from the electron pid
    state_path = ROOT / "test_reports" / "instances" / "dev-70" / "start_dev_state.json"
    dev_state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    dev_node_pid = (dev_state.get("dev") or {}).get("pid")
    vite_ok = bool(dev70_owners.get("5243")) and dev_node_pid in dev70_owners.get("5243", [])
    api_ok = bool(dev70_owners.get("23403")) and rp_pid in dev70_owners.get("23403", [])

    kernel_owner = dev70_owners.get("23342", [])
    bridge_owner = dev70_owners.get("8781", [])
    kernel_health_pid = (kbody or {}).get("pid") if isinstance(kbody, dict) else None
    bridge_health_pid = bdata.get("pid") if isinstance(bdata, dict) else None

    before = json.loads(BEFORE.read_text(encoding="utf-8")) if BEFORE.is_file() else None
    before_shared = ((before or {}).get("port_owners") or {}).get("shared") or {}
    shared_now_cmp = {k: {"before": before_shared.get(str(k)),
                          "now": shared_now.get(str(k)),
                          "same": before_shared.get(str(k)) == shared_now.get(str(k))}
                      for k in SHARED}
    shared_ok = all(v["same"] for v in shared_now_cmp.values()) if before else None

    checks = {
        "runtime_ports_exists": RUNTIME_PORTS.is_file(),
        "runtime_ports_ports_match": runtime_ok,
        "runtime_ports_has_pid": isinstance(rp_pid, int),
        "kernel_health_200": kcode == 200,
        "kernel_ready_true": kready,
        "kernel_instance_offset_70": koff == 70,
        "bridge_healthz_200": bcode == 200,
        "bridge_kernel_channel_up": str(bdata.get("kernelChannel")) == "up",
        "bridge_points_to_23342": str(bdata.get("kernelBaseUrl") or "").rstrip("/")
        == "http://127.0.0.1:23342",
        "bridge_backend_prokaryon": str(kback.get("backend")) == "prokaryon",
        "bridge_default_model_deepseek_flash": str(kback.get("default_model"))
        == "deepseek:deepseek-flash",
        "session_status_200": scode == 200,
        "cdp_9403_owner_is_dev_pid": cdp_ok,
        "kernel_23342_listening": bool(kernel_owner),
        "bridge_8781_listening": bool(bridge_owner),
        "avail_mb_ge_6144": avail_mb() >= 6144,
        "shared_owners_unchanged": shared_ok,
    }
    # task step-5 required set (vite/api ownership is corroboration, not a task gate)
    required = ["runtime_ports_exists", "runtime_ports_ports_match",
                "kernel_health_200", "kernel_ready_true", "kernel_instance_offset_70",
                "bridge_healthz_200", "bridge_kernel_channel_up", "bridge_points_to_23342",
                "bridge_backend_prokaryon", "bridge_default_model_deepseek_flash",
                "session_status_200", "cdp_9403_owner_is_dev_pid",
                "avail_mb_ge_6144", "shared_owners_unchanged"]
    corroboration = {
        "vite_5243_owned_by_dev_node_pid": vite_ok,
        "vite_5243_owners": dev70_owners.get("5243", []),
        "dev_node_pid_from_state": dev_node_pid,
        "api_23403_owner_is_runtime_ports_pid": api_ok,
        "kernel_owner_matches_health_pid": bool(kernel_owner)
        and kernel_health_pid in kernel_owner,
        "bridge_owner_matches_health_pid": bool(bridge_owner)
        and bridge_health_pid in bridge_owner,
        "runtime_ports_pid": rp_pid,
        "cdp_9403_owners": cdp_owners,
    }
    return {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "checks": checks,
        "required": required,
        "all_required_true": all(checks[k] is True for k in required),
        "corroboration": corroboration,
        "raw": {
            "avail_mb": avail_mb(),
            "runtime_ports": rp,
            "kernel_health": {"code": kcode, "body": kbody},
            "bridge_healthz": {"code": bcode, "kernelChannel": bdata.get("kernelChannel"),
                              "kernelBaseUrl": bdata.get("kernelBaseUrl"),
                              "pid": bdata.get("pid"),
                              "kernel_backend": kback},
            "session_status_code": scode,
            "dev70_owners": dev70_owners,
            "shared_now": shared_now,
            "shared_compare": shared_now_cmp,
            "protected_others_now": protected_now,
            "kernel_owner_vs_health_pid": {"owner": kernel_owner,
                                           "health_pid": kernel_health_pid},
            "bridge_owner_vs_health_pid": {"owner": bridge_owner,
                                           "health_pid": bridge_health_pid},
            "owned_pids": {str(p): proc_info(p) for p in
                           [x for v in dev70_owners.values() for x in v]
                           + [rp_pid] if isinstance(p, int)},
        },
    }


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "snapshot"
    if mode == "snapshot":
        out = snapshot()
    elif mode == "ports":
        lm = listen_map()
        out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "avail_mb": avail_mb(),
               "dev70": owners_map(DEV_FAMILY, lm),
               "shared": owners_map(SHARED, lm),
               "protected_others": owners_map(PROTECTED_OTHER, lm)}
    elif mode == "ready":
        out = ready()
    else:
        raise SystemExit("mode: snapshot|ports|ready")
    text = json.dumps(out, ensure_ascii=False, indent=2, default=str)
    if len(sys.argv) > 2:
        pathlib.Path(sys.argv[2]).write_text(text, encoding="utf-8")
        print(json.dumps({"out": sys.argv[2]}, ensure_ascii=False))
    else:
        print(text)
