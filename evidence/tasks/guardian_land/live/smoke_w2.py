# -*- coding: utf-8 -*-
"""W2 isolated live smoke: standalone bridge guard + kill-bridge auto-respawn + kernel re-attach.

Isolated ports/paths only (kernel 24336 / bridge 8870). Never touches 23336/8770/21988.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MODULES = os.path.join(ROOT, "modules")
LIVE = os.path.join(ROOT, "test_reports", "guardian_land", "live")
KPORT = 24336
BPORT = 8870
TRUTH = os.path.join(LIVE, "truth_guardian_live.db")
CONTRACT = os.path.join(MODULES, "\u6a21\u5757i_EurekaProkaryon", "contracts", "provider_contract.json")
MODEL_REF = "Cherry-deepseek/deepseek-v4-flash"
sys.path.insert(0, MODULES)

KPATHS = {
    "lease": os.path.join(LIVE, "kernel_instance.json"),
    "guard": os.path.join(LIVE, "kernel_standalone_guard.json"),
    "lock": os.path.join(LIVE, "kernel_shared.lock"),
    "launch_lock": os.path.join(LIVE, "kernel_launch.lock"),
    "reset": os.path.join(LIVE, "kernel_reset.request"),
    "events": os.path.join(LIVE, "kernel_guardian_events.log"),
    "birth": os.path.join(LIVE, "birth"),
    "stdout": os.path.join(LIVE, "kernel_stdout.log"),
    "stderr": os.path.join(LIVE, "kernel_stderr.log"),
    "guard_out": os.path.join(LIVE, "guard_stdout.log"),
    "guard_err": os.path.join(LIVE, "guard_stderr.log"),
}
BPATHS = {
    "guard": os.path.join(LIVE, "bridge_standalone_guard.json"),
    "sidecar": os.path.join(LIVE, "bridge_instance.json"),
    "log_dir": os.path.join(LIVE, "bridge_logs"),
    "stderr": os.path.join(LIVE, "bridge_stderr.log"),
    "events": os.path.join(LIVE, "bridge_standalone_events.log"),
}
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def http_json(url, timeout=1.5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return 200 <= r.status < 300, json.loads(r.read().decode("utf-8", "replace") or "{}")
    except Exception as exc:  # noqa
        return False, {"error": "%s: %s" % (type(exc).__name__, exc)}


def read(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def alive(pid):
    try:
        import psutil
        return bool(pid) and psutil.pid_exists(int(pid))
    except Exception:
        return False


def kill_exact(pid):
    import psutil
    try:
        p = psutil.Process(int(pid))
        p.terminate()
        p.wait(timeout=5)
    except Exception:
        try:
            p.kill()
        except Exception:
            pass


def kernel_cmd(extra=None):
    return [sys.executable, "-m", "\u6a21\u57570_\u6838\u9002\u914d\u5c42.kernel_guardian",
            "--backend", "prokaryon", "--port", str(KPORT),
            "--truth-db", TRUTH, "--provider-contract", CONTRACT, "--model-ref", MODEL_REF,
            "--lease", KPATHS["lease"], "--guard-path", KPATHS["guard"],
            "--lock", KPATHS["lock"], "--launch-lock", KPATHS["launch_lock"],
            "--reset-flag", KPATHS["reset"], "--events", KPATHS["events"],
            "--birth-dir", KPATHS["birth"], "--stdout", KPATHS["stdout"],
            "--stderr", KPATHS["stderr"], "--guard-stdout", KPATHS["guard_out"],
            "--guard-stderr", KPATHS["guard_err"],
            "--poll-interval", "1.0", "--miss-threshold", "2"] + (extra or [])


def env_base():
    env = dict(os.environ)
    env["EUREKA_KERNEL_BACKEND"] = "prokaryon"
    env["EUREKA_KERNEL_BASE_URL"] = "http://127.0.0.1:%d" % KPORT
    env["EUREKA_KERNEL_PORT"] = str(KPORT)
    env["PYTHONPATH"] = MODULES
    env["PYTHONUTF8"] = "1"
    for key in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG"):
        env.pop(key, None)
    return env


def bridge_health():
    ok, body = http_json("http://127.0.0.1:%d/healthz" % BPORT)
    if not ok or not isinstance(body, dict):
        return None
    payload = body.get("data") if isinstance(body.get("data"), dict) else body
    return payload if isinstance(payload, dict) else None


def wait_bridge_pid(old_pid=None, timeout=30):
    t = time.time()
    while time.time() - t < timeout:
        body = bridge_health()
        if body and body.get("pid") and (old_pid is None or int(body["pid"]) != int(old_pid)):
            return body
        time.sleep(0.5)
    return None


def main():
    os.makedirs(LIVE, exist_ok=True)
    os.makedirs(BPATHS["log_dir"], exist_ok=True)
    env = env_base()
    out = open(KPATHS["guard_out"], "a", encoding="utf-8")
    err = open(KPATHS["guard_err"], "a", encoding="utf-8")
    kg = subprocess.Popen(kernel_cmd(), cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                          stdout=out, stderr=err, creationflags=NO_WINDOW)
    out.close()
    err.close()
    lease = None
    t0 = time.time()
    while time.time() - t0 < 45:
        lease = read(KPATHS["lease"])
        if lease and lease.get("state") == "ready" and alive(lease.get("pid")):
            h, body = http_json("http://127.0.0.1:%d/api/health" % KPORT)
            if h:
                break
        time.sleep(0.5)
    if not lease or not alive(lease.get("pid")):
        print(json.dumps({"phase": "kernel_ready", "ok": False, "lease": lease}, ensure_ascii=False))
        return 1
    kernel_pid = int(lease["pid"])
    print(json.dumps({"phase": "kernel_ready", "ok": True, "kernelPid": kernel_pid,
                      "guardPid": kg.pid, "elapsedS": round(time.time() - t0, 2),
                      "leaseId": lease.get("leaseId")}, ensure_ascii=False))

    import importlib
    ub = importlib.import_module("\u6a21\u57570_\u6838\u9002\u914d\u5c42.u0_bridge_standalone")
    res = ub.launch_detached(
        port=BPORT, guard_path=BPATHS["guard"], sidecar_path=BPATHS["sidecar"],
        log_dir=BPATHS["log_dir"], stderr_path=BPATHS["stderr"],
        events_path=BPATHS["events"],
        env_extra={"EUREKA_KERNEL_BACKEND": "prokaryon",
                   "EUREKA_KERNEL_BASE_URL": env["EUREKA_KERNEL_BASE_URL"],
                   "EUREKA_KERNEL_PORT": str(KPORT)},
        wait_ready_s=8.0)
    print(json.dumps({"phase": "bridge_launch", **{k: res.get(k) for k in
                      ("launched", "reason", "guardPid", "guardPath")}}, ensure_ascii=False))
    bridge = wait_bridge_pid(None, timeout=30)
    if bridge is None:
        print(json.dumps({"phase": "bridge_ready", "ok": False, "launch": res}, ensure_ascii=False))
        return 1
    bridge_pid = int(bridge["pid"])
    print(json.dumps({"phase": "bridge_ready", "ok": True, "bridgePid": bridge_pid,
                      "kernelChannel": bridge.get("kernelChannel"),
                      "kernelBaseUrl": bridge.get("kernelBaseUrl")}, ensure_ascii=False))

    # kill bridge -> standalone guard should respawn it
    tk = time.time()
    kill_exact(bridge_pid)
    nb = wait_bridge_pid(bridge_pid, timeout=40)
    result = {"phase": "kill_bridge", "ok": nb is not None,
              "recoverS": round(time.time() - tk, 2),
              "oldBridgePid": bridge_pid, "newBridgePid": (nb or {}).get("pid"),
              "kernelChannel": (nb or {}).get("kernelChannel"),
              "kernelBaseUrl": (nb or {}).get("kernelBaseUrl")}
    print(json.dumps(result, ensure_ascii=False))
    if nb is None:
        return 1
    new_bridge_pid = int(nb["pid"])

    # kill kernel -> guardian respawns; bridge should re-attach to same port (no bridge restart)
    tk = time.time()
    old_kernel = int(read(KPATHS["lease"]).get("pid") or kernel_pid)
    kill_exact(old_kernel)
    new_lease = None
    lease_recover_s = None
    while time.time() - tk < 60:
        new_lease = read(KPATHS["lease"])
        if (new_lease and new_lease.get("state") == "ready"
                and new_lease.get("pid") and int(new_lease["pid"]) != old_kernel
                and alive(new_lease["pid"])):
            lease_recover_s = round(time.time() - tk, 2)
            break
        time.sleep(0.5)
    attach = None
    reconnect_s = None
    t2 = time.time()
    while time.time() - t2 < 30:
        ok, body = http_json("http://127.0.0.1:%d/api/session/status" % BPORT, timeout=3.0)
        if ok:
            attach = bridge_health() or {}
            reconnect_s = round(time.time() - t2, 2)
            break
        time.sleep(0.5)
    result2 = {"phase": "kill_kernel_under_bridge", "ok": attach is not None,
               "kernelRecoverS": lease_recover_s,
               "bridgeProxyReconnectS": reconnect_s,
               "oldKernelPid": old_kernel, "newKernelPid": (new_lease or {}).get("pid"),
               "leaseGeneration": (new_lease or {}).get("generation"),
               "bridgePidStable": (attach or {}).get("pid") == new_bridge_pid,
               "kernelChannel": (attach or {}).get("kernelChannel"),
               "kernelBaseUrl": (attach or {}).get("kernelBaseUrl")}
    print(json.dumps(result2, ensure_ascii=False))

    # teardown (isolated only, exact PIDs)
    subprocess.run([sys.executable, "-m", "\u6a21\u57570_\u6838\u9002\u914d\u5c42.u0_bridge_standalone",
                    "--stop", "--port", str(BPORT), "--guard-path", BPATHS["guard"],
                    "--sidecar", BPATHS["sidecar"]],
                   cwd=ROOT, env=env, capture_output=True, text=True, creationflags=NO_WINDOW)
    subprocess.run(kernel_cmd(["--stop"]), cwd=ROOT, env=env, capture_output=True,
                   text=True, creationflags=NO_WINDOW)
    time.sleep(1)
    for pid in (kg.pid, new_bridge_pid, (new_lease or {}).get("pid")):
        if alive(pid):
            kill_exact(pid)
    return 0 if result2.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
