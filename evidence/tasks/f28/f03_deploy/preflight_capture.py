"""F03-DEPLOY pre-deploy preflight / baseline capture (READ-ONLY).

Captures: port owners (8770/4096/23333/4096..4115), healthz, capability semantics,
Q3 payload probe, ledger raw+active counts, kernel lease, madoka state, 8770 clients,
source file hashes. Writes JSON to <outdir>/pre_deploy/preflight.json + copies byte
snapshots of deploy-target files. Does NOT restart anything, does NOT write product code.
"""
import os, sys, json, time, hashlib, urllib.request, urllib.error, shutil

PROJ = r"d:\eureka_agent"
MOD0 = os.path.join(PROJ, "modules", "\u6a21\u57570_\u6838\u9002\u914d\u5c42")
BRIDGE = os.path.join(MOD0, "u0_http_bridge.py")
LEDGER_PY = os.path.join(MOD0, "u0_capability_ledger.py")
SESSION_BRIDGE = os.path.join(MOD0, "u0_session_capability_bridge.py")
CONSUMER = os.path.join(MOD0, "u0_capability_semantics_consumer.py")
GOVCONSUMER = os.path.join(MOD0, "u0_governance_consumer.py")
LEDGER_JSONL = os.path.join(MOD0, "data", "capability_ledger.jsonl")
LEASE = os.path.join(MOD0, "data", "logs", "kernel_instance.json")
MADOKA = os.path.join(PROJ, "modules", "\u6a21\u57573_\u63a7\u5236\u9762\u95f8\u95e8", "data", "logs", "madoka_state.json")

OUT = os.path.join(PROJ, "test_reports", "f28", "f03_deploy")
PRE = os.path.join(OUT, "pre_deploy")
SNAP = os.path.join(PRE, "snapshot")


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def filestat(path):
    if not os.path.isfile(path):
        return {"exists": False, "path": path}
    st = os.stat(path)
    return {
        "exists": True,
        "path": path,
        "size": st.st_size,
        "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)),
        "sha256": sha256(path),
    }


def http(method, url, body=None, timeout=10):
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            try:
                return {"status": r.status, "json": json.loads(raw), "raw": raw}
            except Exception:
                return {"status": r.status, "json": None, "raw": raw}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            j = json.loads(raw)
        except Exception:
            j = None
        return {"status": e.code, "json": j, "raw": raw}
    except Exception as e:
        return {"status": None, "json": None, "raw": "", "error": repr(e)}


def tcp_world():
    """Return list of {port, state, pid, laddr, raddr} for TCP. Prefer psutil."""
    try:
        import psutil
        out = []
        for c in psutil.net_connections(kind="tcp"):
            try:
                lport = c.laddr.port if c.laddr else None
            except Exception:
                lport = None
            out.append({
                "port": lport,
                "state": c.status,
                "pid": c.pid,
                "laddr": (c.laddr.ip if c.laddr else None),
                "raddr": (c.raddr.ip + ":" + str(c.raddr.port) if c.raddr else None),
            })
        return out, "psutil"
    except Exception:
        pass
    # fallback: netstat -ano
    import subprocess
    out = []
    try:
        p = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=15)
        for line in p.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[0].upper() == "TCP":
                local, remote, state, pid = parts[1], parts[2], parts[3], parts[-1]
                try:
                    lport = int(local.rsplit(":", 1)[1])
                except Exception:
                    lport = None
                try:
                    pid_i = int(pid)
                except Exception:
                    pid_i = None
                out.append({"port": lport, "state": state, "pid": pid_i,
                            "laddr": local, "raddr": remote})
    except Exception:
        pass
    return out, "netstat"


def proc_info(pid):
    if not pid:
        return None
    try:
        import psutil
        p = psutil.Process(pid)
        return {"pid": pid, "name": p.name(), "create_time": time.strftime(
            "%Y-%m-%d %H:%M:%S", time.localtime(p.create_time())),
            "cmdline": p.cmdline()}
    except Exception:
        pass
    try:
        import subprocess
        p = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "$p=Get-CimInstance Win32_Process -Filter \"ProcessId=%d\"; "
                            "if($p){ \"$($p.Name)|$($p.CreationDate)|$($p.CommandLine)\" }" % pid],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=15)
        line = (p.stdout or "").strip()
        if line:
            name, ct, cmd = (line.split("|", 2) + ["", "", ""])[:3]
            return {"pid": pid, "name": name, "create_time": ct, "cmdline": cmd}
    except Exception:
        pass
    return {"pid": pid}


def ledger_diag():
    sys.path.insert(0, os.path.join(PROJ, "modules"))
    try:
        import importlib
        led = importlib.import_module("\u6a21\u57570_\u6838\u9002\u914d\u5c42.u0_capability_ledger")
        led.reset_cache()
        rows = led.active_rows()
        p = led.ledger_path()
        raw = []
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                raw = f.read().splitlines()
        compacts = {k: v for k, v in rows.items() if k.startswith("cap.compact")}
        active_legacy = [k for k in compacts if led.is_legacy_compact_key(k)]
        return {
            "ok": True,
            "ledger_path": p,
            "raw_lines": len(raw),
            "active_total": len(rows),
            "active_compact": len(compacts),
            "active_compact_keys": list(compacts.keys()),
            "active_legacy_compact": len(active_legacy),
            "active_legacy_keys": active_legacy,
            "expected_migration_tombstones": len(active_legacy),
        }
    except Exception as e:
        return {"ok": False, "error": repr(e)}


