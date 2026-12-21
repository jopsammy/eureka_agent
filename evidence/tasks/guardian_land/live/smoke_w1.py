# -*- coding: utf-8 -*-
"""W1 isolated live smoke: prokaryon guardian adopt/spawn + kill-kernel auto-respawn.

Isolated ports/paths only (24336, test_reports/guardian_land/live). Never touches 23336/21988.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
LIVE = os.path.join(ROOT, "test_reports", "guardian_land", "live")
PORT = 24336
TRUTH = os.path.join(LIVE, "truth_guardian_live.db")
CONTRACT = os.path.join(ROOT, "modules", "\u6a21\u5757i_EurekaProkaryon", "contracts", "provider_contract.json")
MODEL_REF = "Cherry-deepseek/deepseek-v4-flash"

PATHS = {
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

NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def health(port=None):
    port = port or PORT
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/api/health" % port, timeout=1.5) as r:
            body = json.loads(r.read().decode("utf-8", "replace") or "{}")
            return 200 <= r.status < 300, body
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


def guard_cmd():
    return [sys.executable, "-m", "\u6a21\u57570_\u6838\u9002\u914d\u5c42.kernel_guardian",
            "--backend", "prokaryon", "--port", str(PORT),
            "--truth-db", TRUTH, "--provider-contract", CONTRACT, "--model-ref", MODEL_REF,
            "--lease", PATHS["lease"], "--guard-path", PATHS["guard"],
            "--lock", PATHS["lock"], "--launch-lock", PATHS["launch_lock"],
            "--reset-flag", PATHS["reset"], "--events", PATHS["events"],
            "--birth-dir", PATHS["birth"], "--stdout", PATHS["stdout"],
            "--stderr", PATHS["stderr"], "--guard-stdout", PATHS["guard_out"],
            "--guard-stderr", PATHS["guard_err"],
            "--poll-interval", "1.0", "--miss-threshold", "2"]


def main():
    os.makedirs(LIVE, exist_ok=True)
    env = dict(os.environ)
    env.pop("EUREKA_KERNEL_BASE_URL", None)
    env.pop("EUREKA_KERNEL_PORT", None)
    env["EUREKA_KERNEL_BACKEND"] = "prokaryon"
    env["PYTHONPATH"] = os.path.join(ROOT, "modules")
    env["PYTHONUTF8"] = "1"
    for key in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG", "EUREKA_BRIDGE_PORT"):
        env.pop(key, None)
    out = open(PATHS["guard_out"], "a", encoding="utf-8")
    err = open(PATHS["guard_err"], "a", encoding="utf-8")
    proc = subprocess.Popen(guard_cmd(), cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                            stdout=out, stderr=err, creationflags=NO_WINDOW)
    out.close()
    err.close()
    t0 = time.time()
    lease = None
    ok = False
    while time.time() - t0 < 45:
        lease = read(PATHS["lease"])
        h, body = health()
        if lease and lease.get("state") == "ready" and lease.get("pid") and alive(lease["pid"]) and h:
            ok = True
            break
        time.sleep(0.5)
    result = {"phase": "first_ready", "ok": ok, "elapsedS": round(time.time() - t0, 2),
              "guardPid": proc.pid, "lease": lease, "health": body}
    print(json.dumps(result, ensure_ascii=False))
    if not ok:
        return 1

    old_pid = int(lease["pid"])
    old_lease_id = lease.get("leaseId")
    tk = time.time()
    kill_exact(old_pid)
    died = time.time()
    new_lease = None
    recovered = False
    while time.time() - tk < 70:
        new_lease = read(PATHS["lease"])
        h, body = health()
        if (new_lease and new_lease.get("state") == "ready"
                and new_lease.get("pid") and int(new_lease["pid"]) != old_pid
                and alive(new_lease["pid"]) and h):
            recovered = True
            break
        time.sleep(0.5)
    result2 = {"phase": "kill_kernel", "ok": recovered,
               "recoverS": round(time.time() - tk, 2),
               "oldKernelPid": old_pid, "newKernelPid": (new_lease or {}).get("pid"),
               "oldLeaseId": old_lease_id, "newLeaseId": (new_lease or {}).get("leaseId"),
               "leaseGeneration": (new_lease or {}).get("generation"),
               "lease": new_lease, "health": body}
    print(json.dumps(result2, ensure_ascii=False))

    # teardown: stop guard + its kernel by exact PID (isolated only)
    subprocess.run(
                   [sys.executable, "-m", "\u6a21\u57570_\u6838\u9002\u914d\u5c42.kernel_guardian",
                    "--stop", "--lease", PATHS["lease"], "--guard-path", PATHS["guard"],
                    "--lock", PATHS["lock"], "--launch-lock", PATHS["launch_lock"],
                    "--reset-flag", PATHS["reset"], "--events", PATHS["events"],
                    "--birth-dir", PATHS["birth"], "--stdout", PATHS["stdout"],
                    "--stderr", PATHS["stderr"], "--guard-stdout", PATHS["guard_out"],
                    "--guard-stderr", PATHS["guard_err"]],
                   cwd=ROOT, env=env, capture_output=True, text=True, creationflags=NO_WINDOW)
    time.sleep(1)
    for pid in (getattr(proc, "pid", None), (new_lease or {}).get("pid")):
        if alive(pid):
            kill_exact(pid)
    return 0 if recovered else 1


if __name__ == "__main__":
    sys.exit(main())
