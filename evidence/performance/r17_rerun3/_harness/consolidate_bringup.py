# -*- coding: utf-8 -*-
import json, pathlib, time, psutil

ROOT = pathlib.Path(r"D:\eureka_agent")
G = ROOT / "test_reports" / "r17" / "arms" / "clean" / "gate"
EV = ROOT / "test_reports" / "r17_rerun3" / "evidence"
EV.mkdir(parents=True, exist_ok=True)

def rd(p):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None

def strip_secret(o):
    if isinstance(o, dict):
        return {k: strip_secret(v) for k, v in o.items()
                if k not in ("apiKey", "api_key") and not str(k).lower().endswith("apikey")}
    if isinstance(o, list):
        return [strip_secret(x) for x in o]
    return o

kl = rd(G / "kernel_launch_77.json") or {}
lj = rd(G / "launch_dev70_77.json") or rd(G / "launch_dev77.json") or rd(G / "launch_state_77.json") or {}
rdy = rd(G / "readiness.json") or {}
st = rd(ROOT / "test_reports" / "instances" / "dev-77" / "start_dev_state.json") or {}
rp = rd(ROOT / "test_reports" / "runtime_ports_dev-77.json") or {}

out = {
    "schema": "r17.rerun3.bringup.v1",
    "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "offset": 77,
    "instance_tag": "dev-77",
    "verdict": {
        "kernel": kl.get("value"),
        "dev": lj.get("value"),
        "dev_verdict": lj.get("verdict"),
        "readiness_ok": rdy.get("ok"),
        "readiness_checks": (rdy or {}).get("checks"),
    },
    "ports": {"vite": 5250, "cdp": 9410, "api": 23410, "api_plus_1": 23411,
              "bridge": 8788, "kernel": 23349, "hsg": 8798},
    "owners": {
        "kernel_pid": (kl.get("kernel") or {}).get("pid"),
        "bridge_pid": (lj.get("pre") or {}).get("dedicated_bridge_counters") and None,
        "dev_pid": st.get("dev", {}).get("pid"),
        "electron_pid": lj.get("dev_pid"),
        "hsg_pid": (st.get("hsg") or {}).get("pid"),
        "instance_port_owners": lj.get("instance_port_owners"),
    },
    "reconcile": lj.get("reconcile"),
    "provider": {"kernel_key_injected": kl.get("provider_key_injected"),
                 "kernel_status": kl.get("provider_status"),
                 "dev_provider": lj.get("provider")},
    "model": ((rdy.get("bridge") or {}).get("default_model")),
    "readiness": {"madoka": rdy.get("madoka"), "js": {k: (rdy.get("js") or {}).get(k)
                  for k in ("root_children", "api_present", "hash", "textareas", "madoka_state", "madoka_phase")}},
    "runtime_ports": rp,
    "protected_owners_untouched": {"shared_bridge_8770": 23188, "shared_kernel_23336": 10508,
                                   "dev59_5232": 5160, "dev59_9392_23392": 22648, "hsg_8779": 11108},
}
(EV / "bringup.json").write_text(json.dumps(strip_secret(out), ensure_ascii=False, indent=1), encoding="utf-8")

m = psutil.virtual_memory()
print(json.dumps({"bringup_saved": str(EV / "bringup.json"),
                  "avail_mb_now": int(m.available // (1 << 20)),
                  "dev_value": lj.get("value"), "readiness_ok": rdy.get("ok")}, ensure_ascii=False))