def main():
    os.makedirs(PRE, exist_ok=True)
    os.makedirs(SNAP, exist_ok=True)
    result = {"captured_at": now(), "kind": "F03-DEPLOY pre_deploy preflight (read-only)"}

    # ports / owners
    world, src = tcp_world()
    result["tcp_source"] = src
    listened = {}
    established_8770 = []
    kernel_range = []
    for c in world:
        st = (c.get("state") or "").upper()
        port = c.get("port")
        if st in ("LISTEN", "LISTENING"):
            listened[port] = c
        if port == 8770 and st in ("ESTABLISHED",):
            established_8770.append(c)
        if port is not None and 4096 <= port <= 4115 and st in ("LISTEN", "LISTENING"):
            kernel_range.append(c)
    ports = {}
    for want in (8770, 4096, 23333):
        c = listened.get(want)
        ports[str(want)] = {"listening": bool(c), "owner_pid": c["pid"] if c else None,
                            "proc": proc_info(c["pid"]) if c else None}
    result["ports"] = ports
    result["kernel_range_listeners_4096_4115"] = kernel_range
    result["bridge_8770_established_clients"] = established_8770
    result["bridge_8770_established_count"] = len(established_8770)

    # health / semantics / Q3
    result["bridge_healthz"] = http("GET", "http://127.0.0.1:8770/healthz")
    result["kernel_health"] = http("GET", "http://127.0.0.1:4096/api/health")
    result["capability_semantics"] = http("GET", "http://127.0.0.1:8770/api/capability/semantics")
    result["q3_revert_nonexistent"] = http(
        "POST", "http://127.0.0.1:8770/api/session/ses_deadbeefdeadbeefdeadbeef00/revert", body={})

    # host resources
    try:
        import ctypes

        class MEM(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MEM()
        m.dwLength = ctypes.sizeof(MEM)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        result["resources"] = {"avail_mb": round(m.ullAvailPhys / 1048576, 1),
                               "total_mb": round(m.ullTotalPhys / 1048576, 1)}
    except Exception as e:
        result["resources"] = {"error": repr(e)}

    # source hashes
    result["source_files"] = {
        "u0_http_bridge.py": filestat(BRIDGE),
        "u0_capability_ledger.py": filestat(LEDGER_PY),
        "u0_session_capability_bridge.py": filestat(SESSION_BRIDGE),
        "u0_capability_semantics_consumer.py": filestat(CONSUMER),
        "u0_governance_consumer.py": filestat(GOVCONSUMER),
        "capability_ledger.jsonl": filestat(LEDGER_JSONL),
    }

    # lease / madoka
    try:
        with open(LEASE, encoding="utf-8") as f:
            result["kernel_lease"] = json.load(f)
    except Exception as e:
        result["kernel_lease"] = {"error": repr(e)}
    try:
        with open(MADOKA, encoding="utf-8") as f:
            result["madoka_state"] = json.load(f)
    except Exception as e:
        result["madoka_state"] = {"error": repr(e)}

    result["ledger_diag"] = ledger_diag()

    # byte snapshot of deploy-target files
    snap_map = {}
    for path in (BRIDGE, LEDGER_PY, SESSION_BRIDGE, CONSUMER, GOVCONSUMER, LEDGER_JSONL, LEASE):
        if os.path.isfile(path):
            dst = os.path.join(SNAP, os.path.basename(path))
            shutil.copy2(path, dst)
            snap_map[os.path.basename(path)] = {"from": path, "to": dst, "sha256": sha256(path),
                                                "size": os.path.getsize(path)}
    result["snapshot"] = snap_map

    outp = os.path.join(PRE, "preflight.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    # concise console summary
    print("PREFLIGHT written:", outp)
    print("ports:", {k: (v["listening"], v["owner_pid"]) for k, v in ports.items()})
    print("8770_established_clients:", result["bridge_8770_established_count"])
    print("healthz_status:", result["bridge_healthz"].get("status"),
          "kernelChannel:", (result["bridge_healthz"].get("json") or {}).get("data", {}).get("kernelChannel"))
    print("semantics_status:", result["capability_semantics"].get("status"),
          "count:", ((result["capability_semantics"].get("json") or {}).get("data") or {}).get("count"))
    q3 = (result["q3_revert_nonexistent"].get("json") or {}).get("error") or {}
    print("Q3_status:", result["q3_revert_nonexistent"].get("status"),
          "keys:", sorted(q3.keys()))
    ld = result["ledger_diag"]
    print("ledger: raw=%s active=%s active_legacy=%s expected_tombstones=%s" % (
        ld.get("raw_lines"), ld.get("active_total"), ld.get("active_legacy_compact"),
        ld.get("expected_migration_tombstones")))
    print("resources avail_mb:", result["resources"].get("avail_mb"))
    print("source bridge sha:", result["source_files"]["u0_http_bridge.py"].get("sha256"))
    print("source govconsumer mtime:", result["source_files"]["u0_governance_consumer.py"].get("mtime"))


if __name__ == "__main__":
    main()
