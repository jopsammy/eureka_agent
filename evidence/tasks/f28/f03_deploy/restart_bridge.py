"""F03-DEPLOY controlled restart of the SHARED bridge 8770 (exact-PID).

- Stops ONLY the bridge PID tree (bridge listener on 8770 + its b7_worker children),
  explicitly EXCLUDING the kernel guardian (13600) and kernel (21340) PIDs.
- Never kills by process name / port range / tree of the kernel.
- Launches current workspace head (W4-M2 + F05-D10) detached, on 8770, kernel via lease.
- Bounded waits (code-level wall): port-free <=15s, healthz-ready <=45s; no unbounded loops.
Writes restart/restart_result.json. Does NOT touch public/, current-note, or kernel.
"""
import os, sys, time, json, subprocess, socket

PROJ = r"d:\eureka_agent"
MODULES = os.path.join(PROJ, "modules")
OUT = os.path.join(PROJ, "test_reports", "f28", "f03_deploy")
RDIR = os.path.join(OUT, "restart")
os.makedirs(RDIR, exist_ok=True)
STDOUT = os.path.join(RDIR, "bridge_stdout.log")
STDERR = os.path.join(RDIR, "bridge_stderr.log")

# Expected identities captured preflight (assert, do not trust blindly)
EXPECT_KERNEL_PID = 21340
EXPECT_GUARD_PID = 13600

DETACHED = 0x00000008
NEWGRP = 0x00000200
NOWIN = 0x08000000


def listen_pid(port):
    try:
        import psutil
        for c in psutil.net_connections(kind="tcp"):
            if c.status in ("LISTEN", "LISTENING") and getattr(c.laddr, "port", None) == port:
                return c.pid
    except Exception:
        pass
    # netstat fallback
    try:
        p = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=15)
        for line in p.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[0].upper() == "TCP" and parts[3].upper() in ("LISTENING", "LISTEN"):
                try:
                    if int(parts[1].rsplit(":", 1)[1]) == port:
                        return int(parts[-1])
                except Exception:
                    pass
    except Exception:
        pass
    return None


def pid_alive(pid):
    try:
        import psutil
        return psutil.pid_exists(pid)
    except Exception:
        try:
            p = subprocess.run(["powershell", "-NoProfile", "-Command",
                                "(Get-Process -Id %d -ErrorAction SilentlyContinue) -ne $null" % pid],
                               capture_output=True, text=True, timeout=10)
            return "True" in p.stdout
        except Exception:
            return False


def children(pid):
    try:
        import psutil
        return [c.pid for c in psutil.Process(pid).children(recursive=True)]
    except Exception:
        return []


def kill_exact(pids, timeout_s=10.0):
    """Kill a set of exact PIDs (never /T, never by name)."""
    killed = []
    import psutil
    for pid in pids:
        try:
            p = psutil.Process(pid)
            p.kill()
            killed.append(pid)
        except Exception as e:
            killed.append({"pid": pid, "err": repr(e)})
    # bounded reaping
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        alive = [pid for pid in pids if pid_alive(pid)]
        if not alive:
            break
        time.sleep(0.2)
    return killed


