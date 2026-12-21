"""Isolated cold-start smoke for packaged-relative _pth (kernel + bridge).

Constraints honored:
- total <= 3 min; per-step subprocess timeouts; fixed polling deadlines
- no PYTHONPATH/PYTHONHOME in env (verifies _pth ..\\modules)
- no-window flags; only exact own PIDs are terminated
- ports 24436 (kernel) / 24470 (bridge), pre-checked free
"""
import datetime
import json
import os
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request

BASE = pathlib.Path(r"D:\eureka_agent\test_reports\runtime_pth_fix_1_0_0_c")
SMOKE = BASE / "smoke"
RT = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9\resources\runtime")
PY = str(RT / "python" / "python.exe")
NO_WINDOW = 0x08000000

KERNEL_PORT = 24436
BRIDGE_PORT = 24470

result = {
    "startedAt": datetime.datetime.now().isoformat(timespec="seconds"),
    "python": PY,
    "ports": {"kernel": KERNEL_PORT, "bridge": BRIDGE_PORT},
}


def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def port_listening(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def http_get(url, timeout=2.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return {"ok": True, "status": resp.status, "body": body[:4000]}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def poll_healthz(port, deadline_s):
    t0 = time.time()
    attempts = []
    while time.time() - t0 < deadline_s:
        r = http_get(f"http://127.0.0.1:{port}/healthz")
        attempts.append({"t": round(time.time() - t0, 2), "result": r})
        if r.get("ok") and r.get("status") == 200:
            return {"ok": True, "elapsed": round(time.time() - t0, 2), "attempts": attempts}
        time.sleep(1.5)
    return {"ok": False, "elapsed": round(time.time() - t0, 2), "attempts": attempts[-8:]}


def read_text(path):
    p = pathlib.Path(path)
    if not p.exists():
        return None
    return p.read_text(encoding="utf-8", errors="replace")[-4000:]


def clean_env(extra=None):
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    env["PYTHONIOENCODING"] = "utf-8"
    if extra:
        env.update(extra)
    return env


# ── preflight ports ─────────────────────────────────────────────────────────
kf = port_free(KERNEL_PORT)
bf = port_free(BRIDGE_PORT)
result["preflight"] = {"kernelPortFree": kf, "bridgePortFree": bf}
if not (kf and bf):
    result["verdict"] = "BLOCKED(port_in_use)"
    (BASE / "smoke_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result["preflight"], ensure_ascii=False))
    sys.exit(2)

# ── kernel smoke ────────────────────────────────────────────────────────────
kdir = SMOKE / "kernel"
for sub in [kdir]:
    sub.mkdir(parents=True, exist_ok=True)
kernel_args = [
    PY, "-m", "模块0_核适配层.u0_kernel_standalone",
    "--backend", "prokaryon",
    "--port", str(KERNEL_PORT),
    "--truth-db", str(kdir / "truth_eureka.db"),
    "--provider-contract", str(RT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"),
    "--guard-path", str(kdir / "guard.json"),
    "--lease", str(kdir / "kernel_instance.json"),
    "--stdout", str(kdir / "kernel_stdout.log"),
    "--stderr", str(kdir / "kernel_stderr.log"),
    "--guard-stdout", str(kdir / "guard_stdout.log"),
    "--guard-stderr", str(kdir / "guard_stderr.log"),
]
kres = {"args": kernel_args, "cwd": str(SMOKE)}
t0 = time.time()
try:
    r = subprocess.run(kernel_args, cwd=str(SMOKE), env=clean_env(), capture_output=True, timeout=30, creationflags=NO_WINDOW)
    kres["launch_rc"] = r.returncode
    kres["launch_stdout"] = r.stdout.decode("utf-8", errors="replace")[:4000]
    kres["launch_stderr"] = r.stderr.decode("utf-8", errors="replace")[:4000]
except subprocess.TimeoutExpired as exc:
    kres["launch_rc"] = "TIMEOUT(30s)"
    kres["launch_stdout"] = (exc.stdout or b"").decode("utf-8", errors="replace")[:4000] if isinstance(exc.stdout, bytes) else str(exc.stdout)[:4000]
    kres["launch_stderr"] = (exc.stderr or b"").decode("utf-8", errors="replace")[:4000] if isinstance(exc.stderr, bytes) else str(exc.stderr)[:4000]
kres["launch_elapsed"] = round(time.time() - t0, 2)
kres["healthz"] = poll_healthz(KERNEL_PORT, 60)
kres["lease_exists"] = (kdir / "kernel_instance.json").exists()
kres["guard_exists"] = (kdir / "guard.json").exists()
kres["lease_raw"] = read_text(kdir / "kernel_instance.json")
kres["guard_raw"] = read_text(kdir / "guard.json")
kres["kernel_stdout_tail"] = read_text(kdir / "kernel_stdout.log")
kres["kernel_stderr_tail"] = read_text(kdir / "kernel_stderr.log")
kres["guard_stdout_tail"] = read_text(kdir / "guard_stdout.log")
kres["guard_stderr_tail"] = read_text(kdir / "guard_stderr.log")
kres["port_listening_before_stop"] = port_listening(KERNEL_PORT)

# stop using same --stop + same paths
stop_args = [
    PY, "-m", "模块0_核适配层.u0_kernel_standalone", "--stop",
    "--lease", str(kdir / "kernel_instance.json"),
    "--guard-path", str(kdir / "guard.json"),
    "--stdout", str(kdir / "kernel_stdout.log"),
    "--stderr", str(kdir / "kernel_stderr.log"),
    "--guard-stdout", str(kdir / "guard_stdout.log"),
    "--guard-stderr", str(kdir / "guard_stderr.log"),
]
try:
    r = subprocess.run(stop_args, cwd=str(SMOKE), env=clean_env(), capture_output=True, timeout=30, creationflags=NO_WINDOW)
    kres["stop_rc"] = r.returncode
    kres["stop_stdout"] = r.stdout.decode("utf-8", errors="replace")[:4000]
    kres["stop_stderr"] = r.stderr.decode("utf-8", errors="replace")[:4000]
except subprocess.TimeoutExpired:
    kres["stop_rc"] = "TIMEOUT(30s)"
dead_deadline = time.time() + 10
while time.time() < dead_deadline and port_listening(KERNEL_PORT):
    time.sleep(0.5)
kres["port_listening_after_stop"] = port_listening(KERNEL_PORT)
result["kernel"] = kres

# ── bridge smoke ────────────────────────────────────────────────────────────
bdir = SMOKE / "bridge"
blogdir = bdir / "logs"
blobdir = bdir / "cwd"
for sub in [bdir, blogdir, blobdir]:
    sub.mkdir(parents=True, exist_ok=True)
sidecar = bdir / "bridge_instance.json"
stderr_path = bdir / "bridge_stderr.log"
stdout_path = bdir / "bridge_stdout.log"
benv = clean_env({
    "EUREKA_BRIDGE_PORT": str(BRIDGE_PORT),
    "EUREKA_BRIDGE_HOST": "127.0.0.1",
    "EUREKA_BRIDGE_SIDECAR_PATH": str(sidecar),
    "EUREKA_BRIDGE_LOG_DIR": str(blogdir),
    "EUREKA_BRIDGE_STDERR_PATH": str(stderr_path),
    # smoke 隔离：不让 bridge 再 spawn b7_worker 子进程（减少副作用面；仅测桥自身 healthz/sidecar）
    "EUREKA_B7_WORKER_HOST": "off",
})
bargs = [PY, "-m", "模块0_核适配层.u0_http_bridge"]
bres = {"args": bargs, "cwd": str(blobdir), "env_bridge": {k: v for k, v in benv.items() if k.startswith("EUREKA_BRIDGE_") or k.startswith("EUREKA_B7_")}}
out_handle = open(stdout_path, "wb")
err_handle = open(stderr_path, "wb")
proc = subprocess.Popen(
    bargs,
    cwd=str(blobdir),
    env=benv,
    stdout=out_handle,
    stderr=err_handle,
    creationflags=NO_WINDOW,
)
bres["pid"] = proc.pid
try:
    bres["healthz"] = poll_healthz(BRIDGE_PORT, 60)
    time.sleep(0.8)
    bres["sidecar_exists"] = sidecar.exists()
    bres["sidecar_raw"] = read_text(sidecar)
    bres["healthz_after_sidecar"] = http_get(f"http://127.0.0.1:{BRIDGE_PORT}/healthz")
    bres["bridge_log_exists"] = (blogdir / "bridge.log").exists()
    bres["bridge_log_tail"] = read_text(blogdir / "bridge.log")
finally:
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
    bres["exit_code"] = proc.poll()
    out_handle.close()
    err_handle.close()
    bres["stdout_tail"] = read_text(stdout_path)
    bres["stderr_tail"] = read_text(stderr_path)
    dead_deadline = time.time() + 10
    while time.time() < dead_deadline and port_listening(BRIDGE_PORT):
        time.sleep(0.5)
    bres["port_listening_after_stop"] = port_listening(BRIDGE_PORT)
result["bridge"] = bres

# ── verdict ─────────────────────────────────────────────────────────────────
kernel_ok = (
    kres.get("launch_rc") == 0
    and kres["healthz"].get("ok")
    and not kres.get("port_listening_after_stop")
)
bridge_ok = (
    bres.get("healthz", {}).get("ok")
    and bres.get("sidecar_exists")
    and bres.get("exit_code") is not None
    and not bres.get("port_listening_after_stop")
)
result["kernel_ok"] = bool(kernel_ok)
result["bridge_ok"] = bool(bridge_ok)
result["verdict"] = "PASS" if (kernel_ok and bridge_ok) else ("KERNEL_FAIL" if not kernel_ok else "BRIDGE_FAIL")
result["finishedAt"] = datetime.datetime.now().isoformat(timespec="seconds")
(BASE / "smoke_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "verdict": result["verdict"],
    "kernel_launch_rc": kres.get("launch_rc"),
    "kernel_healthz_ok": kres["healthz"].get("ok"),
    "kernel_healthz_elapsed": kres["healthz"].get("elapsed"),
    "kernel_port_after_stop": kres.get("port_listening_after_stop"),
    "kernel_stop_rc": kres.get("stop_rc"),
    "bridge_healthz_ok": bres.get("healthz", {}).get("ok"),
    "bridge_sidecar_exists": bres.get("sidecar_exists"),
    "bridge_exit_code": bres.get("exit_code"),
    "bridge_port_after_stop": bres.get("port_listening_after_stop"),
}, ensure_ascii=False, indent=2))
sys.exit(0 if (kernel_ok and bridge_ok) else 1)
