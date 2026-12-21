"""W7-1 environment probe: precheck / preflight / cleanup evidence.

Read-only for shared surfaces (kernel 4096, bridge 8770, human Cherry 23333).
Phase via argv[1]: precheck | preflight | cleanup | sharedcheck
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

try:
    import psutil
except Exception:  # pragma: no cover
    psutil = None

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f27", "w7_1")
BRIDGE = "http://127.0.0.1:8770"
KERNEL = "http://127.0.0.1:4096"
LEASE = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "logs", "kernel_instance.json")
PORTS = {"vite": 5218, "cdp": 9378, "api": 23378}
SHARED = {"kernel": 4096, "bridge": 8770, "human_cherry": 23333}


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def get_json(url, timeout=5.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except Exception as exc:
        return None, {"error": repr(exc)}


def unwrap(doc):
    if isinstance(doc, dict) and isinstance(doc.get("data"), dict):
        return doc["data"]
    return doc if isinstance(doc, dict) else {}


def bridge_health():
    st, doc = get_json(BRIDGE + "/healthz", 5.0)
    data = unwrap(doc)
    counters = data.get("bridgeCounters") or {}
    b7 = data.get("b7") or {}
    return {
        "status": st,
        "pid": data.get("pid"),
        "kernelChannel": data.get("kernelChannel"),
        "kernelBaseUrl": data.get("kernelBaseUrl"),
        "sseClientBusy": counters.get("sseClientBusy"),
        "sseClientCapacity": counters.get("sseClientCapacity"),
        "workerBusy": counters.get("workerBusy"),
        "workerCapacity": counters.get("workerCapacity"),
        "connectionsBusy": counters.get("connectionsBusy"),
        "connectionsCapacity": counters.get("connectionsCapacity"),
        "queueDepth": counters.get("queueDepth"),
        "sseHandoffs": counters.get("sseHandoffs"),
        "accepted": counters.get("accepted"),
        "b7_state": b7.get("state"),
        "b7_pid": b7.get("pid"),
        "b7_watermark": (b7.get("watermark") or {}).get("last_seq"),
        "b7_queueDepth": b7.get("queueDepth"),
        "raw_error": doc.get("error") if isinstance(doc, dict) else None,
    }


def kernel_health():
    st, doc = get_json(KERNEL + "/api/health", 5.0)
    return {"status": st, "body": doc}


def lease():
    try:
        with open(LEASE, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        return {k: d.get(k) for k in ("kind", "pid", "kernelPid", "actualPort", "state",
                                      "generation", "guardPid", "asOf", "fallback")}
    except Exception as exc:
        return {"error": repr(exc)}


def port_state(port):
    s = socket.socket()
    s.settimeout(0.5)
    rc = s.connect_ex(("127.0.0.1", port))
    s.close()
    return "OPEN" if rc == 0 else "closed"


def port_owners():
    """Listening owner PIDs via netstat (IPv4+IPv6, full owner set, no -First 1)."""
    try:
        out = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=20).stdout
    except Exception as exc:
        return {"error": repr(exc)}
    owners = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() != "TCP":
            continue
        local, state, pid = parts[1], parts[3].upper(), parts[4]
        if state != "LISTENING":
            continue
        try:
            p = int(local.rsplit(":", 1)[1])
        except Exception:
            continue
        owners.setdefault(p, set()).add(int(pid))
    return {str(p): sorted(owners.get(p, [])) for p in list(PORTS.values()) + list(SHARED.values())}


def proc_info(pid):
    if not pid or psutil is None:
        return None
    try:
        p = psutil.Process(int(pid))
        return {"pid": p.pid, "name": p.name(), "create_time": p.create_time(),
                "rss_mb": round(p.memory_info().rss / 1024 / 1024, 2)}
    except Exception as exc:
        return {"pid": pid, "error": repr(exc)}


def mem():
    if psutil is None:
        return None
    v = psutil.virtual_memory()
    return {"avail_mb": int(v.available / 1024 / 1024), "total_mb": int(v.total / 1024 / 1024)}


def runtime_ports():
    p = os.path.join(ROOT, "test_reports", "runtime_ports_dev-45.json")
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception as exc:
        return {"error": repr(exc), "path": p}


def api_probe(port):
    res = {}
    for path in ("/", "/api/health", "/healthz"):
        st, doc = get_json("http://127.0.0.1:%d%s" % (port, path), 3.0)
        res[path] = {"status": st, "body": doc if path != "/" else "skipped-body"}
    return res


def main():
    phase = sys.argv[1] if len(sys.argv) > 1 else "precheck"
    rec = {
        "phase": phase,
        "at": now(),
        "bridge_8770": bridge_health(),
        "kernel_4096_health": kernel_health(),
        "kernel_lease": lease(),
        "ports_state": {name: port_state(p) for name, p in PORTS.items()},
        "shared_ports_state": {name: port_state(p) for name, p in SHARED.items()},
        "port_owners": port_owners(),
        "memory": mem(),
    }
    if phase in ("preflight", "cleanup"):
        rec["runtime_ports_dev45"] = runtime_ports()
        rec["instance_api_23378"] = api_probe(PORTS["api"])
        owners = rec.get("port_owners") or {}
        pids = set()
        for key in ("5218", "9378", "23378"):
            for pid in owners.get(key) or []:
                pids.add(pid)
        rec["instance_proc_info"] = [proc_info(p) for p in sorted(pids)]
    if phase == "cleanup":
        meta_path = os.path.join(OUT, "dev45_launcher.json")
        try:
            with open(meta_path, "r", encoding="utf-8") as fh:
                rec["launcher_meta"] = json.load(fh)
        except Exception as exc:
            rec["launcher_meta"] = {"error": repr(exc)}

    path = os.path.join(OUT, "%s.json" % phase)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=2)
    print(json.dumps(rec, ensure_ascii=False)[:1800])


if __name__ == "__main__":
    main()