def wait_port_free(port, timeout_s=15.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if listen_pid(port) is None:
            return True
        time.sleep(0.25)
    return listen_pid(port) is None


def http_healthz(timeout=5):
    import urllib.request
    try:
        with urllib.request.urlopen("http://127.0.0.1:8770/healthz", timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:
        return None, {"error": repr(e)}


def main():
    res = {"started_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "steps": []}
    # checks before we touch anything
    old_pid = listen_pid(8770)
    res["old_8770_pid"] = old_pid
    res["kernel_pid_alive_before"] = pid_alive(EXPECT_KERNEL_PID)
    res["guard_pid_alive_before"] = pid_alive(EXPECT_GUARD_PID)
    kernel_pid_before = listen_pid(4096)
    res["kernel_4096_pid_before"] = kernel_pid_before
    if old_pid is None:
        res["verdict"] = "BLOCKED"
        res["reason"] = "no bridge listener on 8770 to restart"
        _write(res); print(json.dumps(res, ensure_ascii=False, indent=2)); return 2
    if old_pid in (EXPECT_KERNEL_PID, EXPECT_GUARD_PID):
        res["verdict"] = "BLOCKED"
        res["reason"] = "8770 listener pid collides with kernel/guardian pid; abort"
        _write(res); print(json.dumps(res, ensure_ascii=False, indent=2)); return 2
    if kernel_pid_before != EXPECT_KERNEL_PID:
        res["verdict"] = "BLOCKED"
        res["reason"] = "kernel 4096 owner != expected %d (got %r)" % (EXPECT_KERNEL_PID, kernel_pid_before)
        _write(res); print(json.dumps(res, ensure_ascii=False, indent=2)); return 2

    # collect bridge subtree, excluding kernel/guardian defensively
    kid = children(old_pid)
    excl = {EXPECT_KERNEL_PID, EXPECT_GUARD_PID}
    kill_set = [p for p in kid if p not in excl]
    res["steps"].append({"step": "children_of_old_bridge", "pid": old_pid, "children": kid,
                         "to_kill": kill_set, "excluded": list(excl)})

    # stop children first, then bridge
    if kill_set:
        res["steps"].append({"step": "kill_bridge_children", "killed": kill_exact(kill_set)})
    res["steps"].append({"step": "kill_bridge", "killed": kill_exact([old_pid])})

    free = wait_port_free(8770, 15.0)
    res["steps"].append({"step": "wait_port_free_8770", "free": free})
    if not free:
        res["verdict"] = "FAIL"
        res["reason"] = "8770 did not free within 15s after stopping old bridge"
        _write(res); print(json.dumps(res, ensure_ascii=False, indent=2)); return 1

    # kernel untouched?
    res["kernel_4096_pid_after_stop"] = listen_pid(4096)
    res["kernel_pid_alive_after_stop"] = pid_alive(EXPECT_KERNEL_PID)
    if not res["kernel_pid_alive_after_stop"] or res["kernel_4096_pid_after_stop"] != EXPECT_KERNEL_PID:
        res["verdict"] = "FAIL"
        res["reason"] = "kernel 4096 changed/disappeared during bridge stop"
        _write(res); print(json.dumps(res, ensure_ascii=False, indent=2)); return 1

    # launch new bridge (current head) detached
    env = os.environ.copy()
    env["PYTHONPATH"] = MODULES
    env["EUREKA_SPECTRUM_OFFSET"] = "0"
    env.pop("EUREKA_SELF_ITERATION", None)
    env["PYTHONIOENCODING"] = "utf-8"
    fout = open(STDOUT, "a", encoding="utf-8", errors="replace")
    ferr = open(STDERR, "a", encoding="utf-8", errors="replace")
    fout.write("\n==== F03-DEPLOY launch %s ====\n" % res["started_at"]); fout.flush()
    # ensure 8770 bind env not overridden by an explicit bridge port
    for k in ("EUREKA_BRIDGE_PORT",):
        env.pop(k, None)
    proc = subprocess.Popen(
        [sys.executable, "-m", "\u6a21\u57570_\u6838\u9002\u914d\u5c42.u0_http_bridge"],
        cwd=PROJ, env=env, stdin=subprocess.DEVNULL,
        stdout=fout, stderr=ferr,
        creationflags=DETACHED | NEWGRP | NOWIN,
    )
    res["new_launcher_pid"] = proc.pid

    # bounded readiness poll (<=45s), no fixed sleep
    deadline = time.monotonic() + 45.0
    ready = False
    last = None
    while time.monotonic() < deadline:
        st, body = http_healthz()
        last = {"status": st}
        data = (body or {}).get("data") or {}
        if st == 200 and data.get("pid") and data.get("kernelChannel") == "up":
            res["new_8770_pid"] = data.get("pid")
            res["healthz"] = body
            ready = True
            break
        time.sleep(0.5)
    res["steps"].append({"step": "wait_healthz_ready", "ready": ready, "last": last})
    res["healthz_ready_seconds_budget"] = 45.0

    if not ready:
        res["verdict"] = "FAIL"
        res["reason"] = "new bridge not healthy within 45s"
        _write(res); print(json.dumps(res, ensure_ascii=False, indent=2)); return 1

    # post checks
    res["kernel_4096_pid_after"] = listen_pid(4096)
    res["kernel_pid_alive_after"] = pid_alive(EXPECT_KERNEL_PID)
    res["guard_pid_alive_after"] = pid_alive(EXPECT_GUARD_PID)
    res["verdict"] = "PASS" if res["kernel_4096_pid_after"] == EXPECT_KERNEL_PID else "FAIL"
    res["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    _write(res)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["verdict"] == "PASS" else 1


def _write(res):
    with open(os.path.join(RDIR, "restart_result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    sys.exit(main())
