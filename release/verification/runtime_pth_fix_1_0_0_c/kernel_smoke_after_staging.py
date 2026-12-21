"""Isolated cold-start smoke (kernel only) after staging bridge_guardian.py.

Validation target: packaged runtime python.exe -m 模块0_核适配层.u0_kernel_standalone
--backend prokaryon --port <free> ... -> /healthz 200; then --stop cleanup exact own PID.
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
SMOKE = BASE / "smoke_after_staging"
KDIR = SMOKE / "kernel"
RT = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9\resources\runtime")
PY = str(RT / "python" / "python.exe")
NO_WINDOW = 0x08000000

result = {"startedAt": datetime.datetime.now().isoformat(timespec="seconds"), "python": PY}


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
    return {"ok": False, "elapsed": round(time.time() - t0, 2), "attempts": attempts[-10:]}


def read_text(path):
    p = pathlib.Path(path)
    if not p.exists():
        return None
    return p.read_text(encoding="utf-8", errors="replace")[-6000:]


def clean_env():
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def cmdline_of(pid):
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-CimInstance Win32_Process -Filter \"ProcessId={int(pid)}\").CommandLine"],
            capture_output=True, timeout=10, creationflags=NO_WINDOW)
        return r.stdout.decode("utf-8", errors="replace").strip()
    except Exception:  # noqa: BLE001
        return ""


def kill_exact_own(pid, marker):
    cmd = cmdline_of(pid)
    if not cmd or marker not in cmd:
        return {"pid": pid, "killed": False, "reason": "pid_missing_or_cmdline_mismatch", "cmdline": cmd[:500]}
    r = subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, timeout=15, creationflags=NO_WINDOW)
    return {"pid": pid, "killed": r.returncode == 0, "taskkill_rc": r.returncode,
            "cmdline": cmd[:500], "stdout": r.stdout.decode("utf-8", errors="replace")[:500]}


# port selection: prefer 24436, else first free in 24436..24455
selected_port = None
for port in range(24436, 24456):
    if port_free(port):
        selected_port = port
        break
if selected_port is None:
    result["verdict"] = "BLOCKED(no_free_port)"
    (BASE / "smoke_kernel_after_staging.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(2)
KDIR.mkdir(parents=True, exist_ok=True)
result["port"] = selected_port

common_paths = [
    "--lease", str(KDIR / "kernel_instance.json"),
    "--guard-path", str(KDIR / "guard.json"),
    "--lock", str(KDIR / "kernel.lock"),
    "--launch-lock", str(KDIR / "launch.lock"),
    "--reset-flag", str(KDIR / "reset.flag"),
    "--events", str(KDIR / "guard_events.jsonl"),
    "--birth-dir", str(KDIR / "birth"),
    "--stdout", str(KDIR / "kernel_stdout.log"),
    "--stderr", str(KDIR / "kernel_stderr.log"),
    "--guard-stdout", str(KDIR / "guard_stdout.log"),
    "--guard-stderr", str(KDIR / "guard_stderr.log"),
]
launch_args = [
    PY, "-m", "模块0_核适配层.u0_kernel_standalone",
    "--backend", "prokaryon",
    "--port", str(selected_port),
    "--truth-db", str(KDIR / "truth_eureka.db"),
    "--provider-contract", str(RT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"),
] + common_paths
res = {"args": launch_args, "cwd": str(SMOKE)}
t0 = time.time()
try:
    r = subprocess.run(launch_args, cwd=str(SMOKE), env=clean_env(), capture_output=True, timeout=30, creationflags=NO_WINDOW)
    res["launch_rc"] = r.returncode
    res["launch_stdout"] = r.stdout.decode("utf-8", errors="replace")[:5000]
    res["launch_stderr"] = r.stderr.decode("utf-8", errors="replace")[:5000]
except subprocess.TimeoutExpired as exc:
    res["launch_rc"] = "TIMEOUT(30s)"
    res["launch_stdout"] = (exc.stdout or b"").decode("utf-8", errors="replace")[:5000] if isinstance(exc.stdout, bytes) else str(exc.stdout)[:5000]
    res["launch_stderr"] = (exc.stderr or b"").decode("utf-8", errors="replace")[:5000] if isinstance(exc.stderr, bytes) else str(exc.stderr)[:5000]
res["launch_elapsed"] = round(time.time() - t0, 2)

guard_pid = None
try:
    parsed = json.loads(res.get("launch_stdout") or "{}")
    guard_pid = parsed.get("guardPid")
except Exception:  # noqa: BLE001
    pass
res["guardPid"] = guard_pid

res["healthz"] = poll_healthz(selected_port, 60)
res["lease_exists"] = (KDIR / "kernel_instance.json").exists()
res["guard_exists"] = (KDIR / "guard.json").exists()
res["lease_raw"] = read_text(KDIR / "kernel_instance.json")
res["guard_raw"] = read_text(KDIR / "guard.json")
res["kernel_stdout_tail"] = read_text(KDIR / "kernel_stdout.log")
res["kernel_stderr_tail"] = read_text(KDIR / "kernel_stderr.log")
res["guard_stdout_tail"] = read_text(KDIR / "guard_stdout.log")
res["guard_stderr_tail"] = read_text(KDIR / "guard_stderr.log")
res["port_listening_before_stop"] = port_listening(selected_port)

stop_args = [PY, "-m", "模块0_核适配层.u0_kernel_standalone", "--stop"] + common_paths
try:
    r = subprocess.run(stop_args, cwd=str(SMOKE), env=clean_env(), capture_output=True, timeout=30, creationflags=NO_WINDOW)
    res["stop_rc"] = r.returncode
    res["stop_stdout"] = r.stdout.decode("utf-8", errors="replace")[:5000]
    res["stop_stderr"] = r.stderr.decode("utf-8", errors="replace")[:5000]
except subprocess.TimeoutExpired:
    res["stop_rc"] = "TIMEOUT(30s)"

deadline = time.time() + 15
while time.time() < deadline and port_listening(selected_port):
    time.sleep(0.5)

res["fallback_kills"] = []
if port_listening(selected_port) or (guard_pid and cmdline_of(guard_pid)):
    marker = str(KDIR)
    candidate_pids = []
    if guard_pid:
        candidate_pids.append(int(guard_pid))
    for fn in ['guard.json', 'kernel_instance.json']:
        p = KDIR / fn
        if p.exists():
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                for key in ('pid', 'kernelPid', 'guardPid', 'serverPid'):
                    v = d.get(key)
                    if isinstance(v, int):
                        candidate_pids.append(v)
            except Exception:  # noqa: BLE001
                pass
    for pid in sorted(set(candidate_pids)):
        info = kill_exact_own(pid, marker)
        if info.get("killed") or info.get("reason") != "pid_missing_or_cmdline_mismatch":
            res["fallback_kills"].append(info)
    deadline = time.time() + 10
    while time.time() < deadline and port_listening(selected_port):
        time.sleep(0.5)

res["port_listening_after_stop"] = port_listening(selected_port)
res["kernel_ok"] = bool(res.get("launch_rc") == 0 and res["healthz"].get("ok") and not res["port_listening_after_stop"])
result["kernel"] = res
result["verdict"] = "PASS" if res["kernel_ok"] else "FAIL"
result["finishedAt"] = datetime.datetime.now().isoformat(timespec="seconds")
(BASE / "smoke_kernel_after_staging.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "verdict": result["verdict"],
    "port": selected_port,
    "launch_rc": res.get("launch_rc"),
    "launch_elapsed": res.get("launch_elapsed"),
    "guardPid": guard_pid,
    "healthz_ok": res["healthz"].get("ok"),
    "healthz_elapsed": res["healthz"].get("elapsed"),
    "lease_exists": res["lease_exists"],
    "guard_exists": res["guard_exists"],
    "port_before_stop": res["port_listening_before_stop"],
    "stop_rc": res.get("stop_rc"),
    "fallback_kills": res["fallback_kills"],
    "port_after_stop": res["port_listening_after_stop"],
}, ensure_ascii=False, indent=2))
sys.exit(0 if res["kernel_ok"] else 1)
